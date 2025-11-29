"""
Flask App with Enhanced Parsing, State Prediction, and Proper Database Insertion
Fixed all field mappings for Annexure 2 and 3
"""

from flask import Flask, render_template, request, jsonify
import os
from datetime import datetime
from werkzeug.utils import secure_filename
import mysql.connector
import PyPDF2
import re

app = Flask(__name__)
app.config['SECRET_KEY'] = 'annexure-secret-key'
app.config['UPLOAD_FOLDER'] = 'uploads/annexures'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Yash@SQl',
    'database': 'fra'
}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf'}

# ======================================================
# STATE PREDICTION SYSTEM - COMPREHENSIVE DISTRICT MAPPING
# ======================================================

DISTRICT_TO_STATE = {
    # Andhra Pradesh
    'anantapur': 'Andhra Pradesh', 'chittoor': 'Andhra Pradesh', 'east godavari': 'Andhra Pradesh',
    'guntur': 'Andhra Pradesh', 'krishna': 'Andhra Pradesh', 'kurnool': 'Andhra Pradesh',
    'prakasam': 'Andhra Pradesh', 'srikakulam': 'Andhra Pradesh', 'visakhapatnam': 'Andhra Pradesh',
    'vizianagaram': 'Andhra Pradesh', 'west godavari': 'Andhra Pradesh', 'ysr kadapa': 'Andhra Pradesh',
    'nellore': 'Andhra Pradesh', 'kadapa': 'Andhra Pradesh',
    
    # Arunachal Pradesh
    'tawang': 'Arunachal Pradesh', 'west kameng': 'Arunachal Pradesh', 'east kameng': 'Arunachal Pradesh',
    'papum pare': 'Arunachal Pradesh', 'lower subansiri': 'Arunachal Pradesh', 'upper subansiri': 'Arunachal Pradesh',
    'west siang': 'Arunachal Pradesh', 'east siang': 'Arunachal Pradesh', 'upper siang': 'Arunachal Pradesh',
    'changlang': 'Arunachal Pradesh', 'tirap': 'Arunachal Pradesh', 'longding': 'Arunachal Pradesh',
    'lohit': 'Arunachal Pradesh', 'anjaw': 'Arunachal Pradesh', 'dibang valley': 'Arunachal Pradesh',
    'lower dibang valley': 'Arunachal Pradesh', 'kurung kumey': 'Arunachal Pradesh',
    
    # Assam
    'baksa': 'Assam', 'barpeta': 'Assam', 'biswanath': 'Assam', 'bongaigaon': 'Assam',
    'cachar': 'Assam', 'charaideo': 'Assam', 'chirang': 'Assam', 'darrang': 'Assam',
    'dhemaji': 'Assam', 'dhubri': 'Assam', 'dibrugarh': 'Assam', 'dima hasao': 'Assam',
    'goalpara': 'Assam', 'golaghat': 'Assam', 'hailakandi': 'Assam', 'hojai': 'Assam',
    'jorhat': 'Assam', 'kamrup': 'Assam', 'kamrup metropolitan': 'Assam', 'karbi anglong': 'Assam',
    'karimganj': 'Assam', 'kokrajhar': 'Assam', 'lakhimpur': 'Assam', 'majuli': 'Assam',
    'morigaon': 'Assam', 'nagaon': 'Assam', 'nalbari': 'Assam', 'sivasagar': 'Assam',
    'sonitpur': 'Assam', 'south salmara-mankachar': 'Assam', 'tinsukia': 'Assam', 'udalguri': 'Assam',
    'west karbi anglong': 'Assam',
    
    # Bihar
    'araria': 'Bihar', 'arwal': 'Bihar', 'aurangabad': 'Bihar', 'banka': 'Bihar',
    'begusarai': 'Bihar', 'bhagalpur': 'Bihar', 'bhojpur': 'Bihar', 'buxar': 'Bihar',
    'darbhanga': 'Bihar', 'east champaran': 'Bihar', 'gaya': 'Bihar', 'gopalganj': 'Bihar',
    'jamui': 'Bihar', 'jehanabad': 'Bihar', 'kaimur': 'Bihar', 'katihar': 'Bihar',
    'khagaria': 'Bihar', 'kishanganj': 'Bihar', 'lakhisarai': 'Bihar', 'madhepura': 'Bihar',
    'madhubani': 'Bihar', 'munger': 'Bihar', 'muzaffarpur': 'Bihar', 'nalanda': 'Bihar',
    'nawada': 'Bihar', 'patna': 'Bihar', 'purnia': 'Bihar', 'rohtas': 'Bihar',
    'saharsa': 'Bihar', 'samastipur': 'Bihar', 'saran': 'Bihar', 'sheikhpura': 'Bihar',
    'sheohar': 'Bihar', 'sitamarhi': 'Bihar', 'siwan': 'Bihar', 'supaul': 'Bihar',
    'vaishali': 'Bihar', 'west champaran': 'Bihar',
    
    # Chhattisgarh
    'balod': 'Chhattisgarh', 'baloda bazar': 'Chhattisgarh', 'balrampur': 'Chhattisgarh',
    'bastar': 'Chhattisgarh', 'bemetara': 'Chhattisgarh', 'bijapur': 'Chhattisgarh',
    'bilaspur': 'Chhattisgarh', 'dantewada': 'Chhattisgarh', 'dhamtari': 'Chhattisgarh',
    'durg': 'Chhattisgarh', 'gariaband': 'Chhattisgarh', 'gaurela pendra marwahi': 'Chhattisgarh',
    'janjgir-champa': 'Chhattisgarh', 'jashpur': 'Chhattisgarh', 'kabirdham': 'Chhattisgarh',
    'kanker': 'Chhattisgarh', 'kondagaon': 'Chhattisgarh', 'korba': 'Chhattisgarh',
    'koriya': 'Chhattisgarh', 'mahasamund': 'Chhattisgarh', 'mungeli': 'Chhattisgarh',
    'narayanpur': 'Chhattisgarh', 'raigarh': 'Chhattisgarh', 'raipur': 'Chhattisgarh',
    'rajnandgaon': 'Chhattisgarh', 'sukma': 'Chhattisgarh', 'surajpur': 'Chhattisgarh',
    'surguja': 'Chhattisgarh',
    
    # Goa
    'north goa': 'Goa', 'south goa': 'Goa',
    
    # Gujarat
    'ahmedabad': 'Gujarat', 'amreli': 'Gujarat', 'anand': 'Gujarat', 'aravalli': 'Gujarat',
    'banaskantha': 'Gujarat', 'bharuch': 'Gujarat', 'bhavnagar': 'Gujarat', 'botad': 'Gujarat',
    'chhota udaipur': 'Gujarat', 'dahod': 'Gujarat', 'dang': 'Gujarat', 'devbhoomi dwarka': 'Gujarat',
    'gandhinagar': 'Gujarat', 'gir somnath': 'Gujarat', 'jamnagar': 'Gujarat', 'junagadh': 'Gujarat',
    'kheda': 'Gujarat', 'kutch': 'Gujarat', 'mahisagar': 'Gujarat', 'mehsana': 'Gujarat',
    'morbi': 'Gujarat', 'narmada': 'Gujarat', 'navsari': 'Gujarat', 'panchmahal': 'Gujarat',
    'patan': 'Gujarat', 'porbandar': 'Gujarat', 'rajkot': 'Gujarat', 'sabarkantha': 'Gujarat',
    'surat': 'Gujarat', 'surendranagar': 'Gujarat', 'tapi': 'Gujarat', 'vadodara': 'Gujarat',
    'valsad': 'Gujarat',
    
    # Haryana
    'ambala': 'Haryana', 'bhiwani': 'Haryana', 'charkhi dadri': 'Haryana', 'faridabad': 'Haryana',
    'fatehabad': 'Haryana', 'gurugram': 'Haryana', 'hisar': 'Haryana', 'jhajjar': 'Haryana',
    'jind': 'Haryana', 'kaithal': 'Haryana', 'karnal': 'Haryana', 'kurukshetra': 'Haryana',
    'mahendragarh': 'Haryana', 'nuh': 'Haryana', 'palwal': 'Haryana', 'panchkula': 'Haryana',
    'panipat': 'Haryana', 'rewari': 'Haryana', 'rohtak': 'Haryana', 'sirsa': 'Haryana',
    'sonipat': 'Haryana', 'yamunanagar': 'Haryana',
    
    # Himachal Pradesh
    'bilaspur': 'Himachal Pradesh', 'chamba': 'Himachal Pradesh', 'hamirpur': 'Himachal Pradesh',
    'kangra': 'Himachal Pradesh', 'kinnaur': 'Himachal Pradesh', 'kullu': 'Himachal Pradesh',
    'lahaul spiti': 'Himachal Pradesh', 'mandi': 'Himachal Pradesh', 'shimla': 'Himachal Pradesh',
    'sirmaur': 'Himachal Pradesh', 'solan': 'Himachal Pradesh', 'una': 'Himachal Pradesh',
    
    # Jharkhand
    'bokaro': 'Jharkhand', 'chatra': 'Jharkhand', 'deoghar': 'Jharkhand', 'dhanbad': 'Jharkhand',
    'dumka': 'Jharkhand', 'east singhbhum': 'Jharkhand', 'garhwa': 'Jharkhand', 'giridih': 'Jharkhand',
    'godda': 'Jharkhand', 'gumla': 'Jharkhand', 'hazaribagh': 'Jharkhand', 'jamtara': 'Jharkhand',
    'khunti': 'Jharkhand', 'koderma': 'Jharkhand', 'latehar': 'Jharkhand', 'lohardaga': 'Jharkhand',
    'pakur': 'Jharkhand', 'palamu': 'Jharkhand', 'ramgarh': 'Jharkhand', 'ranchi': 'Jharkhand',
    'sahebganj': 'Jharkhand', 'seraikela kharsawan': 'Jharkhand', 'simdega': 'Jharkhand',
    'west singhbhum': 'Jharkhand',
    
    # Karnataka
    'bagalkot': 'Karnataka', 'ballari': 'Karnataka', 'belagavi': 'Karnataka', 'bengaluru rural': 'Karnataka',
    'bengaluru urban': 'Karnataka', 'bidar': 'Karnataka', 'chamarajanagar': 'Karnataka', 'chikballapur': 'Karnataka',
    'chikkamagaluru': 'Karnataka', 'chitradurga': 'Karnataka', 'dakshina kannada': 'Karnataka', 'davanagere': 'Karnataka',
    'dharwad': 'Karnataka', 'gadag': 'Karnataka', 'hassan': 'Karnataka', 'haveri': 'Karnataka',
    'kalaburagi': 'Karnataka', 'kodagu': 'Karnataka', 'kolar': 'Karnataka', 'koppal': 'Karnataka',
    'mandya': 'Karnataka', 'mysuru': 'Karnataka', 'raichur': 'Karnataka', 'ramanagara': 'Karnataka',
    'shivamogga': 'Karnataka', 'tumakuru': 'Karnataka', 'udupi': 'Karnataka', 'uttara kannada': 'Karnataka',
    'vijayapura': 'Karnataka', 'yadgir': 'Karnataka', 'bangalore': 'Karnataka', 'belgaum': 'Karnataka',
    
    # Kerala
    'alappuzha': 'Kerala', 'ernakulam': 'Kerala', 'idukki': 'Kerala', 'kannur': 'Kerala',
    'kasaragod': 'Kerala', 'kollam': 'Kerala', 'kottayam': 'Kerala', 'kozhikode': 'Kerala',
    'malappuram': 'Kerala', 'palakkad': 'Kerala', 'pathanamthitta': 'Kerala', 'thiruvananthapuram': 'Kerala',
    'thrissur': 'Kerala', 'wayanad': 'Kerala',
    
    # Madhya Pradesh
    'agar malwa': 'Madhya Pradesh', 'alirajpur': 'Madhya Pradesh', 'anuppur': 'Madhya Pradesh',
    'ashoknagar': 'Madhya Pradesh', 'balaghat': 'Madhya Pradesh', 'barwani': 'Madhya Pradesh',
    'betul': 'Madhya Pradesh', 'bhind': 'Madhya Pradesh', 'bhopal': 'Madhya Pradesh',
    'burhanpur': 'Madhya Pradesh', 'chhatarpur': 'Madhya Pradesh', 'chhindwara': 'Madhya Pradesh',
    'damoh': 'Madhya Pradesh', 'datia': 'Madhya Pradesh', 'dewas': 'Madhya Pradesh',
    'dhar': 'Madhya Pradesh', 'dindori': 'Madhya Pradesh', 'guna': 'Madhya Pradesh',
    'gwalior': 'Madhya Pradesh', 'harda': 'Madhya Pradesh', 'hoshangabad': 'Madhya Pradesh',
    'indore': 'Madhya Pradesh', 'jabalpur': 'Madhya Pradesh', 'jhabua': 'Madhya Pradesh',
    'katni': 'Madhya Pradesh', 'khandwa': 'Madhya Pradesh', 'khargone': 'Madhya Pradesh',
    'mandla': 'Madhya Pradesh', 'mandsaur': 'Madhya Pradesh', 'morena': 'Madhya Pradesh',
    'narsinghpur': 'Madhya Pradesh', 'neemuch': 'Madhya Pradesh', 'panna': 'Madhya Pradesh',
    'raisen': 'Madhya Pradesh', 'rajgarh': 'Madhya Pradesh', 'ratlam': 'Madhya Pradesh',
    'rewa': 'Madhya Pradesh', 'sagar': 'Madhya Pradesh', 'satna': 'Madhya Pradesh',
    'sehore': 'Madhya Pradesh', 'seoni': 'Madhya Pradesh', 'shahdol': 'Madhya Pradesh',
    'shajapur': 'Madhya Pradesh', 'sheopur': 'Madhya Pradesh', 'shivpuri': 'Madhya Pradesh',
    'sidhi': 'Madhya Pradesh', 'singrauli': 'Madhya Pradesh', 'tikamgarh': 'Madhya Pradesh',
    'ujjain': 'Madhya Pradesh', 'umaria': 'Madhya Pradesh', 'vidisha': 'Madhya Pradesh',
    
    # Maharashtra
    'ahmednagar': 'Maharashtra', 'akola': 'Maharashtra', 'amravati': 'Maharashtra', 'aurangabad': 'Maharashtra',
    'beed': 'Maharashtra', 'bhandara': 'Maharashtra', 'buldhana': 'Maharashtra', 'chandrapur': 'Maharashtra',
    'dhule': 'Maharashtra', 'gadchiroli': 'Maharashtra', 'gondia': 'Maharashtra', 'hingoli': 'Maharashtra',
    'jalgaon': 'Maharashtra', 'jalna': 'Maharashtra', 'kolhapur': 'Maharashtra', 'latur': 'Maharashtra',
    'mumbai city': 'Maharashtra', 'mumbai suburban': 'Maharashtra', 'nagpur': 'Maharashtra', 'nanded': 'Maharashtra',
    'nandurbar': 'Maharashtra', 'nashik': 'Maharashtra', 'osmanabad': 'Maharashtra', 'palghar': 'Maharashtra',
    'parbhani': 'Maharashtra', 'pune': 'Maharashtra', 'raigad': 'Maharashtra', 'ratnagiri': 'Maharashtra',
    'sangli': 'Maharashtra', 'satara': 'Maharashtra', 'sindhudurg': 'Maharashtra', 'solapur': 'Maharashtra',
    'thane': 'Maharashtra', 'wardha': 'Maharashtra', 'washim': 'Maharashtra', 'yavatmal': 'Maharashtra',
    
    # Manipur
    'bishnupur': 'Manipur', 'chandel': 'Manipur', 'churachandpur': 'Manipur', 'imphal east': 'Manipur',
    'imphal west': 'Manipur', 'jiribam': 'Manipur', 'kakching': 'Manipur', 'kamjong': 'Manipur',
    'kangpokpi': 'Manipur', 'noney': 'Manipur', 'pherzawl': 'Manipur', 'senapati': 'Manipur',
    'tamenglong': 'Manipur', 'tengnoupal': 'Manipur', 'thoubal': 'Manipur', 'ukhrul': 'Manipur',
    
    # Meghalaya
    'east garo hills': 'Meghalaya', 'east jaintia hills': 'Meghalaya', 'east khasi hills': 'Meghalaya',
    'north garo hills': 'Meghalaya', 'ri bhoi': 'Meghalaya', 'south garo hills': 'Meghalaya',
    'south west garo hills': 'Meghalaya', 'south west khasi hills': 'Meghalaya', 'west garo hills': 'Meghalaya',
    'west jaintia hills': 'Meghalaya', 'west khasi hills': 'Meghalaya',
    
    # Mizoram
    'aizawl': 'Mizoram', 'champhai': 'Mizoram', 'kolasib': 'Mizoram', 'lawngtlai': 'Mizoram',
    'lunglei': 'Mizoram', 'mamit': 'Mizoram', 'saiha': 'Mizoram', 'serchhip': 'Mizoram',
    
    # Nagaland
    'dimapur': 'Nagaland', 'kiphire': 'Nagaland', 'kohima': 'Nagaland', 'longleng': 'Nagaland',
    'mokokchung': 'Nagaland', 'mon': 'Nagaland', 'peren': 'Nagaland', 'phek': 'Nagaland',
    'tuensang': 'Nagaland', 'wokha': 'Nagaland', 'zunheboto': 'Nagaland',
    
    # Odisha
    'angul': 'Odisha', 'balangir': 'Odisha', 'balasore': 'Odisha', 'bargarh': 'Odisha',
    'bhadrak': 'Odisha', 'boudh': 'Odisha', 'cuttack': 'Odisha', 'deogarh': 'Odisha',
    'dhenkanal': 'Odisha', 'gajapati': 'Odisha', 'ganjam': 'Odisha', 'jagatsinghpur': 'Odisha',
    'jajpur': 'Odisha', 'jharsuguda': 'Odisha', 'kalahandi': 'Odisha', 'kandhamal': 'Odisha',
    'kendrapara': 'Odisha', 'kendujhar': 'Odisha', 'khordha': 'Odisha', 'koraput': 'Odisha',
    'malkangiri': 'Odisha', 'mayurbhanj': 'Odisha', 'nabarangpur': 'Odisha', 'nayagarh': 'Odisha',
    'nuapada': 'Odisha', 'puri': 'Odisha', 'rayagada': 'Odisha', 'sambalpur': 'Odisha',
    'subarnapur': 'Odisha', 'sundargarh': 'Odisha',
    
    # Punjab
    'amritsar': 'Punjab', 'barnala': 'Punjab', 'bathinda': 'Punjab', 'faridkot': 'Punjab',
    'fatehgarh sahib': 'Punjab', 'fazilka': 'Punjab', 'ferozepur': 'Punjab', 'gurdaspur': 'Punjab',
    'hoshiarpur': 'Punjab', 'jalandhar': 'Punjab', 'kapurthala': 'Punjab', 'ludhiana': 'Punjab',
    'mansa': 'Punjab', 'moga': 'Punjab', 'mohali': 'Punjab', 'muktsar': 'Punjab',
    'pathankot': 'Punjab', 'patiala': 'Punjab', 'rupnagar': 'Punjab', 'sangrur': 'Punjab',
    'shahid bhagat singh nagar': 'Punjab', 'tarn taran': 'Punjab',
    
    # Rajasthan
    'ajmer': 'Rajasthan', 'alwar': 'Rajasthan', 'banswara': 'Rajasthan', 'baran': 'Rajasthan',
    'barmer': 'Rajasthan', 'bharatpur': 'Rajasthan', 'bhilwara': 'Rajasthan', 'bikaner': 'Rajasthan',
    'bundi': 'Rajasthan', 'chittorgarh': 'Rajasthan', 'churu': 'Rajasthan', 'dausa': 'Rajasthan',
    'dholpur': 'Rajasthan', 'dungarpur': 'Rajasthan', 'hanumangarh': 'Rajasthan', 'jaipur': 'Rajasthan',
    'jaisalmer': 'Rajasthan', 'jalore': 'Rajasthan', 'jhalawar': 'Rajasthan', 'jhunjhunu': 'Rajasthan',
    'jodhpur': 'Rajasthan', 'karauli': 'Rajasthan', 'kota': 'Rajasthan', 'nagaur': 'Rajasthan',
    'pali': 'Rajasthan', 'pratapgarh': 'Rajasthan', 'rajsamand': 'Rajasthan', 'sawai madhopur': 'Rajasthan',
    'sikar': 'Rajasthan', 'sirohi': 'Rajasthan', 'sri ganganagar': 'Rajasthan', 'tonk': 'Rajasthan',
    'udaipur': 'Rajasthan',
    
    # Sikkim
    'east sikkim': 'Sikkim', 'north sikkim': 'Sikkim', 'south sikkim': 'Sikkim', 'west sikkim': 'Sikkim',
    
    # Tamil Nadu
    'ariyalur': 'Tamil Nadu', 'chengalpattu': 'Tamil Nadu', 'chennai': 'Tamil Nadu', 'coimbatore': 'Tamil Nadu',
    'cuddalore': 'Tamil Nadu', 'dharmapuri': 'Tamil Nadu', 'dindigul': 'Tamil Nadu', 'erode': 'Tamil Nadu',
    'kallakurichi': 'Tamil Nadu', 'kanchipuram': 'Tamil Nadu', 'kanyakumari': 'Tamil Nadu', 'karur': 'Tamil Nadu',
    'krishnagiri': 'Tamil Nadu', 'madurai': 'Tamil Nadu', 'mayiladuthurai': 'Tamil Nadu', 'nagapattinam': 'Tamil Nadu',
    'namakkal': 'Tamil Nadu', 'nilgiris': 'Tamil Nadu', 'perambalur': 'Tamil Nadu', 'pudukkottai': 'Tamil Nadu',
    'ramanathapuram': 'Tamil Nadu', 'ranipet': 'Tamil Nadu', 'salem': 'Tamil Nadu', 'sivaganga': 'Tamil Nadu',
    'tenkasi': 'Tamil Nadu', 'thanjavur': 'Tamil Nadu', 'theni': 'Tamil Nadu', 'thoothukudi': 'Tamil Nadu',
    'tiruchirappalli': 'Tamil Nadu', 'tirunelveli': 'Tamil Nadu', 'tirupathur': 'Tamil Nadu', 'tiruppur': 'Tamil Nadu',
    'tiruvallur': 'Tamil Nadu', 'tiruvannamalai': 'Tamil Nadu', 'tiruvarur': 'Tamil Nadu', 'vellore': 'Tamil Nadu',
    'viluppuram': 'Tamil Nadu', 'virudhunagar': 'Tamil Nadu',
    
    # Telangana
    'adilabad': 'Telangana', 'bhadradri kothagudem': 'Telangana', 'hyderabad': 'Telangana', 'jagtial': 'Telangana',
    'jangaon': 'Telangana', 'jayashankar': 'Telangana', 'jogulamba': 'Telangana', 'kamareddy': 'Telangana',
    'karimnagar': 'Telangana', 'khammam': 'Telangana', 'komaram bheem': 'Telangana', 'mahabubabad': 'Telangana',
    'mahbubnagar': 'Telangana', 'mancherial': 'Telangana', 'medak': 'Telangana', 'medchal': 'Telangana',
    'mulugu': 'Telangana', 'nagarkurnool': 'Telangana', 'nalgonda': 'Telangana', 'narayanpet': 'Telangana',
    'nirmal': 'Telangana', 'nizamabad': 'Telangana', 'peddapalli': 'Telangana', 'rajanna sircilla': 'Telangana',
    'rangareddy': 'Telangana', 'sangareddy': 'Telangana', 'siddipet': 'Telangana', 'suryapet': 'Telangana',
    'vikarabad': 'Telangana', 'wanaparthy': 'Telangana', 'warangal rural': 'Telangana', 'warangal urban': 'Telangana',
    'yadadri bhuvanagiri': 'Telangana',
    
    # Tripura
    'dhalai': 'Tripura', 'gomati': 'Tripura', 'khowai': 'Tripura', 'north tripura': 'Tripura',
    'sepahijala': 'Tripura', 'south tripura': 'Tripura', 'unakoti': 'Tripura', 'west tripura': 'Tripura',
    
    # Uttar Pradesh
    'agra': 'Uttar Pradesh', 'aligarh': 'Uttar Pradesh', 'ambedkar nagar': 'Uttar Pradesh', 'amethi': 'Uttar Pradesh',
    'amroha': 'Uttar Pradesh', 'auraiya': 'Uttar Pradesh', 'ayodhya': 'Uttar Pradesh', 'azamgarh': 'Uttar Pradesh',
    'baghpat': 'Uttar Pradesh', 'bahraich': 'Uttar Pradesh', 'ballia': 'Uttar Pradesh', 'balrampur': 'Uttar Pradesh',
    'banda': 'Uttar Pradesh', 'barabanki': 'Uttar Pradesh', 'bareilly': 'Uttar Pradesh', 'basti': 'Uttar Pradesh',
    'bhadohi': 'Uttar Pradesh', 'bijnor': 'Uttar Pradesh', 'budaun': 'Uttar Pradesh', 'bulandshahr': 'Uttar Pradesh',
    'chandauli': 'Uttar Pradesh', 'chitrakoot': 'Uttar Pradesh', 'deoria': 'Uttar Pradesh', 'etah': 'Uttar Pradesh',
    'etawah': 'Uttar Pradesh', 'farrukhabad': 'Uttar Pradesh', 'fatehpur': 'Uttar Pradesh', 'firozabad': 'Uttar Pradesh',
    'gautam buddha nagar': 'Uttar Pradesh', 'ghaziabad': 'Uttar Pradesh', 'ghazipur': 'Uttar Pradesh', 'gonda': 'Uttar Pradesh',
    'gorakhpur': 'Uttar Pradesh', 'hamirpur': 'Uttar Pradesh', 'hapur': 'Uttar Pradesh',
    'hardoi': 'Uttar Pradesh', 'hathras': 'Uttar Pradesh', 'jalaun': 'Uttar Pradesh', 'jaunpur': 'Uttar Pradesh',
    'jhansi': 'Uttar Pradesh', 'kannauj': 'Uttar Pradesh', 'kanpur dehat': 'Uttar Pradesh', 'kanpur nagar': 'Uttar Pradesh',
    'kasganj': 'Uttar Pradesh', 'kaushambi': 'Uttar Pradesh', 'kheri': 'Uttar Pradesh', 'kushinagar': 'Uttar Pradesh',
    'lalitpur': 'Uttar Pradesh', 'lucknow': 'Uttar Pradesh', 'maharajganj': 'Uttar Pradesh', 'mahoba': 'Uttar Pradesh',
    'mainpuri': 'Uttar Pradesh', 'mathura': 'Uttar Pradesh', 'mau': 'Uttar Pradesh', 'meerut': 'Uttar Pradesh',
    'mirzapur': 'Uttar Pradesh', 'moradabad': 'Uttar Pradesh', 'muzaffarnagar': 'Uttar Pradesh', 'pilibhit': 'Uttar Pradesh',
    'pratapgarh': 'Uttar Pradesh', 'prayagraj': 'Uttar Pradesh', 'raebareli': 'Uttar Pradesh', 'rampur': 'Uttar Pradesh',
    'saharanpur': 'Uttar Pradesh', 'sambhal': 'Uttar Pradesh', 'sant kabir nagar': 'Uttar Pradesh', 'shahjahanpur': 'Uttar Pradesh',
    'shamli': 'Uttar Pradesh', 'shravasti': 'Uttar Pradesh', 'siddharthnagar': 'Uttar Pradesh', 'sitapur': 'Uttar Pradesh',
    'sonbhadra': 'Uttar Pradesh', 'sultanpur': 'Uttar Pradesh', 'unnao': 'Uttar Pradesh', 'varanasi': 'Uttar Pradesh',
    
    # Uttarakhand
    'almora': 'Uttarakhand', 'bageshwar': 'Uttarakhand', 'chamoli': 'Uttarakhand', 'champawat': 'Uttarakhand',
    'dehradun': 'Uttarakhand', 'haridwar': 'Uttarakhand', 'nainital': 'Uttarakhand', 'pauri garhwal': 'Uttarakhand',
    'pithoragarh': 'Uttarakhand', 'rudraprayag': 'Uttarakhand', 'tehri garhwal': 'Uttarakhand', 'udham singh nagar': 'Uttarakhand',
    'uttarkashi': 'Uttarakhand',
    
    # West Bengal
    'alipurduar': 'West Bengal', 'bankura': 'West Bengal', 'birbhum': 'West Bengal', 'cooch behar': 'West Bengal',
    'dakshin dinajpur': 'West Bengal', 'darjeeling': 'West Bengal', 'hooghly': 'West Bengal', 'howrah': 'West Bengal',
    'jalpaiguri': 'West Bengal', 'jhargram': 'West Bengal', 'kalimpong': 'West Bengal', 'kolkata': 'West Bengal',
    'malda': 'West Bengal', 'murshidabad': 'West Bengal', 'nadia': 'West Bengal', 'north 24 parganas': 'West Bengal',
    'paschim bardhaman': 'West Bengal', 'paschim medinipur': 'West Bengal', 'purba bardhaman': 'West Bengal',
    'purba medinipur': 'West Bengal', 'purulia': 'West Bengal', 'south 24 parganas': 'West Bengal', 'uttar dinajpur': 'West Bengal',
    
    # Union Territories
    'andaman': 'Andaman and Nicobar Islands', 'nicobar': 'Andaman and Nicobar Islands',
    'chandigarh': 'Chandigarh',
    'dadra and nagar haveli': 'Dadra and Nagar Haveli and Daman and Diu', 'daman': 'Dadra and Nagar Haveli and Daman and Diu', 'diu': 'Dadra and Nagar Haveli and Daman and Diu',
    'lakshadweep': 'Lakshadweep',
    'central delhi': 'Delhi', 'east delhi': 'Delhi', 'new delhi': 'Delhi', 'north delhi': 'Delhi',
    'north east delhi': 'Delhi', 'north west delhi': 'Delhi', 'shahdara': 'Delhi', 'south delhi': 'Delhi',
    'south east delhi': 'Delhi', 'south west delhi': 'Delhi', 'west delhi': 'Delhi',
    'karaikal': 'Puducherry', 'mahe': 'Puducherry', 'puducherry': 'Puducherry', 'yanam': 'Puducherry',
    'jammu': 'Jammu and Kashmir', 'samba': 'Jammu and Kashmir', 'kathua': 'Jammu and Kashmir', 'udhampur': 'Jammu and Kashmir',
    'reasi': 'Jammu and Kashmir', 'rajouri': 'Jammu and Kashmir', 'poonch': 'Jammu and Kashmir', 'doda': 'Jammu and Kashmir',
    'ramban': 'Jammu and Kashmir', 'kishtwar': 'Jammu and Kashmir', 'srinagar': 'Jammu and Kashmir', 'ganderbal': 'Jammu and Kashmir',
    'budgam': 'Jammu and Kashmir', 'anantnag': 'Jammu and Kashmir', 'kulgam': 'Jammu and Kashmir', 'shopian': 'Jammu and Kashmir',
    'pulwama': 'Jammu and Kashmir', 'baramulla': 'Jammu and Kashmir', 'bandipora': 'Jammu and Kashmir', 'kupwara': 'Jammu and Kashmir',
    'kargil': 'Ladakh', 'leh': 'Ladakh',
}

def predict_state_from_district(district_name):
    """
    Predict state from district name using comprehensive mapping
    Returns state name or None if not found
    """
    if not district_name:
        return None
    
    # Normalize district name for matching
    district_normalized = district_name.lower().strip()
    
    # Direct lookup
    if district_normalized in DISTRICT_TO_STATE:
        predicted_state = DISTRICT_TO_STATE[district_normalized]
        print(f"   ðŸŽ¯ State Prediction: '{district_name}' â†’ '{predicted_state}'")
        return predicted_state
    
    # Fuzzy matching - check if any key contains the district name or vice versa
    for district_key, state_value in DISTRICT_TO_STATE.items():
        if district_key in district_normalized or district_normalized in district_key:
            print(f"   ðŸŽ¯ State Prediction (fuzzy): '{district_name}' â†’ '{state_value}' (matched with '{district_key}')")
            return state_value
    
    print(f"   âš ï¸ State Prediction: Could not predict state for district '{district_name}'")
    return None

# ======================================================
# END OF STATE PREDICTION SYSTEM
# ======================================================

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('upload_2.html')

@app.route('/upload_annexure', methods=['POST'])
def upload_annexure():
    """Process Annexure uploads with detailed debug output and state prediction"""
    
    print("\n" + "="*70)
    print("ðŸš€ NEW UPLOAD REQUEST RECEIVED")
    print("="*70)
    
    if 'file' not in request.files:
        print("âŒ ERROR: No file in request")
        return jsonify({'success': False, 'message': 'No file uploaded'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        print("âŒ ERROR: Empty filename")
        return jsonify({'success': False, 'message': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        print("âŒ ERROR: Invalid file type")
        return jsonify({'success': False, 'message': 'Only PDF files are allowed'}), 400
    
    try:
        # Save file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_filename = f"{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        print(f"âœ… File saved: {filepath}")
        
        # Extract text
        print("ðŸ“„ Extracting text from PDF...")
        text = extract_text_from_pdf(filepath)
        
        if not text:
            print("âŒ ERROR: Could not extract text")
            return jsonify({'success': False, 'message': 'Could not extract text from PDF'}), 500
        
        print(f"âœ… Extracted {len(text)} characters")
        print(f"   First 300 chars: {text[:300]}...")
        
        # Detect annexure type
        annexure_type = detect_annexure_type(text)
        print(f"âœ… Detected type: {annexure_type}")
        
        # Parse based on type
        print(f"ðŸ“Š Parsing {annexure_type} fields...")
        if annexure_type == 'Annexure-2':
            data = parse_annexure_2(text)
        else:
            data = parse_annexure_3(text)
        
        print(f"\nâœ… PARSED DATA:")
        for key, value in data.items():
            status = "âœ“" if value else "âš ï¸ NULL"
            print(f"   {status} {key}: {value}")
        
        # STATE PREDICTION - Apply if state is missing
        if not data.get('state_name') and data.get('district_name'):
            print(f"\nðŸ”® STATE PREDICTION SYSTEM ACTIVATED")
            print(f"   District found: {data.get('district_name')}")
            predicted_state = predict_state_from_district(data.get('district_name'))
            if predicted_state:
                data['state_name'] = predicted_state
                print(f"   âœ… State predicted and applied: {predicted_state}")
            else:
                print(f"   âš ï¸ Could not predict state for district: {data.get('district_name')}")
        elif data.get('state_name'):
            print(f"\nâœ… State already extracted from PDF: {data.get('state_name')}")
        
        # Generate document ID
        import time
        import random

       # Generate a unique numeric ID
        doc_id = str(int(time.time())) + str(random.randint(1000, 9999))
        print(f"\n✔ Generated Doc ID: {doc_id}")

        print(f"\nâœ… Generated Doc ID: {doc_id}")
        
        # Insert into database
        print(f"\nðŸ’¾ Attempting database insertion...")
        if annexure_type == 'Annexure-2':
            success = insert_annexure_2(data, doc_id)
        else:
            success = insert_annexure_3(data, doc_id)
        
        if not success:
            print("âŒ DATABASE INSERTION FAILED!")
            print("   Check error messages above")
            return jsonify({'success': False, 'message': 'Database insertion failed'}), 500
        
        print("âœ… SUCCESS! Data inserted into database")
        print("="*70 + "\n")
        
        return jsonify({
            'success': True,
            'doc_id': doc_id,
            'annexure_type': annexure_type,
            'data': data,
            'message': 'Data extracted and stored successfully'
        })
        
    except Exception as e:
        print(f"âŒ EXCEPTION OCCURRED: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


def extract_text_from_pdf(pdf_path):
    """Extract text from PDF file"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
    except Exception as e:
        print(f"âŒ PDF extraction error: {e}")
        return None


def extract_field_value(text, field_patterns, multiline=False):
    """Extract field value using regex patterns"""
    for pattern in field_patterns:
        if multiline:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        else:
            match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            value = re.sub(r'\s+', ' ', value)
            value = re.sub(r'[:.]', '', value).strip()
            return value if value else None
    return None


def detect_annexure_type(text):
    """Detect if document is Annexure 2 or 3"""
    text_lower = text.lower()
    
    annexure_2_keywords = [
        'annexure ii', 'annexure 2',
        'title for forest land under occupation',
        'rule 8(h)',
        'holder(s) of forest rights (including spouse)'
    ]
    
    annexure_3_keywords = [
        'annexure iii', 'annexure 3',
        'title to community forest rights',
        'holder(s) of community forest right',
        'nature of community rights'
    ]
    
    score_2 = sum(1 for kw in annexure_2_keywords if kw in text_lower)
    score_3 = sum(1 for kw in annexure_3_keywords if kw in text_lower)
    
    if score_2 > score_3:
        return 'Annexure-2'
    elif score_3 > score_2:
        return 'Annexure-3'
    else:
        if 'community forest right' in text_lower:
            return 'Annexure-3'
        return 'Annexure-2'


def parse_annexure_2(text):
    """Parse Annexure 2 fields with improved extraction"""
    data = {}
    
    # Field 1: Name(s) of holder(s)
    data['community_name'] = extract_field_value(text, [
        r'1\.\s*Name\(s\)\s+of\s+holder\(s\).*?:\s*([^\n]+)',
        r'Name\(s\)\s+of\s+holder\(s\)\s+of\s+forest\s+rights.*?:\s*([^\n]+)',
    ])
    
    # Field 2: Father/Mother name
    data['father_mother_name'] = extract_field_value(text, [
        r'2\.\s*Name\s+of\s+the\s+father/mother\s*:\s*([^\n]+)',
        r'Name\s+of\s+the\s+father/mother\s*:\s*([^\n]+)',
    ])
    
    # Field 3: Dependents
    data['dependents'] = extract_field_value(text, [
        r'3\.\s*Name\s+of\s+dependents\s*:\s*([^\n]+)',
        r'Name\s+of\s+dependents\s*:\s*([^\n]+)',
    ])
    
    # Field 4: Address
    data['address'] = extract_field_value(text, [
        r'4\.\s*Address\s*:\s*([^\n]+)',
        r'Address\s*:\s*([^\n]+)',
    ])
    
    # Field 5: Village/gram sabha
    data['village_name'] = extract_field_value(text, [
        r'5\.\s*Village/gram\s+sabha\s*:\s*([^\n]+)',
        r'Village/gram\s+sabha\s*:\s*([^\n]+)',
    ])
    
    # Field 6: Gram Panchayat
    data['gp_name'] = extract_field_value(text, [
        r'6\.\s*Gram\s+Panchayat\s*:\s*([^\n]+)',
        r'Gram\s+Panchayat\s*:\s*([^\n]+)',
    ])
    
    # Field 7: Tehsil/Taluka
    data['tehsil_name'] = extract_field_value(text, [
        r'7\.\s*Tehsil/Taluka\s*:\s*([^\n]+)',
        r'Tehsil/Taluka\s*:\s*([^\n]+)',
    ])
    
    # Field 8: District
    data['district_name'] = extract_field_value(text, [
        r'8\.\s*District\s*:\s*([^\n]+)',
        r'District\s*:\s*([^\n]+)',
    ])
    
    # State (extracted from Government of... or other sources)
    data['state_name'] = extract_field_value(text, [
        r'State\s*:\s*([^\n]+)',
        r'Government\s+of\s+([^\n\(]+)',
    ])
    
    # Field 9: Category (Scheduled Tribe or Other Traditional Forest Dweller)
    category_text = extract_field_value(text, [
        r'9\.\s*Whether\s+Scheduled\s+Tribe.*?:\s*([^\n]+)',
        r'Scheduled\s+Tribe\s+or\s+Other.*?:\s*([^\n]+)',
    ])
    
    if category_text:
        cat_lower = category_text.lower()
        if 'scheduled tribe' in cat_lower and 'other' in cat_lower:
            data['category'] = 'Both'
        elif 'scheduled tribe' in cat_lower:
            data['category'] = 'Scheduled Tribe'
        elif 'other' in cat_lower:
            data['category'] = 'Other Traditional Forest Dweller'
        else:
            data['category'] = None
    else:
        data['category'] = None
    
    # Field 10: Area
    area_text = extract_field_value(text, [
        r'10\.\s*(?:Dweller\s+)?10\.?\s*Area\s*:\s*([^\n]+)',
        r'Area\s*:\s*([0-9.]+)',
    ])
    if area_text:
        area_match = re.search(r'([0-9.]+)', area_text)
        if area_match:
            data['area'] = float(area_match.group(1))
        else:
            data['area'] = None
    else:
        data['area'] = None
    
    # Field 11: Description of boundaries
    data['boundary_description'] = extract_field_value(text, [
        r'11\.\s*Description\s+of\s+boundaries.*?:\s*(.+?)(?=We,\s+the\s+undersigned|This\s+title|Name\(s\)|$)',
        r'Description\s+of\s+boundaries.*?:\s*(.+?)(?=We,\s+the\s+undersigned|This\s+title|$)',
    ], multiline=True)
    
    # Resource details (same as boundary for now)
    data['resource_details'] = data['boundary_description']
    
    # Nature of rights
    data['nature_of_rights'] = extract_field_value(text, [
        r'Nature\s+of\s+rights.*?:\s*(.+?)(?=\n\n|Evidence|$)',
    ], multiline=True)
    
    # Evidence
    data['evidence_summary'] = extract_field_value(text, [
        r'Evidence.*?:\s*(.+?)(?=\n\n|We,\s+the\s+undersigned|$)',
    ], multiline=True)
    
    return data


def parse_annexure_3(text):
    """Parse Annexure 3 fields with improved extraction"""
    data = {}
    
    # Field 1: Name(s) of the holder(s) of community forest right
    data['community_name'] = extract_field_value(text, [
        r'1\.\s*Name\(s\)\s+of\s+the\s+holder.*?:\s*([^\n]+)',
        r'Name\(s\)\s+of.*?community\s+forest\s+right.*?:\s*([^\n]+)',
    ])
    
    # Field 2: Village/Gram Sabha
    data['village_name'] = extract_field_value(text, [
        r'2\.\s*Village/Gram\s+Sabha\s*:\s*([^\n]+)',
        r'Village/Gram\s+Sabha\s*:\s*([^\n]+)',
    ])
    
    # Field 3: Gram Panchayat
    data['gp_name'] = extract_field_value(text, [
        r'3\.\s*Gram\s+Panchayat\s*:\s*([^\n]+)',
        r'Gram\s+Panchayat\s*:\s*([^\n]+)',
    ])
    
    # Field 4: Tehsil/Taluka
    data['tehsil_name'] = extract_field_value(text, [
        r'4\.\s*Tehsil/Taluka\s*:\s*([^\n]+)',
        r'Tehsil/Taluka\s*:\s*([^\n]+)',
    ])
    
    # Field 5: District
    data['district_name'] = extract_field_value(text, [
        r'5\.\s*District\s*:\s*([^\n]+)',
        r'District\s*:\s*([^\n]+)',
    ])
    
    # State
    data['state_name'] = extract_field_value(text, [
        r'State\s*:\s*([^\n]+)',
        r'Government\s+of\s+([^\n\(]+)',
    ])
    
    # Field 6: Category
    category_text = extract_field_value(text, [
        r'6\.\s*Scheduled\s+Tribe.*?:\s*([^\n]+)',
        r'Scheduled\s+Tribe/Other.*?:\s*([^\n]+)',
    ])
    
    if category_text:
        cat_lower = category_text.lower()
        if 'scheduled tribe' in cat_lower and 'other' in cat_lower:
            data['category'] = 'Both'
        elif 'scheduled tribe' in cat_lower:
            data['category'] = 'Scheduled Tribe'
        elif 'other' in cat_lower:
            data['category'] = 'Other Traditional Forest Dweller'
        else:
            data['category'] = None
    else:
        data['category'] = None
    
    # Field 7: Nature of community rights
    data['nature_of_rights'] = extract_field_value(text, [
        r'7\.\s*Nature\s+of\s+community\s+rights\s*:\s*([^\n]+)',
        r'Nature\s+of\s+community\s+rights\s*:\s*([^\n]+)',
    ])
    
    # Field 8: Conditions if any
    data['conditions_if_any'] = extract_field_value(text, [
        r'8\.\s*Conditions\s+if\s+any\s*:\s*([^\n]+)',
        r'Conditions\s+if\s+any\s*:\s*([^\n]+)',
    ])
    
    # Field 9: Description of boundaries
    data['boundary_description'] = extract_field_value(text, [
        r'9\.\s*Description\s+of\s+boundaries.*?:\s*(.+?)(?=Name\(s\)|We,\s+the\s+undersigned|$)',
        r'Description\s+of\s+boundaries.*?:\s*(.+?)(?=Name\(s\)|We,\s+the\s+undersigned|$)',
    ], multiline=True)
    
    # Area description (same as boundary)
    data['area_description'] = data['boundary_description']
    
    # Khasra/Compartment No
    data['khasra_or_compartment_no'] = extract_field_value(text, [
        r'khasra/compartment\s+No[:.]\s*([^\n]+)',
        r'compartment\s+No[:.]\s*([^\n]+)',
    ])
    
    # Bordering villages
    data['bordering_villages'] = extract_field_value(text, [
        r'bordering\s+villages.*?:\s*(.+?)(?=\n\n|Name\(s\)|$)',
    ], multiline=True)
    
    # Holders list (after "Name(s) of the holder(s) of community forest right:")
    holders_text = extract_field_value(text, [
        r'Name\(s\)\s+of\s+the\s+holder.*?:\s*(.+?)(?=We,\s+the\s+undersigned|$)',
    ], multiline=True)
    
    if holders_text:
        # Extract numbered list items (1., 2., 3., etc.)
        holders_list = re.findall(r'\d+\.\s*([^\n]+)', holders_text)
        data['holders_list'] = ', '.join(holders_list) if holders_list else holders_text
    else:
        data['holders_list'] = None
    
    # Evidence
    data['evidence_summary'] = extract_field_value(text, [
        r'Evidence.*?:\s*(.+?)(?=\n\n|Name\(s\)|We,\s+the\s+undersigned|$)',
    ], multiline=True)
    
    return data


def insert_annexure_2(data, doc_id):
    """Insert Annexure 2 data into database with all fields"""
    try:
        print("   â†’ Connecting to database...")
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        query = """
        INSERT INTO annexure_2 (
            doc_id, community_name, father_mother_name, dependents, address,
            category, village_name, gp_name, tehsil_name, district_name, state_name,
            nature_of_rights, area, resource_details, boundary_description, evidence_summary
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        values = (
            doc_id,
            data.get('community_name'),
            data.get('father_mother_name'),
            data.get('dependents'),
            data.get('address'),
            data.get('category'),
            data.get('village_name'),
            data.get('gp_name'),
            data.get('tehsil_name'),
            data.get('district_name'),
            data.get('state_name'),
            data.get('nature_of_rights'),
            data.get('area'),
            data.get('resource_details'),
            data.get('boundary_description'),
            data.get('evidence_summary')
        )
        
        print("   â†’ Executing INSERT query...")
        print(f"   â†’ Values: {[f'{k}={v}' for k, v in zip(['doc_id', 'community_name', 'father_mother_name', 'dependents', 'address', 'category', 'village_name', 'gp_name', 'tehsil_name', 'district_name', 'state_name', 'nature_of_rights', 'area', 'resource_details', 'boundary_description', 'evidence_summary'], values)]}")
        
        cursor.execute(query, values)
        
        print("   â†’ Committing transaction...")
        conn.commit()
        
        print("   â†’ Verifying insertion...")
        cursor.execute("SELECT * FROM annexure_2 WHERE doc_id = %s", (doc_id,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            print(f"   âœ… VERIFIED: Record exists in database!")
            print(f"      Row ID: {result[0]}")
            return True
        else:
            print(f"   âŒ ERROR: Record NOT found after insertion!")
            return False
            
    except Exception as e:
        print(f"   âŒ DATABASE ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def insert_annexure_3(data, doc_id):
    """Insert Annexure 3 data into database with all fields"""
    try:
        print("   â†’ Connecting to database...")
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        query = """
        INSERT INTO annexure_3 (
            doc_id, community_name, category, village_name, gp_name, 
            tehsil_name, district_name, state_name,
            nature_of_rights, conditions_if_any, area_description, 
            boundary_description, khasra_or_compartment_no, 
            bordering_villages, holders_list, evidence_summary
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        values = (
            doc_id,
            data.get('community_name'),
            data.get('category'),
            data.get('village_name'),
            data.get('gp_name'),
            data.get('tehsil_name'),
            data.get('district_name'),
            data.get('state_name'),
            data.get('nature_of_rights'),
            data.get('conditions_if_any'),
            data.get('area_description'),
            data.get('boundary_description'),
            data.get('khasra_or_compartment_no'),
            data.get('bordering_villages'),
            data.get('holders_list'),
            data.get('evidence_summary')
        )
        
        print("   â†’ Executing INSERT query...")
        print(f"   â†’ Values: {[f'{k}={v}' for k, v in zip(['doc_id', 'community_name', 'category', 'village_name', 'gp_name', 'tehsil_name', 'district_name', 'state_name', 'nature_of_rights', 'conditions_if_any', 'area_description', 'boundary_description', 'khasra_or_compartment_no', 'bordering_villages', 'holders_list', 'evidence_summary'], values)]}")
        
        cursor.execute(query, values)
        
        print("   â†’ Committing transaction...")
        conn.commit()
        
        print("   â†’ Verifying insertion...")
        cursor.execute("SELECT * FROM annexure_3 WHERE doc_id = %s", (doc_id,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            print(f"   âœ… VERIFIED: Record exists in database!")
            print(f"      Row ID: {result[0]}")
            return True
        else:
            print(f"   âŒ ERROR: Record NOT found after insertion!")
            return False
            
    except Exception as e:
        print(f"   âŒ DATABASE ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    print("=" * 70)
    print("Annexure Processing System - UPDATED VERSION WITH STATE PREDICTION")
    print("=" * 70)
    print("Server starting on http://127.0.0.1:5000")
    print("\nFeatures in this version:")
    print("  âœ“ Fixed Annexure-2: Added missing village_name field")
    print("  âœ“ Fixed Annexure-2: Added father_mother_name, dependents, address")
    print("  âœ“ Fixed Annexure-3: Added nature_of_rights field")
    print("  âœ“ Fixed Annexure-3: Added conditions_if_any, holders_list")
    print("  âœ“ Improved parsing for all fields")
    print("  âœ“ Better regex patterns for field extraction")
    print("  âœ“ ðŸŽ¯ STATE PREDICTION SYSTEM - Predicts state from district name")
    print("  âœ“ Comprehensive district-to-state mapping for all Indian states")
    print("  âœ“ Fuzzy matching for district name variations")
    print("\nWatch this terminal for detailed debug output!")
    print("=" * 70 + "\n")
    app.run(debug=True, port=5000)