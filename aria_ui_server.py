"""
ARIA UI Server — serves HTML dashboard + bridges main.py state
"""
import json
import time
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

# ══════════════════════════════════════════
# SHARED STATE
# ══════════════════════════════════════════
state = {
    "status":      "idle",
    "emotion":     "neutral",
    "presence":    True,
    "command":     "",
    "response":    "",
    "response_ms": 0,
    "intent":      "conversation"
}
_lock = threading.Lock()

def update_state(**kwargs):
    with _lock:
        state.update(kwargs)

# ══════════════════════════════════════════
# HTTP SERVER
# ══════════════════════════════════════════
HTML_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aria_ui.html")

class ARIAHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/state':
            with _lock:
                data = json.dumps(state).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Length', len(data))
            self.end_headers()
            self.wfile.write(data)

        elif self.path == '/' or self.path == '/index.html':
            try:
                with open(HTML_PATH, 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html')
                self.send_header('Content-Length', len(content))
                self.end_headers()
                self.wfile.write(content)
            except:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # silence logs

def start_server(port=5500):
    server = HTTPServer(('localhost', port), ARIAHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"✅ ARIA UI Server running at http://localhost:{port}")
    return server

# ══════════════════════════════════════════
# HOOK FUNCTIONS
# ══════════════════════════════════════════
def on_listening():
    update_state(status="listening")

def on_speaking(text):
    update_state(status="speaking", response=text)

def on_thinking():
    update_state(status="thinking")

def on_idle():
    update_state(status="idle")

def on_command(text, intent="conversation"):
    update_state(command=text, intent=intent, status="thinking")

def on_response(text, response_ms=0):
    update_state(response=text, response_ms=response_ms, status="speaking")

def on_emotion(emotion, presence=True):
    update_state(emotion=emotion, presence=presence)

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    start_server()
    print("Open http://localhost:5500 in Chrome")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Server stopped.")