import time
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from aria_brain import speak, listen, reset_proactive_timer

# ══════════════════════════════════════════
# REUSE BROWSER.PY DRIVER — no new Chrome!
# ══════════════════════════════════════════
def get_driver():
    from browser import get_driver as browser_get_driver
    return browser_get_driver()

def safe_get(url):
    from browser import safe_get as browser_safe_get
    return browser_safe_get(url)

def js_click(element):
    try:
        get_driver().execute_script("arguments[0].scrollIntoView(true);", element)
        time.sleep(0.2)
        get_driver().execute_script("arguments[0].click();", element)
        return True
    except:
        return False

def wait_clickable(by, value, timeout=8):
    try:
        return WebDriverWait(get_driver(), timeout).until(
            EC.element_to_be_clickable((by, value))
        )
    except TimeoutException:
        return None

def extract_number(text):
    if not text: return None
    text = text.lower()
    if any(w in text for w in ["one","1","first"]):   return 1
    if any(w in text for w in ["two","2","second"]):  return 2
    if any(w in text for w in ["three","3","third"]): return 3
    if any(w in text for w in ["four","4","fourth"]): return 4
    if any(w in text for w in ["five","5","fifth"]):  return 5
    return None

# ══════════════════════════════════════════
# READ EMAILS
# ══════════════════════════════════════════
def read_emails():
    speak("Opening your Gmail inbox.")
    if not safe_get("https://mail.google.com/mail/u/0/#inbox"):
        return
    time.sleep(4)
    try:
        driver = get_driver()

        # wait for inbox to load
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "tr.zA"))
            )
        except:
            speak("Gmail inbox didn't load. Please make sure you are logged in.")
            return

        emails = driver.find_elements(By.CSS_SELECTOR, "tr.zA")[:5]
        if not emails:
            speak("No emails found. Please log in to Gmail first.")
            return

        speak(f"You have {len(emails)} emails.")
        for i, email in enumerate(emails, 1):
            try:
                sender = ""
                for sel in [".yP", ".zF", "span[email]", ".bA4 span"]:
                    try:
                        sender = email.find_element(By.CSS_SELECTOR, sel).text.strip()
                        if sender: break
                    except: continue

                subject = ""
                for sel in [".bog", ".y6", ".bqe"]:
                    try:
                        subject = email.find_element(By.CSS_SELECTOR, sel).text.strip()
                        if subject: break
                    except: continue

                is_unread = "zE" in (email.get_attribute("class") or "")
                status    = "unread" if is_unread else "read"
                speak(f"Email {i}. {status}. From {sender}. Subject: {subject}.")
                time.sleep(0.2)
            except:
                speak(f"Email {i}. Could not read details.")

        speak("Say open email one to five, or compose new email.")
        time.sleep(1.2)
        choice = listen(timeout=10)
        if not choice: return

        if any(w in choice.lower() for w in ["compose","new","write","send"]):
            compose_email(); return

        num = extract_number(choice)
        if num and num <= len(emails):
            speak(f"Opening email {num}.")
            js_click(emails[num - 1])
            time.sleep(3)
            _read_open_email()

    except Exception as e:
        speak("Sorry, couldn't read emails.")
        print(f"Gmail read error: {e}")

def _read_open_email():
    try:
        driver = get_driver()
        time.sleep(2)
        body_el = None
        for sel in [".a3s.aiL", ".a3s", ".ii.gt div", ".Am.Al.editable"]:
            try:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                if els:
                    body_el = els[0]; break
            except: continue

        if body_el:
            text = body_el.text.strip()[:1500]
            speak(text if text else "The email body is empty.")
        else:
            speak("Couldn't read the email body.")

        speak("Say reply, delete, or go back.")
        time.sleep(1.0)
        action = listen(timeout=10)
        if not action: return

        if any(w in action.lower() for w in ["reply","respond"]):
            reply_email()
        elif any(w in action.lower() for w in ["delete","trash"]):
            delete_email()
        elif any(w in action.lower() for w in ["back","inbox"]):
            driver.back(); time.sleep(2)
    except Exception as e:
        speak("Sorry, something went wrong reading the email.")
        print(f"Email body error: {e}")

# ══════════════════════════════════════════
# COMPOSE EMAIL
# ══════════════════════════════════════════
def compose_email(to=None, subject=None, body=None):
    speak("Going to Gmail.")
    if not safe_get("https://mail.google.com/mail/u/0/#inbox"):
        return
    time.sleep(4)

    try:
        driver = get_driver()

        # click compose button
        compose_btn = None
        for sel in ["div.T-I.T-I-KE.L3", "div[gh='cm']",
                    "//div[contains(@class,'T-I-KE')]",
                    "//div[normalize-space()='Compose']"]:
            try:
                if sel.startswith("//"):
                    compose_btn = wait_clickable(By.XPATH, sel, timeout=5)
                else:
                    compose_btn = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if compose_btn: break
            except: continue

        if not compose_btn:
            speak("Couldn't find the compose button.")
            return

        js_click(compose_btn)
        time.sleep(3)  # wait for compose window to fully load
        speak("Compose window is open.")

        # TO
        if not to:
            to = listen("Who do you want to send the email to?")
        if not to:
            speak("I didn't catch the recipient."); return

        to_field = None
        for sel in ["input[name='to']", "textarea[name='to']",
                    "div[aria-label='To recipients']",
                    "div[aria-label='To']", "input[aria-label='To']"]:
            try:
                to_field = wait_clickable(By.CSS_SELECTOR, sel, timeout=8)
                if to_field: break
            except: continue

        # fallback — try finding any input inside compose window
        if not to_field:
            try:
                inputs = get_driver().find_elements(
                    By.CSS_SELECTOR, "div.nH.Hd input")
                if inputs:
                    to_field = inputs[0]
            except: pass

        if to_field:
            to_field.click()
            to_field.send_keys(to)
            to_field.send_keys(Keys.TAB)
            time.sleep(0.5)
        else:
            speak("Couldn't find the To field."); return

        # SUBJECT
        if not subject:
            subject = listen("What is the subject?")
        if subject:
            for sel in ["input[name='subjectbox']", "input[aria-label='Subject']"]:
                try:
                    sf = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                    if sf:
                        sf.click()
                        sf.send_keys(subject)
                        time.sleep(0.5)
                        break
                except: continue

        # BODY
        if not body:
            body = listen("What do you want to say?", timeout=15)
        if body:
            for sel in ["div[aria-label='Message Body']",
                        "div.Am.Al.editable", "div[aria-multiline='true']"]:
                try:
                    bf = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                    if bf:
                        bf.click()
                        bf.send_keys(body)
                        time.sleep(0.5)
                        break
                except: continue

        speak(f"Email ready. To {to}. Say yes to send or no to cancel.")
        time.sleep(1.0)
        confirm = listen(timeout=8)

        if confirm and "yes" in confirm.lower():
            sent = False
            for sel in ["div[aria-label*='Send']", "div[data-tooltip*='Send']"]:
                try:
                    sb = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                    if sb:
                        js_click(sb)
                        sent = True; break
                except: continue
            if not sent:
                driver.find_element(
                    By.TAG_NAME, "body").send_keys(Keys.CONTROL + Keys.RETURN)
            time.sleep(2)
            speak("Email sent!")
        else:
            speak("Email cancelled.")
            try:
                cb = driver.find_elements(
                    By.CSS_SELECTOR,
                    "img[aria-label*='Discard'], div[aria-label*='Discard']")
                if cb: js_click(cb[0])
            except: pass

    except Exception as e:
        speak("Sorry, something went wrong composing the email.")
        print(f"Compose error: {e}")

# ══════════════════════════════════════════
# REPLY EMAIL
# ══════════════════════════════════════════
def reply_email(message=None):
    try:
        speak("Opening reply window.")
        driver    = get_driver()
        reply_btn = None
        for sel in ["span[data-tooltip='Reply']", "div[aria-label='Reply']",
                    "//span[@data-tooltip='Reply']"]:
            try:
                if sel.startswith("//"):
                    reply_btn = wait_clickable(By.XPATH, sel, timeout=5)
                else:
                    reply_btn = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if reply_btn: break
            except: continue

        if not reply_btn:
            speak("Couldn't find the reply button."); return

        js_click(reply_btn)
        time.sleep(1.5)

        if not message:
            message = listen("What do you want to reply?", timeout=15)
        if not message:
            speak("I didn't catch your reply."); return

        for sel in ["div[aria-label='Message Body']", "div.Am.Al.editable"]:
            try:
                rb = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if rb:
                    rb.click()
                    rb.send_keys(message)
                    time.sleep(0.5)
                    break
            except: continue

        speak("Reply ready. Say yes to send or no to cancel.")
        time.sleep(1.0)
        confirm = listen(timeout=8)

        if confirm and "yes" in confirm.lower():
            sent = False
            for sel in ["div[aria-label*='Send']", "div[data-tooltip*='Send']"]:
                try:
                    sb = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                    if sb:
                        js_click(sb); sent = True; break
                except: continue
            if not sent:
                driver.find_element(
                    By.TAG_NAME, "body").send_keys(Keys.CONTROL + Keys.RETURN)
            time.sleep(2)
            speak("Reply sent!")
        else:
            speak("Reply cancelled.")

    except Exception as e:
        speak("Sorry, couldn't send the reply.")
        print(f"Reply error: {e}")

# ══════════════════════════════════════════
# DELETE EMAIL
# ══════════════════════════════════════════
def delete_email():
    try:
        confirm = listen("Are you sure? Say yes or no.")
        if not confirm or "yes" not in confirm.lower():
            speak("Delete cancelled."); return
        get_driver().find_element(By.TAG_NAME, "body").send_keys("#")
        time.sleep(2)
        speak("Email moved to trash.")
    except Exception as e:
        speak("Sorry, couldn't delete the email.")
        print(f"Delete error: {e}")

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def handle_gmail_command(command):
    c = command.lower()
    if any(w in c for w in ["read email","read mail","check email","check mail",
                              "open gmail","open mail","my emails","inbox"]):
        read_emails(); return True
    if any(w in c for w in ["compose","new email","write email",
                              "send email","send a mail","new mail"]):
        compose_email(); return True
    if any(w in c for w in ["reply","respond to email"]):
        reply_email(); return True
    if any(w in c for w in ["delete email","trash email","remove email"]):
        delete_email(); return True
    return False

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak("ARIA Gmail ready. Say read emails, compose email, or check inbox.")
    while True:
        command = listen("Listening.")
        if not command:
            continue
        if any(w in command.lower() for w in ["exit","quit","bye","stop aria"]):
            speak("Closing Gmail. Talk later!")
            break
        handled = handle_gmail_command(command)
        if not handled:
            speak("Try: read emails, compose email, or check inbox.")