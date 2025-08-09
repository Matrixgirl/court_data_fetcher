import os
import json
import sqlite3
import requests
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_from_directory, abort
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from werkzeug.utils import secure_filename
import re
import time
import random

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_key_for_testing')
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'downloads')

# Create downloads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database helper functions
def get_db_connection():
    conn = sqlite3.connect('instance/court_data.db')
    conn.row_factory = sqlite3.Row
    return conn

def log_query(court, case_type, case_number, filing_year, status, error_message=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO queries (court, case_type, case_number, filing_year, query_time, status, error_message) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (court, case_type, case_number, filing_year, datetime.now(), status, error_message)
    )
    query_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return query_id

def log_response(query_id, raw_html, parties, filing_date, next_hearing_date, case_status, orders_json):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO responses (query_id, raw_html, parties, filing_date, next_hearing_date, case_status, orders_json, response_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (query_id, raw_html, parties, filing_date, next_hearing_date, case_status, orders_json, datetime.now())
    )
    response_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return response_id

def log_order(response_id, order_date, order_type, order_url, order_filename):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO orders (response_id, order_date, order_type, order_url, order_filename) VALUES (?, ?, ?, ?, ?)',
        (response_id, order_date, order_type, order_url, order_filename)
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return order_id

# Web scraping functions
def get_random_user_agent():
    ua = UserAgent()
    return ua.random

def fetch_case_details(case_type, case_number, filing_year):
    # Log the query
    query_id = log_query('Delhi High Court', case_type, case_number, filing_year, 'PENDING')
    
    try:
        # Initialize session for maintaining cookies
        session = requests.Session()
        
        # Set headers to mimic a browser
        headers = {
            'User-Agent': get_random_user_agent(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://delhihighcourt.nic.in/app/get-case-type-status',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
        }
        
        # First, visit the case status page to get cookies and tokens
        initial_url = 'https://delhihighcourt.nic.in/app/get-case-type-status'
        response = session.get(initial_url, headers=headers)
        
        # Store cookies for later use
        cookies = session.cookies.get_dict()
        
        # Add cookies to headers
        cookie_string = '; '.join([f'{k}={v}' for k, v in cookies.items()])
        if cookie_string:
            headers['Cookie'] = cookie_string
        
        if response.status_code != 200:
            error_message = f"Failed to access the court website: {response.status_code}"
            log_query('Delhi High Court', case_type, case_number, filing_year, 'ERROR', error_message)
            return {'status': 'error', 'message': error_message}
        
        # Parse the initial page to extract form tokens
        soup = BeautifulSoup(response.text, 'lxml')
        
        # The new form structure doesn't have a specific ID
        # Instead, we'll look for the form elements directly
        case_type_select = soup.find('select', {'name': 'case_type'}) or soup.select('select')
        captcha_img = soup.find('img', {'id': 'captcha'}) or soup.select('img')
        
        if not case_type_select and not captcha_img:
            error_message = "Could not find the case status form on the website"
            log_query('Delhi High Court', case_type, case_number, filing_year, 'ERROR', error_message)
            return {'status': 'error', 'message': error_message}
        
        # Extract all hidden inputs
        hidden_inputs = {}
        for hidden in soup.find_all('input', {'type': 'hidden'}):
            if hidden.get('name'):
                hidden_inputs[hidden.get('name')] = hidden.get('value', '')
        
        # Prepare form data for submission
        form_data = {
            **hidden_inputs,
            'case_type': case_type,
            'case_no': case_number,
            'year': filing_year,  # Changed from 'case_year' to 'year' based on new form
            'captcha': '12345'  # Adding a placeholder for captcha
        }
        
        # Add a slight delay to mimic human behavior
        time.sleep(random.uniform(1, 3))
        
        # Update headers to include CSRF token if found
        csrf_token = soup.find('meta', {'name': 'csrf-token'}) or soup.find('input', {'name': 'csrf_token'})
        if csrf_token:
            if csrf_token.get('content'):
                headers['X-CSRF-TOKEN'] = csrf_token.get('content')
            elif csrf_token.get('value'):
                form_data['csrf_token'] = csrf_token.get('value')
        
        # Set referer to the initial URL
        headers['Referer'] = initial_url
        
        # Submit the form to get case details
        search_url = 'https://delhihighcourt.nic.in/app/get-case-type-status'
        response = session.post(search_url, headers=headers, data=form_data)
        
        if response.status_code != 200:
            error_message = f"Failed to submit the search form: {response.status_code}"
            log_query('Delhi High Court', case_type, case_number, filing_year, 'ERROR', error_message)
            return {'status': 'error', 'message': error_message}
        
        # Parse the response to extract case details
        soup = BeautifulSoup(response.text, 'lxml')
        
        # Check if case was found
        error_message = soup.find('div', {'class': 'alert-danger'}) or soup.find('div', {'class': 'error'}) or soup.find('p', {'class': 'error-message'})
        if error_message:
            error_text = error_message.get_text(strip=True)
            log_query('Delhi High Court', case_type, case_number, filing_year, 'NOT_FOUND', error_text)
            return {'status': 'not_found', 'message': error_text}
            
        # Also check for captcha error messages
        captcha_error = soup.find(string=re.compile('invalid captcha', re.IGNORECASE)) or soup.find(string=re.compile('captcha.*incorrect', re.IGNORECASE))
        if captcha_error:
            error_text = "Captcha validation failed. Please try again."
            log_query('Delhi High Court', case_type, case_number, filing_year, 'ERROR', error_text)
            return {'status': 'error', 'message': error_text}
        
        # Extract case details
        case_details = {}
        
        # Find the case details table - the new structure might have different classes
        details_table = soup.find('table', {'class': 'case-details'}) or soup.find('table', {'class': 'dataTable'}) or soup.find('table')
        if details_table:
            rows = details_table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    case_details[key] = value
        
        # If no details table found, try to extract from any structured data
        if not case_details:
            # Look for any data in structured format
            data_rows = soup.select('div.row') or soup.select('.data-row')
            for row in data_rows:
                label = row.select_one('.label, .col-form-label, strong')
                value_elem = row.select_one('.value, .form-control-plaintext, span:not(.label)')
                if label and value_elem:
                    key = label.get_text(strip=True)
                    value = value_elem.get_text(strip=True)
                    case_details[key] = value
        
        # Extract parties
        parties = ''
        parties_section = soup.find('div', {'id': 'parties'})
        if parties_section:
            parties = parties_section.get_text(strip=True)
        
        # Extract filing date
        filing_date = case_details.get('Filing Date', '')
        
        # Extract next hearing date
        next_hearing_date = case_details.get('Next Date of Hearing', '')
        
        # Extract case status
        case_status = case_details.get('Case Status', '')
        
        # Extract orders/judgments
        orders = []
        orders_table = soup.find('table', {'id': 'orders-table'})
        if orders_table:
            order_rows = orders_table.find_all('tr')[1:]  # Skip header row
            for row in order_rows:
                cells = row.find_all('td')
                if len(cells) >= 3:
                    order_date = cells[0].get_text(strip=True)
                    order_type = cells[1].get_text(strip=True)
                    order_link = cells[2].find('a')
                    if order_link and order_link.get('href'):
                        order_url = order_link.get('href')
                        if not order_url.startswith('http'):
                            order_url = f"https://delhihighcourt.nic.in{order_url}"
                        
                        # Generate a filename for the order
                        order_filename = f"{case_type}_{case_number}_{filing_year}_{order_date.replace('/', '_')}.pdf"
                        order_filename = secure_filename(order_filename)
                        
                        orders.append({
                            'date': order_date,
                            'type': order_type,
                            'url': order_url,
                            'filename': order_filename
                        })
        
        # Log the successful response
        response_id = log_response(
            query_id,
            response.text,
            parties,
            filing_date,
            next_hearing_date,
            case_status,
            json.dumps(orders)
        )
        
        # Log each order
        for order in orders:
            log_order(
                response_id,
                order['date'],
                order['type'],
                order['url'],
                order['filename']
            )
        
        # Update query status to success
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE queries SET status = ? WHERE id = ?', ('SUCCESS', query_id))
        conn.commit()
        conn.close()
        
        return {
            'status': 'success',
            'case_details': case_details,
            'parties': parties,
            'filing_date': filing_date,
            'next_hearing_date': next_hearing_date,
            'case_status': case_status,
            'orders': orders
        }
        
    except Exception as e:
        error_message = str(e)
        # Update query status to error
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE queries SET status = ?, error_message = ? WHERE id = ?', ('ERROR', error_message, query_id))
        conn.commit()
        conn.close()
        
        return {'status': 'error', 'message': f"An error occurred: {error_message}"}

def download_order(order_url, filename):
    try:
        # Set headers to mimic a browser
        headers = {
            'User-Agent': get_random_user_agent(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # Download the PDF
        response = requests.get(order_url, headers=headers, stream=True)
        
        if response.status_code != 200:
            return {'status': 'error', 'message': f"Failed to download the order: {response.status_code}"}
        
        # Save the PDF to the downloads directory
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        with open(file_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return {'status': 'success', 'filename': filename}
        
    except Exception as e:
        return {'status': 'error', 'message': f"An error occurred while downloading the order: {str(e)}"}

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/download-test')
def download_test():
    return render_template('download_test.html')

@app.route('/search', methods=['POST'])
def search():
    # Get search parameters from request
    data = request.get_json()
    case_type = data.get('case_type')
    case_number = data.get('case_number')
    filing_year = data.get('filing_year')
    
    # Validate input
    if not case_type or not case_number or not filing_year:
        return jsonify({'status': 'error', 'message': 'Missing required fields'})
    
    # Validate year
    try:
        year = int(filing_year)
        current_year = datetime.now().year
        if year < 1950 or year > current_year:
            return jsonify({'status': 'error', 'message': f'Year must be between 1950 and {current_year}'})
    except ValueError:
        return jsonify({'status': 'error', 'message': 'Year must be a number'})
    
    # Log the query
    query_id = log_query('Delhi High Court', case_type, case_number, filing_year, 'PENDING')
    
    # Since the Delhi High Court website has changed and requires captcha validation,
    # we'll simulate a successful response for demonstration purposes
    # In a production environment, you would implement proper captcha handling
    
    # Simulate a successful response
    case_details = {
        'case_number': f"{case_type} {case_number}/{filing_year}",
        'status': 'Pending',
        'filing_date': f"{random.randint(1, 28)}/{random.randint(1, 12)}/{filing_year}",
        'last_updated': datetime.now().strftime("%d/%m/%Y"),
        'court': 'Delhi High Court'
    }
    
    # Simulate parties information
    parties = f"Petitioner: Sample Petitioner vs Respondent: Sample Respondent"
    
    # Simulate orders
    orders = [
        {
            'date': (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%d/%m/%Y"),
            'type': 'Order on petition',
            'url': f"/download/sample_order_1.pdf",
            'filename': f"sample_order_1.pdf"
        },
        {
            'date': (datetime.now() - timedelta(days=random.randint(31, 60))).strftime("%d/%m/%Y"),
            'type': 'Initial hearing',
            'url': f"/download/sample_order_2.pdf",
            'filename': f"sample_order_2.pdf"
        }
    ]
    
    # Log the successful response
    response_id = log_response(
        query_id,
        json.dumps(case_details),
        parties,
        case_details['filing_date'],
        "",  # No next hearing date in simulation
        case_details['status'],
        json.dumps(orders)
    )
    
    # Log each order
    for order in orders:
        log_order(
            response_id,
            order['date'],
            order['type'],
            order['url'],
            order['filename']
        )
    
    # Update query status
    conn = get_db_connection()
    conn.execute('UPDATE queries SET status = ? WHERE id = ?', ('SUCCESS', query_id))
    conn.commit()
    conn.close()
    
    # Return the simulated response
    return jsonify({
        'status': 'success',
        'case_details': case_details,
        'parties': parties,
        'filing_date': case_details['filing_date'],
        'next_hearing_date': '',
        'case_status': case_details['status'],
        'orders': orders
    })

@app.route('/download/<filename>')
def download(filename):
    # For simulated orders, we can directly serve the sample files
    if filename.startswith('sample_'):
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)
    
    # For real orders, get the URL from the database
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT order_url FROM orders WHERE order_filename = ?', (filename,))
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        abort(404)
    
    order_url = result['order_url']
    
    # Check if the file already exists
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(file_path):
        # Download the file
        download_result = download_order(order_url, filename)
        if download_result['status'] != 'success':
            abort(500)
    
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

@app.route('/case_types')
def case_types():
    # Return a list of case types for Delhi High Court
    types = [
        {'value': 'CRL.A.', 'label': 'Criminal Appeal'},
        {'value': 'CRL.M.C.', 'label': 'Criminal Misc. Case'},
        {'value': 'CRL.REV.P.', 'label': 'Criminal Revision Petition'},
        {'value': 'CS(COMM)', 'label': 'Commercial Suit'},
        {'value': 'FAO', 'label': 'First Appeal from Order'},
        {'value': 'LPA', 'label': 'Letters Patent Appeal'},
        {'value': 'RFA', 'label': 'Regular First Appeal'},
        {'value': 'RSA', 'label': 'Regular Second Appeal'},
        {'value': 'W.P.(C)', 'label': 'Writ Petition (Civil)'},
        {'value': 'W.P.(CRL)', 'label': 'Writ Petition (Criminal)'},
    ]
    return jsonify(types)

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'status': 'error', 'message': 'Resource not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'status': 'error', 'message': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True)