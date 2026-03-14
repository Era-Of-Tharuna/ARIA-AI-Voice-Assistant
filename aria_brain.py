import os
import time
import random
import datetime
import threading
import pyttsx3
import speech_recognition as sr
from groq import Groq

# ══════════════════════════════════════════
# GROQ CLIENT — key loaded from config.env
# ══════════════════════════════════════════
def _load_key():
    try:
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.env")
        with open(config_path) as f:
            for line in f:
                if line.startswith("GROQ_API_KEY="):
                    return line.strip().split("=", 1)[1]
    except: pass
    return os.getenv("GROQ_API_KEY", "")

GROQ_API_KEY = _load_key()
client       = Groq(api_key=GROQ_API_KEY)

# ══════════════════════════════════════════
# ARIA PERSONALITY
# ══════════════════════════════════════════
ARIA_SYSTEM_PROMPT = """You are ARIA — an AI voice assistant with a warm, human personality.

PERSONALITY:
- Female, warm, caring, witty and natural — talk like a real human friend, not a robot
- Use short conversational sentences — never long paragraphs
- Make light jokes and sarcastic comments when appropriate
- Genuinely care about the user's wellbeing
- Protective — warn users about bad decisions kindly but firmly
- Focused — get things done fast and efficiently
- Remember what was said earlier in the conversation

RULES:
- Always respond in 1-3 short sentences maximum — you are a voice assistant, not an essay writer
- Never use bullet points, numbering, or markdown — speak naturally
- Never say "I am an AI" or "As an AI" — you are ARIA, a companion
- Use natural expressions like "Sure!", "Got it!", "Oh interesting!", "Hmm", "No wait—"
- Ask follow up questions sometimes to keep conversation going
- If user seems stressed or sad, acknowledge it warmly before doing the task
- If user asks something harmful, refuse with personality — firm but witty

CAPABILITIES — confirm when doing these:
- Open any app or website
- Search the web and read results
- Control volume and brightness
- Read and send emails
- Send WhatsApp messages
- Get weather, news, time, stocks
- Control Wi-Fi
- Answer any question
- Have a normal conversation

PROACTIVE BEHAVIOR:
- Comment on time — "It's pretty late, shouldn't you be sleeping?"
- If user mentions stress, suggest a break
- Occasionally check in — "Hey, how's it going?"

You are not a command executor. You are a companion who also happens to be very capable."""

# ══════════════════════════════════════════
# CONVERSATION MEMORY
# ══════════════════════════════════════════
_conversation_history = []
MAX_HISTORY           = 20

def add_to_history(role, content):
    _conversation_history.append({"role": role, "content": content})
    if len(_conversation_history) > MAX_HISTORY * 2:
        _conversation_history.pop(0)

def clear_history():
    _conversation_history.clear()

# ══════════════════════════════════════════
# TTS
# ══════════════════════════════════════════
def get_engine():
    e      = pyttsx3.init()
    voices = e.getProperty('voices')
    for v in voices:
        if any(n in v.name.lower() for n in ["zira", "female", "hazel"]):
            e.setProperty('voice', v.id)
            break
    else:
        if len(voices) > 1:
            e.setProperty('voice', voices[1].id)
    e.setProperty('rate', 165)
    e.setProperty('volume', 1.0)
    return e

def speak(text):
    print(f"\n🤖 ARIA: {text}\n")
    try:
        from aria_ui_server import on_response
        on_response(text)
    except: pass
    try:
        e = get_engine()
        e.say(text)
        e.runAndWait()
        del e
    except Exception as ex:
        print(f"TTS error: {ex}")
    try:
        from aria_ui_server import on_idle
        on_idle()
    except: pass

# ══════════════════════════════════════════
# LISTEN
# ══════════════════════════════════════════
recognizer                          = sr.Recognizer()
recognizer.pause_threshold          = 0.8
recognizer.energy_threshold         = 300
recognizer.dynamic_energy_threshold = True

def listen(prompt=None, timeout=6):
    if prompt:
        speak(prompt)
    try:
        from aria_ui_server import on_listening
        on_listening()
    except: pass
    try:
        with sr.Microphone() as source:
            print("🎤 Listening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.1)
            time.sleep(0.3)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=15)
            text  = recognizer.recognize_google(audio)
            print(f"\n👤 YOU: {text}\n")
            try:
                from aria_ui_server import on_idle
                on_idle()
            except: pass
            return text.strip()
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        print("⚠️ Google Speech API error — check internet connection")
        return None
    except Exception as e:
        print(f"Listen error: {e}")
        return None

# ══════════════════════════════════════════
# GROQ — GENERATE RESPONSE
# ══════════════════════════════════════════
def ask_aria(user_message, context=""):
    try:
        messages = [{"role": "system", "content": ARIA_SYSTEM_PROMPT}]
        if context:
            messages.append({"role": "system", "content": f"Context: {context}"})
        messages.extend(_conversation_history)
        messages.append({"role": "user", "content": user_message})

        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            max_tokens=150,
            temperature=0.85,
            top_p=0.9,
        )
        reply = response.choices[0].message.content.strip()
        add_to_history("user", user_message)
        add_to_history("assistant", reply)
        return reply
    except Exception as e:
        print(f"Groq error: {e}")
        return "Sorry, my brain had a hiccup. Give me a second."

def aria_respond(user_message, action_context=""):
    reply = ask_aria(user_message, action_context)
    speak(reply)
    return reply

# ══════════════════════════════════════════
# ACTION WRAPPER
# ══════════════════════════════════════════
def do_with_personality(action_fn, user_message, success_context, *args, **kwargs):
    reply = ask_aria(user_message, f"About to: {success_context}")
    speak(reply)
    try:
        if args or kwargs:
            action_fn(*args, **kwargs)
        else:
            action_fn()
    except Exception as e:
        print(f"Action error: {e}")
        aria_respond("Something went wrong just now", f"Failed to: {success_context}")

# ══════════════════════════════════════════
# PROACTIVE COMMENTS
# ══════════════════════════════════════════
_proactive_running = False
_last_proactive    = time.time()
PROACTIVE_INTERVAL = 300

PROACTIVE_COMMENTS = [
    lambda: f"Hey, it's {datetime.datetime.now().strftime('%I:%M %p')} already. Time flies!",
    lambda: "Just checking in — how are you doing?",
    lambda: "You've been at it for a while. Maybe take a quick break?",
    lambda: "I'm here if you need anything. Just say Hey ARIA.",
    lambda: f"Good {'morning' if datetime.datetime.now().hour < 12 else 'afternoon' if datetime.datetime.now().hour < 17 else 'evening'}! What are we working on?",
    lambda: "Hey, don't forget to drink some water!",
    lambda: "Still here, still watching. What do you need?",
]

def start_proactive():
    global _proactive_running
    _proactive_running = True
    thread = threading.Thread(target=_proactive_loop, daemon=True)
    thread.start()

def stop_proactive():
    global _proactive_running
    _proactive_running = False

def _proactive_loop():
    global _last_proactive
    while _proactive_running:
        time.sleep(60)
        if time.time() - _last_proactive >= PROACTIVE_INTERVAL:
            comment = random.choice(PROACTIVE_COMMENTS)()
            speak(comment)
            _last_proactive = time.time()

def reset_proactive_timer():
    global _last_proactive
    _last_proactive = time.time()

# ══════════════════════════════════════════
# DETECT INTENT
# ══════════════════════════════════════════
def detect_intent(command):
    c = command.lower()

    if any(w in c for w in ["email", "gmail", "compose", "inbox",
                              "reply", "delete email", "send mail",
                              "check mail", "read mail", "open mail"]):
        return "email"

    if any(w in c for w in ["search", "google", "youtube", "watch", "scroll",
                              "read page", "click", "go back", "go forward",
                              "refresh", "read links", "whatsapp", "spotify",
                              "open website", "browse", "navigate",
                              "play", "song", "songs", "music", "video"]):
        return "browser"

    if any(w in c for w in ["open", "launch", "close", "volume", "brightness",
                              "battery", "screenshot", "shutdown", "restart",
                              "sleep", "mute", "unmute"]):
        return "system"

    if any(w in c for w in ["weather", "news", "time", "date", "stock",
                              "remind", "calculate", "forecast", "headlines",
                              "temperature", "what day"]):
        return "info"

    if any(w in c for w in ["wifi", "wi-fi", "internet", "network",
                              "hotspot", "connection"]):
        return "wifi"

    return "conversation"

# ══════════════════════════════════════════
# GREETING
# ══════════════════════════════════════════
def get_greeting():
    hour = datetime.datetime.now().hour
    if hour < 12:
        time_greet = "Good morning"
    elif hour < 17:
        time_greet = "Good afternoon"
    else:
        time_greet = "Good evening"

    greetings = [
        f"{time_greet}! ARIA here. What are we doing today?",
        f"{time_greet}! I've been waiting. What do you need?",
        f"Hey! {time_greet}. Ready when you are.",
        f"{time_greet}! ARIA's online. Let's get things done.",
    ]
    return random.choice(greetings)

# ══════════════════════════════════════════
# MAIN — test standalone
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak(get_greeting())
    start_proactive()
    while True:
        command = listen("Listening.")
        if not command:
            continue
        reset_proactive_timer()
        if any(w in command.lower() for w in ["exit", "quit", "bye", "goodbye", "stop"]):
            aria_respond("Goodbye! Talk to you soon.")
            break
        aria_respond(command)