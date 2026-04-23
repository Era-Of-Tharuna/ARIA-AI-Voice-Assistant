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
        subprocess.run("taskkill /F /IM chromedriver.exe /T",
                       shell=True, capture_output=True)
        time.sleep(1)
        options = uc.ChromeOptions()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--new-window")
        options.add_argument(r"--user-data-dir=D:\AI-ASS\chrome_profile")
        options.add_argument("--profile-directory=Default")
        try:
            # auto-detect Chrome version
            _driver = uc.Chrome(options=options)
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
    global _driver
    try:
        driver = get_driver()
        if not driver:
            return False
        driver.get(url)
        time.sleep(3)
        return True
    except WebDriverException as e:
        err = str(e)
        # auto-reconnect if session died (user closed Chrome)
        if "invalid session" in err or "session deleted" in err or "disconnected" in err:
            print("Browser session lost — reconnecting...")
            _driver = None
            driver = get_driver()
            if driver:
                try:
                    driver.get(url)
                    time.sleep(3)
                    return True
                except: pass
        speak("Sorry, I couldn't open that page. Say reset browser to try again.")
        print(f"Navigation error: {e}")
        return False

def wait_for(by, value, timeout=10):
    try:
        return WebDriverWait(get_driver(), timeout).until(
            EC.presence_of_element_located((by, value))
        )
    except TimeoutException:
        return None

def wait_clickable(by, value, timeout=10):
    try:
        return WebDriverWait(get_driver(), timeout).until(
            EC.element_to_be_clickable((by, value))
        )
    except TimeoutException:
        return None

def js_click(element):
    try:
        get_driver().execute_script("arguments[0].scrollIntoView(true);", element)
        time.sleep(0.2)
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
    t = text.lower()
    if any(w in t for w in ["one","1","first"]):   return 1
    if any(w in t for w in ["two","2","second"]):  return 2
    if any(w in t for w in ["three","3","third"]): return 3
    if any(w in t for w in ["four","4","fourth"]): return 4
    if any(w in t for w in ["five","5","fifth"]):  return 5
    return None

# ══════════════════════════════════════════
# PAGE SUMMARY — single clean version
# ══════════════════════════════════════════
def page_summary():
    """Auto-reads a short summary of current page — critical for blind users."""
    try:
        driver = get_driver()
        if not driver: return
        title = driver.title or "Unknown page"
        body  = get_visible_text(max_chars=600)
        if not body:
            speak(f"You are on {title}.")
            _next_options()
            return
        from aria_brain import ask_aria
        summary = ask_aria(
            f"Page title: {title}. Content: {body}",
            "Summarize this webpage in 2 short sentences for a blind user. "
            "Tell what the page is about and what they can do here. Be natural and concise."
        )
        speak(summary)
        _next_options()
    except Exception as e:
        print(f"Page summary error: {e}")

def _next_options():
    speak("Say read page, scroll down, click, go back, or ask me anything about this page.")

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
    # go directly to search results — no need to find search box
    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    if not safe_get(search_url):
        return
    try:
        time.sleep(2)
        _read_and_store_results()
    except Exception as e:
        speak("Sorry, search failed.")
        print(f"Search error: {e}")

def _read_and_store_results():
    global _last_search_results
    try:
        driver = get_driver()
        time.sleep(3)
        result_data = []

        # Use JavaScript to extract results — works regardless of Google's HTML changes
        js_results = driver.execute_script("""
            var results = [];
            var links = document.querySelectorAll('a[href]');
            for (var i = 0; i < links.length; i++) {
                var href = links[i].href;
                var text = links[i].innerText.trim();
                if (text.length > 10 &&
                    href.startsWith('http') &&
                    href.indexOf('google.com') === -1 &&
                    href.indexOf('googleapis') === -1 &&
                    href.indexOf('gstatic') === -1 &&
                    href.indexOf('accounts.') === -1 &&
                    href.indexOf('support.') === -1) {
                    results.push({text: text.substring(0,80), href: href});
                }
                if (results.length >= 5) break;
            }
            return results;
        """)

        if js_results:
            result_data = js_results[:5]

        if not result_data:
            speak("I couldn't find any results. Try searching again.")
            return

        _last_search_results = result_data
        speak(f"Here are the top {len(result_data)} results.")
        for i, r in enumerate(result_data, 1):
            speak(f"Result {i}. {r['text']}")
            time.sleep(0.2)
        speak("Say the number to open — one, two, three, four, or five.")
        time.sleep(1.5)
        choice = listen(timeout=15)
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
                page_summary()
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
        choice = listen(timeout=10)
        if choice:
            num = extract_number(choice)
            if num and num <= len(links):
                js_click(links[num - 1])
                time.sleep(2)
                speak(f"Opened link {num}.")
                page_summary()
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
        time.sleep(2)
        page_summary()
    except:
        speak("Sorry, couldn't go back.")

def go_forward():
    try:
        get_driver().forward()
        time.sleep(2)
        page_summary()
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
    if safe_get(url):
        page_summary()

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
        try:
            el = driver.find_element(By.PARTIAL_LINK_TEXT, text)
            js_click(el); time.sleep(1.5); speak(f"Clicked {text}."); return
        except NoSuchElementException:
            pass
        for b in driver.find_elements(By.TAG_NAME, "button"):
            if text.lower() in b.text.lower():
                js_click(b); time.sleep(1.5); speak(f"Clicked {text}."); return
        els = driver.find_elements(By.XPATH,
            f"//*[contains(translate(@aria-label,'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
            f"'abcdefghijklmnopqrstuvwxyz'),'{text.lower()}')]")
        if els:
            js_click(els[0]); time.sleep(1.5); speak(f"Clicked {text}."); return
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
    time.sleep(5)
    try:
        driver = get_driver()
        # Use JavaScript to extract video titles
        video_data = driver.execute_script("""
            var results = [];
            var titles = document.querySelectorAll('ytd-video-renderer #video-title, ytd-video-renderer h3 a');
            for (var i = 0; i < titles.length; i++) {
                var text = titles[i].innerText.trim() || titles[i].getAttribute('title') || '';
                var href = titles[i].href || '';
                if (text.length > 3) {
                    results.push({text: text, href: href});
                }
                if (results.length >= 5) break;
            }
            return results;
        """)

        if not video_data:
            # fallback to selenium
            els = driver.find_elements(By.CSS_SELECTOR, "ytd-video-renderer #video-title")
            video_data = [{"text": e.text.strip(), "href": e.get_attribute("href") or ""}
                         for e in els if e.text.strip()][:5]

        if not video_data:
            speak("Couldn't find any videos. Please try again.")
            return

        # store as list for js_click to use
        video_elements = driver.find_elements(By.CSS_SELECTOR, "ytd-video-renderer #video-title")
        video_elements = [v for v in video_elements if v.text.strip()][:5]

        speak(f"Found {len(video_data)} videos.")
        for i, v in enumerate(video_data, 1):
            speak(f"Video {i}. {v['text'][:60]}")
            time.sleep(0.2)
        speak("Say the number — one, two, three, four, or five.")
        time.sleep(2.0)
        choice = listen(timeout=15)
        num = extract_number(choice) if choice else None
        if not num:
            speak("Didn't catch that. Which number? Say one to five.")
            time.sleep(1.5)
            choice2 = listen(timeout=10)
            num = extract_number(choice2) if choice2 else 1
        if not num or num > len(video_data):
            num = 1
        speak(f"Opening video {num}.")
        if video_elements and num <= len(video_elements):
            js_click(video_elements[num - 1])
        else:
            href = video_data[num-1].get("href","")
            if href:
                driver.get(href)
            else:
                speak("Sorry, couldn't open that video.")
                return
        time.sleep(5)
        speak(f"Playing video {num}. Say pause, play, forward, rewind, or go back.")
        youtube_control_loop()
    except Exception as e:
        speak("Sorry, something went wrong with YouTube.")
        print(f"YouTube error: {e}")

def youtube_control_loop():
    time.sleep(2)
    while True:
        cmd = listen(timeout=15)
        if not cmd:
            continue
        c = cmd.lower()
        try:
            body = get_driver().find_element(By.TAG_NAME, "body")
        except:
            speak("Browser was closed."); break

        if any(w in c for w in ["pause", "stop"]):
            body.send_keys("k"); speak("Paused.")
        elif any(w in c for w in ["play", "resume", "continue"]):
            body.send_keys("k"); speak("Playing.")
        elif any(w in c for w in ["forward", "skip", "next"]):
            body.send_keys("l"); speak("Skipped forward.")
        elif any(w in c for w in ["rewind", "backward"]):
            body.send_keys("j"); speak("Rewound.")
        elif any(w in c for w in ["fullscreen", "full screen"]):
            body.send_keys("f"); speak("Toggled fullscreen.")
        elif any(w in c for w in ["go back", "exit", "leave", "close", "done", "quit"]):
            speak("Leaving YouTube."); go_back(); break
        else:
            speak("Say pause, play, forward, rewind, or go back.")

# ══════════════════════════════════════════
# GMAIL
# ══════════════════════════════════════════
def read_emails():
    speak("Opening Gmail inbox.")
    if not safe_get("https://mail.google.com"):
        return
    time.sleep(4)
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
        time.sleep(1.2)
        choice = listen(timeout=10)
        if not choice: return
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
# WHATSAPP — Full Control
# ══════════════════════════════════════════
def whatsapp_send(contact=None, message=None):
    speak("Opening WhatsApp.")
    if not safe_get("https://web.whatsapp.com"):
        return
    time.sleep(4)
    if not contact:
        contact = listen("Who do you want to message?")
    if not contact:
        speak("I didn't catch the contact name.")
        return
    try:
        search = wait_for(
            By.CSS_SELECTOR, "div[contenteditable='true'][data-tab='3']", timeout=15)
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
            time.sleep(1.2)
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

def whatsapp_send_link(contact=None):
    """Copy current URL and send to WhatsApp contact."""
    try:
        current_url = get_driver().current_url
        speak(f"Current link is {current_url}.")
        if not contact:
            contact = listen("Who should I send this link to?")
        if not contact:
            speak("I didn't catch the contact name.")
            return
        whatsapp_send(contact, f"Here's the link: {current_url}")
    except Exception as e:
        speak("Sorry, couldn't get the current link.")
        print(f"Send link error: {e}")

def whatsapp_send_screenshot(contact=None):
    """Take screenshot and send to WhatsApp contact."""
    try:
        import pyautogui
        path = os.path.expanduser("~\\Pictures\\aria_share.png")
        screenshot = pyautogui.screenshot()
        screenshot.save(path)
        speak("Screenshot taken.")
        if not contact:
            contact = listen("Who should I send this screenshot to?")
        if not contact:
            speak("I didn't catch the contact name.")
            return
        speak(f"Opening WhatsApp to send screenshot to {contact}.")
        if not safe_get("https://web.whatsapp.com"):
            return
        time.sleep(4)
        search = wait_for(By.CSS_SELECTOR, "div[contenteditable='true'][data-tab='3']", timeout=15)
        if not search:
            speak("Couldn't find WhatsApp. Make sure you are logged in.")
            return
        search.clear()
        search.send_keys(contact)
        time.sleep(2)
        result = wait_for(By.CSS_SELECTOR, "span[title]", timeout=5)
        if result:
            js_click(result)
            time.sleep(1.5)
        # click attach button
        attach = wait_for(By.CSS_SELECTOR, "span[data-icon='attach-menu-plus']", timeout=5)
        if attach:
            js_click(attach)
            time.sleep(1)
        # click image option
        img_input = wait_for(By.CSS_SELECTOR, "input[accept*='image']", timeout=5)
        if img_input:
            img_input.send_keys(path)
            time.sleep(2)
        speak("Screenshot attached. Say yes to send or no to cancel.")
        time.sleep(1.2)
        confirm = listen(timeout=8)
        if confirm and "yes" in confirm:
            send_btn = wait_for(By.CSS_SELECTOR, "span[data-icon='send']", timeout=5)
            if send_btn:
                js_click(send_btn)
                speak("Screenshot sent!")
            else:
                speak("Couldn't find send button.")
        else:
            speak("Screenshot cancelled.")
    except Exception as e:
        speak("Sorry, couldn't send the screenshot.")
        print(f"Screenshot send error: {e}")

# ══════════════════════════════════════════
# GITHUB DEEP CONTROL
# ══════════════════════════════════════════
def github_control(command=""):
    c = command.lower()
    if any(w in c for w in ["my repos", "list repos", "my repositories", "how many repos"]):
        safe_get("https://github.com?tab=repositories")
        time.sleep(3)
        repos = get_driver().find_elements(By.CSS_SELECTOR, "a[itemprop='name codeRepository']")
        if repos:
            speak(f"You have {len(repos)} repositories.")
            for i, r in enumerate(repos[:5], 1):
                speak(f"{i}. {r.text.strip()}")
        else:
            page_summary()
        return

    if any(w in c for w in ["trending", "popular repos", "search repos"]):
        query = c
        for w in ["search repos", "trending", "popular repos", "github"]:
            query = query.replace(w, "").strip()
        if query:
            safe_get(f"https://github.com/search?q={query.replace(' ','+')}&type=repositories")
        else:
            safe_get("https://github.com/trending")
        time.sleep(3)
        page_summary()
        return

    if any(w in c for w in ["profile link", "share profile", "my profile"]):
        safe_get("https://github.com")
        time.sleep(2)
        try:
            profile = get_driver().find_element(By.CSS_SELECTOR, "a[href*='Era-Of-Tharuna']")
            url = profile.get_attribute("href")
            speak(f"Your GitHub profile link is {url}.")
        except:
            speak("Your GitHub profile is at github.com/Era-Of-Tharuna")
        return

    # default — just open GitHub
    safe_get("https://github.com")
    time.sleep(2)
    page_summary()

# ══════════════════════════════════════════
# GEMINI INTEGRATION
# ══════════════════════════════════════════
def open_gemini(query=None):
    speak("Opening Gemini.")
    if not safe_get("https://gemini.google.com"):
        return
    time.sleep(4)
    if not query:
        query = listen("What do you want to ask Gemini?")
    if not query:
        speak("Gemini is open. Ask me anything.")
        return
    try:
        # find Gemini input box
        input_box = wait_for(By.CSS_SELECTOR,
            "div[contenteditable='true'], textarea, input[type='text']", timeout=10)
        if input_box:
            input_box.click()
            input_box.send_keys(query)
            time.sleep(0.5)
            input_box.send_keys(Keys.RETURN)
            time.sleep(4)
            # read response
            response = get_visible_text(max_chars=800)
            if response:
                speak(f"Gemini says: {response[:500]}")
            else:
                speak("Gemini responded but I couldn't read the answer.")
        else:
            speak("Couldn't find Gemini input box. Try again.")
    except Exception as e:
        speak("Sorry, something went wrong with Gemini.")
        print(f"Gemini error: {e}")

# ══════════════════════════════════════════
# COPY CURRENT LINK
# ══════════════════════════════════════════
def copy_current_link():
    try:
        url = get_driver().current_url
        import subprocess
        subprocess.run(['clip'], input=url.encode(), check=True)
        speak(f"Link copied. The current page is {url}.")
        return url
    except:
        speak("Sorry, couldn't copy the link.")
        return None

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def handle_browser_command(command):
    c = command.lower()

    # reset browser
    if any(w in c for w in ["reset browser", "restart browser", "reopen browser"]):
        reset_driver(); return True

    # open result
    if any(w in c for w in ["open result", "open link", "first link", "second link",
                              "third link", "fourth link", "fifth link",
                              "open first", "open second", "open third", "open fourth", "open fifth"]):
        if not any(w in c for w in ["scroll", "go up", "go down", "move"]):
            open_result(c); return True

    # google search
    if any(w in c for w in ["search for", "search", "google", "look up", "find information", "find out"]):
        query = c
        for w in ["search for", "search about", "search", "google for", "google",
                  "look up", "find information about", "find information",
                  "find out about", "find out", "please"]:
            query = query.replace(w, "").strip()
        google_search(query if query else None); return True

    # youtube
    if any(w in c for w in ["youtube", "watch", "play video", "play song", "play music",
                              "tamil songs", "english songs", "play tamil", "play english",
                              "video", "songs", "music on youtube"]):
        query = c
        for w in ["open the", "open", "youtube", "watch", "play video", "play song",
                  "play music", "play", "video on youtube", "songs on youtube",
                  "music on youtube", "on youtube", "please", "songs", "music",
                  "video", "the", "a", "an"]:
            query = query.replace(w, "").strip()
        if not query or len(query) < 2:
            safe_get("https://youtube.com")
            speak("YouTube is open. What do you want to watch?")
            song = listen(timeout=10)
            if song: youtube_search(song)
        else:
            youtube_search(query)
        return True

    # spotify
    if any(w in c for w in ["spotify", "open spotify"]):
        safe_get("https://open.spotify.com"); speak("Spotify is open."); return True

    # gmail
    if any(w in c for w in ["gmail", "read email", "read mail", "check email",
                              "check mail", "open mail", "open gmail", "my emails"]):
        read_emails(); return True

    # whatsapp
    if any(w in c for w in ["send screenshot", "share screenshot"]):
        contact = c
        for w in ["send screenshot to", "share screenshot to", "send screenshot", "share screenshot"]:
            contact = contact.replace(w, "").strip()
        whatsapp_send_screenshot(contact if contact else None); return True

    if any(w in c for w in ["send this link", "share this link", "send link"]):
        contact = c
        for w in ["send this link to", "share this link to", "send link to",
                  "send this link", "share this link", "send link"]:
            contact = contact.replace(w, "").strip()
        whatsapp_send_link(contact if contact else None); return True

    if any(w in c for w in ["whatsapp", "send message", "whats app", "message"]):
        whatsapp_send(); return True

    # github
    if any(w in c for w in ["github", "git hub", "my repos", "trending repos"]):
        github_control(c); return True

    # gemini
    if any(w in c for w in ["gemini", "ask gemini", "open gemini"]):
        query = c
        for w in ["ask gemini", "open gemini", "gemini"]:
            query = query.replace(w, "").strip()
        open_gemini(query if query else None); return True

    # copy link
    if any(w in c for w in ["copy link", "copy this link", "copy url"]):
        copy_current_link(); return True

    # page reading
    if any(w in c for w in ["read page", "read this", "read the page", "read content",
                              "read aloud", "tell me what", "what does it say"]):
        read_page(); return True

    if any(w in c for w in ["summarize", "summary", "what is on this page",
                              "what is this page", "explain this page",
                              "what is here", "describe this page"]):
        page_summary(); return True

    if any(w in c for w in ["read headings", "headings", "what are the headings"]):
        read_headings(); return True

    if any(w in c for w in ["read links", "show links", "list links"]):
        read_links(); return True

    # scrolling
    if any(w in c for w in ["scroll down", "go down", "move down"]):
        scroll_down(); return True
    if any(w in c for w in ["scroll up", "go up", "move up"]):
        scroll_up(); return True
    if any(w in c for w in ["top of page", "go to top", "scroll to top"]):
        scroll_top(); return True
    if any(w in c for w in ["bottom of page", "go to bottom", "scroll to bottom"]):
        scroll_bottom(); return True

    # navigation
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

    # click
    if any(w in c for w in ["click", "press", "tap", "select"]):
        if "result" not in c and "link" not in c:
            target = c
            for w in ["click on", "click", "press", "tap", "select", "please", "the", "button"]:
                target = target.replace(w, "").strip()
            click_element(target if target else None); return True

    # login / forms
    if any(w in c for w in ["login", "log in", "sign in"]):
        do_login(); return True
    if any(w in c for w in ["fill", "type in", "enter text", "input", "write in"]):
        fill_form(); return True
    if any(w in c for w in ["submit", "send form", "done filling"]):
        submit_form(); return True

    # search on page
    if any(w in c for w in ["find on page", "search on page", "search here", "find here"]):
        query = c
        for w in ["find on page", "search on page", "search here", "find here"]:
            query = query.replace(w, "").strip()
        search_on_page(query if query else None); return True

    # close browser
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