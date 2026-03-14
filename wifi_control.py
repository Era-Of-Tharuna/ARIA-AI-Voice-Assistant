import os
import subprocess
import time
from aria_brain import speak, listen, reset_proactive_timer

# ══════════════════════════════════════════
# WI-FI CONTROL
# ══════════════════════════════════════════
def wifi_on():
    try:
        result = subprocess.run(
            ["netsh", "interface", "set", "interface", "Wi-Fi", "enable"],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            speak("Wi-Fi has been turned on.")
        else:
            subprocess.run(
                ["netsh", "interface", "set", "interface", "WiFi", "enable"],
                capture_output=True
            )
            speak("Wi-Fi has been turned on.")
    except Exception as e:
        speak("Sorry, I couldn't turn on Wi-Fi.")
        print(f"WiFi on error: {e}")

def wifi_off():
    try:
        confirm = listen("Are you sure you want to turn off Wi-Fi? Say yes or no.")
        if confirm and "yes" in confirm:
            result = subprocess.run(
                ["netsh", "interface", "set", "interface", "Wi-Fi", "disable"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                speak("Wi-Fi has been turned off.")
            else:
                subprocess.run(
                    ["netsh", "interface", "set", "interface", "WiFi", "disable"],
                    capture_output=True
                )
                speak("Wi-Fi has been turned off.")
        else:
            speak("Wi-Fi off cancelled.")
    except Exception as e:
        speak("Sorry, I couldn't turn off Wi-Fi.")
        print(f"WiFi off error: {e}")

def get_wifi_status():
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True, text=True
        )
        output = result.stdout
        if "connected" in output.lower():
            for line in output.splitlines():
                if "SSID" in line and "BSSID" not in line:
                    ssid = line.split(":")[1].strip()
                    speak(f"Wi-Fi is connected to {ssid}.")
                    return
            speak("Wi-Fi is connected.")
        elif "disconnected" in output.lower():
            speak("Wi-Fi is disconnected.")
        else:
            speak("Wi-Fi status is unknown.")
    except Exception as e:
        speak("Sorry, I couldn't check Wi-Fi status.")
        print(f"WiFi status error: {e}")

def list_wifi_networks():
    try:
        speak("Scanning for nearby Wi-Fi networks.")
        result = subprocess.run(
            ["netsh", "wlan", "show", "networks"],
            capture_output=True, text=True
        )
        networks = []
        for line in result.stdout.splitlines():
            if "SSID" in line and "BSSID" not in line:
                ssid = line.split(":")[1].strip()
                if ssid:
                    networks.append(ssid)
        networks = networks[:5]
        if networks:
            speak(f"Found {len(networks)} networks nearby.")
            for i, n in enumerate(networks, 1):
                speak(f"Network {i}. {n}")
                time.sleep(0.2)
        else:
            speak("No networks found nearby.")
    except Exception as e:
        speak("Sorry, I couldn't scan for networks.")
        print(f"WiFi scan error: {e}")

def connect_wifi(ssid=None, password=None):
    if not ssid:
        ssid = listen("Which network do you want to connect to?")
    if not ssid:
        speak("I didn't catch the network name.")
        return
    if not password:
        password = listen(f"What is the password for {ssid}?")
    if not password:
        speak("I didn't catch the password.")
        return
    try:
        speak(f"Connecting to {ssid}.")
        profile_xml = f"""<?xml version=\"1.0\"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
    <name>{ssid}</name>
    <SSIDConfig>
        <SSID><name>{ssid}</name></SSID>
    </SSIDConfig>
    <connectionType>ESS</connectionType>
    <connectionMode>auto</connectionMode>
    <MSM>
        <security>
            <authEncryption>
                <authentication>WPA2PSK</authentication>
                <encryption>AES</encryption>
                <useOneX>false</useOneX>
            </authEncryption>
            <sharedKey>
                <keyType>passPhrase</keyType>
                <protected>false</protected>
                <keyMaterial>{password}</keyMaterial>
            </sharedKey>
        </security>
    </MSM>
</WLANProfile>"""
        profile_path = r"D:\AI-ASS\wifi_profile.xml"
        with open(profile_path, "w") as f:
            f.write(profile_xml)
        subprocess.run(
            ["netsh", "wlan", "add", "profile", f"filename={profile_path}"],
            capture_output=True
        )
        result = subprocess.run(
            ["netsh", "wlan", "connect", f"name={ssid}"],
            capture_output=True, text=True
        )
        time.sleep(3)
        if result.returncode == 0:
            speak(f"Connected to {ssid} successfully.")
        else:
            speak(f"Sorry, couldn't connect to {ssid}. Please check the password.")
        try:
            os.remove(profile_path)
        except:
            pass
    except Exception as e:
        speak(f"Sorry, couldn't connect to {ssid}.")
        print(f"WiFi connect error: {e}")

def disconnect_wifi():
    try:
        subprocess.run(["netsh", "wlan", "disconnect"], capture_output=True)
        speak("Wi-Fi disconnected.")
    except:
        speak("Sorry, couldn't disconnect Wi-Fi.")

# ══════════════════════════════════════════
# COMMAND ROUTER
# ══════════════════════════════════════════
def handle_wifi_command(command):
    c = command.lower()

    if any(w in c for w in ["turn on wifi", "enable wifi", "wifi on",
                              "switch on wifi", "start wifi", "turn on wi-fi",
                              "switch on wi-fi", "enable wi-fi"]):
        wifi_on(); return True

    if any(w in c for w in ["turn off wifi", "disable wifi", "wifi off",
                              "switch off wifi", "stop wifi", "turn off wi-fi",
                              "disable wi-fi", "switch off wi-fi"]):
        wifi_off(); return True

    if any(w in c for w in ["wifi status", "wi-fi status", "check wifi", "check wi-fi",
                              "is wifi on", "wifi connected", "am i connected",
                              "internet status", "wifi", "wi-fi"]):
        get_wifi_status(); return True

    if any(w in c for w in ["list network", "list networks", "show network",
                              "show networks", "available network", "available networks",
                              "nearby network", "nearby networks", "scan wifi",
                              "find network", "find networks", "network list"]):
        list_wifi_networks(); return True

    if any(w in c for w in ["connect to", "join network", "connect network",
                              "connect wifi", "join wifi"]):
        ssid = c
        for w in ["connect to", "join network", "connect network",
                  "connect", "please", "wifi", "network", "join"]:
            ssid = ssid.replace(w, "").strip()
        connect_wifi(ssid if len(ssid) > 1 else None)
        return True

    if any(w in c for w in ["disconnect wifi", "disconnect network",
                              "leave network", "disconnect"]):
        disconnect_wifi(); return True

    return False

# ══════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════
if __name__ == "__main__":
    speak("ARIA Wi-Fi control ready. Say wifi on, wifi off, wifi status, list networks, or connect to a network.")
    while True:
        command = listen("Listening.")
        if not command:
            continue
        if any(w in command for w in ["exit", "quit", "bye", "goodbye", "stop aria"]):
            speak("Closing Wi-Fi control. Talk later!")
            break
        handled = handle_wifi_command(command)
        if not handled:
            speak("Try: wifi on, wifi off, wifi status, list networks, or connect to network name.")