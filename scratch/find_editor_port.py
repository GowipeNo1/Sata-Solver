import urllib.request
import urllib.error

for port in range(8000, 8010):
    url = f"http://localhost:{port}/timetables/editor.html"
    try:
        with urllib.request.urlopen(url, timeout=1.0) as res:
            if res.status == 200:
                print(f"Found active server on port {port}!")
                # Let's check if it is our custom server
                # (SimpleHTTPRequestHandler doesn't print custom headers, but we can verify)
                # Let's see if we can do a test request
    except urllib.error.URLError as e:
        # Port not open
        pass
    except Exception as e:
        print(f"Port {port} error:", e)
