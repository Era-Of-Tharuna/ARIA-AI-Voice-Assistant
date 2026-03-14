import time
import threading
import speech_recognition as sr
from aria_brain import speak

# ══════════════════════════════════════════
# WAKE WORD LISTENER
# Always listening in background for "Hey ARIA"
# ══════════════════════════════════════════
recognizer   = sr.Recognizer()
_wake_active = False
_callback    = None  # function to call when wake word detected

WAKE_WORDS = [
    "hey aria", "aria", "hey arya", "arya",
    "ok aria", "okay aria", "hi aria"
]

def set_wake_callback(fn):
    """Set the function to call when wake word is detected."""
    global _callback
    _callback = fn

def _wake_listen_loop():
    global _wake_active
    while _wake_active:
        try:
            with sr.Microphone() as source:
                recognizer.energy_threshold         = 250
                recognizer.dynamic_energy_threshold = True
                recognizer.adjust_for_ambient_noise(source, duration=0.1)
                audio = recognizer.listen(source, timeout=3, phrase_time_limit=3)
                text  = recognizer.recognize_google(audio).lower().strip()
                print(f"[Wake listener heard]: {text}")
                if any(w in text for w in WAKE_WORDS):
                    print("✅ Wake word detected!")
                    if _callback:
                        _callback()
        except sr.WaitTimeoutError:
            pass  # no speech — keep listening
        except sr.UnknownValueError:
            pass  # couldn't understand — keep listening
        except Exception as e:
            print(f"Wake word error: {e}")
            time.sleep(1)

def start_wake_word():
    global _wake_active
    if _wake_active:
        return
    _wake_active = True
    thread = threading.Thread(target=_wake_listen_loop, daemon=True)
    thread.start()
    print("🎤 Wake word listener running in background...")

def stop_wake_word():
    global _wake_active
    _wake_active = False
    print("Wake word listener stopped.")

def is_wake_active():
    return _wake_active

# ══════════════════════════════════════════
# MAIN — test wake word standalone
# ══════════════════════════════════════════
if __name__ == "__main__":
    def on_wake():
        speak("Yes? I'm listening. How can I help you?")

    set_wake_callback(on_wake)
    start_wake_word()
    speak("Say Hey ARIA to test the wake word. Say stop to exit.")

    recognizer2 = sr.Recognizer()
    while True:
        try:
            with sr.Microphone() as source:
                audio = recognizer2.listen(source, timeout=5, phrase_time_limit=5)
                text  = recognizer2.recognize_google(audio).lower()
                if any(w in text for w in ["stop", "exit", "bye"]):
                    stop_wake_word()
                    break
        except:
            pass