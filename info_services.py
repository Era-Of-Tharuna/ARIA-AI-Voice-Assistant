import os
import re
import time
import json
import datetime
import threading
import requests
from aria_brain import speak, listen, ask_aria, reset_proactive_timer

# ══════════════════════════════════════════
# TIME & DATE
# ══════════════════════════════════════════
def get_time():
    now  = datetime.datetime.now()
    hour = now.strftime("%I").lstrip("0")
    mins = now.strftime("%M")
    ampm = now.strftime("%p")
    if mins == "00":
        speak(f"It's {hour} {ampm}.")
    else:
        speak(f"It's {hour} {mins} {ampm}.")

def get_date():
    now  = datetime.datetime.now()
    day  = now.strftime("%A")
    date = now.strftime("%B %d, %Y").replace(" 0", " ")
    speak(f"Today is {day}, {date}.")

# ══════════════════════════════════════════
# WEATHER
# ══════════════════════════════════════════
def get_weather(city=None):
    if not city:
        city = listen("Which city?")
    if not city:
        city = "Chennai"
    try:
        speak(f"Getting weather for {city}.")
        url      = f"https://wttr.in/{city.replace(' ', '+')}?format=3"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            speak(f"Weather in {response.text.strip()}")
        else:
            speak(f"Sorry, couldn't get weather for {city}.")
    except requests.ConnectionError:
        speak("No internet connection.")
    except Exception as e:
        speak(f"Sorry, couldn't fetch weather.")
        print(f"Weather error: {e}")

def get_detailed_weather(city=None):
    if not city:
        city = listen("Which city?")
    if not city:
        city = "Chennai"
    try:
        url      = f"https://wttr.in/{city.replace(' ', '+')}?format=%l:+%C+%t+feels+like+%f+humidity+%h+wind+%w"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            speak(response.text.strip())
        else:
            speak(f"Sorry, couldn't get detailed weather for {city}.")
    except Exception as e:
        speak("Sorry, couldn't fetch detailed weather.")
        print(f"Detailed weather error: {e}")

# ══════════════════════════════════════════
# NEWS
# ══════════════════════════════════════════
def get_news(category="top"):
    try:
        speak(f"Getting {category} news.")
        rss_urls = {
            "top":      "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en",
            "tech":     "https://news.google.com/rss/search?q=technology&hl=en-IN&gl=IN&ceid=IN:en",
            "india":    "https://news.google.com/rss/search?q=india&hl=en-IN&gl=IN&ceid=IN:en",
            "sports":   "https://news.google.com/rss/search?q=sports&hl=en-IN&gl=IN&ceid=IN:en",
            "business": "https://news.google.com/rss/search?q=business&hl=en-IN&gl=IN&ceid=IN:en",
            "science":  "https://news.google.com/rss/search?q=science&hl=en-IN&gl=IN&ceid=IN:en",
        }
        url      = rss_urls.get(category.lower(), rss_urls["top"])
        response = requests.get(url, timeout=8)
        if response.status_code != 200:
            speak("Sorry, couldn't fetch news right now.")
            return

        titles = re.findall(r"<title><!\[CDATA\[(.*?)\]\]></title>", response.text)
        if not titles:
            titles = re.findall(r"<title>(.*?)</title>", response.text)
        titles = [t for t in titles if "Google News" not in t][:5]

        if not titles:
            speak("No news found right now.")
            return

        speak(f"Here are the top {len(titles)} {category} headlines.")
        for i, title in enumerate(titles, 1):
            speak(f"{i}. {title}")
            time.sleep(0.3)

    except requests.ConnectionError:
        speak("No internet connection.")
    except Exception as e:
        speak("Sorry, couldn't fetch news.")
        print(f"News error: {e}")

# ══════════════════════════════════════════
# STOCKS
# ══════════════════════════════════════════
def get_stock(symbol=None):
    if not symbol:
        symbol = listen("Which stock? Say a symbol like AAPL, TSLA, or RELIANCE.")
    if not symbol:
        speak("I didn't catch the stock symbol.")
        return
    symbol = symbol.upper().strip().replace(" ", "")
    try:
        speak(f"Getting stock price for {symbol}.")
        url      = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        headers  = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=8)
        data     = response.json()
        price    = data["chart"]["result"][0]["meta"]["regularMarketPrice"]
        currency = data["chart"]["result"][0]["meta"].get("currency", "USD")
        speak(f"{symbol} is currently at {price:.2f} {currency}.")
    except requests.ConnectionError:
        speak("No internet connection.")
    except (KeyError, IndexError, TypeError):
        speak(f"Couldn't find stock data for {symbol}. Check the symbol.")
    except Exception as e:
        speak(f"Sorry, couldn't fetch {symbol}.")
        print(f"Stock error: {e}")

# ══════════════════════════════════════════
# CALCULATOR
# ══════════════════════════════════════════
def calculate(expression=None):
    if not expression:
        expression = listen("What do you want to calculate?")
    if not expression:
        speak("I didn't catch that.")
        return
    try:
        expr = expression.lower()
        replacements = [
            ("plus", "+"), ("minus", "-"), ("times", "*"),
            ("multiplied by", "*"), ("divided by", "/"),
            ("divide by", "/"), ("divided", "/"),
            ("percent of", "* 0.01 *"), ("squared", "**2"),
            ("cubed", "**3"), ("power of", "**"),
            ("to the power of", "**"), (" ", ""),
        ]
        for word, symbol in replacements:
            expr = expr.replace(word, symbol)

        safe = re.sub(r"[^0-9+\-*/().**]", "", expr)
        if not safe:
            speak("Sorry, I couldn't understand that calculation.")
            return

        result = eval(safe)
        if isinstance(result, float) and result == int(result):
            result = int(result)
        elif isinstance(result, float):
            result = round(result, 4)

        speak(f"{expression} equals {result}.")
    except ZeroDivisionError:
        speak("You can't divide by zero!")
    except Exception as e:
        speak("Sorry, I couldn't calculate that.")
        print(f"Calculator error: {e}")

# ══════════════════════════════════════════
# SMART REMINDERS — with alarm at exact time
# ══════════════════════════════════════════
_REMINDERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reminders.json")
_reminders      = []
_reminder_thread_running = False

def _load_reminders():
    global _reminders
    try:
        with open(_REMINDERS_FILE) as f:
            data = json.load(f)
            # convert string times back to datetime
            for r in data:
                if r.get("alarm_time"):
                    r["alarm_time"] = datetime.datetime.fromisoformat(r["alarm_time"])
            _reminders = data
    except:
        _reminders = []

def _save_reminders():
    try:
        data = []
        for r in _reminders:
            entry = dict(r)
            if entry.get("alarm_time") and isinstance(entry["alarm_time"], datetime.datetime):
                entry["alarm_time"] = entry["alarm_time"].isoformat()
            data.append(entry)
        with open(_REMINDERS_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Save reminders error: {e}")

def set_reminder():
    reminder = listen("What should I remind you about?")
    if not reminder:
        speak("I didn't catch the reminder.")
        return

    # ask if they want a timed reminder
    when = listen("When should I remind you? Say a time like 5 PM or in 30 minutes, or say just save it.")
    alarm_time = None

    if when and "save" not in when.lower() and "just" not in when.lower():
        alarm_time = _parse_time(when)
        if alarm_time:
            formatted = alarm_time.strftime("%I:%M %p")
            speak(f"Got it! I'll remind you about '{reminder}' at {formatted}.")
        else:
            speak(f"Couldn't understand the time. Saving reminder without alarm.")
    else:
        speak(f"Got it. I'll remember: {reminder}.")

    _reminders.append({
        "text": reminder,
        "alarm_time": alarm_time,
        "done": False
    })
    _save_reminders()
    _start_reminder_thread()

def _parse_time(text):
    try:
        now = datetime.datetime.now()
        t   = text.lower()

        # in X minutes
        m = re.search(r'in\s+(\d+)\s+min', t)
        if m: return now + datetime.timedelta(minutes=int(m.group(1)))

        # in X hours
        m = re.search(r'in\s+(\d+)\s+hour', t)
        if m: return now + datetime.timedelta(hours=int(m.group(1)))

        # at X am/pm
        m = re.search(r'(\d+)(?::(\d+))?\s*(am|pm)', t)
        if m:
            hour = int(m.group(1))
            mins = int(m.group(2)) if m.group(2) else 0
            ampm = m.group(3)
            if "pm" in ampm and hour != 12: hour += 12
            if "am" in ampm and hour == 12: hour = 0
            result = now.replace(hour=hour, minute=mins, second=0, microsecond=0)
            if result < now:
                result += datetime.timedelta(days=1)
            return result

        # tomorrow
        if "tomorrow" in t:
            m = re.search(r'(\d+)(?::(\d+))?\s*(am|pm)', t)
            if m:
                hour = int(m.group(1))
                mins = int(m.group(2)) if m.group(2) else 0
                ampm = m.group(3)
                if "pm" in ampm and hour != 12: hour += 12
                if "am" in ampm and hour == 12: hour = 0
                return (now + datetime.timedelta(days=1)).replace(
                    hour=hour, minute=mins, second=0, microsecond=0)

        return None
    except:
        return None

def _start_reminder_thread():
    global _reminder_thread_running
    if not _reminder_thread_running:
        _reminder_thread_running = True
        t = threading.Thread(target=_reminder_loop, daemon=True)
        t.start()

def _reminder_loop():
    global _reminder_thread_running
    while True:
        now = datetime.datetime.now()
        fired = False
        for r in _reminders:
            if not r["done"] and r.get("alarm_time"):
                if isinstance(r["alarm_time"], datetime.datetime) and now >= r["alarm_time"]:
                    speak(f"Hey! Reminder: {r['text']}")
                    r["done"] = True
                    fired = True
        if fired:
            _save_reminders()
        time.sleep(30)

def read_reminders():
    active = [r for r in _reminders if not r["done"]]
    if not active:
        speak("You have no active reminders.")
        return
    speak(f"You have {len(active)} reminders.")
    for i, r in enumerate(active, 1):
        if r.get("alarm_time") and isinstance(r["alarm_time"], datetime.datetime):
            t = r["alarm_time"].strftime("%I:%M %p")
            speak(f"{i}. {r['text']} — at {t}.")
        else:
            speak(f"{i}. {r['text']}.")
        time.sleep(0.2)

def clear_reminders():
    confirm = listen("Clear all reminders? Say yes or no.")
    if confirm and "yes" in confirm:
        _reminders.clear()
        _save_reminders()
        speak("All reminders cleared.")
    else:
        speak("Reminders kept.")

# ══════════════════════════════════════════
# VOICE NOTES — save and read back
# ══════════════════════════════════════════
_NOTES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_notes.json")
_notes      = []

def _load_notes():
    global _notes
    try:
        with open(_NOTES_FILE) as f:
            _notes = json.load(f)
    except:
        _notes = []

def _save_notes():
    try:
        with open(_NOTES_FILE, "w") as f:
            json.dump(_notes, f, indent=2)
    except: pass

def save_note():
    note = listen("What do you want to save?")
    if not note:
        speak("I didn't catch that.")
        return
    timestamp = datetime.datetime.now().strftime("%B %d, %I:%M %p")
    _notes.append({"text": note, "time": timestamp})
    _save_notes()
    speak(f"Note saved: {note}.")

def read_notes():
    _load_notes()
    if not _notes:
        speak("You have no saved notes.")
        return
    speak(f"You have {len(_notes)} notes.")
    for i, n in enumerate(_notes, 1):
        speak(f"Note {i} from {n['time']}: {n['text']}.")
        time.sleep(0.3)

def clear_notes():
    confirm = listen("Clear all notes? Say yes or no.")
    if confirm and "yes" in confirm:
        _notes.clear()
        _save_notes()
        speak("All notes cleared.")
    else:
        speak("Notes kept.")

# ══════════════════════════════════════════
# DAILY BRIEFING
# ══════════════════════════════════════════
def give_daily_briefing():
    hour = datetime.datetime.now().hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    speak(f"{greeting}! Here's your daily briefing.")
    time.sleep(0.3)

    # weather
    get_weather("Chennai")
    time.sleep(0.5)

    # top news
    get_news("top")
    time.sleep(0.5)

    # reminders
    active = [r for r in _reminders if not r["done"]]
    if active:
        speak(f"You have {len(active)} reminders today.")
        for r in active[:3]:
            speak(f"{r['text']}.")
    else:
        speak("No reminders for today.")

    # notes
    if _notes:
        speak(f"You have {len(_notes)} saved notes.")

    speak("That's your briefing. What shall we do today?")

# ══════════════════════════════════════════
# JOKE / FUN FACT
# ══════════════════════════════════════════
def tell_joke():
    try:
        response = requests.get("https://official-joke-api.appspot.com/random_joke", timeout=5)
        if response.status_code == 200:
            data   = response.json()
            setup  = data.get("setup", "")
            punchline = data.get("punchline", "")
            speak(setup)
            time.sleep(2)
            speak(punchline)
            return
    except: pass
    # fallback — ask Groq for a joke
    joke = ask_aria("Tell me a funny short joke.", "Tell one short funny joke. Keep it clean and clever.")
    speak(joke)

def tell_fun_fact():
    fact = ask_aria(
        "Give me one interesting fun fact.",
        "Give one surprising, interesting fun fact in 1-2 sentences. Make it genuinely fascinating."
    )
    speak(fact)

# ══════════════════════════════════════════
# CURRENCY CONVERTER
# ══════════════════════════════════════════
def convert_currency(text=None):
    if not text:
        text = listen("How much and which currencies? Say like 100 dollars to rupees.")
    if not text:
        speak("I didn't catch that.")
        return
    try:
        # extract amount and currencies
        t = text.lower()
        amount_match = re.search(r'(\d+(?:\.\d+)?)', t)
        amount = float(amount_match.group(1)) if amount_match else 1.0

        currency_map = {
            "dollar": "USD", "dollars": "USD", "usd": "USD",
            "rupee": "INR", "rupees": "INR", "inr": "INR",
            "euro": "EUR", "euros": "EUR", "eur": "EUR",
            "pound": "GBP", "pounds": "GBP", "gbp": "GBP",
            "yen": "JPY", "jpn": "JPY",
        }

        from_currency = "USD"
        to_currency   = "INR"
        for word, code in currency_map.items():
            if word in t:
                if from_currency == "USD":
                    from_currency = code
                else:
                    to_currency = code

        speak(f"Converting {amount} {from_currency} to {to_currency}.")
        url      = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
        response = requests.get(url, timeout=8)
        data     = response.json()
        rate     = data["rates"].get(to_currency, 1)
        result   = round(amount * rate, 2)
        speak(f"{amount} {from_currency} equals {result} {to_currency}.")

    except requests.ConnectionError:
        speak("No internet connection.")
    except Exception as e:
        speak("Sorry, couldn't convert currency.")
        print(f"Currency error: {e}")

# ══════════════════════════════════════════
# DICTIONARY
# ══════════════════════════════════════════
def define_word(word=None):
    if not word:
        word = listen("Which word do you want me to define?")
    if not word:
        speak("I didn't catch the word.")
        return
    try:
        speak(f"Looking up {word}.")
        url      = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word.strip().lower()}"
        response = requests.get(url, timeout=8)
        data     = response.json()
        if isinstance(data, list) and data:
            meanings = data[0].get("meanings", [])
            if meanings:
                part    = meanings[0].get("partOfSpeech", "")
                defs    = meanings[0].get("definitions", [])
                if defs:
                    definition = defs[0].get("definition", "")
                    example    = defs[0].get("example", "")
                    speak(f"{word} — {part}. {definition}.")
                    if example:
                        speak(f"Example: {example}")
                    return
        speak(f"Couldn't find a definition for {word}.")
    except requests.ConnectionError:
        speak("No internet connection.")
    except Exception as e:
        speak(f"Sorry, couldn't define {word}.")
        print(f"Dictionary error: {e}")

# ══════════════════════════════════════════
# UNIT CONVERTER
# ══════════════════════════════════════════
def convert_units(text=None):
    if not text:
        text = listen("What do you want to convert? Say like 5 km to miles.")
    if not text:
        speak("I didn't catch that.")
        return
    try:
        t = text.lower()
        amount_match = re.search(r'(\d+(?:\.\d+)?)', t)
        amount = float(amount_match.group(1)) if amount_match else 1.0

        conversions = {
            ("km", "mile"):    ("kilometers to miles",    lambda x: round(x * 0.621371, 3)),
            ("mile", "km"):    ("miles to kilometers",    lambda x: round(x * 1.60934, 3)),
            ("kg", "pound"):   ("kilograms to pounds",    lambda x: round(x * 2.20462, 3)),
            ("pound", "kg"):   ("pounds to kilograms",    lambda x: round(x * 0.453592, 3)),
            ("cm", "inch"):    ("centimeters to inches",  lambda x: round(x * 0.393701, 3)),
            ("inch", "cm"):    ("inches to centimeters",  lambda x: round(x * 2.54, 3)),
            ("meter", "feet"): ("meters to feet",         lambda x: round(x * 3.28084, 3)),
            ("feet", "meter"): ("feet to meters",         lambda x: round(x * 0.3048, 3)),
            ("celsius", "fahrenheit"): ("Celsius to Fahrenheit", lambda x: round((x * 9/5) + 32, 2)),
            ("fahrenheit", "celsius"): ("Fahrenheit to Celsius", lambda x: round((x - 32) * 5/9, 2)),
            ("liter", "gallon"): ("liters to gallons",    lambda x: round(x * 0.264172, 3)),
            ("gallon", "liter"): ("gallons to liters",    lambda x: round(x * 3.78541, 3)),
        }

        for (from_u, to_u), (label, fn) in conversions.items():
            if from_u in t and to_u in t:
                result = fn(amount)
                speak(f"{amount} {from_u} equals {result} {to_u}.")
                return

        speak("Sorry, I couldn't understand that conversion. Try saying something like 5 km to miles.")

    except Exception as e:
        speak("Sorry, couldn't convert that.")
        print(f"Unit convert error: {e}")

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def handle_info_command(command):
    c = command.lower()

    # time
    if any(w in c for w in ["what time", "current time", "time now", "tell me the time"]):
        get_time(); return True

    # date
    if any(w in c for w in ["what date", "today's date", "what is the date",
                              "current date", "what day is it", "which day"]):
        get_date(); return True

    # daily briefing
    if any(w in c for w in ["daily briefing", "morning briefing", "briefing",
                              "what's my day", "my day today"]):
        give_daily_briefing(); return True

    # weather
    if any(w in c for w in ["weather", "temperature", "how hot", "how cold",
                              "is it raining", "forecast"]):
        city = None
        for w in ["weather in", "temperature in", "weather for", "forecast for"]:
            if w in c:
                city = c.split(w)[-1].strip()
                break
        if "detailed" in c or "full" in c:
            get_detailed_weather(city)
        else:
            get_weather(city)
        return True

    # news
    if any(w in c for w in ["news", "headlines", "what's happening", "latest news"]):
        category = "top"
        if "tech" in c or "technology" in c:    category = "tech"
        elif "india" in c or "indian" in c:     category = "india"
        elif "sport" in c or "cricket" in c:    category = "sports"
        elif "business" in c or "finance" in c: category = "business"
        elif "science" in c:                    category = "science"
        get_news(category); return True

    # stocks
    if any(w in c for w in ["stock", "share price", "stock price", "market price", "trading at"]):
        symbol = None
        for w in ["stock price of", "price of", "stock of", "trading at", "stock", "share price of"]:
            if w in c:
                symbol = c.split(w)[-1].strip()
                break
        get_stock(symbol); return True

    # calculator
    if any(w in c for w in ["calculate", "compute", "solve",
                              "plus", "minus", "times", "divided by", "multiplied"]):
        expr = c
        for w in ["calculate", "what is", "how much is", "compute", "solve", "please", "aria"]:
            expr = expr.replace(w, "").strip()
        calculate(expr if expr else None); return True

    # reminders
    if any(w in c for w in ["set reminder", "remind me", "add reminder", "remember this"]):
        set_reminder(); return True
    if any(w in c for w in ["my reminders", "show reminders", "list reminders", "read reminders"]):
        read_reminders(); return True
    if any(w in c for w in ["clear reminders", "delete reminders"]):
        clear_reminders(); return True

    # voice notes
    if any(w in c for w in ["save note", "take note", "note this", "write this down", "remember"]):
        save_note(); return True
    if any(w in c for w in ["read notes", "my notes", "show notes", "read my notes"]):
        read_notes(); return True
    if any(w in c for w in ["clear notes", "delete notes"]):
        clear_notes(); return True

    # joke
    if any(w in c for w in ["tell me a joke", "joke", "make me laugh", "say something funny"]):
        tell_joke(); return True

    # fun fact
    if any(w in c for w in ["fun fact", "interesting fact", "did you know", "tell me something interesting"]):
        tell_fun_fact(); return True

    # currency
    if any(w in c for w in ["convert", "currency", "exchange rate", "dollars to", "rupees to",
                              "euros to", "pounds to"]):
        if any(w in c for w in ["dollar", "rupee", "euro", "pound", "yen", "currency"]):
            convert_currency(c); return True

    # dictionary
    if any(w in c for w in ["define", "meaning of", "what does", "what is the meaning",
                              "dictionary", "definition of"]):
        word = c
        for w in ["define", "meaning of", "what does", "what is the meaning of",
                  "dictionary", "definition of", "mean", "please", "aria"]:
            word = word.replace(w, "").strip()
        define_word(word if word else None); return True

    # unit converter
    if any(w in c for w in ["km to", "miles to", "kg to", "pounds to", "celsius to",
                              "fahrenheit to", "convert", "cm to", "inches to",
                              "meters to", "feet to", "liters to", "gallons to"]):
        convert_units(c); return True

    return False

# ══════════════════════════════════════════
# STARTUP — load saved data
# ══════════════════════════════════════════
_load_reminders()
_load_notes()
_start_reminder_thread()

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak("ARIA Info Services ready.")
    while True:
        command = listen("Listening.")
        if not command:
            continue
        if any(w in command for w in ["exit", "quit", "bye", "stop aria"]):
            speak("Closing info services. Talk later!")
            break
        handled = handle_info_command(command)
        if not handled:
            speak("Try: weather, news, time, stock price, calculate, set reminder, save note, tell a joke, define a word, or convert units.")