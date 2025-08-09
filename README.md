# Court-Data Fetcher & Mini-Dashboard

A web application that allows users to fetch and display case metadata and latest orders/judgments from Indian courts.

## Court Chosen

Delhi High Court (https://delhihighcourt.nic.in/)

## Features

- Simple form interface to input Case Type, Case Number, and Filing Year
- Backend scraping of court website to fetch case details
- Storage of queries and responses in SQLite database
- Display of parsed case details including parties' names, filing dates, next hearing dates, and order/judgment links
- Download functionality for linked PDFs
- Error handling for invalid case numbers or site downtime

## Setup Instructions

### Prerequisites

- Python 3.8+
- pip (Python package manager)

### Installation

1. Clone this repository
2. Create a virtual environment:
   ```
   python -m venv venv
   ```
3. Activate the virtual environment:
   - Windows: `venv\Scripts\activate`
   - Unix/MacOS: `source venv/bin/activate`
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
5. Initialize the database:
   ```
   python init_db.py
   ```
6. Run the application:
   ```
   python app.py
   ```
7. Access the application at `http://localhost:5000`

## CAPTCHA Strategy

This application uses a combination of techniques to handle CAPTCHAs on the court website:

1. Session management to maintain cookies and tokens
2. Automated extraction of viewstate tokens from forms
3. User-assisted CAPTCHA solving when automated methods fail

## Environment Variables

Create a `.env` file in the root directory with the following variables:

```
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your_secret_key_here
DATABASE_URL=sqlite:///court_data.db
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.