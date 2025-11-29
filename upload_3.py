from flask import Flask, render_template, request, jsonify
import os
from datetime import datetime
from werkzeug.utils import secure_filename
import mysql.connector
import PyPDF2
import re

app = Flask(__name__)
app.config['SECRET_KEY'] = 'annexure5-secret-key'
app.config['UPLOAD_FOLDER'] = 'uploads/annexure5'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Yash@SQl',
    'database': 'fra'
}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    return render_template('upload_3.html')


@app.route('/upload_annexure5', methods=['POST'])
def upload_annexure5():
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file uploaded'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'}), 400
    if not allowed_file(file.filename):
        return jsonify({'success': False, 'message': 'Only PDF files are allowed'}), 400

    try:
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_filename = f"{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)

        text = extract_text_from_pdf(filepath)
        if not text:
            return jsonify({'success': False, 'message': 'Could not extract text from PDF'}), 500

        data = parse_annexure_5(text)

        # Generate document id
        import time, random
        doc_id = str(int(time.time())) + str(random.randint(1000, 9999))

        if not insert_annexure_5(data, doc_id):
            return jsonify({'success': False, 'message': 'Database insertion failed'}), 500

        return jsonify({
            'success': True,
            'doc_id': doc_id,
            'annexure_type': 'Annexure-5',
            'data': data,
            'message': 'Annexure-5 extracted and stored successfully'
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


def extract_text_from_pdf(pdf_path):
    try:
        with open(pdf_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            text = ''
            for page in reader.pages:
                text += (page.extract_text() or '') + "\n"
            return text
    except Exception as e:
        print('PDF extraction error:', e)
        return None


def extract_number(text_line):
    if not text_line:
        return None
    m = re.search(r'(-?\d+(?:[.,]\d+)*)', text_line)
    if m:
        try:
            return float(m.group(1).replace(',', ''))
        except Exception:
            return None
    return None


def extract_block(text, start_regex, end_regex=None):
    start = re.search(start_regex, text, re.IGNORECASE)
    if not start:
        return None
    start_idx = start.end()
    if end_regex:
        end = re.search(end_regex, text, re.IGNORECASE)
        end_idx = end.start() if end else len(text)
    else:
        end_idx = len(text)
    block = text[start_idx:end_idx]
    return block.strip()


def parse_annexure_5(text):
    data = {}

    # Header
    data['state_name'] = extract_field_value(text, [
        r'1\.\s*Name\s+of\s+State\s*[:\-]?\s*([^\n]+)',
        r'Name\s+of\s+State\s*[:\-]?\s*([^\n]+)'
    ])

    # Section a) Individual Rights
    indiv_block = extract_block(text, r'2\.[\s\S]*?a\)\s*Individual\s+Rights', r'\nb\)\s*Community|\nc\)\s*Details|$')
    # Fallback if above fails: from 'a) Individual Rights' till 'b)'
    if not indiv_block:
        indiv_block = extract_block(text, r'a\)\s*Individual\s+Rights', r'\nb\)\s*Community|\nc\)\s*Details|$')

    def find_line(patterns):
        if not indiv_block:
            return None
        for p in patterns:
            m = re.search(p, indiv_block, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        return None

    data['indiv_filed'] = extract_number(find_line([r'Filed\s*[:\-]?\s*([^\n]+)']))
    data['indiv_accepted'] = extract_number(find_line([r'Accepted\s*[:\-]?\s*([^\n]+)']))
    data['indiv_rejected'] = extract_number(find_line([r'Rejected\s*[:\-]?\s*([^\n]+)']))
    data['indiv_pending'] = extract_number(find_line([r'Pending\s*[:\-]?\s*([^\n]+)']))
    data['indiv_rejection_reasons'] = find_line([r'Reasons\s+for\s+rejection.*?[:\-]?\s*([^\n]+)'])
    data['indiv_corrective_measures'] = find_line([r'Corrective\s+measures\s+suggested\s*[:\-]?\s*([^\n]+)'])
    data['indiv_observations'] = find_line([r'Any\s+other\s+observations\s*[:\-]?\s*([^\n]+)'])
    data['indiv_extent_ha'] = extract_number(find_line([r'Extent\s+of\s+forest\s+land\s+covered.*?\(in\s*Ha\.?\)\s*[:\-]?\s*([^\n]+)']))
    data['indiv_records_updation_ha'] = extract_number(find_line([r'Status\s+of\s+updation.*?Section\s*3\(1\)\(a\).*?\(in\s*Ha\.?\)\s*[:\-]?\s*([^\n]+)']))

    # Section b) Community Forest Rights
    comm_block = extract_block(text, r'b\)\s*Community\s+Forest\s+Rights', r'\nc\)\s*Details|$')
    def find_line_b(patterns):
        if not comm_block:
            return None
        for p in patterns:
            m = re.search(p, comm_block, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        return None

    data['comm_filed'] = extract_number(find_line_b([r'Filed\s*[:\-]?\s*([^\n]+)']))
    data['comm_accepted'] = extract_number(find_line_b([r'Accepted\s*[:\-]?\s*([^\n]+)']))
    data['comm_rejected'] = extract_number(find_line_b([r'Rejected\s*[:\-]?\s*([^\n]+)']))
    data['comm_pending'] = extract_number(find_line_b([r'Pending\s*[:\-]?\s*([^\n]+)']))
    data['comm_extent_ha'] = extract_number(find_line_b([r'Extent\s+of\s+forest\s+land\s+covered\s*[:\-]?\s*([^\n]+)']))
    data['comm_records_updation_ha'] = extract_number(find_line_b([r'Status\s+of\s+updation\s+of\s+forest\s+and\s+revenue\s+record.*?\(in\s*Ha\.?\)\s*[:\-]?\s*([^\n]+)']))
    data['comm_rejection_reasons'] = find_line_b([r'Reasons\s+for\s+rejections?.*?[:\-]?\s*([^\n]+)'])
    data['comm_corrective_measures'] = find_line_b([r'Corrective\s+measures\s+suggested\s*[:\-]?\s*([^\n]+)'])
    data['comm_observations'] = find_line_b([r'Any\s+other\s+observations\s*[:\-]?\s*([^\n]+)'])

    # Section c) Details of Community Forest Resource being managed and by whom
    c_text = extract_block(text, r'c\)\s*Details\s+of\s+Community\s+Forest\s+Resource.*', None)
    data['cfr_management_details'] = c_text

    return data


def extract_field_value(text, field_patterns, multiline=False):
    for pattern in field_patterns:
        match = re.search(pattern, text, re.IGNORECASE | (re.DOTALL if multiline else 0))
        if match:
            value = match.group(1).strip()
            value = re.sub(r'\s+', ' ', value)
            value = re.sub(r'[:.]$', '', value).strip()
            return value if value else None
    return None


def insert_annexure_5(data, doc_id):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        query = (
            """
            INSERT INTO annexure_5 (
                doc_id, state_name,
                indiv_filed, indiv_accepted, indiv_rejected, indiv_pending,
                indiv_rejection_reasons, indiv_corrective_measures, indiv_observations,
                indiv_extent_ha, indiv_records_updation_ha,
                comm_filed, comm_accepted, comm_rejected, comm_pending,
                comm_extent_ha, comm_records_updation_ha,
                comm_rejection_reasons, comm_corrective_measures, comm_observations,
                cfr_management_details
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """
        )
        values = (
            doc_id,
            data.get('state_name'),
            data.get('indiv_filed'),
            data.get('indiv_accepted'),
            data.get('indiv_rejected'),
            data.get('indiv_pending'),
            data.get('indiv_rejection_reasons'),
            data.get('indiv_corrective_measures'),
            data.get('indiv_observations'),
            data.get('indiv_extent_ha'),
            data.get('indiv_records_updation_ha'),
            data.get('comm_filed'),
            data.get('comm_accepted'),
            data.get('comm_rejected'),
            data.get('comm_pending'),
            data.get('comm_extent_ha'),
            data.get('comm_records_updation_ha'),
            data.get('comm_rejection_reasons'),
            data.get('comm_corrective_measures'),
            data.get('comm_observations'),
            data.get('cfr_management_details')
        )
        cursor.execute(query, values)
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        print('DB error:', e)
        return False


if __name__ == '__main__':
    app.run(debug=True, port=5001)


