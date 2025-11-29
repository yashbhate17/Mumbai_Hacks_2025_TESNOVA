import folium
import mysql.connector
import pandas as pd
import math
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
import time
import google.generativeai as genai
import json
import config

# Configure Gemini API
genai.configure(api_key=config.api_key)

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Yash@SQl',
    'database': 'fra'
}

# Load schemes mapping
SCHEMES_MAPPING = {
    "farming": [
        "PM Kisan Samman Nidhi",
        "PM Kisan Maandhan Yojana",
        "PM Annadata Aay Sanrakshan Abhiyan",
        "PM Kisan Urja Suraksha Evam Utthan Mahabhiyan"
    ],
    "Fisheries": [
        "PM Matsya Sampada Yojana",
        "Blue Revolution Scheme"
    ],
    "Mining": [
        "Skill Development for Mining Sector",
        "Mine Workers Welfare Scheme"
    ],
    "Handicrafts": [
        "PM Vishwakarma Yojana",
        "Pradhan Mantri Mudra Yojana",
        "KVIC Schemes"
    ],
    "Healthcare": [
        "Ayushman Bharat Yojana",
        "Rashtriya Swasthya Bima Yojana",
        "National Health Mission"
    ],
    "Education": [
        "Samagra Shiksha",
        "Sarva Shiksha Abhiyan",
        "Rashtriya Madhyamik Shiksha Abhiyan"
    ],
    "Women Empowerment": [
        "Pradhan Mantri Matritva Vandana Yojana",
        "Rajiv Gandhi Scheme for Empowerment of Adolescent Girls",
        "Beti Bachao Beti Padhao"
    ],
    "Social Security": [
        "PM Shram Yogi Mandhan",
        "National Social Assistance Programme",
        "Madhu Babu Pension Yojana"
    ],
    "Housing": [
        "Pradhan Mantri Awas Yojana",
        "Svamitva Yojana"
    ],
    "Food Security": [
        "Pradhan Mantri Garib Kalyan Anna Yojana",
        "Antyodaya Anna Yojana"
    ],
    "Infrastructure": [
        "Pradhan Mantri Gram Sadak Yojana",
        "Atal Mission for Rejuvenation and Urban Transformation"
    ]
}

# Occupation to scheme category mapping
OCCUPATION_TO_SCHEME = {
    "farmer": ["farming", "Food Security", "Social Security"],
    "agriculture": ["farming", "Food Security", "Social Security"],
    "fisherman": ["Fisheries", "Food Security", "Social Security"],
    "fishing": ["Fisheries", "Food Security", "Social Security"],
    "miner": ["Mining", "Social Security", "Healthcare"],
    "mining": ["Mining", "Social Security", "Healthcare"],
    "weaver": ["Handicrafts", "Social Security", "Women Empowerment"],
    "artisan": ["Handicrafts", "Social Security"],
    "craftsman": ["Handicrafts", "Social Security"],
    "handicraft": ["Handicrafts", "Social Security"],
    "labourer": ["Social Security", "Healthcare", "Housing"],
    "labor": ["Social Security", "Healthcare", "Housing"],
    "worker": ["Social Security", "Healthcare", "Housing"],
    "trader": ["Social Security", "Infrastructure"],
    "business": ["Social Security", "Infrastructure"],
    "hunter": ["Food Security", "Social Security", "Healthcare"],
    "gatherer": ["Food Security", "Social Security"],
    "tribal": ["Social Security", "Healthcare", "Education", "Housing"]
}

def connect_to_database():
    """Connect to MySQL database"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        print(f"✅ Connected to MySQL database: {DB_CONFIG['database']}")
        return conn
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return None

def update_database_schema(conn):
    """Add occupation and schemes columns if they don't exist"""
    try:
        cursor = conn.cursor()
        
        # Check and add occupation column
        cursor.execute("""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = %s 
            AND TABLE_NAME = 'fra_claim_master' 
            AND COLUMN_NAME = 'predicted_occupation'
        """, (DB_CONFIG['database'],))
        
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                ALTER TABLE fra_claim_master 
                ADD COLUMN predicted_occupation VARCHAR(100)
            """)
            print("✅ Added 'predicted_occupation' column")
        
        # Check and add schemes column
        cursor.execute("""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = %s 
            AND TABLE_NAME = 'fra_claim_master' 
            AND COLUMN_NAME = 'recommended_schemes'
        """, (DB_CONFIG['database'],))
        
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                ALTER TABLE fra_claim_master 
                ADD COLUMN recommended_schemes TEXT
            """)
            print("✅ Added 'recommended_schemes' column")
        
        conn.commit()
        cursor.close()
        
    except Exception as e:
        print(f"⚠️ Schema update warning: {e}")

def predict_occupation(community_name, evidence_summary, boundary_description=""):
    """
    Predict occupation using Gemini API with fallback logic
    """
    try:
        model = genai.GenerativeModel("gemini-1.5-flash")

        prompt = f"""
        You are an expert in Indian tribal livelihoods and forest dwellers.

        Based on the following information, predict the most likely primary occupation 
        of the community. Respond with ONLY ONE of these options:
        Farmer, Agricultural Labourer, Forest Gatherer, Fisherman, Hunter, Trader, 
        Artisan, Weaver, Miner, or Herder

        Community: {community_name}
        Evidence: {evidence_summary}
        Boundary: {boundary_description}

        Response (single word only):
        """

        response = model.generate_content([prompt])
        print(f"🔍 Gemini Raw Response for {community_name}: {response.text}")

        occupation = response.text.strip()
        
        # Clean up the response
        if not occupation or len(occupation) > 50:
            occupation = "Unknown"
        elif ":" in occupation:
            occupation = occupation.split(":")[-1].strip()
        
        # Remove any extra punctuation or formatting
        occupation = occupation.strip('.*-•').strip()

        # 🔍 Keyword-based fallback if Gemini fails
        if occupation == "Unknown" or not occupation:
            occupation = fallback_occupation_prediction(community_name, evidence_summary)

        print(f"✅ Final predicted occupation for {community_name}: {occupation}")
        return occupation

    except Exception as e:
        print(f"⚠️ Error with Gemini API: {e}")
        # Use fallback
        return fallback_occupation_prediction(community_name, evidence_summary)

def fallback_occupation_prediction(community_name, evidence_summary):
    """
    Fallback occupation prediction based on keywords
    """
    text = f"{community_name} {evidence_summary}".lower()
    
    # Keyword matching
    if any(word in text for word in ['farm', 'cultivat', 'crop', 'agriculture', 'field']):
        return "Farmer"
    elif any(word in text for word in ['forest', 'gather', 'collect', 'ntfp', 'bamboo', 'tendu']):
        return "Forest Gatherer"
    elif any(word in text for word in ['fish', 'river', 'water', 'net']):
        return "Fisherman"
    elif any(word in text for word in ['hunt', 'animal', 'wildlife']):
        return "Hunter"
    elif any(word in text for word in ['labor', 'labour', 'work', 'daily wage']):
        return "Agricultural Labourer"
    elif any(word in text for word in ['weav', 'cloth', 'textile', 'handloom']):
        return "Weaver"
    elif any(word in text for word in ['craft', 'artisan', 'handicraft']):
        return "Artisan"
    elif any(word in text for word in ['cattle', 'livestock', 'herd', 'pastoral']):
        return "Herder"
    elif any(word in text for word in ['mine', 'mineral', 'stone']):
        return "Miner"
    elif any(word in text for word in ['trade', 'business', 'shop']):
        return "Trader"
    
    # Community name based prediction
    name_lower = community_name.lower()
    if 'gond' in name_lower:
        return "Farmer"
    elif 'baiga' in name_lower:
        return "Forest Gatherer"
    elif 'kolam' in name_lower:
        return "Forest Gatherer"
    elif 'korku' in name_lower:
        return "Agricultural Labourer"
    elif 'bhil' in name_lower:
        return "Farmer"
    elif 'warli' in name_lower:
        return "Farmer"
    
    return "Agricultural Labourer"  # Default fallback

def get_recommended_schemes(occupation):
    """Get recommended schemes based on occupation"""
    schemes_list = []
    occupation_lower = occupation.lower()
    
    # Get relevant scheme categories
    categories = OCCUPATION_TO_SCHEME.get(occupation_lower, ["Social Security"])
    
    # Collect all schemes from relevant categories
    for category in categories:
        if category in SCHEMES_MAPPING:
            schemes_list.extend(SCHEMES_MAPPING[category])
    
    # If no specific schemes found, add default social security schemes
    if not schemes_list:
        schemes_list = SCHEMES_MAPPING.get("Social Security", [])
    
    # Remove duplicates
    unique_schemes = list(set(schemes_list))
    return unique_schemes

def process_occupation_prediction(conn, batch_size=10):
    """Process claims and predict occupation if not already done"""
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Fetch claims that don't have predicted occupation yet or have "Unknown"
        cursor.execute("""
            SELECT claim_id, doc_id, community_name, evidence_summary 
            FROM fra_claim_master
            WHERE predicted_occupation IS NULL 
               OR predicted_occupation = '' 
               OR predicted_occupation = 'Unknown'
        """)
        
        rows = cursor.fetchall()
        total_claims = len(rows)
        
        if total_claims == 0:
            print("✅ All claims already have occupation predictions!")
            cursor.close()
            return
        
        print(f"\n🔄 Processing {total_claims} claims for occupation prediction...")
        
        processed = 0
        update_cursor = conn.cursor()
        
        for row in rows:
            try:
                # Predict occupation
                occupation = predict_occupation(
                    row['community_name'], 
                    row['evidence_summary']
                )
                
                # Get recommended schemes
                schemes = get_recommended_schemes(occupation)
                schemes_json = json.dumps(schemes)
                
                # Update database
                update_cursor.execute("""
                    UPDATE fra_claim_master 
                    SET predicted_occupation = %s,
                        recommended_schemes = %s
                    WHERE claim_id = %s
                """, (occupation, schemes_json, row['claim_id']))
                
                processed += 1
                print(f"✅ [{processed}/{total_claims}] {row['doc_id']} -> {occupation}")
                
                # Commit in batches
                if processed % batch_size == 0:
                    conn.commit()
                    print(f"💾 Saved batch of {batch_size} records")
                
                # Rate limiting to avoid API quota issues
                time.sleep(2)  # Increased to 2 seconds
                
            except Exception as e:
                print(f"❌ Error processing {row['doc_id']}: {e}")
                continue
        
        # Final commit
        conn.commit()
        update_cursor.close()
        cursor.close()
        
        print(f"\n✅ Successfully processed {processed}/{total_claims} claims")
        
    except Exception as e:
        print(f"❌ Error in occupation prediction: {e}")
        import traceback
        traceback.print_exc()

def geocode_location(gp_name, tehsil_name, district_name, state_name, geolocator, retry=3):
    """
    Geocode a location based on village/GP, tehsil, district, and state
    """
    # Try multiple address formats for better accuracy
    address_formats = [
        f"{gp_name}, {tehsil_name}, {district_name}, {state_name}, India",
        f"{gp_name}, {district_name}, {state_name}, India",
        f"{tehsil_name}, {district_name}, {state_name}, India",
        f"{district_name}, {state_name}, India"
    ]
    
    for attempt in range(retry):
        for address in address_formats:
            try:
                location = geolocator.geocode(address, timeout=10)
                if location:
                    print(f"✅ Geocoded: {address} -> ({location.latitude}, {location.longitude})")
                    return location.latitude, location.longitude
                time.sleep(1)  # Rate limiting
            except (GeocoderTimedOut, GeocoderServiceError) as e:
                print(f"⚠️ Geocoding timeout/error for {address}, attempt {attempt + 1}/{retry}")
                time.sleep(2)
                continue
            except Exception as e:
                print(f"❌ Unexpected error geocoding {address}: {e}")
                continue
    
    print(f"❌ Failed to geocode: {gp_name}, {tehsil_name}, {district_name}, {state_name}")
    return None, None

def fetch_claims_data(conn):
    """Fetch all claims from database"""
    try:
        query = """
        SELECT 
            claim_id,
            doc_id,
            claim_type_name,
            community_name,
            state_name,
            district_name,
            tehsil_name,
            gp_name,
            area,
            khasra_or_compartment_no,
            status,
            evidence_summary,
            predicted_occupation,
            recommended_schemes
        FROM fra_claim_master
        """
        
        df = pd.read_sql(query, conn)
        print(f"✅ Fetched {len(df)} claims from database")
        
        # Add empty lat_col and lon_col columns (will be filled by geocoding)
        df['lat_col'] = None
        df['lon_col'] = None
        
        # Add claimer_name column using community_name as default
        df['claimer_name'] = df['community_name']
        
        return df
    except Exception as e:
        print(f"❌ Error fetching data: {e}")
        import traceback
        traceback.print_exc()
        return None

def geocode_claims(df):
    """
    Add latitude and longitude to claims that don't have coordinates
    """
    # Initialize geocoder
    geolocator = Nominatim(user_agent="fra_claims_mapper_v1.0")
    
    # Count claims needing geocoding
    needs_geocoding = df[(df['lat_col'].isna()) | (df['lon_col'].isna())]
    print(f"\n🔍 Found {len(needs_geocoding)} claims needing geocoding...")
    
    # Geocode missing coordinates
    for idx, row in needs_geocoding.iterrows():
        if pd.isna(row['lat_col']) or pd.isna(row['lon_col']):
            lat, lon = geocode_location(
                row['gp_name'],
                row['tehsil_name'],
                row['district_name'],
                row['state_name'],
                geolocator
            )
            
            if lat and lon:
                df.at[idx, 'lat_col'] = lat
                df.at[idx, 'lon_col'] = lon
            
            # Rate limiting to avoid overloading the geocoding service
            time.sleep(1)
    
    # Filter out claims that still don't have valid coordinates
    valid_coords = df[(df['lat_col'].notna()) & (df['lon_col'].notna())]
    print(f"✅ Successfully geocoded. Total claims with valid coordinates: {len(valid_coords)}")
    
    return valid_coords

def create_octagon_coordinates(center_lat, center_lon, radius_km=2):
    """
    Create octagon coordinates around a center point
    """
    coordinates = []
    lat_degree = radius_km / 111.0
    lon_degree = radius_km / (111.0 * math.cos(math.radians(center_lat)))

    for i in range(8):
        angle = math.radians(i * 45)
        lat = center_lat + (lat_degree * math.sin(angle))
        lon = center_lon + (lon_degree * math.cos(angle))
        coordinates.append([lat, lon])

    coordinates.append(coordinates[0])  # close polygon
    return coordinates

def create_india_satellite_map_with_claims(df, radius_km=2):
    """
    Create a satellite map of India with tehsil-level village octagons from database
    """
    # Base map centered on India with satellite view
    india_map = folium.Map(
        location=[22.0, 79.0], 
        zoom_start=5, 
        tiles=None,
        control_scale=True
    )

    # Add satellite layer (Esri World Imagery - TRUE SATELLITE)
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Tiles © Esri, Maxar, Earthstar Geographics',
        name='Satellite View',
        overlay=False,
        control=True
    ).add_to(india_map)

    # Add alternative layers
    folium.TileLayer('OpenStreetMap', name='Street Map').add_to(india_map)
    folium.TileLayer('CartoDB positron', name='Light Map').add_to(india_map)

    # Color mapping for claim status
    status_colors = {
        'approved': '#00FF00',  # Green
        'rejected': '#FF0000'   # Red
    }
    
    all_bounds = []
    approved_count = 0
    rejected_count = 0

    # Plot each claim as an octagon
    for idx, row in df.iterrows():
        lat = float(row['lat_col'])
        lon = float(row['lon_col'])
        
        # Generate octagon coordinates
        octagon_coords = create_octagon_coordinates(lat, lon, radius_km)
        all_bounds.extend(octagon_coords)
        
        # Get status and color
        status = row['status']
        color = status_colors.get(status, '#FFA500')
        
        if status == 'approved':
            approved_count += 1
        else:
            rejected_count += 1
        
        # Parse recommended schemes
        schemes_text = "N/A"
        if pd.notna(row['recommended_schemes']):
            try:
                schemes = json.loads(row['recommended_schemes'])
                schemes_text = "<br>• " + "<br>• ".join(schemes[:5])  # Show top 5 schemes
            except:
                schemes_text = str(row['recommended_schemes'])
        
        # Handle occupation display - ensure it's not "Unknown"
        occupation_display = "Not Predicted"
        if pd.notna(row['predicted_occupation']) and row['predicted_occupation'] != 'Unknown':
            occupation_display = row['predicted_occupation'].capitalize()
        
        # Create hover tooltip
        tooltip_text = (
            f"{row['claimer_name']} | {row['community_name']} | "
            f"Occupation: {occupation_display} | "
            f"Khasra: {row['khasra_or_compartment_no']} | "
            f"{row['gp_name']}, {row['tehsil_name']}, {row['district_name']}, {row['state_name']}"
        )
        
        # Create detailed popup
        popup_html = f"""
        <div style="font-family: Arial; width: 350px;">
            <h4 style="color: #2c3e50; margin-bottom: 10px;">
                {row['claim_type_name']} - {row['claim_id']}
            </h4>
            <table style="width: 100%; font-size: 12px;">
                <tr><td><b>Claimer:</b></td><td>{row['claimer_name']}</td></tr>
                <tr><td><b>Community:</b></td><td>{row['community_name']}</td></tr>
                <tr><td><b>Occupation:</b></td><td style="color: #2980b9; font-weight: bold;">{occupation_display}</td></tr>
                <tr><td><b>Khasra/Comp:</b></td><td>{row['khasra_or_compartment_no']}</td></tr>
                <tr><td><b>GP:</b></td><td>{row['gp_name']}</td></tr>
                <tr><td><b>Tehsil:</b></td><td>{row['tehsil_name']}</td></tr>
                <tr><td><b>District:</b></td><td>{row['district_name']}</td></tr>
                <tr><td><b>State:</b></td><td>{row['state_name']}</td></tr>
                <tr><td><b>Area:</b></td><td>{row['area']} ha</td></tr>
                <tr><td><b>Evidence:</b></td><td>{row['evidence_summary']}</td></tr>
                <tr><td><b>Status:</b></td><td style="color: {color}; font-weight: bold;">{status.upper()}</td></tr>
            </table>
            <hr style="margin: 10px 0;">
            <div style="font-size: 11px;">
                <b>📋 Recommended Schemes:</b>
                {schemes_text}
            </div>
        </div>
        """
        
        # Draw octagon polygon
        folium.Polygon(
            locations=octagon_coords,
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.4,
            weight=2,
            popup=folium.Popup(popup_html, max_width=370),
            tooltip=folium.Tooltip(tooltip_text, sticky=False)
        ).add_to(india_map)

        # Village center marker
        folium.CircleMarker(
            location=[lat, lon],
            radius=6,
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.9,
            weight=2,
            popup=folium.Popup(popup_html, max_width=370),
            tooltip=folium.Tooltip(tooltip_text, sticky=False)
        ).add_to(india_map)

    # Auto-zoom to fit all octagons
    if all_bounds:
        lats = [pt[0] for pt in all_bounds]
        lons = [pt[1] for pt in all_bounds]
        india_map.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])

    # Layer control
    folium.LayerControl().add_to(india_map)
    
    # Add title box
    title_html = '''
    <div style="position: fixed; 
                top: 10px; left: 60px; width: 350px;
                background-color: rgba(255, 255, 255, 0.95); z-index:9999; font-size:14px;
                border:2px solid #FF5733; border-radius: 5px; padding: 12px;
                box-shadow: 3px 3px 8px rgba(0,0,0,0.4);">
        <h3 style="margin: 0; color: #FF5733;">🗺️ India FRA Claims - Satellite View</h3>
        <p style="margin: 5px 0; font-size: 12px; color: #555;">
            Tehsil-level village boundaries with Forest Rights Act claims
        </p>
    </div>
    '''
    india_map.get_root().html.add_child(folium.Element(title_html))

    # Add back button
    back_button_html = '''
    <div style="position: fixed; 
                top: 10px; right: 10px; z-index:9999;">
        <a href="/" style="display: inline-block; padding: 10px 20px; background-color: #3b82f6; color: white; text-decoration: none; border-radius: 5px; font-family: sans-serif; font-weight: bold; box-shadow: 2px 2px 5px rgba(0,0,0,0.3);">Back to Home</a>
    </div>
    '''
    india_map.get_root().html.add_child(folium.Element(back_button_html))

    # Save map
    output_file = 'india_fra_satellite_map.html'
    india_map.save(output_file)
    print(f"✅ Satellite map saved: {output_file}")
    print(f"📊 Statistics:")
    print(f"   - Total Claims: {len(df)}")
    print(f"   - Approved: {approved_count}")
    print(f"   - Rejected: {rejected_count}")
    
    return india_map

def main():
    print("🚀 Starting FRA Claims Map Generator with Occupation Prediction")
    print("=" * 70)
    
    # Connect to database
    conn = connect_to_database()
    if not conn:
        return
    
    try:
        # Update database schema (add occupation columns if needed)
        update_database_schema(conn)
        
        # Process occupation predictions for claims that need it
        process_occupation_prediction(conn)
        
        # Fetch claims data
        df = fetch_claims_data(conn)
        
        if df is not None and not df.empty:
            # Geocode claims that don't have coordinates
            df_with_coords = geocode_claims(df)
            
            if not df_with_coords.empty:
                # Create satellite map with octagons
                create_india_satellite_map_with_claims(df_with_coords, radius_km=5)
            else:
                print("⚠️ No claims could be geocoded")
        else:
            print("⚠️ No data available to create map")
            
    except Exception as e:
        print(f"❌ Error in main execution: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Close database connection
        if conn:
            conn.close()
            print("\n✅ Database connection closed")
            print("=" * 70)

if __name__ == "__main__":
    main()