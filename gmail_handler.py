import time
import threading
import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from aria_brain import speak, listen, ask_aria, reset_proactive_timer

# ══════════════════════════════════════════
# REUSE BROWSER.PY DRIVER — no new Chrome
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

def wait_clickable(by, value, timeout=10):
    try:
        return WebDriverWait(get_driver(), timeout).until(
            EC.element_to_be_clickable((by, value))
        )
    except TimeoutException:
        return None

def wait_for(by, value, timeout=10):
    try:
        return WebDriverWait(get_driver(), timeout).until(
            EC.presence_of_element_located((by, value))
        )
    except TimeoutException:
        return None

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
# READ EMAILS — human summary style
# ══════════════════════════════════════════
def read_emails():
    speak("Opening your Gmail inbox.")
    if not safe_get("https://mail.google.com/mail/u/0/#inbox"):
        return
    time.sleep(4)
    try:
        driver = get_driver()
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "tr.zA"))
            )
        except:
            speak("Gmail didn't load. Make sure you are logged in.")
            return

        emails = driver.find_elements(By.CSS_SELECTOR, "tr.zA")[:5]
        if not emails:
            speak("No emails found. Please log in to Gmail first.")
            return

        speak(f"You have {len(emails)} emails. Let me give you a quick summary.")
        time.sleep(0.3)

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

                # human-style summary using Groq
                summary = ask_aria(
                    f"Email from {sender}. Subject: {subject}.",
                    "Describe this email in one casual sentence like a human friend would. "
                    "Example: 'Looks like Priya sent you something about the project deadline.' "
                    "Keep it very short and natural. Don't say 'This email is about'."
                )
                speak(f"Email {i}. {status}. {summary}")
                time.sleep(0.3)
            except:
                speak(f"Email {i}. Could not read details.")

        speak("Say open email one to five, compose new email, or go back.")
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

        # get email body
        body_el = None
        for sel in [".a3s.aiL", ".a3s", ".ii.gt div", ".Am.Al.editable"]:
            try:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                if els:
                    body_el = els[0]; break
            except: continue

        if body_el:
            raw_text = body_el.text.strip()[:1500]
            # summarize like a human instead of reading robotically
            if raw_text:
                summary = ask_aria(
                    f"Email content: {raw_text}",
                    "Summarize this email in 2-3 casual sentences like a human friend reading it to you. "
                    "Start with what it's about, then the key points, then if any action is needed. "
                    "Be warm and natural. Never say 'This email says' — just summarize naturally."
                )
                speak(summary)
            else:
                speak("The email body is empty.")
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
# AI COMPOSE — ARIA writes the full email
# ══════════════════════════════════════════
def compose_email(to=None, subject=None, body=None):
    speak("Sure! Let me help you compose an email.")

    # get recipient
    if not to:
        to = listen("Who do you want to send the email to?", timeout=10)
    if not to:
        speak("I didn't catch the recipient."); return

    # get topic
    if not subject:
        subject = listen("What is the subject or topic of this email?", timeout=10)
    if not subject:
        speak("I didn't catch the subject."); return

    # ask for any extra details
    extra = listen("Any specific details or points to include? Say skip to let me write it.", timeout=10)
    if extra and "skip" in extra.lower():
        extra = ""

    # ARIA writes the full email using Groq
    speak("Let me write that for you.")
    prompt = f"Write a professional email to {to} about: {subject}."
    if extra:
        prompt += f" Include these points: {extra}."

    email_body = ask_aria(
        prompt,
        "Write a complete, professional email body. "
        "Start with a proper greeting, write clear paragraphs, end with a professional sign-off. "
        "Do NOT include subject line — just the email body. "
        "Keep it concise but complete. Use formal but warm tone."
    )

    speak(f"Here's the email I wrote. To: {to}. Subject: {subject}.")
    speak(email_body[:300])  # read first 300 chars
    speak("Should I send this? Say yes to send, no to cancel, or rewrite to try again.")
    time.sleep(1.2)
    confirm = listen(timeout=10)

    if not confirm:
        speak("Cancelled."); return

    if "rewrite" in confirm.lower():
        compose_email(to, subject)
        return

    if "yes" not in confirm.lower():
        speak("Email cancelled."); return

    # now open Gmail and send
    speak("Sending your email now.")
    _send_email_via_gmail(to, subject, email_body)

def _send_email_via_gmail(to, subject, body):
    if not safe_get("https://mail.google.com/mail/u/0/#inbox"):
        return
    time.sleep(4)
    try:
        driver = get_driver()

        # click compose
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
            speak("Couldn't find the compose button."); return

        js_click(compose_btn)
        time.sleep(3)

        # fill TO field
        to_field = None
        for sel in ["input[name='to']", "textarea[name='to']",
                    "div[aria-label='To recipients']",
                    "div[aria-label='To']", "input[aria-label='To']"]:
            try:
                to_field = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if to_field: break
            except: continue

        if not to_field:
            try:
                inputs = driver.find_elements(By.CSS_SELECTOR, "div.nH.Hd input")
                if inputs: to_field = inputs[0]
            except: pass

        if to_field:
            to_field.click()
            to_field.send_keys(to)
            to_field.send_keys(Keys.TAB)
            time.sleep(0.5)
        else:
            speak("Couldn't find the To field."); return

        # fill subject
        for sel in ["input[name='subjectbox']", "input[aria-label='Subject']"]:
            try:
                sf = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if sf:
                    sf.click()
                    sf.send_keys(subject)
                    time.sleep(0.3)
                    break
            except: continue

        # fill body
        for sel in ["div[aria-label='Message Body']",
                    "div.Am.Al.editable", "div[aria-multiline='true']"]:
            try:
                bf = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if bf:
                    bf.click()
                    bf.send_keys(body)
                    time.sleep(0.3)
                    break
            except: continue

        # send
        sent = False
        for sel in ["div[aria-label*='Send']", "div[data-tooltip*='Send']"]:
            try:
                sb = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if sb:
                    js_click(sb)
                    sent = True; break
            except: continue

        if not sent:
            driver.find_element(By.TAG_NAME, "body").send_keys(Keys.CONTROL + Keys.RETURN)

        time.sleep(2)
        speak("Email sent successfully!")

    except Exception as e:
        speak("Sorry, something went wrong sending the email.")
        print(f"Send email error: {e}")

# ══════════════════════════════════════════
# SMART REPLY — ARIA drafts reply
# ══════════════════════════════════════════
def reply_email(message=None):
    try:
        driver = get_driver()

        # get email content for context
        email_content = ""
        for sel in [".a3s.aiL", ".a3s"]:
            try:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                if els:
                    email_content = els[0].text.strip()[:500]
                    break
            except: continue

        if not message:
            # ask if user wants AI reply or manual
            speak("Should I write a reply for you? Say yes or tell me what to say.")
            time.sleep(1.0)
            user_input = listen(timeout=10)

            if not user_input:
                speak("Cancelled."); return

            if "yes" in user_input.lower() or "write" in user_input.lower():
                # AI writes the reply
                speak("Writing a reply for you.")
                message = ask_aria(
                    f"Original email: {email_content}",
                    "Write a short, professional reply to this email. "
                    "Be warm, clear and concise. Just the reply body, no subject."
                )
                speak(f"Here's my reply: {message[:200]}")
                speak("Say yes to send or no to cancel.")
                time.sleep(1.0)
                confirm = listen(timeout=8)
                if not confirm or "yes" not in confirm.lower():
                    speak("Reply cancelled."); return
            else:
                message = user_input

        # find reply button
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

        for sel in ["div[aria-label='Message Body']", "div.Am.Al.editable"]:
            try:
                rb = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if rb:
                    rb.click()
                    rb.send_keys(message)
                    time.sleep(0.3)
                    break
            except: continue

        # send
        sent = False
        for sel in ["div[aria-label*='Send']", "div[data-tooltip*='Send']"]:
            try:
                sb = wait_clickable(By.CSS_SELECTOR, sel, timeout=5)
                if sb:
                    js_click(sb); sent = True; break
            except: continue

        if not sent:
            driver.find_element(By.TAG_NAME, "body").send_keys(Keys.CONTROL + Keys.RETURN)

        time.sleep(2)
        speak("Reply sent!")

    except Exception as e:
        speak("Sorry, couldn't send the reply.")
        print(f"Reply error: {e}")

# ══════════════════════════════════════════
# DELETE EMAIL
# ══════════════════════════════════════════
def delete_email():
    try:
        confirm = listen("Are you sure? Say yes to delete.")
        if not confirm or "yes" not in confirm.lower():
            speak("Delete cancelled."); return
        get_driver().find_element(By.TAG_NAME, "body").send_keys("#")
        time.sleep(2)
        speak("Email moved to trash.")
    except Exception as e:
        speak("Sorry, couldn't delete the email.")
        print(f"Delete error: {e}")

# ══════════════════════════════════════════
# SCHEDULED EMAIL
# ══════════════════════════════════════════
_scheduled_emails = []

def schedule_email():
    speak("Sure! Let's schedule an email.")
    to = listen("Who do you want to send it to?", timeout=10)
    if not to: speak("Didn't catch recipient."); return

    subject = listen("What is the subject?", timeout=10)
    if not subject: speak("Didn't catch subject."); return

    when = listen("When should I send it? Say something like tomorrow at 9 AM or in 2 hours.", timeout=10)
    if not when: speak("Didn't catch the time."); return

    # parse time
    send_time = _parse_schedule_time(when)
    if not send_time:
        speak("Couldn't understand the time. Try saying tomorrow at 9 AM or in 2 hours.")
        return

    _scheduled_emails.append({
        "to": to,
        "subject": subject,
        "send_time": send_time,
        "sent": False
    })

    formatted = send_time.strftime("%I:%M %p on %B %d")
    speak(f"Got it! I'll send the email to {to} about {subject} at {formatted}.")

    # start scheduler thread if not running
    t = threading.Thread(target=_check_scheduled_emails, daemon=True)
    t.start()

def _parse_schedule_time(text):
    try:
        now = datetime.datetime.now()
        t   = text.lower()

        if "tomorrow" in t:
            base = now + datetime.timedelta(days=1)
        else:
            base = now

        # extract hour
        import re
        hour_match = re.search(r'(\d+)\s*(am|pm|a\.m|p\.m)', t)
        if hour_match:
            hour = int(hour_match.group(1))
            ampm = hour_match.group(2)
            if "pm" in ampm and hour != 12: hour += 12
            if "am" in ampm and hour == 12: hour = 0
            return base.replace(hour=hour, minute=0, second=0, microsecond=0)

        # in X hours
        hours_match = re.search(r'in\s+(\d+)\s+hour', t)
        if hours_match:
            return now + datetime.timedelta(hours=int(hours_match.group(1)))

        # in X minutes
        mins_match = re.search(r'in\s+(\d+)\s+min', t)
        if mins_match:
            return now + datetime.timedelta(minutes=int(mins_match.group(1)))

        return None
    except:
        return None

def _check_scheduled_emails():
    while True:
        now = datetime.datetime.now()
        for email in _scheduled_emails:
            if not email["sent"] and now >= email["send_time"]:
                speak(f"Sending scheduled email to {email['to']} now.")
                body = ask_aria(
                    f"Write a professional email to {email['to']} about {email['subject']}.",
                    "Write a complete professional email body. Be clear and concise."
                )
                _send_email_via_gmail(email["to"], email["subject"], body)
                email["sent"] = True
        time.sleep(30)

# ══════════════════════════════════════════
# NEW MAIL NOTIFICATION — background thread
# ══════════════════════════════════════════
_notification_running  = False
_last_known_email_id   = None

def start_email_notifications():
    global _notification_running
    if _notification_running:
        return
    _notification_running = True
    t = threading.Thread(target=_notification_loop, daemon=True)
    t.start()
    print("📧 Email notification thread running...")

def stop_email_notifications():
    global _notification_running
    _notification_running = False

def _notification_loop():
    global _last_known_email_id
    while _notification_running:
        try:
            time.sleep(120)  # check every 2 minutes
            driver = get_driver()
            if not driver: continue

            # silently check Gmail
            current_url = driver.current_url
            driver.get("https://mail.google.com/mail/u/0/#inbox")
            time.sleep(4)

            emails = driver.find_elements(By.CSS_SELECTOR, "tr.zA.zE")  # unread only
            if emails:
                # get first unread email details
                try:
                    sender = ""
                    for sel in [".yP", ".zF"]:
                        try:
                            sender = emails[0].find_element(By.CSS_SELECTOR, sel).text.strip()
                            if sender: break
                        except: continue

                    subject = ""
                    for sel in [".bog", ".y6"]:
                        try:
                            subject = emails[0].find_element(By.CSS_SELECTOR, sel).text.strip()
                            if subject: break
                        except: continue

                    # generate unique id to avoid repeat notifications
                    email_id = f"{sender}_{subject}"
                    if email_id != _last_known_email_id:
                        _last_known_email_id = email_id
                        # speak naturally about new email
                        notification = ask_aria(
                            f"New email from {sender} about: {subject}",
                            "Tell the user about this new email in one casual friendly sentence. "
                            "Like a friend saying 'Hey, you just got an email from...' Keep it very short."
                        )
                        speak(notification)
                        speak("Say read my emails to check it.")
                except:
                    pass

            # go back to what user was doing
            if current_url and "mail.google" not in current_url:
                try:
                    driver.get(current_url)
                except: pass

        except Exception as e:
            print(f"Email notification error: {e}")
            time.sleep(30)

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

    if any(w in c for w in ["schedule email","scheduled email","send later",
                              "send email tomorrow","send email at"]):
        schedule_email(); return True

    if any(w in c for w in ["reply","respond to email"]):
        reply_email(); return True

    if any(w in c for w in ["delete email","trash email","remove email"]):
        delete_email(); return True

    return False

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak("ARIA Gmail ready. Say read emails, compose email, schedule email, or check inbox.")
    start_email_notifications()
    while True:
        command = listen("Listening.")
        if not command:
            continue
        if any(w in command.lower() for w in ["exit","quit","bye","stop aria"]):
            speak("Closing Gmail. Talk later!")
            break
        handled = handle_gmail_command(command)
        if not handled:
            speak("Try: read emails, compose email, schedule email, or check inbox.")