async function searchLocation() {
  const input = document.getElementById('locationSearch');
  const results = document.getElementById('locationResults');
  if (!input || !results) return;
  const query = input.value.trim();
  if (query.length < 3) { results.textContent = 'Enter at least 3 characters.'; return; }
  results.textContent = 'Searching locations…';
  try {
    const response = await fetch('/api/location-search?q=' + encodeURIComponent(query));
    const data = await response.json();
    results.replaceChildren();
    if (!response.ok || !Array.isArray(data)) { results.textContent = data.error || 'Location search failed.'; return; }
    if (!data.length) { results.textContent = 'No locations found. Try a nearby town or district.'; return; }
    data.forEach(place => {
      const button = document.createElement('button');
      button.type = 'button'; button.className = 'location-result'; button.textContent = place.name;
      button.addEventListener('click', () => saveLocation(place.name, place.lat, place.lon));
      results.appendChild(button);
    });
  } catch (_) { results.textContent = 'Unable to search right now. Please try again.'; }
}
function useGPS() {
  if (!navigator.geolocation) { alert('This browser does not support location access.'); return; }
  navigator.geolocation.getCurrentPosition(
    p => saveLocation(`GPS location (${p.coords.latitude.toFixed(4)}, ${p.coords.longitude.toFixed(4)})`, p.coords.latitude, p.coords.longitude),
    () => alert('Location permission was denied or unavailable. Please search for your village instead.'),
    { enableHighAccuracy: true, timeout: 15000 }
  );
}
async function saveLocation(name, lat, lon) {
  try {
    const response = await fetch('/api/save-location', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({name, lat, lon}) });
    const data = await response.json();
    if (!response.ok) { alert(data.error || 'Unable to save location.'); return; }
    window.location.href = '/dashboard#weather'; window.location.reload();
  } catch (_) { alert('Unable to save your location. Please try again.'); }
}


/* Optional Marathi interface layer. Existing app workflows and API calls remain unchanged. */
const SKA_MR = {"WORKSPACE": "कार्य क्षेत्र", "Overview": "आढावा", "Weather": "हवामान", "My crops": "माझी पिके", "Field guides": "शेत मार्गदर्शिका", "Grow with better insights": "अधिक चांगल्या माहितीसह शेती करा", "Observe your field. Make informed decisions.": "शेताचे निरीक्षण करा. माहितीपूर्ण निर्णय घ्या.", "Sign out": "बाहेर पडा", "Farm workspace": "शेत कार्यक्षेत्र", "Practical insights for informed farming": "माहितीपूर्ण शेतीसाठी उपयुक्त मार्गदर्शन", "FARM OVERVIEW": "शेताचा आढावा", "Good to see you,": "आपले स्वागत आहे,", "Your farm at a glance. Keep track of conditions and the crops you’re growing.": "आपल्या शेताचा संक्षिप्त आढावा. हवामान आणि पिकांची माहिती येथे पाहा.", "SMART FARMING STARTS HERE": "स्मार्ट शेतीची सुरुवात येथे", "Stay informed.": "माहितीपूर्ण राहा.", "Grow confidently.": "आत्मविश्वासाने शेती करा.", "Connect your farm location, record your crops and use local conditions to guide your daily field observations.": "शेताचे ठिकाण निवडा, पिकांची नोंद करा आणि स्थानिक हवामानानुसार दररोज शेताचे निरीक्षण करा.", "Set up your crop profiles": "पिकांची माहिती भरा", "FARM DETAILS": "शेताची माहिती", "Farm location": "शेताचे ठिकाण", "Weather readings are requested for this location.": "या ठिकाणासाठी हवामानाची माहिती घेतली जाते.", "YOUR SELECTED LOCATION": "निवडलेले ठिकाण", "No farm location selected": "शेताचे ठिकाण निवडलेले नाही", "Search village, town or district…": "गाव, शहर किंवा जिल्हा शोधा…", "Search location": "ठिकाण शोधा", "Use GPS": "GPS वापरा", "LOCAL CONDITIONS": "स्थानिक परिस्थिती", "Weather now": "सध्याचे हवामान", "Current conditions from your selected farm coordinates.": "निवडलेल्या शेताच्या ठिकाणावरील सध्याची हवामान स्थिती.", "CURRENT CONDITIONS": "सध्याची स्थिती", "Humidity": "आर्द्रता", "Relative humidity": "सापेक्ष आर्द्रता", "Rain probability": "पावसाची शक्यता", "Reported probability": "नोंदवलेली शक्यता", "Wind speed": "वाऱ्याचा वेग", "Current wind": "सध्याचा वारा", "7-day forecast": "७ दिवसांचा हवामान अंदाज", "Weather could not be loaded": "हवामानाची माहिती मिळू शकली नाही", "Connect your farm location": "शेताचे ठिकाण जोडा", "Select a village or use GPS above to load local weather conditions.": "स्थानिक हवामान पाहण्यासाठी गाव निवडा किंवा GPS वापरा.", "CROP MANAGEMENT": "पीक व्यवस्थापन", "Your crop profiles": "आपल्या पिकांची माहिती", "Each crop has its own sowing date and field record.": "प्रत्येक पिकाची पेरणी तारीख आणि स्वतंत्र नोंद येथे ठेवा.", "ACTIVE": "सक्रिय", "Add or update a crop": "पीक जोडा किंवा अद्ययावत करा", "Save the crop and basic field details. Add symptoms and confirm the growth stage inside its profile.": "पीक आणि शेताची प्राथमिक माहिती जतन करा. लक्षणे आणि वाढीची अवस्था पिकाच्या प्रोफाइलमध्ये नोंदवा.", "Crop": "पीक", "Choose crop": "पीक निवडा", "Sowing date": "पेरणीची तारीख", "Variety (optional)": "जात (ऐच्छिक)", "Soil type": "जमिनीचा प्रकार", "Select soil": "जमीन निवडा", "Irrigation": "सिंचन", "Select method": "पद्धत निवडा", "Growth stage": "वाढीची अवस्था", "Save crop profile": "पीक माहिती जतन करा", "Adding a crop that already exists updates its sowing date and growth stage.": "आधीपासून असलेले पीक पुन्हा जोडल्यास पेरणी तारीख आणि वाढीची अवस्था अद्ययावत होईल.", "Days after sowing / transplanting": "पेरणी / लागवडीनंतरचे दिवस", "Not entered": "नोंद नाही", "View crop profile": "पीक माहिती पहा", "Your crop list is ready": "आपली पीक यादी तयार आहे", "Add the crops you currently cultivate to create individual crop profiles.": "आपण घेत असलेली पिके जोडून त्यांची स्वतंत्र माहिती तयार करा.", "FIELD KNOWLEDGE": "शेत मार्गदर्शन", "Practical field guides": "उपयुक्त शेत मार्गदर्शिका", "Simple observation and farm-management checklists.": "शेत निरीक्षण आणि व्यवस्थापनासाठी सोप्या तपासणी याद्या.", "View all guides": "सर्व मार्गदर्शिका पहा", "Explore field activity guides": "शेतातील कामांची मार्गदर्शिका पहा", "Field scouting, drainage checks and irrigation inspection.": "पीक निरीक्षण, पाण्याचा निचरा आणि सिंचन तपासणी.", "CROP PROFILE": "पीक माहिती", "MY FARM": "माझे शेत", "CROP RECORD": "पीक नोंद", "Growing information": "पिकाच्या वाढीची माहिती", "Sowing / transplanting date": "पेरणी / लागवडीची तारीख", "Crop variety": "पिकाची जात", "Enter variety, if known": "माहिती असल्यास पिकाची जात लिहा", "Observed growth stage": "सध्या दिसणारी वाढीची अवस्था", "Select soil type": "जमिनीचा प्रकार निवडा", "Irrigation method": "सिंचन पद्धत", "Select irrigation method": "सिंचन पद्धत निवडा", "What are you observing in the field?": "शेतात काय निरीक्षणात आले?", "Save crop information": "पीक माहिती जतन करा", "How crop age is used": "पिकाचे वय कसे वापरले जाते", "Remove this crop profile?": "हे पीक प्रोफाइल काढायचे का?", "Remove crop from my farm": "माझ्या शेतातून पीक काढा", "SMART CROP PROTECTION": "स्मार्ट पीक संरक्षण", "Personalized field advisory": "आपल्या शेतासाठी वैयक्तिक सल्ला", "Uses your crop record and available current / forecast weather. These are screening prompts, not a confirmed diagnosis.": "आपल्या पीक नोंदी आणि सध्याच्या / अंदाजित हवामानावर आधारित सूचना. हे निरीक्षणासाठी आहे; निश्चित रोगनिदान नाही.", "Forecast unavailable": "हवामान अंदाज उपलब्ध नाही", "Showing current conditions only. Check that your Google Weather API project has forecast access enabled.": "फक्त सध्याची स्थिती दाखवली आहे. Google Weather API मध्ये अंदाजाची सुविधा सुरू आहे का ते तपासा.", "Weather unavailable": "हवामान उपलब्ध नाही", "Important": "महत्त्वाचे", "Weather signals cannot confirm a pest or disease. Before applying pesticides or changing fertilizer / irrigation quantities, verify the issue with a current district advisory or your local KVK / agriculture officer.": "केवळ हवामानावरून कीड किंवा रोग निश्चित होत नाही. कीटकनाशक वापरण्यापूर्वी किंवा खत / सिंचनाचे प्रमाण बदलण्यापूर्वी जिल्हा कृषी सल्ला किंवा स्थानिक कृषी अधिकारी / KVK यांच्याकडून खात्री करा.", "FIELD KNOWLEDGE / LEARNING LIBRARY": "शेत मार्गदर्शन / माहिती केंद्र", "Use these checklists to observe and manage your farm more systematically.": "या तपासणी याद्यांमुळे शेताचे अधिक व्यवस्थित निरीक्षण आणि व्यवस्थापन करता येईल.", "Steps to follow": "करावयाच्या पायऱ्या", "Not specified": "नमूद केलेले नाही", "Germination": "उगवण", "Seedling": "रोप अवस्था", "Vegetative": "शाकीय वाढ", "Flowering": "फुलोरा", "Fruiting / Grain filling": "फळधारणा / दाणे भरणे", "Maturity / Harvest": "परिपक्वता / काढणी", "Cool conditions": "थंड हवामान", "High humidity": "जास्त आर्द्रता", "Rain likely": "पावसाची शक्यता", "Routine monitoring": "नियमित निरीक्षण", "Why it matters:": "हे का महत्त्वाचे:", "What to do:": "काय करावे:", "When:": "कधी:", "FIELD NOTE": "शेत नोंद", "WEATHER WATCH": "हवामान सूचना", "Field scouting": "शेतातील पीक निरीक्षण", "Crop monitoring": "पीक निरीक्षण", "Checking field drainage": "शेतातील पाण्याचा निचरा तपासणे", "Water management": "पाणी व्यवस्थापन", "Drip irrigation inspection": "ठिबक सिंचन तपासणी", "Enter at least 3 characters.": "किमान ३ अक्षरे टाका.", "Searching locations…": "ठिकाणे शोधत आहे…", "Location search failed.": "ठिकाण शोधता आले नाही.", "No locations found. Try a nearby town or district.": "ठिकाण सापडले नाही. जवळचे गाव किंवा जिल्हा शोधा.", "Unable to search right now. Please try again.": "आत्ता शोधता येत नाही. पुन्हा प्रयत्न करा.", "This browser does not support location access.": "या ब्राउझरमध्ये ठिकाण शोधण्याची सुविधा उपलब्ध नाही.", "Location permission was denied or unavailable. Please search for your village instead.": "ठिकाण वापरण्याची परवानगी मिळाली नाही. कृपया गावाचे नाव शोधा.", "Unable to save location.": "ठिकाण जतन करता आले नाही.", "Unable to save your location. Please try again.": "ठिकाण जतन करता आले नाही. पुन्हा प्रयत्न करा.", "Walk through more than one area of the field.": "शेताच्या एकापेक्षा अधिक भागांत फेरफटका मारा.", "Inspect a few representative plants, not only damaged-looking plants.": "फक्त खराब दिसणारी नव्हे तर काही प्रतिनिधिक झाडे तपासा.", "Check both sides of leaves, stems and growing points.": "पानांच्या दोन्ही बाजू, खोड आणि वाढीचे टोक तपासा.", "Record the location and date of any unusual symptoms.": "असामान्य लक्षणे दिसल्यास ठिकाण आणि तारीख नोंदवा.", "Contact a local agriculture officer or qualified expert before treatment decisions.": "उपचाराचा निर्णय घेण्यापूर्वी स्थानिक कृषी अधिकारी किंवा पात्र तज्ज्ञांचा सल्ला घ्या.", "Observe low-lying areas after rain.": "पावसानंतर सखल भागांचे निरीक्षण करा.", "Check that existing drainage channels are not blocked.": "असलेले निचरा चर अडलेले नाहीत याची खात्री करा.", "Avoid working wet soil when it may cause compaction.": "जमीन घट्ट होण्याची शक्यता असल्यास ओली जमीन नांगरू नका.", "Use drainage practices suitable for your crop and soil.": "पीक आणि जमिनीस योग्य अशा निचरा पद्धती वापरा.", "Check the filter and clean it according to its instructions.": "फिल्टर तपासा आणि सूचनांनुसार स्वच्छ करा.", "Look for leaks along the main and lateral lines.": "मुख्य आणि उपनळ्यांमध्ये गळती आहे का ते पाहा.", "Check whether emitters are delivering water consistently.": "ड्रिपरमधून समान प्रमाणात पाणी येते का ते तपासा.", "Use an irrigation schedule suited to crop stage, soil and local advice.": "पीक अवस्था, जमीन आणि स्थानिक सल्ल्यानुसार सिंचन वेळापत्रक ठेवा.", "OPTIONAL AWS STORAGE": "पर्यायी AWS स्टोरेज", "Crop field photos": "पिकाच्या शेतातील छायाचित्रे", "Upload JPG, PNG or WEBP field photos (maximum 5 MB). Photos are stored privately in your configured Amazon S3 bucket.": "JPG, PNG किंवा WEBP शेतातील छायाचित्रे अपलोड करा (कमाल ५ MB). छायाचित्रे आपल्या Amazon S3 बकेटमध्ये सुरक्षितपणे साठवली जातात.", "Choose crop photo": "पिकाचे छायाचित्र निवडा", "Upload photo to S3": "S3 वर छायाचित्र अपलोड करा", "No photos uploaded for this crop yet.": "या पिकासाठी अद्याप छायाचित्रे अपलोड केलेली नाहीत.", "Amazon S3 photo storage is optional and not configured. All existing crop monitoring and advisory features remain available.": "Amazon S3 छायाचित्र साठवण पर्यायी आहे आणि अद्याप सेट केलेली नाही. इतर सर्व पीक निरीक्षण आणि सल्ला सुविधा सुरू राहतील."};
function applySkaLanguage(lang) {
  if (!document.getElementById('languageSelect')) return;
  const dict = lang === 'mr' ? SKA_MR : {};
  document.documentElement.lang = lang === 'mr' ? 'mr' : 'en';
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
  nodes.forEach(node => {
    // Keep the first English text so switching back from Marathi works.
    if (node.__skaOriginalValue === undefined) {
      node.__skaOriginalValue = node.nodeValue;
    }
    const original = node.__skaOriginalValue;
    const trimmed = original.trim();
    if (lang === 'mr' && dict[trimmed]) {
      node.nodeValue = original.replace(trimmed, dict[trimmed]);
    } else {
      node.nodeValue = original;
    }
  });
  document.querySelectorAll('input[placeholder],textarea[placeholder]').forEach(el => {
    if (!el.dataset.skaOriginalPlaceholder) el.dataset.skaOriginalPlaceholder = el.placeholder;
    el.placeholder = lang === 'mr' ? (dict[el.dataset.skaOriginalPlaceholder] || el.dataset.skaOriginalPlaceholder) : el.dataset.skaOriginalPlaceholder;
  });
  document.querySelectorAll('input[aria-label]').forEach(el => {
    if (!el.dataset.skaOriginalAria) el.dataset.skaOriginalAria = el.getAttribute('aria-label');
    el.setAttribute('aria-label', lang === 'mr' ? (dict[el.dataset.skaOriginalAria] || el.dataset.skaOriginalAria) : el.dataset.skaOriginalAria);
  });
  document.querySelectorAll('select option').forEach(el => {
    if (!el.dataset.skaOriginalText) el.dataset.skaOriginalText = el.textContent;
    el.textContent = lang === 'mr' ? (dict[el.dataset.skaOriginalText] || el.dataset.skaOriginalText) : el.dataset.skaOriginalText;
  });
}
document.addEventListener('DOMContentLoaded', () => {
  const select = document.getElementById('languageSelect');
  if (!select) return;
  const saved = localStorage.getItem('ska-language') || 'en';
  select.value = saved;
  applySkaLanguage(saved);
  select.addEventListener('change', () => {
    localStorage.setItem('ska-language', select.value);
    applySkaLanguage(select.value);
  });
});
