import cv2
import threading
import time
import base64
import numpy as np
from deepface import DeepFace
from aria_brain import speak, GROQ_API_KEY

# State
_current_emotion  = "neutral"
_face_count       = 0
_analysis_running = False
_analysis_lock    = threading.Lock()
_last_analysis    = 0
ANALYSIS_INTERVAL = 3.0

EMOTION_COLORS = {
    "happy":   (0,255,100), "sad":     (255,100,100),
    "angry":   (0,0,255),   "neutral": (200,200,200),
    "fear":    (0,165,255), "surprise":(0,255,255),
    "disgust": (128,0,128),
}

# ══════════════════════════════════════════
# DEEPFACE ANALYSIS
# ══════════════════════════════════════════
def run_analysis(frame):
    global _analysis_running, _current_emotion, _face_count
    try:
        small = cv2.resize(frame, (320, 240))
        results = DeepFace.analyze(small, actions=["emotion"],
            enforce_detection=False, silent=True, detector_backend="opencv")
        if results:
            emotion = results[0].get("dominant_emotion", "neutral")
            conf    = results[0].get("face_confidence", 0.0)
            with _analysis_lock:
                if conf > 0.60:
                    _current_emotion = emotion
                _face_count = len(results)
            try:
                from aria_ui_server import on_emotion
                on_emotion(emotion, conf > 0.60)
            except: pass
    except Exception as e:
        print(f"DeepFace error: {e}")
    finally:
        _analysis_running = False

# ══════════════════════════════════════════
# STREAM TO DASHBOARD
# ══════════════════════════════════════════
def stream_frame(frame):
    try:
        _, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 55])
        b64 = base64.b64encode(buf).decode('utf-8')
        from aria_ui_server import update_frame
        update_frame(b64)
    except: pass

# ══════════════════════════════════════════
# OBJECT DETECTION — on demand only
# ══════════════════════════════════════════
def detect_objects(frame=None, speak_result=True):
    if frame is None:
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        cap.release()
        if not ret:
            speak("Camera not available.")
            return []
    IMPORTANT = {"person","bottle","cup","cell phone","laptop","book","bag",
                 "backpack","chair","keyboard","mouse","clock","apple","cat","dog"}
    try:
        from ultralytics import YOLO
        model = YOLO("yolov5nu.pt")
        small = cv2.resize(frame, (320, 320))
        results = model(small, verbose=False, conf=0.4, imgsz=320)
        detected = set()
        for r in results:
            for box in r.boxes:
                label = model.names[int(box.cls[0])].lower()
                if label in IMPORTANT:
                    detected.add(label)
        if not detected:
            if speak_result: speak("I don't see anything notable right now.")
            return []
        obj_list = list(detected)
        if len(obj_list) == 1: desc = obj_list[0]
        elif len(obj_list) == 2: desc = f"{obj_list[0]} and {obj_list[1]}"
        else: desc = ", ".join(obj_list[:-1]) + f" and {obj_list[-1]}"
        if speak_result: speak(f"I can see {desc} in front of you.")
        return obj_list
    except ImportError:
        speak("Install ultralytics to enable object detection.")
        return []
    except Exception as e:
        print(f"YOLO error: {e}")
        return []

# ══════════════════════════════════════════
# OCR — on demand only
# ══════════════════════════════════════════
def read_text_from_frame(frame=None):
    if frame is None:
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        cap.release()
        if not ret:
            speak("Camera not available.")
            return
    try:
        import pytesseract
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        enhanced = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
        text = pytesseract.image_to_string(enhanced).strip()
        if text and len(text) > 3:
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            speak(f"I can read: {' '.join(lines)[:300]}")
        else:
            speak("I can't see any clear text. Hold it closer.")
    except Exception as e:
        speak("Sorry, couldn't read the text.")
        print(f"OCR error: {e}")

# ══════════════════════════════════════════
# MAIN LOOP — visible camera window
# ══════════════════════════════════════════
def start_vision():
    global _analysis_running, _last_analysis
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)
    if not cap.isOpened():
        print("⚠️  Camera not found.")
        return
    print("✅ Vision window open — Press Q to quit")
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            time.sleep(0.5)
            continue
        frame_count += 1
        now = time.time()
        # DeepFace every 3 seconds
        if now - _last_analysis > ANALYSIS_INTERVAL and not _analysis_running:
            _analysis_running = True
            _last_analysis = now
            threading.Thread(target=run_analysis, args=(frame.copy(),), daemon=True).start()
        # Stream to dashboard every 8 frames
        if frame_count % 8 == 0:
            threading.Thread(target=stream_frame, args=(frame.copy(),), daemon=True).start()
        # Draw UI
        with _analysis_lock:
            emo = _current_emotion
            cnt = _face_count
        color = EMOTION_COLORS.get(emo, (200,200,200))
        cv2.rectangle(frame, (0,0), (640,55), (15,15,25), -1)
        cv2.putText(frame, f"Emotion: {emo.upper()}", (10,35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
        cv2.putText(frame, f"People: {cnt}", (380,35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200,200,255), 2)
        cv2.circle(frame, (600,28), 8, (0,255,0) if cnt>0 else (0,0,255), -1)
        cv2.rectangle(frame, (0,455), (640,480), (15,15,25), -1)
        cv2.putText(frame, "ARIA Vision  |  Press Q to quit", (10,472),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100,100,150), 1)
        cv2.imshow("ARIA Vision", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()

def start_vision_background():
    global _vision_thread
    _vision_thread = threading.Thread(target=start_vision, daemon=True)
    _vision_thread.start()

_vision_thread = None

if __name__ == "__main__":
    start_vision()