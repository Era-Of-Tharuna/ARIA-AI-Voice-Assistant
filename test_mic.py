import speech_recognition as sr

print("Testing microphone...")
print(f"Available mics: {sr.Microphone.list_microphone_names()}")

r = sr.Recognizer()
try:
    with sr.Microphone() as source:
        print("✅ Microphone opened successfully")
        print("Adjusting for noise...")
        r.adjust_for_ambient_noise(source, duration=1)
        print("✅ Noise adjustment done")
        print("Say something now...")
        audio = r.listen(source, timeout=5, phrase_time_limit=5)
        print("✅ Audio captured")
        text = r.recognize_google(audio)
        print(f"✅ You said: {text}")
except sr.WaitTimeoutError:
    print("⚠️ No speech detected — microphone works but nothing heard")
except Exception as e:
    print(f"❌ Microphone error: {type(e).__name__}: {e}")