import urllib.request
import json
import sys

def verify():
    base_url = "http://127.0.0.1:8000"
    
    pages = [
        "/timetables/index.html",
        "/timetables/editor.html",
        "/timetables/setup.html"
    ]
    
    print("--- Verifying Timetable Server Static Pages ---")
    for page in pages:
        url = base_url + page
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as res:
                code = res.getcode()
                content = res.read()
                print(f"[SUCCESS] GET {page} -> HTTP {code} (length: {len(content)})")
                if len(content) < 500:
                    print(f"  [WARN] Page content is surprisingly short ({len(content)} bytes)")
                    sys.exit(1)
        except Exception as e:
            print(f"[FAILURE] GET {page} -> Error: {e}")
            sys.exit(1)
            
    print("\n--- Verifying Timetable API Enpoints ---")
    api_endpoints = [
        "/api/profile"
    ]
    for endpoint in api_endpoints:
        url = base_url + endpoint
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as res:
                code = res.getcode()
                content = res.read()
                print(f"[SUCCESS] GET {endpoint} -> HTTP {code} (length: {len(content)})")
                # Parse as JSON to ensure validity
                data = json.loads(content.decode('utf-8'))
                print(f"  [INFO] Successfully parsed JSON from {endpoint}. Found keys: {list(data.keys())}")
                if 'subjects' not in data or 'cohorts' not in data:
                    print(f"  [WARN] Response missing expected keys")
                    sys.exit(1)
        except Exception as e:
            print(f"[FAILURE] GET {endpoint} -> Error: {e}")
            sys.exit(1)
            
    print("\n[VERIFICATION RESULT] All pages and APIs are verified successfully and serve correctly!")

if __name__ == "__main__":
    verify()
