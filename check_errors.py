import sqlite3
import os

# Check if database exists
if not os.path.exists('instance/court_data.db'):
    print("Database file not found!")
    exit(1)

# Connect to the database
conn = sqlite3.connect('instance/court_data.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Query error records
cursor.execute('SELECT id, court, case_type, case_number, filing_year, query_time, status, error_message FROM queries WHERE status = "ERROR" ORDER BY id DESC LIMIT 5')
rows = cursor.fetchall()

print("\nError Queries:\n")
if rows:
    for row in rows:
        print(f"ID: {row['id']}")
        print(f"Court: {row['court']}")
        print(f"Case Type: {row['case_type']}")
        print(f"Case Number: {row['case_number']}")
        print(f"Filing Year: {row['filing_year']}")
        print(f"Query Time: {row['query_time']}")
        print(f"Status: {row['status']}")
        print(f"Error Message: {row['error_message']}")
        print("-" * 50)
else:
    print("No error records found.")

# Close the connection
conn.close()