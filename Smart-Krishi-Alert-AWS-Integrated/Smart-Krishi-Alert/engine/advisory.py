"""Conservative crop-weather screening rules for Smart Krishi Alert.

These rules generate monitoring prompts, not pest/disease diagnoses or
chemical prescriptions. Production thresholds should be configured from
current IMD/ICAR/state agricultural university/KVK advisories for the farm.
"""

CROP_GUIDANCE = {
    'Wheat': {
        'stages': ['Germination', 'CRI / early tillering', 'Tillering', 'Stem elongation', 'Flowering', 'Grain filling', 'Maturity'],
        'focus': 'Check plant stand, soil moisture and the crop stage. Use irrigation and nutrient schedules recommended for your district and variety.',
        'scout': 'Inspect leaves and stems for unusual yellowing, spots, rust-like pustules or insect activity. Record affected patches before deciding on treatment.'
    },
    'Onion': {
        'stages': ['Nursery / establishment', 'Vegetative leaf growth', 'Bulb initiation', 'Bulb development', 'Maturity / curing'],
        'focus': 'Pay particular attention to drainage and prolonged leaf wetness. Irrigation needs change during bulb development and near maturity.',
        'scout': 'Inspect leaves for small lesions, tip drying and thrips-like damage. Check several plants across the field.'
    },
    'Tomato': {
        'stages': ['Nursery / establishment', 'Vegetative growth', 'Flowering', 'Fruit setting', 'Fruit development', 'Maturity / harvest'],
        'focus': 'Avoid prolonged leaf wetness where possible; maintain suitable support, drainage and irrigation for the crop system.',
        'scout': 'Inspect both sides of leaves, stems and fruits for spots, wilting, holes or unusual discoloration. Do not treat from weather data alone.'
    },
    'Soybean': {
        'stages': ['Emergence', 'Vegetative', 'Flowering', 'Pod formation', 'Seed filling', 'Maturity'],
        'focus': 'Check field drainage after rain and avoid unnecessary field operations when soil is wet.',
        'scout': 'Inspect growing points, leaf undersides, flowers and pods for insect activity, defoliation and disease symptoms.'
    },
    'Cotton': {
        'stages': ['Emergence', 'Seedling', 'Vegetative', 'Squaring', 'Flowering / boll setting', 'Boll development', 'Picking'],
        'focus': 'Monitor soil moisture and drainage; avoid making irrigation or spray decisions without checking the field and local advice.',
        'scout': 'Check terminal shoots, leaf undersides, squares and bolls for sucking pests, larvae and damage. Record counts consistently.'
    },
    'Sugarcane': {
        'stages': ['Germination / establishment', 'Tillering', 'Grand growth', 'Maturity'],
        'focus': 'Check soil moisture, drainage and uniform crop establishment. Irrigation intervals depend on soil, season and crop stage.',
        'scout': 'Inspect shoots, leaf whorls and lower stalks for damage, dead hearts, unusual drying or borer-like symptoms.'
    }
}

# These are broad screening signals only. They deliberately produce a
# "check/monitor" message rather than prescribing a treatment.

def build_advisories(crop_name, crop_age, growth_stage, variety, location, soil_type, irrigation, observed_condition, weather, forecast):
    advisories = []
    guidance = CROP_GUIDANCE.get(crop_name, {})
    stage_text = growth_stage if growth_stage and growth_stage != 'Not specified' else 'stage not confirmed'
    context = f"Your {crop_name} is recorded at {stage_text}"
    if crop_age is not None:
        context += f" ({crop_age} days after sowing)"
    context += '.'
    if variety:
        context += f' Variety recorded: {variety}.'
    if location:
        context += f' Farm location: {location}.'

    def add(level, title, why, action, when='Recheck during your next field visit.'):
        advisories.append({
            'level': level, 'title': title, 'why': why,
            'action': action, 'when': when,
            'context': context
        })

    readings = []
    if weather:
        readings.append(('current', weather))
    for item in (forecast or []):
        readings.append(('forecast', item))

    max_temp = max([x.get('max_temperature') for _, x in readings if x.get('max_temperature') is not None] or [weather.get('temperature') if weather and weather.get('temperature') is not None else None], default=None)
    min_temp = min([x.get('min_temperature') for _, x in readings if x.get('min_temperature') is not None] or [weather.get('temperature') if weather and weather.get('temperature') is not None else None], default=None)
    max_rain = max([x.get('precipitation') for _, x in readings if x.get('precipitation') is not None] or [weather.get('precipitation') if weather and weather.get('precipitation') is not None else None], default=None)
    max_humidity = max([x.get('humidity') for _, x in readings if x.get('humidity') is not None] or [weather.get('humidity') if weather and weather.get('humidity') is not None else None], default=None)
    max_wind = max([x.get('wind') for _, x in readings if x.get('wind') is not None] or [weather.get('wind') if weather and weather.get('wind') is not None else None], default=None)

    if max_rain is not None and max_rain >= 70:
        rain_action = 'Inspect low-lying parts of the field and existing drainage channels. Avoid entering or cultivating waterlogged soil. Do not irrigate just because it is on a routine schedule; first check field moisture.'
        if any(token in stage_text.lower() for token in ['germination', 'seedling', 'establishment', 'emergence']):
            rain_action += ' Because the crop is in an establishment stage, check whether seedlings are submerged, washed out or standing in water.'
        elif any(token in stage_text.lower() for token in ['flower', 'fruit', 'pod', 'boll', 'grain', 'bulb']):
            rain_action += ' At this reproductive / development stage, inspect flowers, fruits, pods, bolls or grain heads (as applicable to this crop) for physical damage after the rain.'
        add('watch', 'Rain is likely', 'The available weather data indicates a high chance of precipitation. Waterlogging and wet-field conditions depend on soil, slope and drainage.',
            rain_action, 'Check the latest forecast before planned field operations and inspect after rainfall.')
    if max_humidity is not None and max_humidity >= 85:
        humidity_action = guidance.get('scout', 'Inspect representative plants for symptoms. Photograph affected leaves and note where symptoms occur.')
        if crop_name in ['Onion', 'Tomato']:
            humidity_action += ' Give extra attention to leaf wetness and the lower / inner canopy; record whether symptoms are spreading.'
        add('watch', 'Conditions may favour leaf diseases', 'High humidity can increase the duration of leaf wetness, but humidity alone does not confirm a fungal or bacterial disease.', humidity_action)
    if max_temp is not None and max_temp >= 35:
        heat_action = 'Check soil moisture early in the day and look for wilting, leaf rolling or flower/fruit stress. Follow a locally recommended irrigation schedule rather than applying a fixed extra dose.'
        if any(token in stage_text.lower() for token in ['flower', 'fruit', 'pod', 'boll', 'grain', 'bulb']):
            heat_action += ' Since the recorded stage is reproductive or product development, check for flower drop, poor fruit / pod setting or uneven grain / boll / bulb development, as relevant to this crop.'
        elif any(token in stage_text.lower() for token in ['germination', 'seedling', 'establishment', 'emergence']):
            heat_action += ' Check young plants for wilting and confirm that the seedbed or root zone is not drying excessively.'
        add('watch', 'Hot conditions ahead', 'High temperatures can increase crop water stress; sensitivity varies by crop, variety and growth stage.', heat_action)
    if min_temp is not None and min_temp <= 8:
        add('watch', 'Cool conditions ahead', 'Low temperatures can stress sensitive crops or stages. Actual risk depends on local minimum temperature, duration and crop stage.',
            'Inspect young or sensitive plants for cold injury and check the district agricultural advisory for crop-specific protective measures. Do not apply an unverified treatment.')
    if max_wind is not None and max_wind >= 10:
        wind_action = 'Check for lodging, broken branches and damaged supports. Postpone spraying or other operations when wind conditions make them unsafe or cause drift.'
        if crop_name in ['Wheat', 'Sugarcane', 'Cotton']:
            wind_action += ' Inspect taller rows and exposed field edges for leaning or stem damage.'
        add('watch', 'Windy conditions', 'Strong wind can affect tall or unsupported plants and makes some field operations unsuitable.', wind_action)

    if not advisories:
        add('info', 'Routine crop monitoring', 'No strong weather screening signal was found in the weather values currently available. This does not mean the crop is free from pests or disease.',
            guidance.get('scout', 'Walk through the field and inspect representative plants for changes.'),
            'Continue regular scouting and review the next forecast.')

    # Add profile-specific reminders to every advisory for transparency.
    profile = []
    if soil_type:
        profile.append(f"Soil recorded: {soil_type}.")
    if irrigation:
        profile.append(f"Irrigation recorded: {irrigation}.")
    if observed_condition:
        profile.append(f"Farmer observation: {observed_condition}.")
    for item in advisories:
        item['profile_context'] = ' '.join(profile)

    advisories.insert(0, {
        'level': 'info', 'title': 'Crop-stage context', 'why': context + ' ' + guidance.get('focus', ''),
        'action': 'Confirm the growth stage by observing the plants. Crop age is an estimate and does not automatically determine the stage; variety and local conditions can change development.',
        'when': 'Update the crop record whenever the observed stage changes.',
        'context': context, 'profile_context': ' '.join(profile)
    })
    return advisories
