import os
import time
import threading
import subprocess

print("Loading aria_brain...")
from aria_brain import (speak, listen, aria_respond, ask_aria,
    reset_proactive_timer, detect_intent, get_greeting,
    give_daily_briefing, memory, _save_memory)
print("✅ aria_brain loaded")

print("Loading system...")
from system import handle_system_command
print("✅ system loaded")

print("Loading browser...")
from browser import handle_browser_command, close_driver as close_browser
print("✅ browser loaded")

print("Loading gmail_handler...")
from gmail_handler import handle_gmail_command
print("✅ gmail loaded")

print("Loading info_services...")
from info_services import handle_info_command
print("✅ info loaded")

print("Loading wifi_control...")
from wifi_control import handle_wifi_command
print("✅ wifi loaded")

print("Loading UI server...")
from aria_ui_server import start_server, on_command
print("✅ UI server loaded")

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def route_command(command):
    if not command:
        return True
    c = command.lower().strip()
    reset_proactive_timer()

    # Exit
    if any(w in c for w in ["exit aria","quit aria","bye aria","stop aria","shutdown aria"]):
        speak("Goodbye! Take care!")
        close_browser()
        return False

    # Remember name
    if any(w in c for w in ["my name is","call me","i am called"]):
        for phrase in ["my name is","call me","i am called"]:
            if phrase in c:
                name = c.split(phrase)[-1].strip().title()
                memory["user_name"] = name
                _save_memory(memory)
                speak(f"Got it! I'll call you {name} from now on.")
                return True

    # Daily briefing
    if any(w in c for w in ["daily briefing","morning briefing","briefing"]):
        give_daily_briefing()
        return True

    # Object detection
    if any(w in c for w in ["what do you see","detect objects","what can you see","what is in front"]):
        try:
            from vision import detect_objects
            detect_objects()
        except:
            speak("Object detection not available right now.")
        return True

    # Read text OCR
    if any(w in c for w in ["read text","read this paper","read the sign","ocr"]):
        try:
            from vision import read_text_from_frame
            read_text_from_frame()
        except:
            speak("Text reading not available right now.")
        return True

    # Help
    if any(w in c for w in ["what can you do","help me","your commands","capabilities"]):
        speak("I can open websites and apps, search Google, play YouTube, read emails, check weather and news, control volume and brightness, and much more. Just tell me what you need!")
        return True

    # Route by intent
    intent = detect_intent(c)
    print(f"[Intent]: {intent}")
    try:
        on_command(command, intent)
    except: pass

    if intent == "conversation":
        aria_respond(command)
        return True
    if intent == "info":
        if not handle_info_command(c):
            aria_respond(command)
        return True
    if intent == "wifi":
        if not handle_wifi_command(c):
            aria_respond(command)
        return True
    if intent == "browser":
        if not handle_browser_command(c):
            aria_respond(command)
        return True
    if intent == "email":
        if not handle_gmail_command(c):
            aria_respond(command)
        return True
    if intent == "system":
        if not handle_system_command(c):
            aria_respond(command)
        return True

    aria_respond(command)
    return True

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
def main():
    # Start UI server
    start_server(port=5500)

    # Open dashboard after 2s
    def open_dashboard():
        time.sleep(2)
        subprocess.Popen('start chrome "http://localhost:5500"', shell=True)
    threading.Thread(target=open_dashboard, daemon=True).start()

    # Start vision (camera window)
    try:
        from vision import start_vision_background
        start_vision_background()
        print("📷 Camera window opening...")
    except Exception as e:
        print(f"⚠️  Vision: {e}")

    # Greet
    speak(get_greeting())

    print("\n✅ ARIA is online!")
    print("🌐 Dashboard: http://localhost:5500\n")

    # Main loop
    while True:
        try:
            command = listen(timeout=10)
            if not command:
                continue
            result = route_command(command)
            if result is False:
                break
        except KeyboardInterrupt:
            speak("Shutting down. Goodbye!")
            close_browser()
            break
        except Exception as e:
            print(f"Error: {e}")
            continue

if __name__ == "__main__":
    main()