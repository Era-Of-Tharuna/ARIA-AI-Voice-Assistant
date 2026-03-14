import os
import time
import subprocess
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException, WebDriverException
)
from aria_brain import speak, listen, reset_proactive_timer

# ══════════════════════════════════════════
# DRIVER
# ══════════════════════════════════════════
_driver = None

def get_driver():
    global _driver
    if _driver is None:
        speak("Opening browser. One moment.")
        # ONLY kill chromedriver — never kill user's normal Chrome
        subprocess.run("taskkill /F /IM chromedriver.exe /T",
                       shell=True, capture_output=True)
        time.sleep(1)
        options = uc.ChromeOptions()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument(r"--user-data-dir=D:\AI-ASS\chrome_profile")
        options.add_argument("--profile-directory=Default")
        try:
            _driver = uc.Chrome(options=options, version_main=145)
            speak("Browser is ready.")
        except Exception as e:
            speak("Sorry, I couldn't open the browser.")
            print(f"Driver error: {e}")
            _driver = None
    return _driver

def close_driver():
    global _driver
    if _driver:
        try: _driver.quit()
        except: pass
        _driver = None

def reset_driver():
    global _driver
    close_driver()
    subprocess.run("taskkill /F /IM chromedriver.exe /T",
                   shell=True, capture_output=True)
    time.sleep(1)
    _driver = None
    speak("Browser reset. Ready for your next command.")

# ══════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════
def safe_get(url):
    try:
        driver = get_driver()
        if not driver:
            return False
        driver.get(url)
        time.sleep(2)
        return True
    except WebDriverException as e:
        speak("Sorry, I couldn't open that page. Say reset browser to try again.")
        print(f"Navigation error: {e}")
        return False

def wait_for(by, value, timeout=8):
    try:
        return WebDriverWait(get_driver(), timeout).until(
            EC.presence_of_element_located((by, value))
        )
    except TimeoutException:
        return None

def js_click(element):
    try:
        get_driver().execute_script("arguments[0].click();", element)
        return True
    except:
        return False

def get_visible_text(max_chars=2000):
    try:
        body  = get_driver().find_element(By.TAG_NAME, "body")
        text  = body.text.strip()
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        return " ".join(lines)[:max_chars]
    except:
        return ""

def extract_number(text):
    if not text: return None
    if any(w in text for w in ["one","1","first"]):   return 1
    if any(w in text for w in ["two","2","second"]):  return 2
    if any(w in text for w in ["three","3","third"]): return 3
    if any(w in text for w in ["four","4","fourth"]): return 4
    if any(w in text for w in ["five","5","fifth"]):  return 5
    return None

# ══════════════════════════════════════════
# GOOGLE SEARCH
# ══════════════════════════════════════════
_last_search_results = []

def google_search(query=None):
    global _last_search_results
    if not query:
        query = listen("What do you want to search for?")
    if not query:
        speak("I didn't catch the search query.")
        return
    reset_proactive_timer()
    speak(f"Searching Google for {query}.")
    if not safe_get("https://www.google.com"):
        return
    try:
        box = wait_for(By.NAME, "q")
        if not box:
            speak("Couldn't find the search box.")
            return
        box.clear()
        box.send_keys(query)
        box.send_keys(Keys.RETURN)
        time.sleep(2)
        _read_and_store_results()
    except Exception as e:
        speak("Sorry, search failed.")
        print(f"Search error: {e}")

def _read_and_store_results():
    global _last_search_results
    try:
        driver      = get_driver()
        result_data = []
        selectors   = ["div.g h3", "h3.LC20lb", ".tF2Cxc h3", "h3"]
        for sel in selectors:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            els = [e for e in els if e.text.strip()]
            if len(els) >= 3:
                for el in els[:5]:
                    try:
                        text = el.text.strip()
                        try:
                            parent = el.find_element(By.XPATH, "./ancestor::a[1]")
                            href   = parent.get_attribute("href") or ""
                        except:
                            href = ""
                        if text and href:
                            result_data.append({"text": text, "href": href})
                    except:
                        continue
                if result_data:
                    break

        if not result_data:
            speak("I couldn't find any results. Try searching again.")
            return

        _last_search_results = result_data
        speak(f"Here are the top {len(result_data)} results.")
        for i, r in enumerate(result_data, 1):
            speak(f"Result {i}. {r['text']}")
            time.sleep(0.2)
        speak("Say open result one, two, three, four, or five.")
        time.sleep(1.0)
        choice = listen(timeout=10)
        if choice:
            open_result(choice)
        else:
            speak("No choice heard. Say open result one to five anytime.")
    except Exception as e:
        speak("Sorry, I couldn't read the results.")
        print(f"Results error: {e}")

def open_result(choice=None):
    global _last_search_results
    if not _last_search_results:
        speak("No search results available. Please search first.")
        return
    if not choice:
        choice = listen("Which result? Say one, two, three, four, or five.")
    num = extract_number(choice)
    if num and num <= len(_last_search_results):
        speak(f"Opening result {num}.")
        try:
            result = _last_search_results[num - 1]
            href   = result.get("href", "") if isinstance(result, dict) else ""
            if href:
                get_driver().get(href)
                time.sleep(3)
                try:
                    speak(f"You are now on {get_driver().title}. Say read page to hear the content.")
                except:
                    speak("Page loaded. Say read page to hear the content.")
            else:
                speak("Sorry, couldn't get the link for that result.")
        except Exception as e:
            speak("Sorry, couldn't open that result.")
            print(f"Open result error: {e}")
    else:
        speak("Say open result one to five anytime.")

# ══════════════════════════════════════════
# PAGE READING
# ══════════════════════════════════════════
def read_page():
    speak("Reading the page.")
    text = get_visible_text(max_chars=1500)
    if not text:
        speak("Nothing readable on this page.")
        return
    speak(text)

def read_headings():
    try:
        driver   = get_driver()
        headings = []
        for tag in ["h1", "h2", "h3"]:
            els = driver.find_elements(By.TAG_NAME, tag)
            headings.extend([e.text.strip() for e in els if e.text.strip()])
        headings = headings[:8]
        if not headings:
            speak("No headings found on this page.")
            return
        speak(f"Found {len(headings)} headings.")
        for i, h in enumerate(headings, 1):
            speak(f"{i}. {h}")
            time.sleep(0.2)
    except:
        speak("Sorry, couldn't read headings.")

def read_links():
    try:
        driver = get_driver()
        links  = driver.find_elements(By.TAG_NAME, "a")
        links  = [l for l in links if l.text.strip()][:8]
        if not links:
            speak("No links found on this page.")
            return
        speak(f"Found {len(links)} links.")
        for i, l in enumerate(links, 1):
            speak(f"Link {i}. {l.text.strip()}")
            time.sleep(0.2)
        speak("Say click link one, two, or three to open any link.")
        time.sleep(1.0)
        choice = listen(timeout=8)
        if choice:
            num = extract_number(choice)
            if num and num <= len(links):
                js_click(links[num - 1])
                time.sleep(2)
                speak(f"Opened link {num}.")
    except:
        speak("Sorry, couldn't read links.")

# ══════════════════════════════════════════
# SCROLLING
# ══════════════════════════════════════════
def scroll_down(times=3):
    try:
        for _ in range(times):
            get_driver().execute_script("window.scrollBy(0, 400);")
            time.sleep(0.3)
        speak("Scrolled down.")
    except:
        speak("Sorry, couldn't scroll.")

def scroll_up(times=3):
    try:
        for _ in range(times):
            get_driver().execute_script("window.scrollBy(0, -400);")
            time.sleep(0.3)
        speak("Scrolled up.")
    except:
        speak("Sorry, couldn't scroll.")

def scroll_top():
    try:
        get_driver().execute_script("window.scrollTo(0, 0);")
        speak("Back to top.")
    except:
        speak("Sorry, couldn't scroll.")

def scroll_bottom():
    try:
        get_driver().execute_script("window.scrollTo(0, document.body.scrollHeight);")
        speak("Scrolled to bottom.")
    except:
        speak("Sorry, couldn't scroll.")

# ══════════════════════════════════════════
# NAVIGATION
# ══════════════════════════════════════════
def go_back():
    try:
        get_driver().back()
        time.sleep(1.5)
        speak("Went back.")
    except:
        speak("Sorry, couldn't go back.")

def go_forward():
    try:
        get_driver().forward()
        time.sleep(1.5)
        speak("Went forward.")
    except:
        speak("Sorry, couldn't go forward.")

def refresh_page():
    try:
        get_driver().refresh()
        time.sleep(2)
        speak("Page refreshed.")
    except:
        speak("Sorry, couldn't refresh.")

def go_to_url(url=None):
    if not url:
        url = listen("Which website do you want to go to?")
    if not url:
        speak("I didn't catch the URL.")
        return
    if not url.startswith("http"):
        url = "https://" + url
    speak(f"Going to {url}.")
    safe_get(url)

def read_current_url():
    try:
        speak(f"You are on {get_driver().current_url}")
    except:
        speak("Sorry, couldn't get the current page.")

# ══════════════════════════════════════════
# CLICK BY TEXT
# ══════════════════════════════════════════
def click_element(text=None):
    if not text:
        text = listen("What do you want to click?")
    if not text:
        speak("I didn't catch that.")
        return
    speak(f"Looking for {text}.")
    try:
        driver = get_driver()
        # try link text
        try:
            el = driver.find_element(By.PARTIAL_LINK_TEXT, text)
            js_click(el); time.sleep(1.5); speak(f"Clicked {text}."); return
        except NoSuchElementException:
            pass
        # try button text
        for b in driver.find_elements(By.TAG_NAME, "button"):
            if text.lower() in b.text.lower():
                js_click(b); time.sleep(1.5); speak(f"Clicked {text}."); return
        # try aria-label
        els = driver.find_elements(By.XPATH,
            f"//*[contains(translate(@aria-label,'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
            f"'abcdefghijklmnopqrstuvwxyz'),'{text.lower()}')]")
        if els:
            js_click(els[0]); time.sleep(1.5); speak(f"Clicked {text}."); return
        # try any text match
        els = driver.find_elements(By.XPATH,
            f"//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
            f"'abcdefghijklmnopqrstuvwxyz'),'{text.lower()}')]")
        if els:
            js_click(els[0]); time.sleep(1.5); speak(f"Clicked {text}."); return
        speak(f"Sorry, I couldn't find {text} on the page.")
    except Exception as e:
        speak("Sorry, couldn't click that.")
        print(f"Click error: {e}")

# ══════════════════════════════════════════
# FORM FILLING
# ══════════════════════════════════════════
def fill_form():
    field = listen("What field should I fill? Say email, password, username, or name.")
    if not field:
        speak("I didn't catch the field name.")
        return
    value = listen(f"What should I type in the {field} field?")
    if not value:
        speak("I didn't catch what to type.")
        return
    _type_in_field(field, value)

def _type_in_field(field, value):
    try:
        driver = get_driver()
        el     = None
        for attr in [field, field.replace(" ", "")]:
            try:
                el = driver.find_element(By.CSS_SELECTOR, f"input[type='{attr}']")
                break
            except: pass
        if not el:
            try: el = driver.find_element(By.NAME, field)
            except: pass
        if not el:
            for i in driver.find_elements(By.TAG_NAME, "input"):
                ph   = i.get_attribute("placeholder") or ""
                name = i.get_attribute("name") or ""
                if field.lower() in ph.lower() or field.lower() in name.lower():
                    el = i; break
        if el:
            el.clear()
            el.send_keys(value)
            speak(f"Done. Typed in the {field} field.")
        else:
            speak(f"Sorry, I couldn't find the {field} field on this page.")
    except Exception as e:
        speak("Sorry, something went wrong filling the form.")
        print(f"Form error: {e}")

def submit_form():
    try:
        driver = get_driver()
        try:
            btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            js_click(btn); time.sleep(2); speak("Form submitted."); return
        except: pass
        try:
            btn = driver.find_element(By.CSS_SELECTOR, "input[type='submit']")
            js_click(btn); time.sleep(2); speak("Form submitted."); return
        except: pass
        driver.switch_to.active_element.send_keys(Keys.RETURN)
        time.sleep(2)
        speak("Form submitted.")
    except Exception as e:
        speak("Sorry, couldn't submit the form.")
        print(f"Submit error: {e}")

def do_login():
    email = listen("What is your email address?", timeout=10)
    if email: _type_in_field("email", email); time.sleep(0.5)
    password = listen("What is your password?", timeout=10)
    if password: _type_in_field("password", password); time.sleep(0.5)
    speak("Submitting login.")
    submit_form()

# ══════════════════════════════════════════
# SEARCH ON PAGE
# ══════════════════════════════════════════
def search_on_page(query=None):
    if not query:
        query = listen("What do you want to search on this page?")
    if not query:
        speak("I didn't catch the search term.")
        return
    try:
        driver = get_driver()
        inputs = driver.find_elements(By.CSS_SELECTOR,
            "input[type='search'], input[type='text'], "
            "input[placeholder*='search' i], input[name*='search' i], input[name='q']")
        if inputs:
            inputs[0].clear()
            inputs[0].send_keys(query)
            inputs[0].send_keys(Keys.RETURN)
            time.sleep(2)
            speak(f"Searched for {query}.")
        else:
            from selenium.webdriver.common.action_chains import ActionChains
            ActionChains(driver).key_down(Keys.CONTROL).send_keys('f').key_up(Keys.CONTROL).perform()
            time.sleep(0.5)
            ActionChains(driver).send_keys(query).perform()
            speak(f"Searching for {query} on this page.")
    except Exception as e:
        speak("Sorry, couldn't search on this page.")
        print(f"Page search error: {e}")

# ══════════════════════════════════════════
# YOUTUBE
# ══════════════════════════════════════════
def youtube_search(query=None):
    if not query:
        query = listen("What do you want to watch on YouTube?")
    if not query:
        speak("I didn't catch that.")
        return
    reset_proactive_timer()
    speak(f"Searching YouTube for {query}.")
    if not safe_get(f"https://www.youtube.com/results?search_query={query.replace(' ','+')}"):
        return
    time.sleep(2)
    try:
        videos = get_driver().find_elements(
            By.CSS_SELECTOR, "ytd-video-renderer #video-title")[:5]
        if not videos:
            speak("Couldn't find any videos.")
            return
        speak(f"Found {len(videos)} videos.")
        for i, v in enumerate(videos, 1):
            speak(f"Video {i}. {v.text.strip()}")
            time.sleep(0.2)
        speak("Say open video one, two, three, four, or five.")
        time.sleep(1.0)
        choice = listen(timeout=10)
        num    = extract_number(choice) or 1
        js_click(videos[num - 1])
        time.sleep(3)
        speak(f"Playing video {num}. Say pause, play, mute, forward, rewind, or go back.")
        youtube_control_loop()
    except Exception as e:
        speak("Sorry, something went wrong with YouTube.")
        print(f"YouTube error: {e}")

def youtube_control_loop():
    while True:
        cmd = listen(timeout=8)
        if not cmd:
            continue
        body = get_driver().find_element(By.TAG_NAME, "body")
        if any(w in cmd for w in ["pause", "stop video"]):
            body.send_keys("k"); speak("Paused.")
        elif any(w in cmd for w in ["play", "resume", "continue"]):
            body.send_keys("k"); speak("Playing.")
        elif any(w in cmd for w in ["mute", "unmute"]):
            body.send_keys("m"); speak("Toggled mute.")
        elif any(w in cmd for w in ["forward", "skip", "next"]):
            body.send_keys("l"); speak("Skipped forward.")
        elif any(w in cmd for w in ["rewind", "back 10"]):
            body.send_keys("j"); speak("Rewound.")
        elif any(w in cmd for w in ["full screen", "fullscreen"]):
            body.send_keys("f"); speak("Toggled fullscreen.")
        elif any(w in cmd for w in ["go back", "back", "exit video", "leave", "close video"]):
            go_back(); speak("Left the video."); break
        elif any(w in cmd for w in ["exit", "quit", "stop", "done"]):
            speak("Exiting YouTube controls."); break
        else:
            speak("Say pause, play, mute, forward, rewind, or go back.")

# ══════════════════════════════════════════
# GMAIL
# ══════════════════════════════════════════
def read_emails():
    speak("Opening Gmail inbox.")
    if not safe_get("https://mail.google.com"):
        return
    time.sleep(3)
    try:
        emails = get_driver().find_elements(By.CSS_SELECTOR, "tr.zA")[:5]
        if not emails:
            speak("No emails found. Gmail may need you to log in first.")
            return
        speak(f"You have {len(emails)} emails.")
        for i, email in enumerate(emails, 1):
            try:
                subject = email.find_element(By.CSS_SELECTOR, ".bog, .y6").text.strip()
                sender  = email.find_element(By.CSS_SELECTOR, ".yP, .zF").text.strip()
                speak(f"Email {i}. From {sender}. Subject: {subject}.")
                time.sleep(0.3)
            except:
                speak(f"Email {i}. Could not read details.")
        speak("Say open email one to five.")
        time.sleep(1.0)
        choice = listen(timeout=10)
        if not choice:
            return
        num = extract_number(choice)
        if num and num <= len(emails):
            js_click(emails[num - 1])
            time.sleep(2)
            speak("Reading email content.")
            read_page()
    except Exception as e:
        speak("Sorry, couldn't read emails.")
        print(f"Gmail error: {e}")

# ══════════════════════════════════════════
# WHATSAPP WEB
# ══════════════════════════════════════════
def whatsapp_send(contact=None, message=None):
    if not safe_get("https://web.whatsapp.com"):
        return
    time.sleep(3)
    if not contact:
        contact = listen("Who do you want to message?")
    if not contact:
        speak("I didn't catch the contact name.")
        return
    try:
        search = wait_for(
            By.CSS_SELECTOR, "div[contenteditable='true'][data-tab='3']", timeout=10)
        if not search:
            speak("Couldn't find WhatsApp search. Make sure you are logged in.")
            return
        search.clear()
        search.send_keys(contact)
        time.sleep(2)
        result = wait_for(By.CSS_SELECTOR, "span[title]", timeout=5)
        if result:
            js_click(result)
            time.sleep(1.5)
        if not message:
            message = listen(f"What do you want to say to {contact}?")
        if not message:
            speak("I didn't catch the message.")
            return
        msg_box = wait_for(
            By.CSS_SELECTOR, "div[contenteditable='true'][data-tab='10']", timeout=8)
        if msg_box:
            msg_box.click()
            msg_box.send_keys(message)
            speak("Message ready. Say yes to send or no to cancel.")
            time.sleep(1.0)
            confirm = listen(timeout=8)
            if confirm and "yes" in confirm:
                msg_box.send_keys(Keys.RETURN)
                speak("Message sent!")
            else:
                speak("Message cancelled.")
        else:
            speak("Couldn't find the message box.")
    except Exception as e:
        speak("Sorry, something went wrong with WhatsApp.")
        print(f"WhatsApp error: {e}")

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def handle_browser_command(command):
    c = command.lower()

    if any(w in c for w in ["reset browser", "restart browser", "reopen browser"]):
        reset_driver(); return True

    if any(w in c for w in ["open result", "open link", "first link", "second link",
                              "third link", "fourth link", "fifth link",
                              "open first", "open second", "open third", "open fourth", "open fifth"]):
        if not any(w in c for w in ["scroll", "go up", "go down", "move"]):
            open_result(c); return True

    if any(w in c for w in ["search for", "search", "google", "look up", "find information", "find out"]):
        query = c
        for w in ["search for", "search", "google", "look up", "find information", "find out", "please"]:
            query = query.replace(w, "").strip()
        google_search(query if query else None); return True

    if any(w in c for w in ["youtube", "watch", "play video", "play song", "play music",
                              "tamil songs", "english songs", "play tamil", "play english",
                              "video", "songs", "music on youtube"]):
        query = c
        for w in ["youtube", "watch", "play video", "play song", "play music", "play",
                  "video", "songs", "music on youtube", "on youtube", "please"]:
            query = query.replace(w, "").strip()
        youtube_search(query if query else None); return True

    if any(w in c for w in ["spotify", "open spotify"]):
        safe_get("https://open.spotify.com"); speak("Spotify is open."); return True

    if any(w in c for w in ["gmail", "read email", "read mail", "check email",
                              "check mail", "open mail", "open gmail", "my emails"]):
        read_emails(); return True

    if any(w in c for w in ["whatsapp", "send message", "whats app"]):
        whatsapp_send(); return True

    if any(w in c for w in ["read page", "read this", "read the page", "read content",
                              "read aloud", "tell me what", "what does it say"]):
        read_page(); return True

    if any(w in c for w in ["read headings", "headings", "what are the headings"]):
        read_headings(); return True

    if any(w in c for w in ["read links", "show links", "list links"]):
        read_links(); return True

    if any(w in c for w in ["scroll down", "go down", "move down"]):
        scroll_down(); return True
    if any(w in c for w in ["scroll up", "go up", "move up"]):
        scroll_up(); return True
    if any(w in c for w in ["top of page", "go to top", "scroll to top"]):
        scroll_top(); return True
    if any(w in c for w in ["bottom of page", "go to bottom", "scroll to bottom"]):
        scroll_bottom(); return True

    if any(w in c for w in ["go back", "previous page"]):
        go_back(); return True
    if any(w in c for w in ["go forward", "forward", "next page"]):
        go_forward(); return True
    if any(w in c for w in ["refresh", "reload"]):
        refresh_page(); return True
    if any(w in c for w in ["go to", "open website", "visit", "navigate to"]):
        url = c
        for w in ["go to", "open website", "visit", "navigate to", "please"]:
            url = url.replace(w, "").strip()
        go_to_url(url if url else None); return True
    if any(w in c for w in ["where am i", "current page", "what page", "what site"]):
        read_current_url(); return True

    if any(w in c for w in ["click", "press", "tap", "select"]):
        if "result" not in c and "link" not in c:
            target = c
            for w in ["click on", "click", "press", "tap", "select", "please", "the", "button"]:
                target = target.replace(w, "").strip()
            click_element(target if target else None); return True

    if any(w in c for w in ["login", "log in", "sign in"]):
        do_login(); return True

    if any(w in c for w in ["fill", "type in", "enter text", "input", "write in"]):
        fill_form(); return True

    if any(w in c for w in ["submit", "send form", "done filling"]):
        submit_form(); return True

    if any(w in c for w in ["find on page", "search on page", "search here", "find here"]):
        query = c
        for w in ["find on page", "search on page", "search here", "find here"]:
            query = query.replace(w, "").strip()
        search_on_page(query if query else None); return True

    if any(w in c for w in ["close browser", "close chrome", "exit browser"]):
        close_driver(); speak("Browser closed."); return True

    return False

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak("ARIA Browser ready. Say search, YouTube, read page, scroll down, or go back.")
    while True:
        command = listen("Listening.")
        if not command:
            continue
        if any(w in command for w in ["exit", "quit", "bye", "goodbye", "stop aria"]):
            close_driver()
            speak("Closing browser. Talk later!")
            break
        handled = handle_browser_command(command)
        if not handled:
            speak("Try: search something, play YouTube, scroll down, read page, or go back.")