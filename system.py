import os
import glob
import subprocess
import time
import psutil
import screen_brightness_control as sbc
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from aria_brain import speak, listen, reset_proactive_timer

# ══════════════════════════════════════════
# VOLUME
# ══════════════════════════════════════════
def get_volume_interface():
    devices   = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))

def volume_up():
    try:
        vol = get_volume_interface()
        new = min(100, round(vol.GetMasterVolumeLevelScalar() * 100) + 10)
        vol.SetMasterVolumeLevelScalar(new / 100, None)
        speak(f"Volume is now {new} percent.")
    except Exception as e:
        print(f"Volume error: {e}")
        speak("Sorry, couldn't increase the volume.")

def volume_down():
    try:
        vol = get_volume_interface()
        new = max(0, round(vol.GetMasterVolumeLevelScalar() * 100) - 10)
        vol.SetMasterVolumeLevelScalar(new / 100, None)
        speak(f"Volume is now {new} percent.")
    except Exception as e:
        print(f"Volume error: {e}")
        speak("Sorry, couldn't decrease the volume.")

def set_volume(level):
    try:
        vol = get_volume_interface()
        vol.SetMasterVolumeLevelScalar(max(0, min(100, level)) / 100, None)
        speak(f"Volume set to {level} percent.")
    except:
        speak("Sorry, couldn't set the volume.")

def get_volume():
    try:
        vol = get_volume_interface()
        speak(f"Volume is at {round(vol.GetMasterVolumeLevelScalar() * 100)} percent.")
    except:
        speak("Sorry, couldn't get the volume.")

def mute_volume():
    try:
        vol = get_volume_interface()
        vol.SetMute(not vol.GetMute(), None)
        speak("Muted." if vol.GetMute() else "Unmuted.")
    except:
        speak("Sorry, couldn't mute.")

# ══════════════════════════════════════════
# BRIGHTNESS
# ══════════════════════════════════════════
def brightness_up():
    try:
        level = sbc.get_brightness()[0]
        new   = min(100, level + 10)
        sbc.set_brightness(new)
        speak(f"Brightness is now {new} percent.")
    except:
        speak("Sorry, couldn't increase brightness.")

def brightness_down():
    try:
        level = sbc.get_brightness()[0]
        new   = max(10, level - 10)
        sbc.set_brightness(new)
        speak(f"Brightness is now {new} percent.")
    except:
        speak("Sorry, couldn't decrease brightness.")

def set_brightness(level):
    try:
        sbc.set_brightness(max(10, min(100, level)))
        speak(f"Brightness set to {level} percent.")
    except:
        speak("Sorry, couldn't set brightness.")

def get_brightness():
    try:
        speak(f"Brightness is at {sbc.get_brightness()[0]} percent.")
    except:
        speak("Sorry, couldn't get brightness.")

# ══════════════════════════════════════════
# OPEN IN CHROME — uses browser.py driver
# No double open — just one clean call
# ══════════════════════════════════════════
def chrome(url, label=""):
    try:
        from browser import safe_get, page_summary
        if label:
            speak(f"Opening {label}.")
        if safe_get(url):
            page_summary()
    except Exception as e:
        print(f"Chrome open error: {e}")
        os.system(f'start chrome "{url}"')
        time.sleep(2)

# ══════════════════════════════════════════
# PICK FROM LIST
# ══════════════════════════════════════════
def pick_from_list(results):
    speak(f"I found {len(results)} matches.")
    for idx, r in enumerate(results, start=1):
        name = os.path.basename(r)
        for ext in ['.lnk', '.url', '.exe']:
            name = name.replace(ext, '')
        speak(f"Option {idx}. {name}")
        time.sleep(0.3)

    speak("Which one? Say one, two, three, four, or five.")
    time.sleep(1.5)
    choice = listen(timeout=10)
    if not choice:
        speak("Didn't catch that. Opening the first option.")
        choice = ""

    num = 1
    if   any(w in choice for w in ["two","2","second"]):   num = 2
    elif any(w in choice for w in ["three","3","third"]):  num = 3
    elif any(w in choice for w in ["four","4","fourth"]):  num = 4
    elif any(w in choice for w in ["five","5","fifth"]):   num = 5

    selected = results[min(num, len(results)) - 1]
    name = os.path.basename(selected)
    for ext in ['.lnk', '.url', '.exe']:
        name = name.replace(ext, '')
    speak(f"Opening {name}.")
    return selected

# ══════════════════════════════════════════
# OPEN APP
# ══════════════════════════════════════════
def open_app(app_name=None):
    try:
        if not app_name:
            app_name = listen("What would you like me to open?", timeout=8)
        if not app_name:
            speak("I didn't catch that.")
            return

        n = app_name.lower().strip().replace("open ", "").strip()
        reset_proactive_timer()

        # ── Websites ──
        sites = {
            ("pinterest",):                            ("https://pinterest.com", "Pinterest"),
            ("bolt",):                                 ("https://bolt.new", "Bolt"),
            ("aicte",):                                ("https://aicte-india.org", "AICTE"),
            ("chatfuel",):                             ("https://dashboard.chatfuel.com", "Chatfuel"),
            ("computer vision","annotation","cvat"):   ("https://app.cvat.ai", "CVAT"),
            ("cybrary",):                              ("https://app.cybrary.it", "Cybrary"),
            ("hackerrank","hacker rank"):              ("https://hackerrank.com/dashboard", "HackerRank"),
            ("devpost","dev post"):                    ("https://devpost.com", "Devpost"),
            ("fiverr","fiber","fiver"):                ("https://fiverr.com", "Fiverr"),
            ("freecodecamp","free code camp"):         ("https://freecodecamp.org", "freeCodeCamp"),
            ("github","git hub","get hub"):            ("https://github.com", "GitHub"),
            ("hack the box","hackthebox"):             ("https://hackthebox.com", "Hack The Box"),
            ("hack2skill","hack to skill"):            ("https://hack2skill.com", "Hack2skill"),
            ("irctc","train ticket","railway"):        ("https://www.irctc.co.in", "IRCTC"),
            ("jupyter","jupyterlab","jupiter"):        ("https://jupyter.org/try-jupyter/lab/", "JupyterLite"),
            ("kaggle",):                               ("https://kaggle.com", "Kaggle"),
            ("leetcode","leet code","lee code"):       ("https://leetcode.com", "LeetCode"),
            ("php compiler","php"):                    ("https://onecompiler.com/php", "PHP Compiler"),
            ("pm internship","prime minister intern"): ("https://pminternship.mca.gov.in", "PM Internship"),
            ("oracle","mylearn"):                      ("https://mylearn.oracle.com", "Oracle MyLearn"),
            ("reddit",):                               ("https://reddit.com", "Reddit"),
            ("replit","repl it"):                      ("https://replit.com", "Replit"),
            ("strivers","striver","a2z dsa"):          ("https://takeuforward.org/strivers-a2z-dsa-course/strivers-a2z-dsa-course-sheet-2/", "Strivers A2Z"),
            ("unstop",):                               ("https://unstop.com", "Unstop"),
            ("colab","google colab","collab"):         ("https://colab.research.google.com", "Google Colab"),
            ("coursera","course era"):                 ("https://coursera.org", "Coursera"),
            ("n8n","workflow"):                        ("http://localhost:5678", "n8n"),
            ("yhills","y hills"):                      ("https://yhills.com", "YHills"),
            ("youtube","you tube"):                    ("https://youtube.com", "YouTube"),
            ("gmail","my mail","g mail"):              ("https://mail.google.com", "Gmail"),
            ("stackoverflow","stack overflow"):        ("https://stackoverflow.com", "Stack Overflow"),
            ("chatgpt","chat gpt"):                    ("https://chat.openai.com", "ChatGPT"),
            ("gemini",):                               ("https://gemini.google.com", "Gemini"),
            ("linkedin","linked in"):                  ("https://linkedin.com", "LinkedIn"),
            ("spotify",):                              ("https://open.spotify.com", "Spotify"),
            ("whatsapp",):                             ("https://web.whatsapp.com", "WhatsApp Web"),
            ("google drive","drive"):                  ("https://drive.google.com", "Google Drive"),
            ("google docs","docs"):                    ("https://docs.google.com", "Google Docs"),
            ("google sheets","sheets"):                ("https://sheets.google.com", "Google Sheets"),
            ("google",):                               ("https://google.com", "Google"),
        }

        for keywords, (url, label) in sites.items():
            if any(w in n for w in keywords):
                chrome(url, label)
                return

        # ── Installed apps ──
        apps = {
            ("kiro",):                           r'"C:\Users\bhava\AppData\Local\Programs\Kiro\Kiro.exe"',
            ("vs code","vscode","visual studio"): r'"C:\Users\bhava\AppData\Local\Programs\Microsoft VS Code\Code.exe"',
            ("docker",):                         r'"C:\Program Files\Docker\Docker\Docker Desktop.exe"',
            ("notepad","note pad"):              "notepad.exe",
            ("calculator","calc"):               "calc.exe",
            ("paint",):                          "mspaint.exe",
            ("chrome","google chrome"):          "chrome.exe",
            ("edge","microsoft edge"):           "msedge.exe",
            ("file explorer","explorer"):        "explorer.exe",
            ("task manager",):                   "taskmgr.exe",
            ("cmd","command prompt","terminal"):  "cmd.exe",
            ("settings",):                       "ms-settings:",
            ("camera",):                         "microsoft.windows.camera:",
            ("control panel",):                  "control.exe",
            ("anydesk",):                        "anydesk.exe",
            ("vlc",):                            "vlc.exe",
            ("discord",):                        "discord.exe",
            ("zoom",):                           "zoom.exe",
            ("git bash","gitbash"):              "git-bash.exe",
            ("snipping","snip"):                 "snippingtool.exe",
            ("word","ms word"):                  "winword.exe",
            ("excel","ms excel"):                "excel.exe",
            ("powerpoint","power point","ppt"):  "powerpnt.exe",
            ("power bi","powerbi"):              "PBIDesktop.exe",
        }

        for keywords, exe in apps.items():
            if any(w in n for w in keywords):
                speak(f"Opening {keywords[0].title()}.")
                if exe.startswith("ms-") or exe.startswith("microsoft."):
                    os.system(f"start {exe}")
                else:
                    subprocess.Popen(exe, shell=True)
                return

        # ── File search ──
        speak(f"Let me search your files for {n}.")
        results = []
        search_paths = [
            os.path.expanduser("~\\OneDrive\\Documents"),
            os.path.expanduser("~\\Documents"),
            os.path.expanduser("~\\Downloads"),
            os.path.expanduser("~\\Desktop"),
        ]
        for base in search_paths:
            if not os.path.exists(base):
                continue
            try:
                matches = glob.glob(os.path.join(base, "**", f"*{n}*"), recursive=True)
                results.extend([m for m in matches if m not in results])
            except:
                continue
            if len(results) >= 5:
                break

        results = results[:5]
        if not results:
            speak(f"Sorry, I couldn't find anything called {n}.")
            return
        if len(results) == 1:
            speak(f"Found it. Opening {os.path.basename(results[0])}.")
            os.startfile(results[0])
            return

        selected = pick_from_list(results)
        os.startfile(selected)

    except Exception as e:
        print(f"open_app error: {e}")
        speak("Sorry, I couldn't open that.")

# ══════════════════════════════════════════
# CLOSE APP
# ══════════════════════════════════════════
def close_app(app_name=None):
    try:
        if not app_name:
            app_name = listen("Which app would you like me to close?")
        if not app_name:
            speak("I didn't catch the app name.")
            return
        app_name = app_name.lower().strip()
        killed   = False
        for proc in psutil.process_iter(['name', 'pid']):
            try:
                if app_name in proc.info['name'].lower():
                    proc.kill()
                    speak(f"{app_name.title()} has been closed.")
                    killed = True
                    break
            except:
                continue
        if not killed:
            speak(f"Sorry, I couldn't find {app_name} running.")
    except:
        speak("Sorry, something went wrong.")

# ══════════════════════════════════════════
# SCREENSHOT
# ══════════════════════════════════════════
def take_screenshot(share_to=None):
    try:
        import pyautogui
        path = os.path.expanduser("~\\Pictures\\aria_screenshot.png")
        screenshot = pyautogui.screenshot()
        screenshot.save(path)
        speak("Screenshot saved to your Pictures folder.")
        if share_to:
            from browser import whatsapp_send_screenshot
            whatsapp_send_screenshot(share_to)
        return path
    except:
        try:
            subprocess.Popen("snippingtool /clip", shell=True)
            speak("Opening snipping tool.")
        except:
            speak("Sorry, I couldn't take a screenshot.")
        return None

# ══════════════════════════════════════════
# SYSTEM INFO
# ══════════════════════════════════════════
def get_battery_status():
    try:
        battery = psutil.sensors_battery()
        if battery:
            status = "charging" if battery.power_plugged else "not charging"
            speak(f"Battery is at {battery.percent} percent and {status}.")
        else:
            speak("I couldn't read the battery status.")
    except:
        speak("Sorry, couldn't get battery status.")

def get_system_stats():
    try:
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory().percent
        speak(f"CPU is at {cpu} percent and RAM is at {ram} percent.")
    except:
        speak("Sorry, couldn't get system stats.")

# ══════════════════════════════════════════
# POWER CONTROL
# ══════════════════════════════════════════
def shutdown_system():
    confirm = listen("Are you sure you want to shut down? Say yes to confirm.")
    if confirm and "yes" in confirm:
        speak("Shutting down in 10 seconds.")
        os.system("shutdown /s /t 10")
    else:
        speak("Shutdown cancelled.")

def restart_system():
    confirm = listen("Are you sure you want to restart? Say yes to confirm.")
    if confirm and "yes" in confirm:
        speak("Restarting in 10 seconds.")
        os.system("shutdown /r /t 10")
    else:
        speak("Restart cancelled.")

def sleep_system():
    speak("Putting your computer to sleep. Goodnight!")
    time.sleep(2)
    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def handle_system_command(command):
    c = command.lower()

    # volume
    if any(w in c for w in ["volume up","increase volume","louder","turn up","raise volume"]):
        volume_up(); return True
    if any(w in c for w in ["volume down","decrease volume","quieter","turn down","lower volume"]):
        volume_down(); return True
    if any(w in c for w in ["mute","unmute","silence"]):
        mute_volume(); return True
    if "set volume" in c or ("volume" in c and any(n.isdigit() for n in c.split())):
        nums = [int(n) for n in c.split() if n.isdigit()]
        if nums: set_volume(nums[0]); return True
    if any(w in c for w in ["what is volume","current volume","check volume","how loud"]):
        get_volume(); return True

    # brightness
    if any(w in c for w in ["brightness up","increase brightness","brighter","raise brightness"]):
        brightness_up(); return True
    if any(w in c for w in ["brightness down","decrease brightness","dimmer","dim","lower brightness"]):
        brightness_down(); return True
    if "set brightness" in c or ("brightness" in c and any(n.isdigit() for n in c.split())):
        nums = [int(n) for n in c.split() if n.isdigit()]
        if nums: set_brightness(nums[0]); return True
    if any(w in c for w in ["what is brightness","current brightness","check brightness"]):
        get_brightness(); return True

    # screenshot
    if "screenshot" in c or "capture screen" in c or "snap" in c:
        # check if user wants to share it
        share = None
        if "send to" in c or "share to" in c or "whatsapp" in c:
            for phrase in ["send to", "share to", "send screenshot to"]:
                if phrase in c:
                    share = c.split(phrase)[-1].strip()
                    break
        take_screenshot(share); return True

    # open app
    if any(w in c for w in ["open","launch","start","run","go to","show"]):
        app = c
        for w in ["open","launch","start","run","go to","show me","show",
                  "please","app","application","website","the"]:
            app = app.replace(w, "").strip()
        open_app(app if len(app) > 1 else None)
        return True

    # close app
    if any(w in c for w in ["close","kill","exit app","terminate"]):
        app = c
        for w in ["close","kill","exit app","terminate","please","app","application"]:
            app = app.replace(w, "").strip()
        close_app(app if len(app) > 1 else None)
        return True

    # system info
    if any(w in c for w in ["battery","charge","charging","power level"]):
        get_battery_status(); return True
    if any(w in c for w in ["cpu","ram","memory","system stats","performance"]):
        get_system_stats(); return True

    # power
    if any(w in c for w in ["shutdown","shut down","turn off computer","power off"]):
        shutdown_system(); return True
    if any(w in c for w in ["restart","reboot"]):
        restart_system(); return True
    if any(w in c for w in ["sleep","hibernate","standby"]):
        sleep_system(); return True

    return False

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak("ARIA System Control ready. Say open github, volume up, brightness down, or battery status.")
    while True:
        command = listen("Listening.")
        if not command:
            continue
        if any(w in command for w in ["exit","quit","bye","goodbye","stop aria"]):
            speak("Closing system control. Talk later!")
            break
        handled = handle_system_command(command)
        if not handled:
            speak("Try: open github, volume up, brightness down, battery, shutdown, or close chrome.")