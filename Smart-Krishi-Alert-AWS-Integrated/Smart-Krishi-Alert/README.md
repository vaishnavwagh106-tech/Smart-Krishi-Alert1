SMART KRISHI ALERT - CROP PROTECTION UPGRADE

WHAT THIS UPDATE ADDS
- Keeps the existing Flask login, registration, farm location and dashboard.
- Adds crop variety, soil type, irrigation method and farmer field observations.
- Adds crop-stage guidance for Wheat, Onion, Tomato, Soybean, Cotton and Sugarcane.
- Keeps the existing Rice and Maize choices for compatibility with saved crop profiles.
- Calculates days after sowing and uses the farmer-confirmed crop stage in advisory wording.
- Requests Google's daily forecast endpoint (up to 7 days) as well as current conditions.
- Displays forecast high/low temperatures and rain probability when the forecast endpoint is available.
- Produces weather screening alerts with a reason, action and suggested timing.
- Includes stage-aware checks for establishment and reproductive / development stages.
- Adds responsive advisory and forecast styling.
- Adds safe SQLite migration for the new crop profile columns; existing farmer records are not deleted.

IMPORTANT ABOUT ADVISORIES
The engine creates conservative monitoring prompts. Weather thresholds are broad screening
signals, not validated crop-specific disease thresholds. Humidity does not confirm disease.
The application does not prescribe pesticide, fertilizer or irrigation quantities. For actual
farm decisions, verify the current district / block advisory from IMD, ICAR, the state
agricultural university or the local KVK. Crop stage should be confirmed by observing plants;
days after sowing alone do not prove the growth stage.

INSTALL ON WINDOWS
1. Stop the running Flask server (Ctrl+C).
2. Make a backup of your current project folder, especially farmers.db and .env.
3. Extract this ZIP into your existing Smart-Krishi-Alert project folder and replace app.py,
   templates, static and the new engine/data folders when prompted.
4. Keep your existing farmers.db and .env. This update ZIP intentionally does not contain
   either file, and it does not include the large .venv folder.
5. Open PowerShell in the folder that contains app.py.
6. If your virtual environment is named .venv, activate it:
      .\.venv\Scripts\Activate.ps1
   If PowerShell blocks activation, you can run the environment's Python directly:
      .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Otherwise install with:
      python -m pip install -r requirements.txt
7. Make sure .env contains a NEW valid Google Weather API key and a random SECRET_KEY.
   The old key shared in an earlier chat / archive should be revoked and must not be reused.
8. Run:
      python app.py
9. Open:
      http://127.0.0.1:5000
10. Open each crop profile and fill in variety, soil, irrigation and observed field condition.

GOOGLE WEATHER FORECAST
The app calls:
- /v1/currentConditions:lookup
- /v1/forecast/days:lookup
Google's daily forecast endpoint supports up to 10 forecast days. This project requests 7.
If the forecast endpoint is unavailable or not enabled for your key, current conditions still
load and the crop profile will explain that forecast data is unavailable.
Official docs: https://developers.google.com/maps/documentation/weather/daily-forecast

DATABASE
On startup, init_db() adds the new columns to an older farmer_crops table using ALTER TABLE.
It does not delete existing farmer accounts or crop records. Back up farmers.db before first run.

SECURITY
- Never upload .env, farmers.db, .venv or credentials to GitHub or public ZIP files.
- The .gitignore file excludes these by default.
- Keep API keys on the Flask server; do not put them in browser JavaScript.

NEXT MILESTONE
For reliable production recommendations, add verified crop + variety + district + stage rules
from current IMD / ICAR / state agriculture university / KVK bulletins. AWS deployment and
notifications can be added after the local advisory workflow is tested.


## ☁️ Optional Amazon AWS Integrations

The application supports optional AWS integrations. The core Flask, SQLite, weather and crop-advisory features continue to work when AWS is not configured.

### Amazon S3 – Private crop photo storage
- Upload JPG, PNG or WEBP crop field photos from an individual crop profile (maximum 5 MB per upload).
- Files are stored under a farmer/crop-specific object prefix.
- Images are private; the application creates short-lived (1-hour) presigned links for viewing.
- Server-side encryption (AES-256) is requested for uploaded objects.

### Amazon CloudWatch – Application logs
- When a CloudWatch log group is configured, Flask application logs are also sent to CloudWatch Logs.
- If CloudWatch is unavailable, the application continues using normal local/server logs.

### Amazon EC2 – Hosting
The Flask application can be deployed to an EC2 Linux instance. Use a production WSGI server (such as Gunicorn) behind a reverse proxy (such as Nginx); do not use Flask's development server for public production hosting. Attach an IAM instance profile instead of placing AWS access keys in files.

### AWS configuration
Copy `.env.example` to `.env` and set the existing Google Weather API key and Flask secret key. For AWS, configure:

```env
AWS_REGION=ap-south-1
AWS_S3_BUCKET=your-private-s3-bucket-name
AWS_CLOUDWATCH_LOG_GROUP=/smart-krishi-alert/application
AWS_CLOUDWATCH_LOG_STREAM=smart-krishi-alert
```

Leave `AWS_S3_BUCKET` or `AWS_CLOUDWATCH_LOG_GROUP` blank to disable the corresponding integration. Configure AWS credentials through the standard boto3 credential chain; on EC2, an IAM role is recommended.

### Minimum IAM permissions
Grant only the permissions required by the enabled features. For S3, allow `s3:PutObject`, `s3:ListBucket` (restricted to the app's bucket/prefix), and `s3:GetObject` for the configured bucket/prefix. For CloudWatch Logs, allow `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:DescribeLogStreams`, and `logs:PutLogEvents` for the configured log group. Adjust permissions to match your bucket encryption and account policies.

**Not included:** Amazon SNS SMS alerts and Amazon RDS migration are not enabled in this version. SNS requires a farmer phone-number/consent workflow, and RDS would require a deliberate database migration. The existing SQLite database is retained.
