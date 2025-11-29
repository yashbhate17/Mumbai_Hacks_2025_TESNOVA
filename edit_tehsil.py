from flask import Flask, render_template, request, jsonify, redirect
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)

# ------------------ Database Configuration ------------------
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',              # change as needed
    'password': 'Yash@SQl', # change as needed
    'database': 'fra'            # your database name
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"Error connecting to database: {e}")
        return None

# ------------------ Routes ------------------

# Root route redirects to /tehsil
@app.route('/')
def home():
    return redirect('/tehsil')

@app.route('/tehsil')
def tehsil_dashboard():
    """Render the Tehsil Edit Section page"""
    return render_template('edit_tehsil.html')  # HTML template for Tehsil Edit Section

@app.route('/tehsil/approved-docs')
def tehsil_approved_docs():
    return render_template('edit_tehsil.html')


@app.route('/api/tehsil_claims', methods=['GET'])
def get_tehsil_claims():
    """Fetch all claims that Tehsil can act on (GP-approved only)"""
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT doc_id, claimer_name, form_type, claim_type_name,
               state_id, district_id, tehsil_id, gram_panchayat_id,
               state_name, district_name, tehsil_name, gp_name,
               tehsil_status, rejection_reason
        FROM edit_tehsil
        ORDER BY doc_id DESC
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(rows)

@app.route('/api/tehsil_action', methods=['POST'])
def update_tehsil_action():
    """Update Tehsil status and rejection reason for a claim"""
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
    query = """
        UPDATE edit_tehsil
        SET tehsil_status=%s,
            rejection_reason=%s
        WHERE doc_id=%s
    """
    cursor.execute(query, (action, rejection_reason, doc_id))
    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({"message": "Tehsil action updated successfully"}), 200

# ------------------ Run Server ------------------
if __name__ == '__main__':
    app.run(debug=True)


