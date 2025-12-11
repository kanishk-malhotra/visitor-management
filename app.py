from flask import Flask, render_template, request, jsonify, send_file
import pymysql, os, io, openpyxl
from xhtml2pdf import pisa

app = Flask(__name__)

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_USER = os.getenv('DB_USER', 'root')
DB_PASS = os.getenv('DB_PASS', 'root')
DB_NAME = os.getenv('DB_NAME', 'visitdb')

def get_conn():
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        db=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

def html_to_pdf_bytes(source_html):
    result = io.BytesIO()
    pisa_status = pisa.CreatePDF(src=source_html, dest=result)
    if pisa_status.err:
        return None
    result.seek(0)
    return result

@app.route('/', methods=['GET'])
def index():
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    sort_by = request.args.get('sort_by', 'id')
    order = request.args.get('order', 'DESC').upper()
    q = request.args.get('q', '')

    offset = (page-1)*per_page

    conn = get_conn()
    cur = conn.cursor()

    base_query = "SELECT * FROM visits"
    params = []
    if q:
        base_query += " WHERE CONCAT_WS(' ', name, company, purpose, coming_from, going_back, last_visited, transport, materials, visitor_passport, truck_passport) LIKE %s"
        params.append('%'+q+'%')

    count_q = "SELECT COUNT(*) as cnt FROM (" + base_query + ") as sub"
    cur.execute(count_q, params)
    total = cur.fetchone()['cnt'] if cur.rowcount > 0 else 0

    data_q = base_query + f" ORDER BY {sort_by} {order} LIMIT %s OFFSET %s"
    params.extend([per_page, offset])
    cur.execute(data_q, params)
    rows = cur.fetchall()

    cur.close()
    conn.close()

    total_pages = (total + per_page - 1) // per_page if per_page > 0 else 1

    return render_template('form_full.html', rows=rows, page=page, per_page=per_page,
                           total=total, total_pages=total_pages, q=q, sort_by=sort_by, order=order)

@app.route('/submit', methods=['POST'])
def submit():
    data = request.form
    conn = get_conn()
    cur = conn.cursor()
    if data.get('id'):
        q = """UPDATE visits SET
        date=%s, name=%s, company=%s, purpose=%s, coming_from=%s, going_back=%s,
        last_visited=%s, visit_date=%s, transport=%s, materials=%s,
        visitor_passport=%s, truck_passport=%s
        WHERE id=%s"""
        cur.execute(q, (
            data.get('date') or None,
            data.get('name'),
            data.get('company'),
            data.get('purpose'),
            data.get('coming_from'),
            data.get('going_back'),
            data.get('last_visited'),
            data.get('visit_date') or None,
            data.get('transport'),
            data.get('materials'),
            data.get('visitor_passport'),
            data.get('truck_passport'),
            int(data.get('id'))
        ))
    else:
        q = """INSERT INTO visits
        (date, name, company, purpose, coming_from, going_back, last_visited,
        visit_date, transport, materials, visitor_passport, truck_passport)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
        cur.execute(q, (
            data.get('date') or None,
            data.get('name'),
            data.get('company'),
            data.get('purpose'),
            data.get('coming_from'),
            data.get('going_back'),
            data.get('last_visited'),
            data.get('visit_date') or None,
            data.get('transport'),
            data.get('materials'),
            data.get('visitor_passport'),
            data.get('truck_passport')
        ))
    cur.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/delete/<int:rid>', methods=['POST'])
def delete(rid):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('DELETE FROM visits WHERE id=%s', (rid,))
    cur.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/export/excel', methods=['GET'])
def export_excel():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT * FROM visits ORDER BY id DESC')
    rows = cur.fetchall()
    cur.close()
    conn.close()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Visits"
    headers = ['ID','Date','Name','Company','Purpose','Coming From','Going Back','Last Visited',
               'Visit Date','Transport','Materials','Visitor Passport','Truck Passport','Created At']
    ws.append(headers)
    for r in rows:
        ws.append([r.get('id'), r.get('date'), r.get('name'), r.get('company'), r.get('purpose'),
                   r.get('coming_from'), r.get('going_back'), r.get('last_visited'), r.get('visit_date'),
                   r.get('transport'), r.get('materials'), r.get('visitor_passport'),
                   r.get('truck_passport'), r.get('created_at')])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name='visits.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/download/<int:rid>', methods=['GET'])
def download_pdf(rid):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT * FROM visits WHERE id=%s', (rid,))
    r = cur.fetchone()
    cur.close()
    conn.close()
    if not r:
        return "Not found", 404
    html = render_template('single_pdf.html', r=r)
    pdf_bytes = html_to_pdf_bytes(html)
    if not pdf_bytes:
        return "Failed to create PDF", 500
    return send_file(pdf_bytes, as_attachment=True, download_name=f'visit_{rid}.pdf', mimetype='application/pdf')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
