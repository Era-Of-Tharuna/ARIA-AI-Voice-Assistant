import json
import time
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

state = {
    "status": "idle", "emotion": "neutral", "presence": True,
    "command": "", "response": "", "response_ms": 0,
    "intent": "conversation", "frame": ""
}
_lock = threading.Lock()

def update_state(**kwargs):
    with _lock:
        state.update(kwargs)

def update_frame(frame_b64):
    with _lock:
        state["frame"] = frame_b64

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

        elif self.path == '/frame':
            with _lock:
                frame_data = state.get("frame", "")
            if frame_data:
                try:
                    import base64
                    img_bytes = base64.b64decode(frame_data)
                    self.send_response(200)
                    self.send_header('Content-Type', 'image/jpeg')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.send_header('Content-Length', len(img_bytes))
                    self.end_headers()
                    self.wfile.write(img_bytes)
                except:
                    self.send_response(204)
                    self.end_headers()
            else:
                self.send_response(204)
                self.end_headers()

        elif self.path in ['/', '/index.html']:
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
        pass

    def handle_error(self, request, client_address):
        pass

def start_server(port=5500):
    server = HTTPServer(('localhost', port), ARIAHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"✅ UI Server running at http://localhost:{port}")
    return server

def on_listening():  update_state(status="listening")
def on_speaking(t):  update_state(status="speaking", response=t)
def on_thinking():   update_state(status="thinking")
def on_idle():       update_state(status="idle")
def on_command(t, intent="conversation"): update_state(command=t, intent=intent, status="thinking")
def on_response(t, ms=0): update_state(response=t, response_ms=ms, status="speaking")
def on_emotion(emotion, presence=True): update_state(emotion=emotion, presence=presence)

if __name__ == "__main__":
    start_server()
    print("Open http://localhost:5500 in Chrome")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Server stopped.")