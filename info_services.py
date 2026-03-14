import os
import time
import datetime
import requests
import webbrowser
from aria_brain import speak, listen, reset_proactive_timer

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

def get_day():
    speak(f"Today is {datetime.datetime.now().strftime('%A')}.")

# ══════════════════════════════════════════
# WEATHER
# Uses wttr.in — free, no API key needed
# ══════════════════════════════════════════
def get_weather(city=None):
    if not city:
        city = listen("Which city do you want the weather for?")
    if not city:
        city = "Chennai"  # default to user's city
    try:
        speak(f"Getting weather for {city}.")
        url      = f"https://wttr.in/{city.replace(' ', '+')}?format=3"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            weather = response.text.strip()
            speak(f"Weather in {weather}")
        else:
            speak(f"Sorry, I couldn't get the weather for {city}.")
    except requests.ConnectionError:
        speak("No internet connection. I can't get the weather right now.")
    except Exception as e:
        speak(f"Sorry, couldn't fetch weather for {city}.")
        print(f"Weather error: {e}")

def get_detailed_weather(city=None):
    if not city:
        city = listen("Which city do you want the weather for?")
    if not city:
        city = "Chennai"
    try:
        speak(f"Getting detailed weather for {city}.")
        url      = f"https://wttr.in/{city.replace(' ', '+')}?format=%l:+%C+%t+feels+like+%f+humidity+%h+wind+%w"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            speak(response.text.strip())
        else:
            speak(f"Sorry, couldn't get weather details for {city}.")
    except requests.ConnectionError:
        speak("No internet connection.")
    except Exception as e:
        speak("Sorry, couldn't fetch detailed weather.")
        print(f"Detailed weather error: {e}")

# ══════════════════════════════════════════
# NEWS
# Uses Google News RSS — free, no API key
# ══════════════════════════════════════════
def get_news(category="top"):
    try:
        speak(f"Getting {category} news headlines.")
        rss_urls = {
            "top":       "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en",
            "tech":      "https://news.google.com/rss/search?q=technology&hl=en-IN&gl=IN&ceid=IN:en",
            "india":     "https://news.google.com/rss/search?q=india&hl=en-IN&gl=IN&ceid=IN:en",
            "sports":    "https://news.google.com/rss/search?q=sports&hl=en-IN&gl=IN&ceid=IN:en",
            "business":  "https://news.google.com/rss/search?q=business&hl=en-IN&gl=IN&ceid=IN:en",
            "science":   "https://news.google.com/rss/search?q=science&hl=en-IN&gl=IN&ceid=IN:en",
        }
        url      = rss_urls.get(category.lower(), rss_urls["top"])
        response = requests.get(url, timeout=8)

        if response.status_code != 200:
            speak("Sorry, couldn't fetch news right now.")
            return

        # parse RSS manually — no extra library needed
        import re
        titles = re.findall(r"<title><!\[CDATA\[(.*?)\]\]></title>", response.text)
        if not titles:
            titles = re.findall(r"<title>(.*?)</title>", response.text)

        # skip first title (it's the feed name)
        titles = [t for t in titles if "Google News" not in t][:5]

        if not titles:
            speak("No news found right now.")
            return

        speak(f"Here are the top {len(titles)} {category} news headlines.")
        for i, title in enumerate(titles, 1):
            speak(f"{i}. {title}")
            time.sleep(0.3)

    except requests.ConnectionError:
        speak("No internet connection. I can't get news right now.")
    except Exception as e:
        speak("Sorry, couldn't fetch news.")
        print(f"News error: {e}")

# ══════════════════════════════════════════
# STOCKS
# Uses Yahoo Finance — free, no API key
# ══════════════════════════════════════════
def get_stock(symbol=None):
    if not symbol:
        symbol = listen("Which stock symbol do you want? For example: AAPL, TSLA, RELIANCE.")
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
        speak(f"{symbol} is currently trading at {price:.2f} {currency}.")
    except requests.ConnectionError:
        speak("No internet connection. I can't get stock prices right now.")
    except (KeyError, IndexError, TypeError):
        speak(f"Sorry, I couldn't find stock data for {symbol}. Please check the symbol.")
    except Exception as e:
        speak(f"Sorry, couldn't fetch stock price for {symbol}.")
        print(f"Stock error: {e}")

# ══════════════════════════════════════════
# CALCULATOR
# ══════════════════════════════════════════
def calculate(expression=None):
    if not expression:
        expression = listen("What do you want to calculate?")
    if not expression:
        speak("I didn't catch the calculation.")
        return
    try:
        # convert voice words to math symbols
        expr = expression.lower()
        expr = expr.replace("plus", "+")
        expr = expr.replace("minus", "-")
        expr = expr.replace("times", "*")
        expr = expr.replace("multiplied by", "*")
        expr = expr.replace("x", "*")
        expr = expr.replace("divided by", "/")
        expr = expr.replace("divide by", "/")
        expr = expr.replace("divided", "/")
        expr = expr.replace("percent of", "* 0.01 *")
        expr = expr.replace("squared", "**2")
        expr = expr.replace("cubed", "**3")
        expr = expr.replace("power of", "**")
        expr = expr.replace("to the power of", "**")
        expr = expr.replace(" ", "")

        # only allow safe math characters
        import re
        safe = re.sub(r"[^0-9+\-*/().**]", "", expr)
        if not safe:
            speak("Sorry, I couldn't understand that calculation.")
            return

        result = eval(safe)

        # format result cleanly
        if isinstance(result, float) and result == int(result):
            result = int(result)
        elif isinstance(result, float):
            result = round(result, 4)

        speak(f"{expression} equals {result}.")

    except ZeroDivisionError:
        speak("Sorry, you can't divide by zero.")
    except Exception as e:
        speak("Sorry, I couldn't calculate that.")
        print(f"Calculator error: {e}")

# ══════════════════════════════════════════
# REMINDERS
# ══════════════════════════════════════════
_reminders = []

def set_reminder():
    reminder = listen("What should I remind you about?")
    if not reminder:
        speak("I didn't catch the reminder.")
        return
    _reminders.append(reminder)
    speak(f"Got it. I'll remember: {reminder}.")

def read_reminders():
    if not _reminders:
        speak("You have no reminders set.")
        return
    speak(f"You have {len(_reminders)} reminders.")
    for i, r in enumerate(_reminders, 1):
        speak(f"{i}. {r}")
        time.sleep(0.2)

def clear_reminders():
    confirm = listen("Are you sure you want to clear all reminders? Say yes or no.")
    if confirm and "yes" in confirm:
        _reminders.clear()
        speak("All reminders cleared.")
    else:
        speak("Reminders kept.")

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def handle_info_command(command):
    c = command.lower()

    # time
    if any(w in c for w in ["what time", "current time", "what's the time",
                              "tell me the time", "time now"]):
        get_time(); return True

    # date
    if any(w in c for w in ["what date", "today's date", "what is the date",
                              "current date", "what day is it", "which day"]):
        get_date(); return True

    # weather
    if any(w in c for w in ["weather", "temperature", "how hot", "how cold",
                              "is it raining", "forecast"]):
        # extract city if mentioned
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
    if any(w in c for w in ["news", "headlines", "what's happening",
                              "latest news", "top news"]):
        category = "top"
        if "tech" in c or "technology" in c:   category = "tech"
        elif "india" in c or "indian" in c:    category = "india"
        elif "sport" in c or "cricket" in c:   category = "sports"
        elif "business" in c or "finance" in c: category = "business"
        elif "science" in c:                    category = "science"
        get_news(category); return True

    # stocks
    if any(w in c for w in ["stock", "share price", "stock price", "market price",
                              "how much is", "trading at"]):
        symbol = None
        for w in ["stock price of", "price of", "stock of", "how much is",
                  "trading at", "stock", "share price of"]:
            if w in c:
                symbol = c.split(w)[-1].strip()
                break
        get_stock(symbol); return True

    # calculator
    if any(w in c for w in ["calculate", "what is", "how much is",
                              "compute", "solve", "plus", "minus", "times",
                              "divided by", "multiplied"]):
        expr = c
        for w in ["calculate", "what is", "how much is", "compute", "solve",
                  "please", "aria"]:
            expr = expr.replace(w, "").strip()
        calculate(expr if expr else None); return True

    # reminders
    if any(w in c for w in ["set reminder", "remind me", "add reminder", "remember"]):
        set_reminder(); return True
    if any(w in c for w in ["read reminders", "my reminders", "show reminders",
                              "what are my reminders", "list reminders"]):
        read_reminders(); return True
    if any(w in c for w in ["clear reminders", "delete reminders", "remove reminders"]):
        clear_reminders(); return True

    return False

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak("ARIA Info Services ready. Say weather, news, time, date, stock price, or calculate.")
    while True:
        command = listen("Listening.")
        if not command:
            continue
        if any(w in command for w in ["exit", "quit", "bye", "goodbye", "stop aria"]):
            speak("Closing info services. Talk later!")
            break
        handled = handle_info_command(command)
        if not handled:
            speak("Try: weather in Chennai, top news, what time is it, stock price of AAPL, or calculate 50 plus 30.")