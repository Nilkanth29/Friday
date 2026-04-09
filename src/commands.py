# commands.py — Friday's PC control abilities

import os
import subprocess
import webbrowser
import datetime
import requests

def get_time():
    now = datetime.datetime.now()
    return f"It's {now.strftime('%I:%M %p')} on {now.strftime('%A, %B %d')}"

def get_weather(city="Melbourne"):
    try:
        url = f"https://wttr.in/{city}?format=%C+%t"
        response = requests.get(url, timeout=5)
        weather = response.text.strip()
        return f"Current weather in {city}: {weather}"
    except:
        return "Sorry, I couldn't fetch the weather right now."

def open_application(app_name):
    apps = {
        "chrome": "chrome",
        "notepad": "notepad",
        "calculator": "calc",
        "spotify": "spotify",
        "vs code": "code",
        "file explorer": "explorer",
        "task manager": "taskmgr",
    }
    app = apps.get(app_name.lower())
    if app:
        subprocess.Popen(app)
        return f"Opening {app_name}"
    return f"Sorry, I don't know how to open {app_name}"

def search_web(query):
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Searching for {query}"

def get_battery():
    try:
        import psutil
        battery = psutil.sensors_battery()
        if battery:
            return f"Battery is at {int(battery.percent)}%"
        return "Couldn't read battery status"
    except:
        return "Battery info unavailable"

def process_command(text):
    """Match spoken command to the right function."""
    text = text.lower()

    if "time" in text or "date" in text:
        return get_time()
    elif "weather" in text:
        city = "Melbourne"
        return get_weather(city)
    elif "open" in text:
        app = text.replace("open", "").strip()
        return open_application(app)
    elif "search" in text or "google" in text:
        query = text.replace("search for", "").replace("google", "").strip()
        return search_web(query)
    elif "battery" in text:
        return get_battery()
    else:
        return None  # let AI handle it