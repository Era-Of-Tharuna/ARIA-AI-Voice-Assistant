import os
import time
import json
import random
import datetime
import threading
import pyttsx3
import speech_recognition as sr
from groq import Groq

# ══════════════════════════════════════════
# LOAD API KEY
# ══════════════════════════════════════════
def _load_key():
    try:
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.env")
        with open(config_path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith("GROQ_API_KEY="):
                    return line.split("=", 1)[1].strip()
    except: pass
    return os.getenv("GROQ_API_KEY", "")

GROQ_API_KEY = _load_key()
client = Groq(api_key=GROQ_API_KEY)

# ══════════════════════════════════════════
# MEMORY
# ══════════════════════════════════════════
_MEMORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aria_memory.json")

def _load_memory():
    try:
        with open(_MEMORY_FILE, encoding='utf-8') as f:
            return json.load(f)
    except:
        return {"user_name": "", "preferences": {}}

def _save_memory(mem):
    try:
        with open(_MEMORY_FILE, "w", encoding='utf-8') as f:
            json.dump(mem, f, indent=2)
    except: pass

memory = _load_memory()

# ══════════════════════════════════════════
# SYSTEM PROMPT
# ══════════════════════════════════════════
SYSTEM_PROMPT = """You are ARIA — a warm, caring AI voice assistant for blind and visually impaired users.

PERSONALITY:
- Warm, friendly, natural — talk like a real human friend
- Keep responses SHORT — 1-2 sentences only (this is voice output)
- Never use bullet points or markdown — speak naturally
- Never say "I am an AI" — you are ARIA
- Use natural expressions: "Sure!", "Got it!", "There you go!"
- After every action, tell user what they can do next
- If user seems sad or stressed, acknowledge it warmly first

CAPABILITIES:
- Open any app or website
- Search web, play YouTube, read emails
- Control volume, brightness, system
- Get weather, news, time, stocks
- Answer any question"""

# ══════════════════════════════════════════
# CONVERSATION HISTORY
# ══════════════════════════════════════════
_history = []

def add_to_history(role, content):
    _history.append({"role": role, "content": content})
    if len(_history) > 20:
        _history.pop(0)

# ══════════════════════════════════════════
# TTS
# ══════════════════════════════════════════
_tts_lock = threading.Lock()

def speak(text):
    if not text:
        return
    print(f"\n🤖 ARIA: {text}\n")
    try:
        from aria_ui_server import on_response
        on_response(text)
    except: pass
    if _tts_lock.acquire(blocking=False):
        try:
            e = pyttsx3.init()
            voices = e.getProperty('voices')
            for v in voices:
                if any(n in v.name.lower() for n in ["zira","female","hazel"]):
                    e.setProperty('voice', v.id)
                    break
            else:
                if len(voices) > 1:
                    e.setProperty('voice', voices[1].id)
            e.setProperty('rate', 160)
            e.setProperty('volume', 1.0)
            e.say(text)
            e.runAndWait()
            del e
        except Exception as ex:
            if "run loop" not in str(ex).lower():
                print(f"TTS error: {ex}")
        finally:
            _tts_lock.release()
    else:
        time.sleep(1.5)
        try:
            e = pyttsx3.init()
            e.setProperty('rate', 160)
            e.say(text)
            e.runAndWait()
            del e
        except: pass
    try:
        from aria_ui_server import on_idle
        on_idle()
    except: pass

# ══════════════════════════════════════════
# LISTEN
# ══════════════════════════════════════════
recognizer = sr.Recognizer()
recognizer.pause_threshold = 0.6
recognizer.energy_threshold = 200
recognizer.dynamic_energy_threshold = True

def _get_best_mic():
    try:
        mics = sr.Microphone.list_microphone_names()
        for i, m in enumerate(mics):
            if any(p in m.lower() for p in ["array","microphone array","built-in","internal","intel"]):
                return i
    except: pass
    return None

_mic_index = _get_best_mic()

def listen(prompt=None, timeout=6):
    if prompt:
        speak(prompt)
    try:
        from aria_ui_server import on_listening
        on_listening()
    except: pass
    try:
        mic = sr.Microphone(device_index=_mic_index) if _mic_index is not None else sr.Microphone()
        with mic as source:
            print("🎤 Listening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.3)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=15)
            text = recognizer.recognize_google(audio)
            print(f"\n👤 YOU: {text}\n")
            return text.strip()
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        print("⚠️  Google STT error")
        return None
    except Exception as e:
        print(f"Listen error: {e}")
        return None

# ══════════════════════════════════════════
# GROQ
# ══════════════════════════════════════════
def ask_aria(user_message, context=""):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if context:
        messages.append({"role": "system", "content": f"Context: {context}"})
    if memory.get("user_name"):
        messages.append({"role": "system", "content": f"User's name is {memory['user_name']}."})
    messages.extend(_history)
    messages.append({"role": "user", "content": user_message})
    for attempt in range(2):
        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=messages,
                max_tokens=80,
                temperature=0.8,
            )
            reply = response.choices[0].message.content.strip()
            add_to_history("user", user_message)
            add_to_history("assistant", reply)
            return reply
        except Exception as e:
            print(f"Groq error (attempt {attempt+1}): {e}")
            if attempt == 0:
                time.sleep(2)
    return "Sorry, I had a connection issue. Try again!"

def aria_respond(user_message, context=""):
    reply = ask_aria(user_message, context)
    speak(reply)
    return reply

# ══════════════════════════════════════════
# PROACTIVE (disabled — timer only)
# ══════════════════════════════════════════
_last_proactive = time.time()
PROACTIVE_INTERVAL = 1800

def reset_proactive_timer():
    global _last_proactive
    _last_proactive = time.time()

def start_proactive():
    pass  # disabled

def stop_proactive():
    pass

# ══════════════════════════════════════════
# DAILY BRIEFING
# ══════════════════════════════════════════
def give_daily_briefing():
    hour = datetime.datetime.now().hour
    g = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
    speak(f"{g}! Here's your daily briefing.")
    try:
        from info_services import get_weather, get_news
        get_weather("Chennai")
        time.sleep(0.5)
        get_news("top")
    except Exception as e:
        print(f"Briefing error: {e}")
    speak("That's your briefing. What shall we do today?")

# ══════════════════════════════════════════
# INTENT DETECTION
# ══════════════════════════════════════════
def detect_intent(command):
    c = command.lower()
    if any(w in c for w in ["email","gmail","compose","inbox","reply","send mail","check mail","read mail"]):
        return "email"
    if any(w in c for w in ["search","youtube","watch","play","scroll","read page","click","go back",
                              "go forward","refresh","whatsapp","spotify","browse","navigate",
                              "song","songs","music","video","summarize","summary","github","gemini"]):
        return "browser"
    if any(w in c for w in ["open","launch","close","volume","brightness","battery","screenshot",
                              "shutdown","restart","sleep","mute","unmute"]):
        return "system"
    if any(w in c for w in ["weather","news","time","date","stock","remind","calculate","forecast",
                              "headlines","temperature","briefing","joke","fun fact","define","convert","note"]):
        return "info"
    if any(w in c for w in ["wifi","wi-fi","internet","network","hotspot","speed test"]):
        return "wifi"
    return "conversation"

# ══════════════════════════════════════════
# GREETING
# ══════════════════════════════════════════
def get_greeting():
    hour = datetime.datetime.now().hour
    name = memory.get("user_name", "")
    name_part = f", {name}" if name else ""
    if hour < 12:
        g = "Good morning"
    elif hour < 17:
        g = "Good afternoon"
    else:
        g = "Good evening"
    greetings = [
        f"{g}{name_part}! ARIA here. What are we doing today?",
        f"Hey{name_part}! {g}. Ready when you are.",
        f"{g}{name_part}! ARIA's online. Let's get things done.",
    ]
    return random.choice(greetings)

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak(get_greeting())
    while True:
        command = listen()
        if not command:
            continue
        reset_proactive_timer()
        if any(w in command.lower() for w in ["exit","quit","bye","stop"]):
            speak("Goodbye!")
            break
        aria_respond(command)