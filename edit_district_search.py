from flask import Flask, request, jsonify, render_template
import mysql.connector

app = Flask(__name__)

# MySQL connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Yash@SQl",
    database="fra"
)

@app.route('/')
def index():
    return render_template('edit_district_search.html')

@app.route('/search_edit_district')
def search_edit_district():
    district = request.args.get('district', '').strip()
    doc_id = request.args.get('doc_id', '').strip()

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT doc_id, claimer_name, form_type, district_status, state_name, district_name, tehsil_name, gp_name, updated_at
        FROM edit_district
        WHERE 1=1
    """
    params = []

    if district:
        query += " AND district_name LIKE %s"
        params.append(f"%{district}%")
    if doc_id:
        query += " AND doc_id = %s"
        params.append(doc_id)

    query += " ORDER BY updated_at DESC"

    cursor.execute(query, tuple(params))
    results = cursor.fetchall()
    cursor.close()
    return jsonify(results)

if __name__ == "__main__":
    app.run(debug=True)
