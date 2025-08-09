import requests
import sys

def check_website(url):
    try:
        print(f"Checking URL: {url}")
        response = requests.get(url, timeout=10)
        print(f"Status code: {response.status_code}")
        print(f"URL: {response.url}")
        print(f"Headers: {response.headers}")
        return response.status_code
    except requests.exceptions.RequestException as e:
        print(f"Error accessing the website: {e}")
        return None

if __name__ == "__main__":
    # URLs to check
    urls = [
        'https://delhihighcourt.nic.in/case-status',
        'https://delhihighcourt.nic.in/case-status-dc'
    ]
    
    for url in urls:
        status = check_website(url)
        print("-" * 50)