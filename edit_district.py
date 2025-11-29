from flask import Flask, render_template, request, jsonify, redirect
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)

# ------------------ Database Configuration ------------------
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',               # change as needed
    'password': 'Yash@SQl', # change as needed
    'database': 'fra'             # your database name
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"Error connecting to database: {e}")
        return None


# ------------------ DISTRICT ROUTES ------------------

@app.route('/')
def home():
    """Redirect root to /district"""
    return redirect('/district')


@app.route('/district')
def district_dashboard():
    """Render the District dashboard page"""
    return render_template('edit_district.html')


@app.route('/api/district_claims', methods=['GET'])
def get_district_claims():
    """
    Fetch only Tehsil-approved claims for District level.
    Source table: edit_tehsil
    """
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT doc_id, claimer_name, form_type, claim_type_name,
               state_id, district_id, tehsil_id, gram_panchayat_id,
               state_name, district_name, tehsil_name, gp_name,
               tehsil_status
        FROM edit_tehsil
        WHERE tehsil_status = 'approved'
        ORDER BY doc_id DESC
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(rows)


@app.route('/api/district_action', methods=['POST'])
def update_district_action():
    """
    When district officer approves/rejects a claim:
    → Inserts or updates data in edit_district table independently.
    """
    data = request.get_json()
    doc_id = data.get('doc_id')
    action = data.get('action')  # 'approved' or 'rejected'
    rejection_reason = data.get('rejection_reason', '')

    if not doc_id or action not in ['approved', 'rejected']:
        return jsonify({"error": "Invalid data"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor()

    # Check if the record already exists in edit_district
    cursor.execute("SELECT COUNT(*) FROM edit_district WHERE doc_id = %s", (doc_id,))
    exists = cursor.fetchone()[0] > 0

    if exists:
        # Update the record
        query = """
            UPDATE edit_district
            SET district_status=%s,
                rejection_reason=%s
            WHERE doc_id=%s
        """
        cursor.execute(query, (action, rejection_reason, doc_id))
    else:
        # Insert a new record from approved Tehsil data
        query = """
            INSERT INTO edit_district (
                doc_id, claimer_name, form_type, claim_type_name,
                state_id, district_id, tehsil_id, gram_panchayat_id,
                state_name, district_name, tehsil_name, gp_name,
                district_status, rejection_reason
            )
            SELECT 
                doc_id, claimer_name, form_type, claim_type_name,
                state_id, district_id, tehsil_id, gram_panchayat_id,
                state_name, district_name, tehsil_name, gp_name,
                %s, %s
            FROM edit_tehsil
            WHERE doc_id = %s AND tehsil_status = 'approved'
        """
        cursor.execute(query, (action, rejection_reason, doc_id))

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({"message": "District action recorded successfully"}), 200


# ------------------ Run Server ------------------
if __name__ == '__main__':
    app.run(debug=True)




