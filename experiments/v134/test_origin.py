"""Minimal real-browser regression for Referrer-Policy / Origin on POST."""
import argparse,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
class Server(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        raw=b'<form action="/submit" method="post"><input name="hello" value="test"><button>Submit</button></form>'
        self.send_response(200);self.send_header("Referrer-Policy",self.path[1:]);self.send_header("Content-Type","text/html");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        raw=str(self.headers.get("Origin")).encode();self.send_response(200);self.send_header("Content-Type","text/plain");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
def run(binary):
    s=ThreadingHTTPServer(("127.0.0.1",0),Server);threading.Thread(target=s.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{s.server_port}"
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=binary,headless=True,args=["--no-sandbox"])
            for policy,expected in [("no-referrer","null"),("same-origin",base)]:
                page=b.new_page();page.goto(base+"/"+policy);page.get_by_role("button").click(timeout=5000);assert page.locator("body").text_content()==expected;page.close()
            b.close()
    finally:s.shutdown();s.server_close()
    print("2 browser Origin-policy regression checks passed")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("browser");run(p.parse_args().browser)
