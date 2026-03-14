import cv2
import threading
import time
import random
import numpy as np
from deepface import DeepFace
from groq import Groq
from aria_brain import speak, listen, reset_proactive_timer, GROQ_API_KEY

# ══════════════════════════════════════════
# STATE
# ══════════════════════════════════════════
last_emotion         = None
last_trigger_time    = 0
COOLDOWN             = 35
is_responding        = False
is_listening         = False
emotion_counts       = {}
conversation_history = []

# presence tracking
human_present        = False
last_present_time    = 0
absence_notified     = False
presence_notified    = False

# analysis runs in background thread — never blocks camera
analysis_result      = {"emotion": "neutral", "face_found": False}
analysis_lock        = threading.Lock()
analysis_running     = False

# ══════════════════════════════════════════
# VISION SYSTEM PROMPT
# ══════════════════════════════════════════
VISION_PROMPT = """You are ARIA — a real human companion, not a robot or AI.
You are watching your friend through a camera and reacting naturally to what you see.

RULES:
- Maximum 1-2 short sentences. Never more.
- Talk like a real friend — casual, warm, sometimes funny
- Use natural expressions: "Hey!", "Aww", "Oh no", "Wait—", "Seriously?", "Come on"
- React to emotions genuinely — don't just describe what you see
- Ask follow-up questions sometimes to keep the conversation going
- Never say "I notice you look..." — just react naturally like a human would
- Never mention you are an AI, camera, or system"""

# ══════════════════════════════════════════
# GROQ CLIENT — key from aria_brain
# ══════════════════════════════════════════
_groq_client = Groq(api_key=GROQ_API_KEY)

def get_vision_response(user_input=None, emotion=None, context=""):
    global is_responding, conversation_history
    is_responding = True
    try:
        if user_input:
            content = f"User said: '{user_input}'"
            if emotion:
                content += f" They look {emotion} right now."
        else:
            content = f"Situation: {context}"

        conversation_history.append({'role': 'user', 'content': content})
        if len(conversation_history) > 12:
            conversation_history = conversation_history[-12:]

        messages = [{'role': 'system', 'content': VISION_PROMPT}] + conversation_history

        response = _groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            max_tokens=80,
            temperature=0.9,
        )
        reply = response.choices[0].message.content.strip()
        for phrase in ["I notice", "I can see", "You appear", "You seem to be", "It looks like"]:
            reply = reply.replace(phrase, "").strip()

        conversation_history.append({'role': 'assistant', 'content': reply})
        speak(reply)
        reset_proactive_timer()

        time.sleep(0.3)
        t = threading.Thread(target=handle_user_reply, args=(emotion,))
        t.daemon = True
        t.start()

    except Exception as e:
        print(f"Vision Groq error: {e}")
    finally:
        is_responding = False

# ══════════════════════════════════════════
# USER REPLY HANDLER
# ══════════════════════════════════════════
def handle_user_reply(emotion):
    global is_listening
    if is_listening:
        return
    is_listening = True
    try:
        user_text = listen(timeout=5)
        if user_text:
            reset_proactive_timer()
            t = threading.Thread(
                target=get_vision_response,
                args=(user_text, emotion, "")
            )
            t.daemon = True
            t.start()
    except:
        pass
    finally:
        is_listening = False

# ══════════════════════════════════════════
# BACKGROUND DEEPFACE ANALYSIS
# ══════════════════════════════════════════
def run_analysis(frame):
    global analysis_running
    try:
        result = DeepFace.analyze(
            frame,
            actions=['emotion'],
            enforce_detection=False,
            silent=True,
            detector_backend='opencv'
        )
        emotion    = result[0]['dominant_emotion']
        face_conf  = result[0]['face_confidence']
        face_found = face_conf > 0.5

        with analysis_lock:
            analysis_result['emotion']    = emotion
            analysis_result['face_found'] = face_found

    except Exception as e:
        with analysis_lock:
            analysis_result['face_found'] = False
        print(f"Analysis error: {e}")
    finally:
        analysis_running = False

# ══════════════════════════════════════════
# PRESENCE DETECTION
# ══════════════════════════════════════════
_prev_gray = None

def detect_presence(frame):
    global _prev_gray
    gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray  = cv2.GaussianBlur(gray, (21, 21), 0)
    if _prev_gray is None:
        _prev_gray = gray
        return False
    diff   = cv2.absdiff(_prev_gray, gray)
    thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)[1]
    motion = np.sum(thresh) / 255
    _prev_gray = gray
    return motion > 500

# ══════════════════════════════════════════
# CONTEXT BUILDER
# ══════════════════════════════════════════
def build_context(emotion, count):
    contexts = {
        "happy":    ["The user is smiling and looks really happy.",
                     "The user looks cheerful and in a great mood."],
        "sad":      ["The user looks sad or a bit down.",
                     "The user looks upset about something."],
        "angry":    ["The user looks frustrated or annoyed.",
                     "The user looks irritated about something."],
        "neutral":  ["The user looks focused and calm, staring at the screen.",
                     "The user looks zoned out — maybe tired or deep in thought."],
        "fear":     ["The user looks anxious or nervous.",
                     "The user looks worried about something."],
        "surprise": ["The user looks genuinely shocked or surprised.",
                     "Something clearly caught the user off guard."],
        "disgust":  ["The user looks uncomfortable or grossed out.",
                     "The user looks like something is bothering them."],
    }
    if count >= 3:
        persistent = {
            "sad":     "The user has been looking sad for several minutes. They might need some support.",
            "angry":   "The user has been frustrated for a while now. They might need to vent.",
            "neutral": "The user has been staring blankly for a while — possibly tired or bored.",
            "happy":   "The user has been smiling for a while. Something is clearly going well for them.",
            "fear":    "The user has looked anxious for several minutes. They seem worried.",
        }
        return persistent.get(emotion, random.choice(contexts.get(emotion, ["The user is there."])))
    return random.choice(contexts.get(emotion, ["The user is there."]))

# ══════════════════════════════════════════
# PRESENCE RESPONSES
# ══════════════════════════════════════════
PRESENCE_GREETINGS = [
    "Hey, there you are! What's up?",
    "Oh hey! You're back.",
    "Hey! Glad you're here. What are we doing?",
    "There you are! I was waiting.",
]
ABSENCE_COMMENTS = [
    "Hello? Did you step away?",
    "Hey, where'd you go?",
    "I'm still here whenever you're back!",
]

# ══════════════════════════════════════════
# MAIN VISION LOOP
# ══════════════════════════════════════════
def start_vision():
    global last_emotion, last_trigger_time, is_responding, emotion_counts
    global human_present, last_present_time, absence_notified, presence_notified
    global analysis_running

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)

    if not cap.isOpened():
        speak("Camera not found. Vision module is off.")
        return

    print("\n✅ ARIA Vision is ON. Press Q to quit.\n")
    speak(random.choice(PRESENCE_GREETINGS))

    frame_count     = 0
    current_emotion = "neutral"
    face_found      = False

    while True:
        ret, frame = cap.read()

        if not ret or frame is None:
            speak("Hey, I think something happened to the camera. Can you check?")
            time.sleep(3)
            cap.release()
            time.sleep(1)
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                speak("Camera is still not working. I'll be here when it's back.")
                break
            continue

        mean_brightness = np.mean(frame)
        if mean_brightness < 10:
            cv2.putText(frame, "Camera covered?", (10, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
            if not is_responding:
                speak("Hey, is something covering the camera? I can't see anything.")
                time.sleep(10)

        frame_count += 1

        if frame_count % 15 == 0:
            motion = detect_presence(frame)
            if motion:
                last_present_time = time.time()
                if not human_present:
                    human_present    = True
                    absence_notified = False
                    if presence_notified:
                        t = threading.Thread(
                            target=speak,
                            args=(random.choice(PRESENCE_GREETINGS),))
                        t.daemon = True
                        t.start()
                    presence_notified = True
            else:
                if human_present and time.time() - last_present_time > 15:
                    human_present = False
                    if not absence_notified and not is_responding:
                        absence_notified = True
                        t = threading.Thread(
                            target=speak,
                            args=(random.choice(ABSENCE_COMMENTS),))
                        t.daemon = True
                        t.start()

        if frame_count % 90 == 0 and not analysis_running and human_present:
            analysis_running = True
            frame_copy = frame.copy()
            t = threading.Thread(target=run_analysis, args=(frame_copy,))
            t.daemon = True
            t.start()

        with analysis_lock:
            current_emotion = analysis_result['emotion']
            face_found      = analysis_result['face_found']

        if face_found and not is_responding and not is_listening:
            current_time = time.time()
            if current_emotion == last_emotion:
                emotion_counts[current_emotion] = \
                    emotion_counts.get(current_emotion, 0) + 1
            else:
                emotion_counts = {current_emotion: 1}
            count = emotion_counts.get(current_emotion, 1)
            should_respond = (
                current_emotion != last_emotion or
                current_time - last_trigger_time > COOLDOWN
            )
            if should_respond and frame_count % 90 == 0:
                last_emotion      = current_emotion
                last_trigger_time = current_time
                context           = build_context(current_emotion, count)
                t = threading.Thread(
                    target=get_vision_response,
                    args=(None, current_emotion, context))
                t.daemon = True
                t.start()

        # ── DISPLAY UI ──
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (640, 55), (10, 10, 10), -1)
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

        emotion_color = {
            "happy": (0, 255, 100), "sad": (255, 100, 100),
            "angry": (0, 0, 255),   "neutral": (200, 200, 200),
            "fear": (255, 165, 0),  "surprise": (255, 255, 0),
            "disgust": (128, 0, 128)
        }.get(current_emotion, (200, 200, 200))

        cv2.putText(frame, f"Emotion: {current_emotion.upper()}",
                    (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.85, emotion_color, 2)

        presence_text  = "Present" if human_present else "Away"
        presence_color = (0, 255, 0) if human_present else (0, 0, 255)
        cv2.circle(frame, (580, 20), 8, presence_color, -1)
        cv2.putText(frame, presence_text, (500, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, presence_color, 2)

        if is_responding:
            status = "ARIA: Speaking..."
            color  = (0, 200, 255)
        elif is_listening:
            status = "ARIA: Listening..."
            color  = (255, 200, 0)
        else:
            status = "ARIA: Watching..."
            color  = (180, 180, 180)

        cv2.putText(frame, status, (10, 470),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        cv2.putText(frame, "Press Q to quit", (460, 470),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (120, 120, 120), 1)

        cv2.imshow("ARIA - Vision", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    speak("Alright, closing camera. Catch you later!")

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    start_vision()