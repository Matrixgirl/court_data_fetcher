import requests
import os

def test_download():
    print("Testing file download functionality...")
    
    # URLs to test
    urls = [
        "http://127.0.0.1:5000/download/sample_order_1.pdf",
        "http://127.0.0.1:5000/download/sample_order_2.pdf"
    ]
    
    for url in urls:
        print(f"\nTesting download from: {url}")
        response = requests.get(url)
        
        print(f"Status code: {response.status_code}")
        print(f"Content type: {response.headers.get('Content-Type')}")
        print(f"Content length: {len(response.content)} bytes")
        
        # Check if it's a PDF
        if response.content.startswith(b'%PDF'):
            print("Content appears to be a valid PDF")
        else:
            print("Content does not appear to be a PDF")
        
        # Save the file locally for verification
        filename = url.split('/')[-1]
        test_output_path = os.path.join(os.getcwd(), f"test_output_{filename}")
        
        with open(test_output_path, 'wb') as f:
            f.write(response.content)
        
        print(f"Saved downloaded file to: {test_output_path}")
        print(f"File size: {os.path.getsize(test_output_path)} bytes")

if __name__ == "__main__":
    test_download()