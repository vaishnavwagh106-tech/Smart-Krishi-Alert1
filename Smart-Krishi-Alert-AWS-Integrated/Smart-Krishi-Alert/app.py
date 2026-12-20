import os
import sqlite3
import logging
from datetime import date, datetime
from functools import wraps

import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

from engine.advisory import build_advisories, CROP_GUIDANCE
from aws_services import configure_cloudwatch_logging, get_s3_client, s3_is_configured, list_crop_photos, upload_crop_photo

load_dotenv()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'farmers.db')
WEATHER_KEY = os.getenv('GOOGLE_WEATHER_API_KEY', '').strip()
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'replace-this-development-key')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB per request
configure_cloudwatch_logging(app)

CROP_INFO = {
    'Wheat': {'icon': '🌾', 'season': 'Rabi', 'note': 'Track crop condition regularly and follow locally recommended irrigation and nutrient schedules.'},
    'Rice': {'icon': '🌱', 'season': 'Kharif / Rabi', 'note': 'Water management depends on the rice establishment method and local soil conditions.'},
    'Sugarcane': {'icon': '🎋', 'season': 'Annual / seasonal', 'note': 'Monitor soil moisture, drainage and crop health throughout the growing period.'},
    'Onion': {'icon': '🧅', 'season': 'Rabi / Kharif', 'note': 'Avoid prolonged leaf wetness and monitor the crop for visible disease symptoms.'},
    'Tomato': {'icon': '🍅', 'season': 'Season-dependent', 'note': 'Monitor leaves, stems and fruits regularly; use locally recommended crop protection practices.'},
    'Soybean': {'icon': '🫘', 'season': 'Kharif', 'note': 'Check field drainage and inspect plants for pest or disease symptoms.'},
    'Cotton': {'icon': '☁️', 'season': 'Kharif', 'note': 'Monitor soil moisture and scout the crop regularly for insect activity.'},
    'Maize': {'icon': '🌽', 'season': 'Season-dependent', 'note': 'Monitor moisture conditions and inspect plants during each growth phase.'},
}
GROWTH_STAGES = ['Not specified', 'Germination', 'Seedling', 'Vegetative', 'Flowering', 'Fruiting / Grain filling', 'Maturity / Harvest']
VALID_GROWTH_STAGES = set(GROWTH_STAGES) | {stage for info in CROP_GUIDANCE.values() for stage in info.get('stages', [])}


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def init_db():
    with get_db() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS farmers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
            location TEXT DEFAULT '', latitude REAL, longitude REAL, crops TEXT DEFAULT ''
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS farmer_crops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_id INTEGER NOT NULL,
            crop_name TEXT NOT NULL,
            sowing_date TEXT,
            growth_stage TEXT DEFAULT 'Not specified',
            variety TEXT DEFAULT '', soil_type TEXT DEFAULT '', irrigation_method TEXT DEFAULT '',
            observed_condition TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(farmer_id, crop_name),
            FOREIGN KEY(farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
        )''')
        # Add new crop-profile fields safely to databases created by older versions.
        existing_columns = {row['name'] for row in db.execute('PRAGMA table_info(farmer_crops)').fetchall()}
        for column, definition in {
            'variety': "TEXT DEFAULT ''",
            'soil_type': "TEXT DEFAULT ''",
            'irrigation_method': "TEXT DEFAULT ''",
            'observed_condition': "TEXT DEFAULT ''",
        }.items():
            if column not in existing_columns:
                db.execute(f'ALTER TABLE farmer_crops ADD COLUMN {column} {definition}')
        # Migrate crop names from the earlier comma-separated field without deleting old data.
        farmers = db.execute('SELECT id, crops FROM farmers').fetchall()
        for farmer in farmers:
            for crop in (farmer['crops'] or '').split(','):
                crop = crop.strip()
                if crop in CROP_INFO:
                    db.execute('INSERT OR IGNORE INTO farmer_crops (farmer_id, crop_name) VALUES (?, ?)', (farmer['id'], crop))


def current_farmer():
    farmer_id = session.get('farmer_id')
    if not farmer_id:
        return None
    with get_db() as db:
        return db.execute('SELECT * FROM farmers WHERE id=?', (farmer_id,)).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_farmer():
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped


def get_farmer_crops(farmer_id):
    with get_db() as db:
        rows = db.execute('SELECT * FROM farmer_crops WHERE farmer_id=? ORDER BY crop_name', (farmer_id,)).fetchall()
    result = []
    today = date.today()
    for row in rows:
        item = dict(row)
        item.update(CROP_INFO.get(row['crop_name'], {}))
        item['days_after_sowing'] = None
        if row['sowing_date']:
            try:
                item['days_after_sowing'] = max(0, (today - date.fromisoformat(row['sowing_date'])).days)
            except ValueError:
                pass
        result.append(item)
    return result


def _weather_number(value):
    if isinstance(value, dict):
        return value.get('value', value.get('degrees', value.get('percent')))
    return value


def get_weather(lat, lon):
    """Fetch current conditions and, when enabled, a multi-day forecast."""
    if not WEATHER_KEY:
        raise RuntimeError('Google Weather API key is not configured in .env.')
    common = {'key': WEATHER_KEY, 'location.latitude': lat, 'location.longitude': lon, 'languageCode': 'en'}
    response = requests.get('https://weather.googleapis.com/v1/currentConditions:lookup', params=common, timeout=15)
    if not response.ok:
        try:
            detail = response.json().get('error', {}).get('message', response.text[:180])
        except ValueError:
            detail = response.text[:180]
        raise RuntimeError(f'Google Weather API ({response.status_code}): {detail}')
    data = response.json()
    current = {
        'temperature': _weather_number(data.get('temperature')),
        'humidity': data.get('relativeHumidity'),
        'description': data.get('weatherCondition', {}).get('description', {}).get('text', 'Unknown'),
        'wind': _weather_number(data.get('wind', {}).get('speed')),
        'precipitation': data.get('precipitation', {}).get('probability', {}).get('percent'),
        'updated': data.get('currentTime', '')
    }
    current['forecast'] = []
    forecast_params = dict(common)
    forecast_params['days'] = 7
    try:
        forecast_response = requests.get('https://weather.googleapis.com/v1/forecast/days:lookup', params=forecast_params, timeout=15)
        if forecast_response.ok:
            forecast_data = forecast_response.json()
            for day_item in forecast_data.get('forecastDays', []):
                daytime = day_item.get('daytimeForecast') or {}
                nighttime = day_item.get('nighttimeForecast') or {}
                temp = day_item.get('maxTemperature') or daytime.get('temperature') or {}
                low = day_item.get('minTemperature') or nighttime.get('temperature') or {}
                rain = daytime.get('precipitation', {}).get('probability', {}).get('percent')
                humidity = daytime.get('relativeHumidity')
                wind = daytime.get('wind', {}).get('speed', {}).get('value')
                display_date = day_item.get('displayDate') or {}
                if isinstance(display_date, dict) and display_date.get('year'):
                    date_label = f"{display_date.get('day', 1):02d}-{display_date.get('month', 1):02d}-{display_date.get('year')}"
                else:
                    date_label = day_item.get('interval', {}).get('startTime', '')
                current['forecast'].append({
                    'date': date_label,
                    'max_temperature': _weather_number(temp),
                    'min_temperature': _weather_number(low),
                    'precipitation': rain,
                    'humidity': humidity,
                    'wind': wind,
                    'description': daytime.get('weatherCondition', {}).get('description', {}).get('text', 'Forecast')
                })
    except (requests.RequestException, ValueError, TypeError):
        # Current conditions remain usable if forecast access is unavailable.
        pass
    return current


def weather_alerts(weather, crop_name):
    """Conservative weather monitoring prompts, not disease diagnosis or pesticide advice."""
    alerts = []
    temp = weather.get('temperature')
    humidity = weather.get('humidity')
    rain = weather.get('precipitation')
    if temp is not None and temp <= 8:
        alerts.append({'level': 'watch', 'title': 'Cool conditions', 'message': 'The reported temperature is low. Check local crop advisories for this crop and inspect sensitive plants for cold-related stress.'})
    if humidity is not None and humidity >= 85:
        alerts.append({'level': 'watch', 'title': 'High humidity', 'message': 'Inspect leaves and stems for unusual spots or fungal symptoms. High humidity alone does not confirm disease.'})
    if rain is not None and rain >= 70:
        alerts.append({'level': 'watch', 'title': 'Rain likely', 'message': 'Check field drainage and postpone field work that could damage wet soil, where practical.'})
    if not alerts:
        alerts.append({'level': 'info', 'title': 'Routine monitoring', 'message': f'{crop_name}: continue regular field scouting and follow recommendations from your local agricultural department for the current growth stage.'})
    return alerts


@app.route('/')
def home():
    return redirect(url_for('dashboard' if current_farmer() else 'login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not name or not email or len(password) < 8:
            flash('Enter your name, a valid email and a password of at least 8 characters.', 'error')
        else:
            try:
                with get_db() as db:
                    cur = db.execute('INSERT INTO farmers (name,email,password) VALUES (?,?,?)', (name, email, generate_password_hash(password)))
                    session['farmer_id'] = cur.lastrowid
                flash('Your farmer account is ready.', 'success')
                return redirect(url_for('dashboard'))
            except sqlite3.IntegrityError:
                flash('This email is already registered.', 'error')
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        with get_db() as db:
            farmer = db.execute('SELECT * FROM farmers WHERE email=?', (email,)).fetchone()
        if farmer and check_password_hash(farmer['password'], password):
            session.clear()
            session['farmer_id'] = farmer['id']
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    farmer = current_farmer()
    crops = get_farmer_crops(farmer['id'])
    weather = None
    weather_error = None
    if farmer['latitude'] is not None and farmer['longitude'] is not None:
        try:
            weather = get_weather(farmer['latitude'], farmer['longitude'])
        except (requests.RequestException, RuntimeError, ValueError) as exc:
            weather_error = str(exc)
    return render_template('dashboard.html', farmer=farmer, crops=crops, all_crops=list(CROP_INFO), weather=weather, weather_error=weather_error)


@app.route('/crop/add', methods=['POST'])
@login_required
def add_crop():
    farmer = current_farmer()
    crop = request.form.get('crop_name', '')
    sowing_date = request.form.get('sowing_date', '').strip() or None
    stage = request.form.get('growth_stage', 'Not specified')
    variety = request.form.get('variety', '').strip()[:100]
    soil_type = request.form.get('soil_type', '').strip()[:80]
    irrigation_method = request.form.get('irrigation_method', '').strip()[:80]
    if crop not in CROP_INFO or stage not in VALID_GROWTH_STAGES:
        flash('Please select a valid crop and growth stage.', 'error')
        return redirect(url_for('dashboard') + '#my-crops')
    if sowing_date:
        try:
            parsed = date.fromisoformat(sowing_date)
            if parsed > date.today():
                raise ValueError
        except ValueError:
            flash('Sowing date must be a valid date and cannot be in the future.', 'error')
            return redirect(url_for('dashboard') + '#my-crops')
    with get_db() as db:
        db.execute('''INSERT INTO farmer_crops
            (farmer_id,crop_name,sowing_date,growth_stage,variety,soil_type,irrigation_method)
            VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(farmer_id,crop_name) DO UPDATE SET
            sowing_date=excluded.sowing_date,growth_stage=excluded.growth_stage,
            variety=excluded.variety,soil_type=excluded.soil_type,irrigation_method=excluded.irrigation_method''',
            (farmer['id'], crop, sowing_date, stage, variety, soil_type, irrigation_method))
    flash(f'{crop} profile saved.', 'success')
    return redirect(url_for('crop_detail', crop_id=get_crop_id(farmer['id'], crop)))


def get_crop_id(farmer_id, crop_name):
    with get_db() as db:
        row = db.execute('SELECT id FROM farmer_crops WHERE farmer_id=? AND crop_name=?', (farmer_id, crop_name)).fetchone()
    return row['id']


@app.route('/crop/<int:crop_id>')
@login_required
def crop_detail(crop_id):
    farmer = current_farmer()
    with get_db() as db:
        row = db.execute('SELECT * FROM farmer_crops WHERE id=? AND farmer_id=?', (crop_id, farmer['id'])).fetchone()
    if not row:
        flash('Crop profile not found.', 'error')
        return redirect(url_for('dashboard'))
    crop = dict(row)
    crop.update(CROP_INFO[crop['crop_name']])
    crop['days_after_sowing'] = None
    if crop['sowing_date']:
        crop['days_after_sowing'] = max(0, (date.today() - date.fromisoformat(crop['sowing_date'])).days)
    weather = None
    weather_error = None
    alerts = []
    if farmer['latitude'] is not None and farmer['longitude'] is not None:
        try:
            weather = get_weather(farmer['latitude'], farmer['longitude'])
            alerts = build_advisories(crop['crop_name'], crop['days_after_sowing'], crop.get('growth_stage'),
                crop.get('variety'), farmer['location'], crop.get('soil_type'), crop.get('irrigation_method'),
                crop.get('observed_condition'), weather, weather.get('forecast', []))
        except (requests.RequestException, RuntimeError, ValueError) as exc:
            weather_error = str(exc)
    if not alerts:
        alerts = build_advisories(crop['crop_name'], crop['days_after_sowing'], crop.get('growth_stage'),
            crop.get('variety'), farmer['location'], crop.get('soil_type'), crop.get('irrigation_method'),
            crop.get('observed_condition'), weather, [])
    crop_photos = []
    if s3_is_configured():
        try:
            crop_photos = list_crop_photos(farmer['id'], crop_id)
        except Exception:
            app.logger.exception('Unable to list crop photos from S3')
            flash('Crop photos are temporarily unavailable. Your crop information is unaffected.', 'error')
    return render_template('crop_detail.html', farmer=farmer, crop=crop, stages=CROP_GUIDANCE.get(crop['crop_name'], {}).get('stages', GROWTH_STAGES), weather=weather, weather_error=weather_error, alerts=alerts, aws_s3_enabled=s3_is_configured(), crop_photos=crop_photos)


@app.route('/crop/<int:crop_id>/photos', methods=['POST'])
@login_required
def upload_crop_photo_route(crop_id):
    farmer = current_farmer()
    with get_db() as db:
        crop = db.execute('SELECT id FROM farmer_crops WHERE id=? AND farmer_id=?', (crop_id, farmer['id'])).fetchone()
    if not crop:
        flash('Crop profile not found.', 'error')
        return redirect(url_for('dashboard'))
    if not s3_is_configured():
        flash('Amazon S3 is not configured. Existing crop features continue to work.', 'error')
        return redirect(url_for('crop_detail', crop_id=crop_id))
    photo = request.files.get('crop_photo')
    if not photo or not photo.filename:
        flash('Choose a crop photo first.', 'error')
        return redirect(url_for('crop_detail', crop_id=crop_id))
    try:
        upload_crop_photo(photo, farmer['id'], crop_id)
        app.logger.info('Crop photo uploaded: farmer_id=%s crop_id=%s', farmer['id'], crop_id)
        flash('Crop photo uploaded securely to Amazon S3.', 'success')
    except ValueError as exc:
        flash(str(exc), 'error')
    except Exception:
        app.logger.exception('Crop photo upload failed')
        flash('Photo upload failed. Check AWS S3 configuration and permissions.', 'error')
    return redirect(url_for('crop_detail', crop_id=crop_id))


@app.route('/crop/<int:crop_id>/update', methods=['POST'])
@login_required
def update_crop(crop_id):
    farmer = current_farmer()
    stage = request.form.get('growth_stage', '')
    sowing_date = request.form.get('sowing_date', '').strip() or None
    variety = request.form.get('variety', '').strip()[:100]
    soil_type = request.form.get('soil_type', '').strip()[:80]
    irrigation_method = request.form.get('irrigation_method', '').strip()[:80]
    observed_condition = request.form.get('observed_condition', '').strip()[:500]
    if stage not in VALID_GROWTH_STAGES:
        flash('Select a valid growth stage.', 'error')
        return redirect(url_for('crop_detail', crop_id=crop_id))
    if sowing_date:
        try:
            if date.fromisoformat(sowing_date) > date.today():
                raise ValueError
        except ValueError:
            flash('Please enter a valid sowing date that is not in the future.', 'error')
            return redirect(url_for('crop_detail', crop_id=crop_id))
    with get_db() as db:
        cur = db.execute('''UPDATE farmer_crops SET sowing_date=?,growth_stage=?,variety=?,soil_type=?,
            irrigation_method=?,observed_condition=? WHERE id=? AND farmer_id=?''',
            (sowing_date, stage, variety, soil_type, irrigation_method, observed_condition, crop_id, farmer['id']))
    if not cur.rowcount:
        flash('Crop profile not found.', 'error')
        return redirect(url_for('dashboard'))
    flash('Crop details updated.', 'success')
    return redirect(url_for('crop_detail', crop_id=crop_id))


@app.route('/crop/<int:crop_id>/delete', methods=['POST'])
@login_required
def delete_crop(crop_id):
    farmer = current_farmer()
    with get_db() as db:
        db.execute('DELETE FROM farmer_crops WHERE id=? AND farmer_id=?', (crop_id, farmer['id']))
    flash('Crop removed from your farm.', 'success')
    return redirect(url_for('dashboard') + '#my-crops')


@app.route('/api/location-search')
def location_search():
    query = request.args.get('q', '').strip()
    if len(query) < 3:
        return jsonify([])
    try:
        response = requests.get('https://nominatim.openstreetmap.org/search', params={'q': query, 'format': 'jsonv2', 'limit': 5, 'countrycodes': 'in'}, headers={'User-Agent': 'SmartKrishiAlert/2.0 (farm weather application)'}, timeout=10)
        response.raise_for_status()
        return jsonify([{'name': p['display_name'], 'lat': float(p['lat']), 'lon': float(p['lon'])} for p in response.json()])
    except requests.RequestException:
        return jsonify({'error': 'Location search is temporarily unavailable.'}), 503


@app.route('/api/save-location', methods=['POST'])
@login_required
def save_location():
    farmer = current_farmer()
    data = request.get_json(silent=True) or {}
    try:
        name, lat, lon = str(data['name'])[:200], float(data['lat']), float(data['lon'])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError
        with get_db() as db:
            db.execute('UPDATE farmers SET location=?,latitude=?,longitude=? WHERE id=?', (name, lat, lon, farmer['id']))
        return jsonify({'success': True})
    except (KeyError, TypeError, ValueError):
        return jsonify({'error': 'Invalid location details.'}), 400


@app.route('/activities')
@login_required
def activities():
    guides = [
        {'title': 'Field scouting', 'category': 'Crop monitoring', 'description': 'A regular field walk helps identify changes early. These are observation steps, not a diagnosis.', 'image': 'https://images.unsplash.com/photo-1499529112087-3cb3b73cec95?w=900', 'steps': ['Walk through more than one area of the field.', 'Inspect a few representative plants, not only damaged-looking plants.', 'Check both sides of leaves, stems and growing points.', 'Record the location and date of any unusual symptoms.', 'Contact a local agriculture officer or qualified expert before treatment decisions.']},
        {'title': 'Checking field drainage', 'category': 'Water management', 'description': 'After rainfall, observe whether water is standing in the field and whether drainage paths are clear.', 'image': 'https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=900', 'steps': ['Observe low-lying areas after rain.', 'Check that existing drainage channels are not blocked.', 'Avoid working wet soil when it may cause compaction.', 'Use drainage practices suitable for your crop and soil.']},
        {'title': 'Drip irrigation inspection', 'category': 'Irrigation', 'description': 'Routine inspection can help identify leaks or blocked emitters.', 'image': 'https://images.unsplash.com/photo-1416879595882-3373a0480b5b?w=900', 'steps': ['Check the filter and clean it according to its instructions.', 'Look for leaks along the main and lateral lines.', 'Check whether emitters are delivering water consistently.', 'Use an irrigation schedule suited to crop stage, soil and local advice.']}
    ]
    return render_template('activities.html', guides=guides)


@app.errorhandler(413)
def file_too_large(_error):
    flash('The uploaded file is too large. Maximum size is 5 MB.', 'error')
    return redirect(request.referrer or url_for('dashboard'))


@app.context_processor
def inject_globals():
    farmer = current_farmer()
    return {'current_year': date.today().year, 'current_farmer_name': farmer['name'] if farmer else 'Farmer'}


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
