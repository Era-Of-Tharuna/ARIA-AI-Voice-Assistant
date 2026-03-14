import time
import random
import threading

print("Loading aria_brain...")
from aria_brain import (
    speak, listen, aria_respond, ask_aria,
    start_proactive, stop_proactive, reset_proactive_timer,
    detect_intent, get_greeting
)
print("✅ aria_brain loaded")

print("Loading system...")
from system import handle_system_command
print("✅ system loaded")

print("Loading browser...")
from browser import handle_browser_command, close_driver as close_browser
print("✅ browser loaded")

print("Loading gmail_handler...")
from gmail_handler import handle_gmail_command
print("✅ gmail_handler loaded")

print("Loading info_services...")
from info_services import handle_info_command
print("✅ info_services loaded")

print("Loading wifi_control...")
from wifi_control import handle_wifi_command
print("✅ wifi_control loaded")

print("Loading wake_word...")
from wake_word import start_wake_word, stop_wake_word, set_wake_callback
print("✅ wake_word loaded")

print("Loading UI server...")
from aria_ui_server import (
    start_server, on_listening, on_speaking,
    on_thinking, on_idle, on_command, on_response, on_emotion
)
print("✅ UI server loaded")

# ══════════════════════════════════════════
# PATCH aria_brain speak/listen to update UI
# ══════════════════════════════════════════
import aria_brain as _brain
_original_speak  = _brain.speak
_original_listen = _brain.listen

_response_start = [0]

def _ui_speak(text):
    ms = int((time.time() - _response_start[0]) * 1000) if _response_start[0] else 0
    on_response(text, ms)
    _original_speak(text)
    on_idle()

def _ui_listen(prompt=None, timeout=6):
    on_listening()
    result = _original_listen(prompt, timeout)
    if result:
        on_idle()
    return result

_brain.speak  = _ui_speak
_brain.listen = _ui_listen

# patch all modules to use updated speak/listen
import system, browser, gmail_handler, info_services, wifi_control, wake_word
for mod in [system, browser, gmail_handler, info_services, wifi_control, wake_word]:
    if hasattr(mod, 'speak'):  mod.speak  = _ui_speak
    if hasattr(mod, 'listen'): mod.listen = _ui_listen

# ══════════════════════════════════════════
# MASTER COMMAND ROUTER
# ══════════════════════════════════════════
def route_command(command):
    if not command:
        return True

    c = command.lower().strip()
    reset_proactive_timer()

    # ── Exit ──
    if any(w in c for w in ["exit aria","quit aria","bye aria","goodbye aria",
                              "stop aria","shutdown aria","turn off aria"]):
        speak("Goodbye! I'll be right here whenever you need me. Take care!")
        stop_proactive()
        stop_wake_word()
        close_browser()
        return False

    # ── Help ──
    if any(w in c for w in ["help","what can you do","your commands",
                              "what do you know","capabilities"]):
        aria_respond(command)
        return True

    # ── Detect intent ──
    intent = detect_intent(c)
    print(f"[Intent]: {intent}")
    on_command(command, intent)
    _response_start[0] = time.time()

    # ── Pure conversation ──
    if intent == "conversation":
        aria_respond(command)
        return True

    # ── Info ──
    if intent == "info":
        handled = handle_info_command(c)
        if not handled:
            aria_respond(command)
        return True

    # ── Wi-Fi ──
    if intent == "wifi":
        if any(w in c for w in ["off","disable","turn off"]):
            reply = ask_aria(command, "User wants to turn off WiFi — warn them nicely")
            speak(reply)
        handled = handle_wifi_command(c)
        if not handled:
            aria_respond(command)
        return True

    # ── Browser ──
    if intent == "browser":
        reply = ask_aria(command, f"About to help with: {command}. Short warm response.")
        speak(reply)
        handled = handle_browser_command(c)
        if not handled:
            aria_respond(command)
        return True

    # ── Email ──
    if intent == "email":
        reply = ask_aria(command, f"About to open Gmail for: {command}. Short warm response.")
        speak(reply)
        handled = handle_gmail_command(c)
        if not handled:
            aria_respond(command)
        return True

    # ── System ──
    if intent == "system":
        reply = ask_aria(command, f"About to handle: {command}. Short warm response.")
        speak(reply)
        handled = handle_system_command(c)
        if not handled:
            aria_respond(command)
        return True

    # ── Fallback ──
    aria_respond(command)
    return True

# ══════════════════════════════════════════
# WAKE WORD CALLBACK
# ══════════════════════════════════════════
def on_wake_word():
    responses = [
        "Yes? I'm here.",
        "Hey! What's up?",
        "I'm listening.",
        "You called?",
        "Right here. What do you need?"
    ]
    speak(random.choice(responses))

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
def main():
    # start UI server
    start_server(port=5500)

    # auto open UI in Chrome via localhost (needed for camera access)
    import subprocess
    subprocess.Popen('start chrome "http://localhost:5500"', shell=True)

    print("Starting ARIA...")
    speak(get_greeting())

    set_wake_callback(on_wake_word)
    start_proactive()

    print("\n✅ ARIA is fully online. Say anything!")
    print("🌐 Open aria_ui.html in Chrome to see the dashboard\n")

    while True:
        try:
            print("🎤 Listening for command...")
            command = listen(timeout=10)
            print(f"[Heard]: {command}")
            if not command:
                continue
            result = route_command(command)
            if result is False:
                print("\n👋 ARIA shutting down.\n")
                break
        except KeyboardInterrupt:
            print("\nStopping ARIA...")
            speak("Shutting down. Goodbye!")
            stop_proactive()
            stop_wake_word()
            break
        except Exception as e:
            print(f"❌ Main loop error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            continue

if __name__ == "__main__":
    main()