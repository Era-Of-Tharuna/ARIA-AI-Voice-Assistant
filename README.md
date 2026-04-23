# ARIA — AI Voice Assistant for Visually Impaired

ARIA is a proactive AI voice assistant specifically designed for blind and visually impaired users. It offers complete laptop control through pure voice commands—requiring no screen or keyboard interaction to operate successfully. 

## Features & Modules
ARIA integrates 9 essential modules to assist users:
- **`main.py`**: Entry point and command router.
- **`aria_brain.py`**: Interacts with the Groq AI, performs text-to-speech (TTS), speech-to-text (STT), and handles memory.
- **`browser.py`**: Enables fully functional browser automation right from searches to interacting with emails and YouTube videos.
- **`system.py`**: System control—control volume, brightness, battery, and app shortcuts.
- **`gmail_handler.py`**: Gmail inbox automation, compose flow.
- **`info_services.py`**: Retrieve weather, news, calculations, stocks, reminders, definitions, and currency conversions.
- **`wifi_control.py`**: Assess and manage WiFi connections.
- **`vision.py`**: Camera accessibility for analyzing emotion, YOLO object detection, and reading signs.
- **`wake_word.py`**: Background listener for the "Hey ARIA" trigger.

## Tech Stack
- **Python**: Core logic
- **Groq API**: High-speed conversational AI via `llama-3.1-8b-instant`
- **Selenium + Undetected ChromeDriver**: Web automation
- **OpenCV + PyTesseract + Ultralytics (YOLO) + DeepFace**: Vision services
- **SpeechRecognition + PyTTSx3**: Voice handling

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Era-Of-Tharuna/ARIA-AI-Voice-Assistant.git
   ```

2. Make sure you use **Python 3.11** or a specific environment as needed. 

3. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `config.env` file in the root folder with your Groq credentials:
   ```env
   GROQ_API_KEY=your_key_here
   ```

5. Run the web UI and assistant using the provided startup script:
   ```bash
   run.bat
   ```
*(Or manually run `python main.py`)*

## Voice Commands List

ARIA accepts a variety of conversational instructions:
- **General Conversation**: "Hello", "How are you", "My name is Tharuna"
- **Information**: "What time is it?", "Weather in Chennai", "Top news", "Calculate 50 plus 30", "Convert 100 dollars to rupees"
- **Reminders & Notes**: "Set reminder about meeting at 5 PM", "Remember this"
- **System Actions**: "Volume up", "Battery status", "Take screenshot", "Open Calculator"
- **Browser Automation**: "Search artificial intelligence", "Play Yaariyan on YouTube", "Read page", "Scroll down"
- **Email**: "Read my emails", "Compose email to professor"
- **Vision Commands**: "What do you see?", "Read this text"
- **Exit Command**: "Exit ARIA"

## How to Run

Just execute the **`run.bat`** file included in the root of the project to initialize the assistant alongside its UI Dashboard accessible right away at `http://localhost:5500`.

## Screenshots
*(Add screenshots of the ARIA interface here)*
