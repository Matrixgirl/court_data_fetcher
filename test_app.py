import unittest
import json
import os
from app import app

class CourtDataFetcherTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        
        # Ensure test database exists
        if not os.path.exists('instance/court_data.db'):
            import init_db
    
    def test_index_page(self):
        """Test that the index page loads correctly"""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Search Court Cases', response.data)
    
    def test_case_types_endpoint(self):
        """Test that the case types endpoint returns data"""
        response = self.app.get('/case_types')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertTrue(len(data) > 0)
        self.assertIn('value', data[0])
        self.assertIn('label', data[0])
    
    def test_search_validation(self):
        """Test that search validation works"""
        # Missing fields
        response = self.app.post('/search', 
                               json={'case_type': 'W.P.(C)', 'case_number': '', 'filing_year': '2022'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'error')
        
        # Invalid year
        response = self.app.post('/search', 
                               json={'case_type': 'W.P.(C)', 'case_number': '12345', 'filing_year': '9999'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'error')
        
        # Non-numeric year
        response = self.app.post('/search', 
                               json={'case_type': 'W.P.(C)', 'case_number': '12345', 'filing_year': 'abcd'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'error')

if __name__ == '__main__':
    unittest.main()