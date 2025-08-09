#!/usr/bin/env python

import os
from app import app

if __name__ == '__main__':
    # Check if the database exists, if not initialize it
    if not os.path.exists('instance/court_data.db'):
        print("Database not found. Initializing...")
        import init_db
        print("Database initialized.")
    
    # Run the Flask application
    app.run(host='0.0.0.0', port=5000, debug=True)