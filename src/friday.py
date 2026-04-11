# friday.py — Main Friday Assistant
import pyaudio
import numpy as np
import customtkinter as ctk
import threading
import speech_recognition as sr
import pyttsx3
import os
from groq import Groq
from dotenv import load_dotenv
from commands import process_command

# Load API key
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ─── Voice Setup ───
# engine = pyttsx3.init()
# voices = engine.getProperty('voices')
# # Set female voice
# for voice in voices:
#     if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
#         engine.setProperty('voice', voice.id)
#         break
# engine.setProperty('rate', 175)
# engine.setProperty('volume', 1.0)



def detect_clap():
    """Detect a double clap and trigger listening."""
    CHUNK = 1024
    RATE = 44100
    THRESHOLD = 3000
    
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paInt16, channels=1,
                    rate=RATE, input=True, frames_per_buffer=CHUNK)
    
    clap_times = []
    
    while True:
        data = np.frombuffer(stream.read(CHUNK), dtype=np.int16)
        volume = np.abs(data).mean()
        
        if volume > THRESHOLD:
            import time
            now = time.time()
            clap_times.append(now)
            # Keep only last 2 claps
            clap_times = [t for t in clap_times if now - t < 1.0]
            
            if len(clap_times) >= 2:
                clap_times = []
                return True

# def speak(text):
#     """Friday speaks."""
#     engine.say(text)
#     engine.runAndWait()
def speak(text):
    """Friday speaks."""
    try:
        tts = pyttsx3.init()
        voices = tts.getProperty('voices')
        for voice in voices:
            if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                tts.setProperty('voice', voice.id)
                break
        tts.setProperty('rate', 175)
        tts.setProperty('volume', 1.0)
        tts.say(text)
        tts.runAndWait()
        tts.stop()
    except Exception as e:
        print(f"Speech error: {e}")

# ─── AI Brain ───
conversation_history = []

def ask_friday(user_input):
    """Send message to Groq AI and get Friday's response."""
    conversation_history.append({
        "role": "user",
        "content": user_input
    })

    response = client.chat.completions.create(
        model="llama3-70b-8192",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are Friday, a smart, witty and helpful AI assistant "
                    "inspired by Iron Man's Friday. You are female, confident, "
                    "and concise. Keep responses short and conversational — "
                    "you are speaking out loud, not writing. No bullet points, "
                    "no markdown. Max 2-3 sentences unless asked for more."
                )
            }
        ] + conversation_history,
        max_tokens=200
    )

    reply = response.choices[0].message.content
    conversation_history.append({
        "role": "assistant",
        "content": reply
    })
    return reply

# ─── Speech Recognition ───
recognizer = sr.Recognizer()

def listen():
    """Listen for voice input."""
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
    try:
        text = recognizer.recognize_google(audio)
        return text
    except:
        return None

# ─── UI ───
class FridayApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Friday")
        self.geometry("500x700")
        self.resizable(False, False)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.is_listening = False

        # Title
        self.title_label = ctk.CTkLabel(
            self, text="F R I D A Y",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.title_label.pack(pady=(30, 5))

        self.subtitle = ctk.CTkLabel(
            self, text="AI Personal Assistant",
            font=ctk.CTkFont(size=13),
            text_color="gray"
        )
        self.subtitle.pack(pady=(0, 20))

        # Status indicator
        self.status_label = ctk.CTkLabel(
            self, text="● Idle",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.status_label.pack(pady=(0, 10))

        # Chat log
        self.chat_box = ctk.CTkTextbox(
            self, width=440, height=380,
            font=ctk.CTkFont(size=13),
            wrap="word"
        )
        self.chat_box.pack(pady=10, padx=20)
        self.chat_box.configure(state="disabled")

        # Mic button
        self.mic_button = ctk.CTkButton(
            self,
            text="🎤  Hold to Speak",
            width=220, height=50,
            font=ctk.CTkFont(size=15, weight="bold"),
            corner_radius=25,
            command=self.toggle_listen
        )
        self.mic_button.pack(pady=20)
        self.is_speaking = False
        # Text input fallback
        self.text_input = ctk.CTkEntry(
            self, width=340, height=40,
            placeholder_text="Or type here...",
            font=ctk.CTkFont(size=13)
        )
        self.text_input.pack(pady=(0, 10))
        self.text_input.bind("<Return>", self.handle_text_input)

        # Startup greeting
        self.after(500, self.startup_greeting)
        threading.Thread(target=self.clap_listener, daemon=True).start()
    def startup_greeting(self):
        greeting = "Hello! I'm Friday, your personal assistant. How can I help you today?"
        self.add_message("Friday", greeting)
        speak(greeting)
    def clap_listener(self):
        """Listen for double clap in background."""
        import time
        time.sleep(4)  # Wait for startup greeting to finish
        while True:
            if detect_clap() and not self.is_listening:
                self.after(0, self.toggle_listen)
    def add_message(self, sender, message):
        self.chat_box.configure(state="normal")
        self.chat_box.insert("end", f"{sender}: {message}\n\n")
        self.chat_box.see("end")
        self.chat_box.configure(state="disabled")

    def set_status(self, text, color):
        self.status_label.configure(text=text, text_color=color)

    def toggle_listen(self):
        if not self.is_listening:
            self.is_listening = True
            self.mic_button.configure(text="🔴  Listening...", fg_color="red")
            self.set_status("● Listening", "red")
            threading.Thread(target=self.process_voice, daemon=True).start()

    def process_voice(self):
        user_text = listen()
        self.is_listening = False
        self.mic_button.configure(text="🎤  Hold to Speak", fg_color=("#3B8ED0", "#1F6AA5"))

        if user_text:
            self.add_message("You", user_text)
            self.set_status("● Thinking...", "orange")
            self.handle_response(user_text)
        else:
            self.set_status("● Idle", "gray")
            self.add_message("Friday", "Sorry, I didn't catch that. Could you try again?")

    def handle_text_input(self, event):
        user_text = self.text_input.get().strip()
        if user_text:
            self.text_input.delete(0, "end")
            self.add_message("You", user_text)
            self.set_status("● Thinking...", "orange")
            threading.Thread(target=self.handle_response, args=(user_text,), daemon=True).start()

def handle_response(self, user_text):
    """Process user input and generate Friday's response."""
    # Check PC commands first
    command_result = process_command(user_text)

    if command_result:
        reply = command_result
    else:
        # Fall back to AI
        try:
            reply = ask_friday(user_text)
        except Exception as e:
            reply = "Sorry, I ran into an issue connecting to my brain. Please try again."
            print(f"AI error: {e}")

    self.add_message("Friday", reply)
    self.set_status("● Speaking", "green")
    self.is_speaking = True
    speak(reply)
    self.is_speaking = False
    self.set_status("● Idle", "gray")

if __name__ == "__main__":
    app = FridayApp()
    app.mainloop()