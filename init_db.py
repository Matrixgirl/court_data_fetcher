import sqlite3
import os
from datetime import datetime

# Create database directory if it doesn't exist
os.makedirs('instance', exist_ok=True)

# Connect to SQLite database (will be created if it doesn't exist)
conn = sqlite3.connect('instance/court_data.db')
cursor = conn.cursor()

# Create table for storing queries
cursor.execute('''
CREATE TABLE IF NOT EXISTS queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    court TEXT NOT NULL,
    case_type TEXT NOT NULL,
    case_number TEXT NOT NULL,
    filing_year INTEGER NOT NULL,
    query_time TIMESTAMP NOT NULL,
    status TEXT NOT NULL,
    error_message TEXT
)
''')

# Create table for storing responses
cursor.execute('''
CREATE TABLE IF NOT EXISTS responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id INTEGER NOT NULL,
    raw_html TEXT,
    parties TEXT,
    filing_date TEXT,
    next_hearing_date TEXT,
    case_status TEXT,
    orders_json TEXT,
    response_time TIMESTAMP NOT NULL,
    FOREIGN KEY (query_id) REFERENCES queries (id)
)
''')

# Create table for storing order/judgment PDFs
cursor.execute('''
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    response_id INTEGER NOT NULL,
    order_date TEXT,
    order_type TEXT,
    order_url TEXT,
    order_filename TEXT,
    FOREIGN KEY (response_id) REFERENCES responses (id)
)
''')

# Commit changes and close connection
conn.commit()
conn.close()

print("Database initialized successfully.")