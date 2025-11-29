import os
import logging
import uuid
import json
import re
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
import mysql.connector
import google.generativeai as genai
from pypdf import PdfReader

# Import API key from config
try:
    from config import api_key as GEMINI_API_KEY
    if GEMINI_API_KEY and GEMINI_API_KEY.strip():
        genai.configure(api_key=GEMINI_API_KEY)
        logging.info("✅ Gemini API key loaded from config.py")
    else:
        GEMINI_API_KEY = None
        logging.warning("⚠️ Gemini API key is empty in config.py. AI extraction will use fallback methods.")
except ImportError:
    GEMINI_API_KEY = None
    logging.warning("⚠️ config.py not found. AI extraction will use fallback methods.")
except Exception as e:
    GEMINI_API_KEY = None
    logging.error(f"❌ Error loading API key from config.py: {e}")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), "uploads")
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# MySQL connection
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Yash@SQl',
    'database': 'fra',
    'auth_plugin': 'mysql_native_password'
}

ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Helper: Predict state from district ---
def predict_state_from_district(district_name: str) -> str:
    """Predict state name from district using Gemini API (primary) with fallback mapping"""
    district_name = district_name.strip()
    if not district_name:
        return None
    
    # Try Gemini API FIRST (primary method)
    if GEMINI_API_KEY:
        try:
            model = genai.GenerativeModel('gemini-1.5-flash')
            prompt = f"""What is the Indian state for the district '{district_name}'?
Reply with ONLY the full state name, nothing else.
Examples:
- Indore → Madhya Pradesh
- Mumbai → Maharashtra
- Thane → Maharashtra
- Shimla → Himachal Pradesh
- Kannur → Kerala

District: {district_name}
State:"""
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(temperature=0)
            )
            state_name = response.text.strip()
            
            if '\n' in state_name:
                state_name = state_name.split('\n')[0].strip()
            
            logging.info(f"✅ Gemini predicted state '{state_name}' for district '{district_name}'")
            return state_name
        except Exception as e:
            logging.warning(f"⚠️ Gemini state prediction failed for district '{district_name}': {e}")
            logging.info("Trying fallback mapping...")
    else:
        logging.info("Gemini API not configured, using fallback mapping")
    
    # FALLBACK: Comprehensive mapping for Indian districts
    district_state_map = {
        # Andhra Pradesh
        'visakhapatnam': 'Andhra Pradesh', 'vijayawada': 'Andhra Pradesh', 'guntur': 'Andhra Pradesh',
        'nellore': 'Andhra Pradesh', 'kurnool': 'Andhra Pradesh', 'kakinada': 'Andhra Pradesh',
        'rajahmundry': 'Andhra Pradesh', 'tirupati': 'Andhra Pradesh', 'anantapur': 'Andhra Pradesh',
        
        # Arunachal Pradesh
        'itanagar': 'Arunachal Pradesh', 'naharlagun': 'Arunachal Pradesh', 'pasighat': 'Arunachal Pradesh',
        'tawang': 'Arunachal Pradesh', 'ziro': 'Arunachal Pradesh',
        
        # Assam
        'guwahati': 'Assam', 'silchar': 'Assam', 'dibrugarh': 'Assam', 'jorhat': 'Assam',
        'nagaon': 'Assam', 'tinsukia': 'Assam', 'tezpur': 'Assam', 'bongaigaon': 'Assam',
        
        # Bihar
        'patna': 'Bihar', 'gaya': 'Bihar', 'bhagalpur': 'Bihar', 'muzaffarpur': 'Bihar',
        'purnia': 'Bihar', 'darbhanga': 'Bihar', 'arrah': 'Bihar', 'begusarai': 'Bihar',
        
        # Chhattisgarh
        'raipur': 'Chhattisgarh', 'bilaspur': 'Chhattisgarh', 'durg': 'Chhattisgarh',
        'bhilai': 'Chhattisgarh', 'korba': 'Chhattisgarh', 'rajnandgaon': 'Chhattisgarh',
        'raigarh': 'Chhattisgarh', 'jagdalpur': 'Chhattisgarh',
        
        # Goa
        'panaji': 'Goa', 'margao': 'Goa', 'vasco': 'Goa', 'mapusa': 'Goa',
        'north goa': 'Goa', 'south goa': 'Goa',
        
        # Gujarat
        'ahmedabad': 'Gujarat', 'surat': 'Gujarat', 'vadodara': 'Gujarat', 'rajkot': 'Gujarat',
        'bhavnagar': 'Gujarat', 'jamnagar': 'Gujarat', 'junagadh': 'Gujarat', 'gandhinagar': 'Gujarat',
        'anand': 'Gujarat', 'bharuch': 'Gujarat', 'mehsana': 'Gujarat',
        
        # Haryana
        'faridabad': 'Haryana', 'gurgaon': 'Haryana', 'gurugram': 'Haryana', 'rohtak': 'Haryana',
        'panipat': 'Haryana', 'karnal': 'Haryana', 'sonipat': 'Haryana', 'yamunanagar': 'Haryana',
        'ambala': 'Haryana', 'hisar': 'Haryana',
        
        # Himachal Pradesh
        'shimla': 'Himachal Pradesh', 'mandi': 'Himachal Pradesh', 'solan': 'Himachal Pradesh',
        'dharamshala': 'Himachal Pradesh', 'kullu': 'Himachal Pradesh', 'kangra': 'Himachal Pradesh',
        
        # Jharkhand
        'ranchi': 'Jharkhand', 'jamshedpur': 'Jharkhand', 'dhanbad': 'Jharkhand',
        'bokaro': 'Jharkhand', 'deoghar': 'Jharkhand', 'hazaribagh': 'Jharkhand',
        'giridih': 'Jharkhand', 'ramgarh': 'Jharkhand',
        
        # Karnataka
        'bengaluru': 'Karnataka', 'bangalore': 'Karnataka', 'mysuru': 'Karnataka', 'mysore': 'Karnataka',
        'hubli': 'Karnataka', 'mangaluru': 'Karnataka', 'mangalore': 'Karnataka', 'belgaum': 'Karnataka',
        'gulbarga': 'Karnataka', 'davangere': 'Karnataka', 'bellary': 'Karnataka',
        
        # Kerala
        'thiruvananthapuram': 'Kerala', 'kochi': 'Kerala', 'kozhikode': 'Kerala', 'calicut': 'Kerala',
        'kollam': 'Kerala', 'thrissur': 'Kerala', 'kannur': 'Kerala', 'alappuzha': 'Kerala',
        'palakkad': 'Kerala', 'kottayam': 'Kerala',
        
        # Madhya Pradesh
        'indore': 'Madhya Pradesh', 'bhopal': 'Madhya Pradesh', 'jabalpur': 'Madhya Pradesh',
        'gwalior': 'Madhya Pradesh', 'ujjain': 'Madhya Pradesh', 'sagar': 'Madhya Pradesh',
        'dewas': 'Madhya Pradesh', 'satna': 'Madhya Pradesh', 'ratlam': 'Madhya Pradesh',
        'rewa': 'Madhya Pradesh', 'katni': 'Madhya Pradesh', 'singrauli': 'Madhya Pradesh',
        'sanwer': 'Madhya Pradesh',
        
        # Maharashtra
        'mumbai': 'Maharashtra', 'pune': 'Maharashtra', 'nagpur': 'Maharashtra',
        'thane': 'Maharashtra', 'nashik': 'Maharashtra', 'aurangabad': 'Maharashtra',
        'solapur': 'Maharashtra', 'kolhapur': 'Maharashtra', 'amravati': 'Maharashtra',
        'nanded': 'Maharashtra', 'sangli': 'Maharashtra', 'kalyan': 'Maharashtra',
        'satara': 'Maharashtra', 'wai': 'Maharashtra',
        
        # Manipur
        'imphal': 'Manipur', 'thoubal': 'Manipur', 'bishnupur': 'Manipur',
        
        # Meghalaya
        'shillong': 'Meghalaya', 'tura': 'Meghalaya', 'jowai': 'Meghalaya',
        
        # Mizoram
        'aizawl': 'Mizoram', 'lunglei': 'Mizoram', 'champhai': 'Mizoram',
        
        # Nagaland
        'kohima': 'Nagaland', 'dimapur': 'Nagaland', 'mokokchung': 'Nagaland',
        
        # Odisha
        'bhubaneswar': 'Odisha', 'cuttack': 'Odisha', 'rourkela': 'Odisha',
        'berhampur': 'Odisha', 'sambalpur': 'Odisha', 'puri': 'Odisha',
        'balasore': 'Odisha', 'bhadrak': 'Odisha',
        
        # Punjab
        'ludhiana': 'Punjab', 'amritsar': 'Punjab', 'jalandhar': 'Punjab',
        'patiala': 'Punjab', 'bathinda': 'Punjab', 'mohali': 'Punjab',
        
        # Rajasthan
        'jaipur': 'Rajasthan', 'jodhpur': 'Rajasthan', 'kota': 'Rajasthan',
        'bikaner': 'Rajasthan', 'udaipur': 'Rajasthan', 'ajmer': 'Rajasthan',
        'bhilwara': 'Rajasthan', 'alwar': 'Rajasthan', 'bharatpur': 'Rajasthan',
        
        # Sikkim
        'gangtok': 'Sikkim', 'namchi': 'Sikkim', 'gyalshing': 'Sikkim',
        
        # Tamil Nadu
        'chennai': 'Tamil Nadu', 'coimbatore': 'Tamil Nadu', 'madurai': 'Tamil Nadu',
        'tiruchirappalli': 'Tamil Nadu', 'trichy': 'Tamil Nadu', 'salem': 'Tamil Nadu',
        'tirunelveli': 'Tamil Nadu', 'tiruppur': 'Tamil Nadu', 'vellore': 'Tamil Nadu',
        'erode': 'Tamil Nadu', 'thanjavur': 'Tamil Nadu',
        
        # Telangana
        'hyderabad': 'Telangana', 'warangal': 'Telangana', 'nizamabad': 'Telangana',
        'karimnagar': 'Telangana', 'khammam': 'Telangana', 'mahbubnagar': 'Telangana',
        
        # Tripura
        'agartala': 'Tripura', 'dharmanagar': 'Tripura',
        
        # Uttar Pradesh
        'lucknow': 'Uttar Pradesh', 'kanpur': 'Uttar Pradesh', 'ghaziabad': 'Uttar Pradesh',
        'agra': 'Uttar Pradesh', 'meerut': 'Uttar Pradesh', 'varanasi': 'Uttar Pradesh',
        'allahabad': 'Uttar Pradesh', 'prayagraj': 'Uttar Pradesh', 'bareilly': 'Uttar Pradesh',
        'aligarh': 'Uttar Pradesh', 'moradabad': 'Uttar Pradesh', 'saharanpur': 'Uttar Pradesh',
        'gorakhpur': 'Uttar Pradesh', 'noida': 'Uttar Pradesh',
        
        # Uttarakhand
        'dehradun': 'Uttarakhand', 'haridwar': 'Uttarakhand', 'roorkee': 'Uttarakhand',
        'haldwani': 'Uttarakhand', 'rudrapur': 'Uttarakhand', 'nainital': 'Uttarakhand',
        
        # West Bengal
        'kolkata': 'West Bengal', 'howrah': 'West Bengal', 'durgapur': 'West Bengal',
        'asansol': 'West Bengal', 'siliguri': 'West Bengal', 'bardhaman': 'West Bengal',
        'malda': 'West Bengal', 'baharampur': 'West Bengal', 'jalpaiguri': 'West Bengal',
        
        # Union Territories
        'delhi': 'Delhi', 'new delhi': 'Delhi',
        'chandigarh': 'Chandigarh',
        'puducherry': 'Puducherry', 'pondicherry': 'Puducherry',
        'port blair': 'Andaman and Nicobar Islands',
        'daman': 'Dadra and Nagar Haveli and Daman and Diu',
        'diu': 'Dadra and Nagar Haveli and Daman and Diu',
        'silvassa': 'Dadra and Nagar Haveli and Daman and Diu',
        'lakshadweep': 'Lakshadweep', 'kavaratti': 'Lakshadweep',
        'ladakh': 'Ladakh', 'leh': 'Ladakh', 'kargil': 'Ladakh',
        'jammu': 'Jammu and Kashmir', 'srinagar': 'Jammu and Kashmir', 'kashmir': 'Jammu and Kashmir',
    }
    
    district_lower = district_name.lower()
    if district_lower in district_state_map:
        state = district_state_map[district_lower]
        logging.info(f"✅ State '{state}' found in fallback mapping for district '{district_name}'")
        return state
    
    logging.warning(f"❌ Could not predict state for district '{district_name}'")
    return None

# --- Helper: Detect form type from PDF text ---
def detect_form_type(pdf_text):
    """Detect whether the document is Form A, B, or C"""
    text_lower = pdf_text.lower()
    
    # PRIORITY 1: Look for explicit form type indicators in header
    if 'form - c' in text_lower or 'form-c' in text_lower or 'form c' in text_lower:
        logging.info("Form C detected by explicit form label")
        return 'C'
    elif 'form - b' in text_lower or 'form-b' in text_lower or 'form b' in text_lower:
        logging.info("Form B detected by explicit form label")
        return 'B'
    elif 'form - a' in text_lower or 'form-a' in text_lower or 'form a' in text_lower:
        logging.info("Form A detected by explicit form label")
        return 'A'
    
    # PRIORITY 2: Check for Form C specific indicators (map-based CFR)
    # Form C has: Khasra/Compartment + Bordering Villages + "Community Forest Resource"
    has_khasra = 'khasra' in text_lower or 'compartment no' in text_lower
    has_bordering = 'bordering villages' in text_lower
    has_cfr = 'community forest resource' in text_lower
    has_map_reference = 'attached map' in text_lower or 'map of the community forest resource' in text_lower
    
    # Form C specific score
    form_c_score = sum([has_khasra, has_bordering, has_cfr, has_map_reference])
    
    if form_c_score >= 2:  # At least 2 Form C indicators
        logging.info(f"Form C detected by keywords (score: {form_c_score}/4)")
        return 'C'
    
    # PRIORITY 3: Check for Form B specific indicators
    # Form B has: FDST/OTFD + specific community rights categories
    has_fdst_otfd = 'fdst' in text_lower or 'otfd' in text_lower
    has_nistar = 'nistar' in text_lower
    has_grazing = 'grazing' in text_lower
    has_pastoral = 'pastoral' in text_lower or 'nomadic' in text_lower
    has_minor_forest_produce = 'minor forest produce' in text_lower
    
    # Form B specific score
    form_b_score = sum([has_fdst_otfd, has_nistar, has_grazing, has_pastoral, has_minor_forest_produce])
    
    if form_b_score >= 2:  # At least 2 Form B indicators
        logging.info(f"Form B detected by keywords (score: {form_b_score}/5)")
        return 'B'
    
    # PRIORITY 4: Check for Form A indicators (individual rights)
    has_individual = 'individual' in text_lower
    has_self_cultivation = 'self-cultivation' in text_lower or 'self cultivation' in text_lower
    has_habitation = 'for habitation' in text_lower
    
    if has_individual or has_self_cultivation or has_habitation:
        logging.info("Form A detected by individual rights keywords")
        return 'A'
    
    # Default to Form A if completely unclear
    logging.warning("Could not definitively detect form type, defaulting to Form A")
    return 'A'

# ==================== FORM A EXTRACTION ====================

def extract_basic_data_form_a(pdf_text):
    """Basic extraction for Form A using keyword matching"""
    data = {
        "claimer_name": "",
        "extent_habitation": None,
        "extent_self_cultivation": None,
        "disputed_land": "",
        "pattas_leases": "",
        "land_for_rehab": "",
        "displaced_land_description": "",
        "extent_forest_villages": "",
        "other_traditional_rights": "",
        "evidence_summary": "",
        "state_name": "",
        "district_name": "",
        "tehsil_name": "",
        "gp_name": ""
    }
    
    # Extract claimant name
    name_match = re.search(r'Name of the claimant\s*\(s\)\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if name_match:
        data["claimer_name"] = name_match.group(1).strip()
    
    # Extract Village
    village_match = re.search(r'Village\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if village_match:
        data["gp_name"] = village_match.group(1).strip()
    
    # Extract Gram Panchayat
    gp_match = re.search(r'Gram Panchayat\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if gp_match:
        data["gp_name"] = gp_match.group(1).strip()
    
    # Extract Tehsil/Taluka
    tehsil_match = re.search(r'Tehsil/Taluka\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if tehsil_match:
        data["tehsil_name"] = tehsil_match.group(1).strip()
    
    # Extract District
    district_match = re.search(r'District\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if district_match:
        data["district_name"] = district_match.group(1).strip()
    
    # Extract extent for habitation
    habitation_match = re.search(r'for habitation\s*[:：]\s*([0-9]+\.?[0-9]*)', pdf_text, re.IGNORECASE)
    if habitation_match:
        try:
            data["extent_habitation"] = float(habitation_match.group(1))
        except:
            pass
    
    # Extract extent for self-cultivation
    cultivation_match = re.search(r'for self-cultivation[^:]*[:：]\s*([0-9]+\.?[0-9]*)', pdf_text, re.IGNORECASE)
    if cultivation_match:
        try:
            data["extent_self_cultivation"] = float(cultivation_match.group(1))
        except:
            pass
    
    # Extract disputed lands
    disputed_match = re.search(r'disputed lands[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if disputed_match:
        data["disputed_land"] = disputed_match.group(1).strip()
    
    # Extract Pattas/leases/grants
    pattas_match = re.search(r'Pattas/leases/grants[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if pattas_match:
        data["pattas_leases"] = pattas_match.group(1).strip()
    
    # Extract Land for rehabilitation
    rehab_match = re.search(r'Land for in situ rehabilitation[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if rehab_match:
        data["land_for_rehab"] = rehab_match.group(1).strip()
    
    # Extract displaced land
    displaced_match = re.search(r'Land from where displaced[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if displaced_match:
        data["displaced_land_description"] = displaced_match.group(1).strip()
    
    # Extract forest villages
    forest_village_match = re.search(r'Extent of land in forest villages[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if forest_village_match:
        data["extent_forest_villages"] = forest_village_match.group(1).strip()
    
    # Extract other traditional rights
    traditional_match = re.search(r'Any other traditional right[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if traditional_match:
        data["other_traditional_rights"] = traditional_match.group(1).strip()
    
    # Extract evidence
    evidence_match = re.search(r'Evidence in support\s*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if evidence_match:
        data["evidence_summary"] = evidence_match.group(1).strip()
    
    logging.info(f"Basic extraction for Form A: {data}")
    return data

def extract_claim_data_form_a(pdf_text):
    """Extract Form A data using Gemini with fallback"""
    
    if not GEMINI_API_KEY:
        logging.warning("Gemini API not configured. Using basic keyword extraction.")
        return extract_basic_data_form_a(pdf_text)
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""You are analyzing an FRA Form A (Individual Forest Rights) claim document. Extract the following information and return ONLY a valid JSON object.

Extract these fields:
{{
    "claimer_name": "Full name of the claimant",
    "extent_habitation": 5.5 (number in hectares for habitation, or null),
    "extent_self_cultivation": 3.2 (number in hectares for cultivation, or null),
    "disputed_land": "Details about disputed land",
    "pattas_leases": "Information about pattas/leases/grants",
    "land_for_rehab": "Land for rehabilitation",
    "displaced_land_description": "Land displaced without compensation",
    "extent_forest_villages": "Forest village land details",
    "other_traditional_rights": "Other traditional rights claimed",
    "evidence_summary": "Summary of supporting evidence",
    "state_name": "State name",
    "district_name": "District name",
    "tehsil_name": "Tehsil or Taluka name",
    "gp_name": "Gram Panchayat or Village name"
}}

Rules:
- For numeric fields (extent_habitation, extent_self_cultivation): use actual number or null
- For text fields: extract relevant text or use empty string ""
- Return ONLY the JSON object, no explanation

Document Content:
{pdf_text[:10000]}

JSON Output:"""
        
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.1)
        )
        text_output = response.text.strip()
        
        logging.info(f"Gemini raw response for Form A: {text_output[:200]}...")
        
        # Remove markdown code blocks if present
        if '```' in text_output:
            parts = text_output.split('```')
            if len(parts) >= 2:
                text_output = parts[1]
                if text_output.startswith('json'):
                    text_output = text_output[4:]
                text_output = text_output.strip()
        
        # Try to find JSON object in the response
        json_match = re.search(r'\{[\s\S]*\}', text_output)
        if json_match:
            text_output = json_match.group(0)
        
        # Parse JSON
        claim_data = json.loads(text_output)
        
        # Ensure all fields exist
        default_fields = {
            "claimer_name": "", "extent_habitation": None, "extent_self_cultivation": None,
            "disputed_land": "", "pattas_leases": "", "land_for_rehab": "",
            "displaced_land_description": "", "extent_forest_villages": "",
            "other_traditional_rights": "", "evidence_summary": "",
            "state_name": "", "district_name": "", "tehsil_name": "", "gp_name": ""
        }
        
        for key, default_value in default_fields.items():
            if key not in claim_data or claim_data[key] is None:
                claim_data[key] = default_value
        
        # Convert numeric fields properly
        for field in ['extent_habitation', 'extent_self_cultivation']:
            if field in claim_data and claim_data[field] != "":
                try:
                    claim_data[field] = float(claim_data[field]) if claim_data[field] else None
                except:
                    claim_data[field] = None
        
        logging.info(f"Successfully extracted Form A data using Gemini")
        return claim_data
        
    except Exception as e:
        logging.error(f"Gemini extraction failed: {e}")
        logging.info("Falling back to basic keyword extraction")
        return extract_basic_data_form_a(pdf_text)

# ==================== FORM B EXTRACTION ====================

def extract_basic_data_form_b(pdf_text):
    """Basic extraction for Form B using keyword matching"""
    data = {
        "claimer_name": "",
        "is_fdst": "No",
        "is_otfd": "No",
        "village_name": "",
        "gp_name": "",
        "tehsil_name": "",
        "district_name": "",
        "state_name": "",
        "community_nistar": "",
        "minor_forest_produce": "",
        "uses_entitlements": "",
        "grazing_details": "",
        "pastoral_access": "",
        "community_tenure_details": "",
        "biodiversity_access": "",
        "other_traditional_rights": "",
        "evidence_summary": ""
    }
    
    # Extract claimant name
    name_patterns = [
        r'Name of the claimant\s*\{?\(?s\)?\}?\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\(|$)',
        r'Name of the claimant\s*\{?\(?s\)?\}?\s*[:：]\s*(.+?)(?:\n|$)',
        r'claimant\s*\{?\(?s\)?\}?\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\(|$)',
    ]
    
    for pattern in name_patterns:
        name_match = re.search(pattern, pdf_text, re.IGNORECASE)
        if name_match:
            data["claimer_name"] = name_match.group(1).strip()
            break
    
    # Extract FDST
    fdst_match = re.search(r'FDST community\s*:\s*Yes/No\s*[:：]?\s*([Yy]es|[Nn]o)', pdf_text, re.IGNORECASE)
    if fdst_match:
        data["is_fdst"] = "Yes" if fdst_match.group(1).lower() == "yes" else "No"
    
    # Extract OTFD
    otfd_match = re.search(r'OTFD community\s*:\s*Yes/No\s*[:：]?\s*([Yy]es|[Nn]o)', pdf_text, re.IGNORECASE)
    if otfd_match:
        data["is_otfd"] = "Yes" if otfd_match.group(1).lower() == "yes" else "No"
    
    # Extract Village
    village_match = re.search(r'Village\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if village_match:
        data["village_name"] = village_match.group(1).strip()
    
    # Extract Gram Panchayat
    gp_match = re.search(r'Gram Panchayat\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if gp_match:
        data["gp_name"] = gp_match.group(1).strip()
    
    # Extract Tehsil/Taluka
    tehsil_match = re.search(r'Tehsil/Taluka\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if tehsil_match:
        data["tehsil_name"] = tehsil_match.group(1).strip()
    
    # Extract District
    district_match = re.search(r'District\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)', pdf_text, re.IGNORECASE)
    if district_match:
        data["district_name"] = district_match.group(1).strip()
    
    # Extract Community nistar
    nistar_match = re.search(r'Community rights such as nistar[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if nistar_match:
        data["community_nistar"] = nistar_match.group(1).strip()
    
    # Extract Minor forest produce
    mfp_match = re.search(r'Rights over minor forest produce[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if mfp_match:
        data["minor_forest_produce"] = mfp_match.group(1).strip()
    
    # Extract Uses/Entitlements
    uses_match = re.search(r'Uses or entitlements[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if uses_match:
        data["uses_entitlements"] = uses_match.group(1).strip()
    
    # Extract Grazing
    grazing_match = re.search(r'Grazing[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if grazing_match:
        data["grazing_details"] = grazing_match.group(1).strip()
    
    # Extract Pastoral access
    pastoral_match = re.search(r'Traditional resource access for nomadic and pastoralist[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if pastoral_match:
        data["pastoral_access"] = pastoral_match.group(1).strip()
    
    # Extract Community tenure
    tenure_match = re.search(r'Community tenures of habitat[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if tenure_match:
        data["community_tenure_details"] = tenure_match.group(1).strip()
    
    # Extract Biodiversity access
    biodiversity_match = re.search(r'Right to access biodiversity[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if biodiversity_match:
        data["biodiversity_access"] = biodiversity_match.group(1).strip()
    
    # Extract Other traditional rights
    other_rights_match = re.search(r'Other traditional right[^:]*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if other_rights_match:
        data["other_traditional_rights"] = other_rights_match.group(1).strip()
    
    # Extract Evidence
    evidence_match = re.search(r'Evidence in support\s*[:：]\s*([^\n]+)', pdf_text, re.IGNORECASE)
    if evidence_match:
        data["evidence_summary"] = evidence_match.group(1).strip()
    
    logging.info(f"Basic extraction for Form B: {data}")
    return data

def extract_claim_data_form_b(pdf_text):
    """Extract Form B data using Gemini with fallback"""
    
    if not GEMINI_API_KEY:
        logging.warning("Gemini API not configured. Using basic keyword extraction.")
        return extract_basic_data_form_b(pdf_text)
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""You are analyzing an FRA Form B (Community Forest Rights) claim document. Extract the following information and return ONLY a valid JSON object.

The document starts with:
1. Name of the claimant(s): [Extract this name]
   (a) FDST community: Yes/No : [Extract Yes or No]
   (b) OTFD community: Yes/No : [Extract Yes or No]

Extract these fields EXACTLY as shown in the form:
{{
    "claimer_name": "Name of the claimant(s) - MUST BE EXTRACTED",
    "is_fdst": "Yes" or "No" (FDST community - Scheduled Tribe),
    "is_otfd": "Yes" or "No" (OTFD community - Other Traditional Forest Dweller),
    "village_name": "Village name",
    "gp_name": "Gram Panchayat name",
    "tehsil_name": "Tehsil or Taluka name",
    "district_name": "District name",
    "state_name": "State name (if mentioned)",
    "community_nistar": "Community rights such as nistar, if any",
    "minor_forest_produce": "Rights over minor forest produce, if any",
    "uses_entitlements": "Uses or entitlements (fish, water bodies), if any",
    "grazing_details": "Grazing, if any",
    "pastoral_access": "Traditional resource access for nomadic and pastoralist, if any",
    "community_tenure_details": "Community tenures of habitat and habitation for PTGs, if any",
    "biodiversity_access": "Right to access biodiversity, intellectual property and traditional knowledge, if any",
    "other_traditional_rights": "Other traditional right, if any",
    "evidence_summary": "Evidence in support"
}}

CRITICAL Rules:
- claimer_name is MANDATORY - extract the person's name from field 1
- For Yes/No fields: use exactly "Yes" or "No"
- For text fields: extract the actual value from the form, or use empty string "" if not present
- If a field says "No" or "if any: No", put empty string ""
- Return ONLY the JSON object, no explanation

Document Content:
{pdf_text[:10000]}

JSON Output:"""
        
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.1)
        )
        text_output = response.text.strip()
        
        logging.info(f"Gemini raw response for Form B: {text_output[:200]}...")
        
        # Remove markdown code blocks if present
        if '```' in text_output:
            parts = text_output.split('```')
            if len(parts) >= 2:
                text_output = parts[1]
                if text_output.startswith('json'):
                    text_output = text_output[4:]
                text_output = text_output.strip()
        
        # Try to find JSON object in the response
        json_match = re.search(r'\{[\s\S]*\}', text_output)
        if json_match:
            text_output = json_match.group(0)
        
        # Parse JSON
        claim_data = json.loads(text_output)
        
        # Validate ENUM fields
        if claim_data.get("is_fdst") not in ['Yes', 'No']:
            claim_data["is_fdst"] = "No"
        if claim_data.get("is_otfd") not in ['Yes', 'No']:
            claim_data["is_otfd"] = "No"
        
        # Ensure all fields exist
        default_fields = {
            "claimer_name": "", "is_fdst": "No", "is_otfd": "No",
            "village_name": "", "gp_name": "", "tehsil_name": "",
            "district_name": "", "state_name": "",
            "community_nistar": "", "minor_forest_produce": "",
            "uses_entitlements": "", "grazing_details": "",
            "pastoral_access": "", "community_tenure_details": "",
            "biodiversity_access": "", "other_traditional_rights": "",
            "evidence_summary": ""
        }
        
        for key, default_value in default_fields.items():
            if key not in claim_data or claim_data[key] is None:
                claim_data[key] = default_value
        
        logging.info(f"Successfully extracted Form B data using Gemini")
        return claim_data
        
    except Exception as e:
        logging.error(f"Gemini extraction failed: {e}")
        logging.info("Falling back to basic keyword extraction")
        return extract_basic_data_form_b(pdf_text)

# ==================== FORM C EXTRACTION ====================

def extract_basic_data_form_c(pdf_text):
    """Basic extraction for Form C using keyword matching - IMPROVED"""
    data = {
        "gram_sabha_name": "",
        "gp_name": "",
        "tehsil_name": "",
        "district_name": "",
        "state_name": "",
        "members_list": "",
        "claimer_name": "",
        "khasra_compartment": "",
        "bordering_villages": "",
        "evidence_summary": "",
        "area_description": "",
        "map_details": ""
    }
    
    # Extract Village/Gram Sabha (Field 1)
    gram_sabha_patterns = [
        r'Village\s*/\s*Gram\s+Sabha\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
        r'Gram\s+Sabha\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
        r'1\.\s*Village\s*/\s*Gram\s+Sabha\s*[:：]\s*([A-Za-z\s]+?)(?:\n|$)',
    ]
    for pattern in gram_sabha_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE)
        if match:
            data["gram_sabha_name"] = match.group(1).strip()
            logging.info(f"Extracted Gram Sabha: {data['gram_sabha_name']}")
            break
    
    # Extract Gram Panchayat (Field 2)
    gp_patterns = [
        r'2\.\s*Gram\s+Panchayat\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
        r'Gram\s+Panchayat\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
    ]
    for pattern in gp_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE)
        if match:
            data["gp_name"] = match.group(1).strip()
            logging.info(f"Extracted GP: {data['gp_name']}")
            break
    
    # Extract Tehsil/Taluka (Field 3)
    tehsil_patterns = [
        r'3\.\s*Tehsil\s*/\s*Taluka\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
        r'Tehsil\s*/\s*Taluka\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
    ]
    for pattern in tehsil_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE)
        if match:
            data["tehsil_name"] = match.group(1).strip()
            logging.info(f"Extracted Tehsil: {data['tehsil_name']}")
            break
    
    # Extract District (Field 4)
    district_patterns = [
        r'4\.\s*District\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
        r'District\s*[:：]\s*([A-Za-z\s]+?)(?:\n|\d+\.)',
    ]
    for pattern in district_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE)
        if match:
            data["district_name"] = match.group(1).strip()
            logging.info(f"Extracted District: {data['district_name']}")
            break
    
    # Extract Names of members (Field 5)
    members_patterns = [
        r'5\.\s*Name\(s\)\s+of\s+members[^:]*[:：]\s*([^\n]+?)(?:\n|Presence)',
        r'Name\(s\)\s+of\s+members[^:]*[:：]\s*([^\n]+?)(?:\n|Presence)',
    ]
    for pattern in members_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE)
        if match:
            members_text = match.group(1).strip()
            # Clean up any bracketed text
            members_text = re.sub(r'\[.*?\]', '', members_text).strip()
            data["members_list"] = members_text
            # Extract first name as claimer_name
            first_name = members_text.split(',')[0].strip() if ',' in members_text else members_text.split()[0] if members_text else ""
            data["claimer_name"] = first_name
            logging.info(f"Extracted Members: {data['members_list']}")
            logging.info(f"Extracted Claimer Name: {data['claimer_name']}")
            break
    
    # Extract Khasra/Compartment No. (Field 6)
    khasra_patterns = [
        r'6\.\s*Khasra\s*/\s*Compartment\s+No[^:]*[:：]\s*([^\n]+?)(?:\n|\d+\.)',
        r'Khasra\s*/\s*Compartment\s+No[^:]*[:：]\s*([^\n]+?)(?:\n|\d+\.)',
    ]
    for pattern in khasra_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE)
        if match:
            data["khasra_compartment"] = match.group(1).strip()
            logging.info(f"Extracted Khasra: {data['khasra_compartment']}")
            break
    
    # Extract Bordering Villages (Field 7)
    bordering_patterns = [
        r'7\.\s*Bordering\s+Villages\s*[:：]\s*((?:(?:\([ivx]+\)|[ivx]+\.)\s*[A-Za-z\s]+\n?)+)',
        r'Bordering\s+Villages\s*[:：]\s*((?:(?:\([ivx]+\)|[ivx]+\.)\s*[A-Za-z\s]+\n?)+)',
    ]
    for pattern in bordering_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE | re.DOTALL)
        if match:
            bordering_text = match.group(1).strip()
            # Clean up roman numerals and parentheses
            bordering_text = re.sub(r'\([ivx]+\)\s*', '', bordering_text)
            bordering_text = re.sub(r'[ivx]+\.\s*', '', bordering_text)
            # Replace newlines with commas
            bordering_text = re.sub(r'\s*\n\s*', ', ', bordering_text)
            data["bordering_villages"] = bordering_text.strip()
            logging.info(f"Extracted Bordering Villages: {data['bordering_villages']}")
            break
    
    # Extract Evidence (Field 8)
    evidence_patterns = [
        r'8\.\s*List\s+of\s+Evidence\s+in\s+Support[^:]*[:：]\s*((?:\d+\.\s*[^\n]+\n?)+)',
        r'List\s+of\s+Evidence\s+in\s+Support[^:]*[:：]\s*((?:\d+\.\s*[^\n]+\n?)+)',
    ]
    for pattern in evidence_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE | re.DOTALL)
        if match:
            evidence_text = match.group(1).strip()
            # Keep numbered format but clean up extra whitespace
            evidence_text = re.sub(r'\s+', ' ', evidence_text)
            data["evidence_summary"] = evidence_text.strip()
            logging.info(f"Extracted Evidence: {data['evidence_summary']}")
            break
    
    # Extract area description from resolution text
    area_patterns = [
        r'area\s+detailed\s+below[^.]*comprises\s+our\s+Community\s+Forest\s+Resource[^.]*section\s+3\(1\)\(i\)',
        r'Community\s+Forest\s+Resource[^.]*over\s+which\s+we\s+are\s+claiming',
    ]
    for pattern in area_patterns:
        match = re.search(pattern, pdf_text, re.IGNORECASE)
        if match:
            data["area_description"] = "Community Forest Resource as claimed under section 3(1)(i)"
            logging.info(f"Extracted Area Description: {data['area_description']}")
            break
    
    # Extract map details
    if 'attached map' in pdf_text.lower() or 'map of the community forest resource' in pdf_text.lower():
        data["map_details"] = "Map attached showing traditional or customary boundaries and community forest resource area"
        logging.info(f"Map details detected")
    
    logging.info(f"Basic extraction for Form C completed: {data}")
    return data

def extract_claim_data_form_c(pdf_text):
    """Extract Form C data using Gemini with fallback - IMPROVED"""
    
    if not GEMINI_API_KEY:
        logging.warning("Gemini API not configured. Using basic keyword extraction.")
        return extract_basic_data_form_c(pdf_text)
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""You are analyzing an FRA Form C (Community Forest Resource Rights with Map) claim document. This is specifically FORM C, NOT Form B.

Form C has this exact structure with numbered fields:
1. Village/Gram Sabha: [Extract name]
2. Gram Panchayat: [Extract name]
3. Tehsil / Taluka: [Extract name]
4. District: [Extract name]
5. Name(s) of members of the gram sabha: [Extract names - could be one or multiple people]
   [Attach as separate sheet, with status of Scheduled Tribes / Other Traditional Forest Dwellers indicated next to each member]
6. Khasra / Compartment No.(s), if any and if known: [Extract - might say "No" if not known]
7. Bordering Villages:
   (i) [Village 1]
   (ii) [Village 2]
   (iii) [Village 3]
8. List of Evidence in Support (Please see Rule 13):
   1. [Evidence 1]
   2. [Evidence 2]
   3. [Evidence 3]

Extract these fields into JSON:
{{
    "gram_sabha_name": "Village/Gram Sabha name from field 1",
    "gp_name": "Gram Panchayat name from field 2",
    "tehsil_name": "Tehsil/Taluka name from field 3",
    "district_name": "District name from field 4",
    "state_name": "State name (if explicitly mentioned, else empty string)",
    "members_list": "Comma-separated names from field 5",
    "claimer_name": "First/primary member name from field 5",
    "khasra_compartment": "Khasra/Compartment info from field 6 (or 'No' if not known)",
    "bordering_villages": "Comma-separated list of villages from field 7",
    "evidence_summary": "List of evidence items from field 8 (can be numbered)",
    "area_description": "Any text about Community Forest Resource area or section 3(1)(i)",
    "map_details": "Any mention of attached map or boundaries"
}}

CRITICAL EXTRACTION RULES:
1. This is FORM C - look for numbered fields 1-8
2. Field 5 (members) might have multiple names - extract all of them
3. Field 6 might say "No" if Khasra numbers are not known - that's valid
4. Field 7 has (i), (ii), (iii) format for bordering villages
5. Extract exactly what is written, do not invent data
6. If a field is empty or says "No", use empty string "" (except khasra_compartment which should be "No" if that's what it says)
7. Return ONLY valid JSON, no markdown, no explanation

Document Content:
{pdf_text[:12000]}

JSON Output:"""
        
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.1)
        )
        text_output = response.text.strip()
        
        logging.info(f"Gemini raw response for Form C: {text_output[:300]}...")
        
        # Remove markdown code blocks if present
        if '```' in text_output:
            parts = text_output.split('```')
            if len(parts) >= 2:
                text_output = parts[1]
                if text_output.startswith('json'):
                    text_output = text_output[4:]
                text_output = text_output.strip()
        
        # Try to find JSON object in the response
        json_match = re.search(r'\{[\s\S]*\}', text_output)
        if json_match:
            text_output = json_match.group(0)
        
        # Parse JSON
        claim_data = json.loads(text_output)
        
        # Ensure all fields exist
        default_fields = {
            "gram_sabha_name": "", "gp_name": "", "tehsil_name": "",
            "district_name": "", "state_name": "", "members_list": "",
            "claimer_name": "", "khasra_compartment": "",
            "bordering_villages": "", "evidence_summary": "",
            "area_description": "", "map_details": ""
        }
        
        for key, default_value in default_fields.items():
            if key not in claim_data or claim_data[key] is None:
                claim_data[key] = default_value
        
        # Clean up empty values
        for key in claim_data:
            if isinstance(claim_data[key], str):
                claim_data[key] = claim_data[key].strip()
        
        logging.info(f"✅ Successfully extracted Form C data using Gemini")
        logging.info(f"Form C Extracted Data: {json.dumps(claim_data, indent=2)}")
        return claim_data
        
    except Exception as e:
        logging.error(f"❌ Gemini extraction failed for Form C: {e}")
        logging.info("Falling back to basic keyword extraction for Form C")
        return extract_basic_data_form_c(pdf_text)

# ==================== ROUTES ====================

@app.route("/")
def index():
    return render_template("upload.html")

@app.route("/upload", methods=["POST"])
def upload_pdf():
    if 'file' not in request.files:
        return jsonify({"success": False, "message": "No file part"}), 400

    file = request.files['file']
    if file.filename == "":
        return jsonify({"success": False, "message": "No file selected"}), 400

    if file and allowed_file(file.filename):
        filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        logging.info(f"Saved uploaded file: {file_path}")

        # Extract text from PDF
        try:
            reader = PdfReader(file_path)
            pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            logging.info(f"Extracted {len(pdf_text)} characters from PDF")
        except Exception as e:
            logging.error(f"PDF read error: {e}")
            return jsonify({"success": False, "message": "Failed to read PDF"}), 500

        # Detect form type
        form_type = detect_form_type(pdf_text)
        logging.info(f"🔍 DETECTED FORM TYPE: {form_type}")
        
        # Show first 500 chars for debugging
        logging.info(f"📄 PDF Preview (first 500 chars):\n{pdf_text[:500]}")

        # Extract claim data based on form type
        if form_type == 'A':
            logging.info("📋 Extracting Form A data...")
            claim_data = extract_claim_data_form_a(pdf_text)
        elif form_type == 'B':
            logging.info("📋 Extracting Form B data...")
            claim_data = extract_claim_data_form_b(pdf_text)
        elif form_type == 'C':
            logging.info("📋 Extracting Form C data...")
            claim_data = extract_claim_data_form_c(pdf_text)
        else:
            logging.error(f"❌ Unknown form type: {form_type}")
            return jsonify({"success": False, "message": f"Unknown form type detected"}), 400
        
        logging.info(f"✅ Extraction completed for Form {form_type}")
        logging.info(f"📊 Extracted data summary: {json.dumps({k: v[:50] if isinstance(v, str) and len(v) > 50 else v for k, v in claim_data.items()}, indent=2)}")

        # Extract claim data based on form type
        if form_type == 'A':
            logging.info("📋 Extracting Form A data...")
            claim_data = extract_claim_data_form_a(pdf_text)
        elif form_type == 'B':
            logging.info("📋 Extracting Form B data...")
            claim_data = extract_claim_data_form_b(pdf_text)
        elif form_type == 'C':
            logging.info("📋 Extracting Form C data...")
            claim_data = extract_claim_data_form_c(pdf_text)
        else:
            logging.error(f"❌ Unknown form type: {form_type}")
            return jsonify({"success": False, "message": f"Unknown form type detected"}), 400

        # State prediction
        if not claim_data.get("state_name") and claim_data.get("district_name"):
            predicted_state = predict_state_from_district(claim_data["district_name"])
            if predicted_state:
                claim_data["state_name"] = predicted_state

        # Generate doc_id
        doc_id = str(uuid.uuid4().int)[:12]

        # Insert into appropriate table based on form type
        try:
            conn = mysql.connector.connect(**db_config)
            cursor = conn.cursor()
            
            if form_type == 'A':
                # Insert into claim_form_a
                sql = """INSERT INTO claim_form_a (
                    doc_id, claimer_name, 
                    extent_habitation, extent_self_cultivation,
                    disputed_land, pattas_leases, land_for_rehab, 
                    displaced_land_description, extent_forest_villages,
                    other_traditional_rights, evidence_summary,
                    state_name, district_name, tehsil_name, gp_name,
                    status
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                
                values = (
                    doc_id,
                    claim_data.get("claimer_name", ""),
                    claim_data.get("extent_habitation"),
                    claim_data.get("extent_self_cultivation"),
                    claim_data.get("disputed_land", ""),
                    claim_data.get("pattas_leases", ""),
                    claim_data.get("land_for_rehab", ""),
                    claim_data.get("displaced_land_description", ""),
                    claim_data.get("extent_forest_villages", ""),
                    claim_data.get("other_traditional_rights", ""),
                    claim_data.get("evidence_summary", ""),
                    claim_data.get("state_name", ""),
                    claim_data.get("district_name", ""),
                    claim_data.get("tehsil_name", ""),
                    claim_data.get("gp_name", ""),
                    None  # status is NULL initially
                )
                
            elif form_type == 'B':
                # Insert into claim_form_b
                sql = """INSERT INTO claim_form_b (
                    doc_id, claimer_name, is_fdst, is_otfd,
                    village_name, gp_name, tehsil_name, district_name, state_name,
                    community_nistar, minor_forest_produce, uses_entitlements,
                    grazing_details, pastoral_access, community_tenure_details,
                    biodiversity_access, other_traditional_rights, evidence_summary,
                    status
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                
                values = (
                    doc_id,
                    claim_data.get("claimer_name", ""),
                    claim_data.get("is_fdst", "No"),
                    claim_data.get("is_otfd", "No"),
                    claim_data.get("village_name", ""),
                    claim_data.get("gp_name", ""),
                    claim_data.get("tehsil_name", ""),
                    claim_data.get("district_name", ""),
                    claim_data.get("state_name", ""),
                    claim_data.get("community_nistar", ""),
                    claim_data.get("minor_forest_produce", ""),
                    claim_data.get("uses_entitlements", ""),
                    claim_data.get("grazing_details", ""),
                    claim_data.get("pastoral_access", ""),
                    claim_data.get("community_tenure_details", ""),
                    claim_data.get("biodiversity_access", ""),
                    claim_data.get("other_traditional_rights", ""),
                    claim_data.get("evidence_summary", ""),
                    None  # status is NULL initially
                )
                
            elif form_type == 'C':
                # Insert into claim_form_c
                sql = """INSERT INTO claim_form_c (
                    doc_id, gram_sabha_name, gp_name, tehsil_name, district_name, state_name,
                    members_list, claimer_name, khasra_compartment, bordering_villages,
                    evidence_summary, area_description, map_details, status
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                
                values = (
                    doc_id,
                    claim_data.get("gram_sabha_name", ""),
                    claim_data.get("gp_name", ""),
                    claim_data.get("tehsil_name", ""),
                    claim_data.get("district_name", ""),
                    claim_data.get("state_name", ""),
                    claim_data.get("members_list", ""),
                    claim_data.get("claimer_name", ""),
                    claim_data.get("khasra_compartment", ""),
                    claim_data.get("bordering_villages", ""),
                    claim_data.get("evidence_summary", ""),
                    claim_data.get("area_description", ""),
                    claim_data.get("map_details", ""),
                    None  # status is NULL initially
                )
            
            cursor.execute(sql, values)
            conn.commit()
            
            logging.info(f"✅ Inserted doc_id {doc_id} into claim_form_{form_type.lower()} successfully")
            
            cursor.close()
            conn.close()
            
            claim_data["form_type"] = form_type
            
            return jsonify({"success": True, "data": claim_data, "doc_id": doc_id, "form_type": form_type})
            
        except mysql.connector.Error as e:
            logging.error(f"MySQL insertion failed: {e}")
            return jsonify({"success": False, "message": f"Database insertion failed: {str(e)}"}), 500
            
    else:
        return jsonify({"success": False, "message": "Invalid file type. Only PDF files are allowed."}), 400

@app.route("/finalize_claim", methods=["POST"])
def finalize_claim():
    """Update claim status to approved or rejected"""
    data = request.json
    
    if not data or "doc_id" not in data or "document_status" not in data:
        return jsonify({"success": False, "message": "Invalid request"}), 400

    doc_id = data["doc_id"]
    status = data["document_status"]
    rejection_reason = data.get("rejection_reason", None)
    form_type = data.get("form_type", "A")

    if status not in ['approved', 'rejected']:
        return jsonify({"success": False, "message": "Invalid status"}), 400

    table_name = f"claim_form_{form_type.lower()}"

    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        
        sql = f"UPDATE {table_name} SET status=%s, rejection_reason=%s WHERE doc_id=%s"
        cursor.execute(sql, (status, rejection_reason, doc_id))
        conn.commit()
        
        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "Document not found"}), 404
        
        logging.info(f"✅ Updated doc_id {doc_id} with status '{status}'")
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": "Status updated successfully"})
        
    except mysql.connector.Error as e:
        logging.error(f"Error updating claim status: {e}")
        return jsonify({"success": False, "message": f"Failed to update status: {str(e)}"}), 500

@app.route("/debug_pdf", methods=["POST"])
def debug_pdf():
    """Debug endpoint to see extracted PDF text"""
    if 'file' not in request.files:
        return jsonify({"success": False, "message": "No file part"}), 400
    
    file = request.files['file']
    if file.filename == "" or not allowed_file(file.filename):
        return jsonify({"success": False, "message": "Invalid file"}), 400
    
    filename = f"debug_{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(file_path)
    
    try:
        reader = PdfReader(file_path)
        pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        
        # Detect form type
        form_type = detect_form_type(pdf_text)
        
        # Try basic extraction based on form type
        if form_type == 'A':
            basic_data = extract_basic_data_form_a(pdf_text)
        elif form_type == 'B':
            basic_data = extract_basic_data_form_b(pdf_text)
        elif form_type == 'C':
            basic_data = extract_basic_data_form_c(pdf_text)
        else:
            basic_data = {}
        
        return jsonify({
            "success": True,
            "detected_form_type": form_type,
            "text_length": len(pdf_text),
            "first_500_chars": pdf_text[:500],
            "basic_extraction": basic_data
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)