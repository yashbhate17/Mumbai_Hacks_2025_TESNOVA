from flask import Flask, render_template, request, jsonify, redirect
import os
import uuid
from werkzeug.utils import secure_filename
import mysql.connector
from config import DB_CONFIG

# Reuse existing logic from project modules (no HTML/CSS changes)
import upload as upload_mod
import annexure_app as annexure_mod
import upload_3 as annexure5_mod
import edit_district as edit_district_mod
import edit_tehsil as edit_tehsil_mod
import edit_district_search as district_search_mod
import edit_tehsil_search as tehsil_search_mod
import map as map_mod


def create_app() -> Flask:
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config['SECRET_KEY'] = 'fra-unified-secret'

    # Uploads root
    uploads_root = os.path.join(os.getcwd(), 'uploads')
    os.makedirs(uploads_root, exist_ok=True)
    app.config['UPLOAD_FOLDER'] = uploads_root

    # --- DB config (unified) ---
    # --- DB config (unified) ---
    # DB_CONFIG imported from config.py


    # ------------- CORE PAGES -------------

    @app.route('/')
    def home():
        return render_template('Frontend.html')

    # Alias to support templates using url_for('index')
    @app.route('/index')
    def index():
        return render_template('Frontend.html')

    # Direct routes to existing upload pages (unchanged templates)
    @app.route('/forms/abc')
    def page_forms_abc():
        return render_template('upload.html')

    @app.route('/forms/annexure-2-3')
    def page_annexure_2_3():
        return render_template('upload_2.html')

    @app.route('/forms/annexure-5')
    def page_annexure_5():
        return render_template('upload_3.html')

    # District review pages (unchanged templates)
    @app.route('/district')
    def district_dashboard():
        return render_template('edit_district.html')

    @app.route('/tehsil')
    def tehsil_dashboard():
        return render_template('edit_tehsil.html')

    @app.route('/tehsil/search')
    def tehsil_search():
        return render_template('edit_tehsil_search.html')

    @app.route('/district/search')
    def district_search():
        return render_template('edit_district_search.html')

    @app.route('/map')
    def map_page():
        # Serve last generated map if present
        return render_template('india_fra_satellite_map.html')

    @app.route('/generate_map', methods=['POST'])
    def generate_map():
        try:
            map_mod.main()
            return jsonify({"success": True, "message": "Map generated"})
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500

    # ------------- FORM A/B/C UPLOAD -------------

    @app.route('/upload', methods=['POST'])
    def upload_pdf():
        if 'file' not in request.files:
            return jsonify({"success": False, "message": "No file part"}), 400

        file = request.files['file']
        if file.filename == "":
            return jsonify({"success": False, "message": "No file selected"}), 400

        if file and upload_mod.allowed_file(file.filename):
            filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            file.save(file_path)

            # Extract text from PDF
            try:
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            except Exception as e:
                return jsonify({"success": False, "message": f"Failed to read PDF: {e}"}), 500

            # Detect form and extract
            form_type = upload_mod.detect_form_type(pdf_text)

            if form_type == 'A':
                claim_data = upload_mod.extract_claim_data_form_a(pdf_text)
            elif form_type == 'B':
                claim_data = upload_mod.extract_claim_data_form_b(pdf_text)
            elif form_type == 'C':
                claim_data = upload_mod.extract_claim_data_form_c(pdf_text)
            else:
                return jsonify({"success": False, "message": "Unknown form type detected"}), 400

            # State prediction fallback
            if not claim_data.get("state_name") and claim_data.get("district_name"):
                predicted = upload_mod.predict_state_from_district(claim_data["district_name"]) or None
                if predicted:
                    claim_data["state_name"] = predicted

            doc_id = str(uuid.uuid4().int)[:12]

            # Insert into MySQL
            try:
                conn = mysql.connector.connect(**DB_CONFIG)
                cursor = conn.cursor()

                if form_type == 'A':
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
                        None
                    )
                elif form_type == 'B':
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
                        None
                    )
                else:  # 'C'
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
                        None
                    )

                cursor.execute(sql, values)
                conn.commit()
                cursor.close()
                conn.close()

                claim_data["form_type"] = form_type
                return jsonify({"success": True, "data": claim_data, "doc_id": doc_id, "form_type": form_type})
            except mysql.connector.Error as e:
                return jsonify({"success": False, "message": f"Database insertion failed: {str(e)}"}), 500
        else:
            return jsonify({"success": False, "message": "Invalid file type. Only PDF files are allowed."}), 400

    # Finalize claim status (reuse logic/contract from upload.py)
    @app.route('/finalize_claim', methods=['POST'])
    def finalize_claim():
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
            conn = mysql.connector.connect(**DB_CONFIG)
            cursor = conn.cursor()
            sql = f"UPDATE {table_name} SET status=%s, rejection_reason=%s WHERE doc_id=%s"
            cursor.execute(sql, (status, rejection_reason, doc_id))
            conn.commit()
            updated = cursor.rowcount
            cursor.close()
            conn.close()
            if updated == 0:
                return jsonify({"success": False, "message": "Document not found"}), 404
            return jsonify({"success": True, "message": "Status updated successfully"})
        except mysql.connector.Error as e:
            return jsonify({"success": False, "message": f"Failed to update status: {str(e)}"}), 500

    # ------------- ANNEXURE 2/3 UPLOAD -------------

    @app.route('/upload_annexure', methods=['POST'])
    def upload_annexure():
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        if not annexure_mod.allowed_file(file.filename):
            return jsonify({'success': False, 'message': 'Only PDF files are allowed'}), 400

        filename = secure_filename(file.filename)
        os.makedirs(os.path.join(uploads_root, 'annexures'), exist_ok=True)
        filepath = os.path.join(uploads_root, 'annexures', filename)
        file.save(filepath)

        text = annexure_mod.extract_text_from_pdf(filepath)
        if not text:
            return jsonify({'success': False, 'message': 'Could not extract text from PDF'}), 500

        annexure_type = annexure_mod.detect_annexure_type(text)
        if annexure_type == 'Annexure-2':
            data = annexure_mod.parse_annexure_2(text)
        else:
            data = annexure_mod.parse_annexure_3(text)

        # Predict state if missing
        if not data.get('state_name') and data.get('district_name'):
            predicted_state = annexure_mod.predict_state_from_district(data.get('district_name'))
            if predicted_state:
                data['state_name'] = predicted_state

        # Generate doc id
        doc_id = str(uuid.uuid4().int)[:12]

        ok = annexure_mod.insert_annexure_2(data, doc_id) if annexure_type == 'Annexure-2' else annexure_mod.insert_annexure_3(data, doc_id)
        if not ok:
            return jsonify({'success': False, 'message': 'Database insertion failed'}), 500

        return jsonify({'success': True, 'doc_id': doc_id, 'annexure_type': annexure_type, 'data': data, 'message': 'Data extracted and stored successfully'})

    # ------------- ANNEXURE 5 UPLOAD -------------

    @app.route('/upload_annexure5', methods=['POST'])
    def upload_annexure5():
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        if not annexure5_mod.allowed_file(file.filename):
            return jsonify({'success': False, 'message': 'Only PDF files are allowed'}), 400

        filename = secure_filename(file.filename)
        os.makedirs(os.path.join(uploads_root, 'annexure5'), exist_ok=True)
        filepath = os.path.join(uploads_root, 'annexure5', filename)
        file.save(filepath)

        text = annexure5_mod.extract_text_from_pdf(filepath)
        if not text:
            return jsonify({'success': False, 'message': 'Could not extract text from PDF'}), 500

        data = annexure5_mod.parse_annexure_5(text)

        doc_id = str(uuid.uuid4().int)[:12]
        ok = annexure5_mod.insert_annexure_5(data, doc_id)
        if not ok:
            return jsonify({'success': False, 'message': 'Database insertion failed'}), 500

        return jsonify({'success': True, 'doc_id': doc_id, 'annexure_type': 'Annexure-5', 'data': data, 'message': 'Annexure-5 extracted and stored successfully'})

    # ------------- DISTRICT APIs (reuse logic) -------------

    @app.route('/api/district_claims', methods=['GET'])
    def api_district_claims():
        # Reuse DB config and query from edit_district
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT doc_id, claimer_name, form_type, claim_type_name,
                   state_id, district_id, tehsil_id, gram_panchayat_id,
                   state_name, district_name, tehsil_name, gp_name,tehsil_status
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
    def api_district_action():
        data = request.get_json()
        doc_id = data.get('doc_id')
        action = data.get('action')  # 'approved' or 'rejected'
        rejection_reason = data.get('rejection_reason', '')

        if not doc_id or action not in ['approved', 'rejected']:
            return jsonify({"error": "Invalid data"}), 400

        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # Check existence in edit_district
        cursor.execute("SELECT COUNT(*) FROM edit_district WHERE doc_id = %s", (doc_id,))
        exists = cursor.fetchone()[0] > 0

        if exists:
            query = """
                UPDATE edit_district
                SET district_status=%s,
                    rejection_reason=%s
                WHERE doc_id=%s
            """
            cursor.execute(query, (action, rejection_reason, doc_id))
        else:
            query = """
                INSERT edit_district (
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
                FROM edit_district
                WHERE doc_id = %s AND tehsil_status = 'approved'
            """
            cursor.execute(query, (action, rejection_reason, doc_id))

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"message": "District action recorded successfully"}), 200

    # ------------- TEHSIL APIs (reuse logic) -------------

    @app.route('/api/tehsil_claims', methods=['GET'])
    def api_tehsil_claims():
        conn = mysql.connector.connect(**DB_CONFIG)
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
    def api_tehsil_action():
        data = request.get_json()
        doc_id = data.get('doc_id')
        action = data.get('action')
        rejection_reason = data.get('rejection_reason', '')
        if not doc_id or action not in ['approved', 'rejected']:
            return jsonify({"error": "Invalid data"}), 400

        conn = mysql.connector.connect(**DB_CONFIG)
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

    # ------------- SEARCH APIs (district/tehsil) -------------

    @app.route('/search_edit_district')
    def search_edit_district():
        district = request.args.get('district', '').strip()
        doc_id = request.args.get('doc_id', '').strip()
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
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
        conn.close()
        return jsonify(results)

    @app.route('/search_edit_tehsil')
    def search_edit_tehsil():
        tehsil = request.args.get('tehsil', '').strip()
        doc_id = request.args.get('doc_id', '').strip()
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT doc_id, claimer_name, form_type, tehsil_status, state_name, district_name, tehsil_name, gp_name, action_date
            FROM edit_tehsil
            WHERE 1=1
        """
        params = []
        if tehsil:
            query += " AND tehsil_name LIKE %s"
            params.append(f"%{tehsil}%")
        if doc_id:
            query += " AND doc_id = %s"
            params.append(doc_id)
        query += " ORDER BY action_date DESC"
        cursor.execute(query, tuple(params))
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(results)

    # Optional: simple health check
    @app.route('/health')
    def health():
        return jsonify({"status": "ok"})

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)


