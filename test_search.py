import requests
import json

def test_search():
    print("Testing search functionality...")
    
    # Search parameters
    search_data = {
        'case_type': 'CRL.A.',
        'case_number': '12345',
        'filing_year': '2022'
    }
    
    # Send search request
    response = requests.post('http://127.0.0.1:5000/search', json=search_data)
    
    # Print response
    print(f"Status code: {response.status_code}")
    try:
        result = response.json()
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error parsing response: {e}")
        print(f"Response text: {response.text}")

if __name__ == "__main__":
    test_search()