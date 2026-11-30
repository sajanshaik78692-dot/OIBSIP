import datetime
from email.message import EmailMessage
import os
import smtplib
import time
import urllib.parse
import webbrowser

import pyttsx3
import requests
import speech_recognition as sr

try:
  import wikipedia
except ImportError:
  wikipedia = None

try:
  from google import genai
except ImportError:
  genai = None

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "YOUR_OPENWEATHERMAP_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "test@example.com")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "dummy_password")

CURRENT_LANGUAGE = "en-IN"  # Switchable via voice: "en-IN", "te-IN", "hi-IN"
CONVERSATION_HISTORY = []


def speak(text):
  """Print and speak a response using pyttsx3."""
  clean_text = " ".join(str(text).split())
  print(f"Assistant: {clean_text}")
  try:
    engine = pyttsx3.init()
    engine.setProperty("rate", 172)
    engine.setProperty("volume", 1.0)
    voices = engine.getProperty("voices")
    if voices:
      engine.setProperty("voice", voices[0].id)
    engine.say(clean_text)
    engine.runAndWait()
    engine.stop()
  except Exception as exc:
    print(f"[TTS Error]: {exc}")
  time.sleep(0.35)


def listen_command(language=CURRENT_LANGUAGE):
  """Capture microphone speech and transcribe using Google Speech Recognition."""
  recognizer = sr.Recognizer()
  recognizer.pause_threshold = 0.8
  recognizer.dynamic_energy_threshold = True

  with sr.Microphone() as source:
    print(f"Listening ({language})...")
    recognizer.adjust_for_ambient_noise(source, duration=0.7)
    try:
      audio = recognizer.listen(source, timeout=6, phrase_time_limit=8)
    except sr.WaitTimeoutError:
      return ""

  try:
    text = recognizer.recognize_google(audio, language=language)
    print(f"User: {text}")
    return text.strip()
  except sr.UnknownValueError:
    speak("Sorry, I could not catch that clearly. Please try again.")
    return ""
  except sr.RequestError:
    speak("Speech recognition service is currently unavailable.")
    return ""
  except Exception as exc:
    print(f"[Mic Error]: {exc}")
    speak("There was a problem with the microphone.")
    return ""


def open_google_search(query):
  encoded = urllib.parse.quote(query.strip())
  webbrowser.open(f"https://www.google.com/search?q={encoded}")


def play_on_youtube(query=""):
  topic = query.strip() if query.strip() else "trending music"
  encoded = urllib.parse.quote(topic)
  speak(f"Playing {topic} on YouTube.")
  webbrowser.open(f"https://www.youtube.com/results?search_query={encoded}")


def get_weather(city_name, api_key=OPENWEATHER_API_KEY):
  """Fetch current weather for a city using OpenWeatherMap."""
  if not api_key or api_key == "YOUR_OPENWEATHERMAP_API_KEY":
    speak("Please set your OpenWeatherMap API key to check live weather.")
    return

  url = (
      f"https://api.openweathermap.org/data/2.5/weather"
      f"?q={urllib.parse.quote(city_name)}&appid={api_key}&units=metric"
  )
  try:
    data = requests.get(url, timeout=6).json()
    if str(data.get("cod")) == "200":
      temp = data["main"]["temp"]
      feels_like = data["main"]["feels_like"]
      desc = data["weather"][0]["description"]
      speak(
          f"In {city_name}, it is currently {temp} degrees Celsius, feels like"
          f" {feels_like} degrees, with {desc}."
      )
    else:
      speak(f"I could not find weather information for {city_name}.")
  except Exception:
    speak("Unable to reach the weather service right now.")


def send_email(to_email, subject, body):
  """Send an email over SMTP SSL."""
  msg = EmailMessage()
  msg.set_content(body)
  msg["Subject"] = subject
  msg["From"] = SENDER_EMAIL
  msg["To"] = to_email

  try:
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
      server.login(SENDER_EMAIL, SENDER_PASSWORD)
      server.send_message(msg)
    speak("Email sent successfully.")
  except Exception:
    speak("Failed to send email. Please check your SMTP settings.")


def ask_gemini(prompt):
  """Answer open-ended questions using Gemini if GEMINI_API_KEY is configured."""
  if not GEMINI_API_KEY or genai is None:
    return None

  try:
    client = genai.Client(api_key=GEMINI_API_KEY)
    recent_context = "\n".join(CONVERSATION_HISTORY[-6:])
    full_prompt = (
        "You are a helpful voice assistant like Google Assistant. Give a"
        " concise, natural, spoken-friendly answer in 2 to 3 short sentences"
        " without markdown or bullet symbols.\n"
        f"{recent_context}\nUser: {prompt}\nAssistant:"
    )
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=full_prompt,
    )
    answer = (response.text or "").strip()
    if answer:
      CONVERSATION_HISTORY.append(f"User: {prompt}")
      CONVERSATION_HISTORY.append(f"Assistant: {answer}")
      return answer
  except Exception as exc:
    print(f"[Gemini Error]: {exc}")
  return None


def ask_wikipedia(question):
  """Look up a concise factual summary on Wikipedia."""
  if wikipedia is None:
    return None

  lowered = question.lower().strip()
  for prefix in (
      "what is the ",
      "what is a ",
      "what is an ",
      "what is ",
      "what are ",
      "who is ",
      "who are ",
      "tell me about ",
      "explain ",
      "future of ",
  ):
    if lowered.startswith(prefix):
      lowered = lowered[len(prefix) :].strip()
      break

  if not lowered:
    return None

  try:
    wikipedia.set_lang("en")
    summary = wikipedia.summary(lowered, sentences=2, auto_suggest=True)
    return summary
  except wikipedia.DisambiguationError as exc:
    options = ", ".join(exc.options[:3])
    return (
        f"That can refer to several things, such as {options}. Could you be"
        " more specific?"
    )
  except Exception:
    return None


def answer_open_question(question):
  """Try Gemini AI first, then Wikipedia, then open a Google Search."""
  ai_reply = ask_gemini(question)
  if ai_reply:
    speak(ai_reply)
    return

  wiki_reply = ask_wikipedia(question)
  if wiki_reply:
    speak(wiki_reply)
    return

  speak(
      "I don't have a direct answer saved for that, so I'm opening a web search"
      " for you."
  )
  open_google_search(question)


def handle_command(raw_command):
  """Route voice commands and return False only when exiting."""
  global CURRENT_LANGUAGE
  cmd = raw_command.lower().strip()

  # Language switching (English, Telugu, Hindi)
  if (
      "speak telugu" in cmd
      or "telugu mode" in cmd
      or "switch to telugu" in cmd
      or "తెలుగు" in cmd
  ):
    CURRENT_LANGUAGE = "te-IN"
    speak("Switched speech recognition to Telugu.")
    return True

  if (
      "speak english" in cmd
      or "english mode" in cmd
      or "switch to english" in cmd
      or "ఇంగ్లీష్" in cmd
      or "ఇంగ్లిష్" in cmd
  ):
    CURRENT_LANGUAGE = "en-IN"
    speak("Switched speech recognition to English.")
    return True

  if (
      "speak hindi" in cmd
      or "hindi mode" in cmd
      or "switch to hindi" in cmd
      or "హిందీ" in cmd
  ):
    CURRENT_LANGUAGE = "hi-IN"
    speak("Switched speech recognition to Hindi.")
    return True

  # Identity, capabilities & assistant-style replies
  if "your name" in cmd or "who are you" in cmd or "పేరు" in cmd:
    speak(
        "I am your Python voice assistant, built to help with answers, searches,"
        " time, and tasks."
    )
    return True

  if (
      "who developed" in cmd
      or "who made you" in cmd
      or "who created you" in cmd
      or "డెవలప్" in cmd
  ):
    speak("I was developed as a Python voice assistant project by Shaik Shajin.")
    return True

  if (
      "what are you doing" in cmd
      or "what r u doing" in cmd
      or "what can you do" in cmd
      or "special features" in cmd
      or "features" in cmd
  ):
    speak(
        "I'm ready to help you check the time and date, play songs on YouTube,"
        " search the web, check weather, switch between English, Telugu, and"
        " Hindi voice input, and answer general questions."
    )
    return True

  if "emotion" in cmd or "feelings" in cmd:
    speak(
        "I don't have personal feelings or emotions, though I'm designed to"
        " recognize tone and respond helpfully."
    )
    return True

  if cmd in {"hi", "hello", "hey"} or cmd.startswith(("hi ", "hello ", "hey ")) or (
      "హలో" in cmd
  ):
    speak("Hello! How can I help you today?")
    return True

  # Time & date
  if (
      "time" in cmd
      or "date" in cmd
      or "day is today" in cmd
      or "టైం" in cmd
      or "సమయం" in cmd
  ):
    now_str = datetime.datetime.now().strftime("%I:%M %p on %B %d, %Y")
    speak(f"The current time and date is {now_str}.")
    return True

  # Play song / YouTube
  if (
      cmd.startswith("play ")
      or "play song" in cmd
      or "play music" in cmd
      or "సాంగ్" in cmd
      or "పాట" in cmd
  ):
    query = (
        cmd.replace("play song", "")
        .replace("play music", "")
        .replace("play", "", 1)
        .replace("సాంగ్", "")
        .replace("పాట", "")
        .strip()
    )
    play_on_youtube(query)
    return True

  # Web search
  if cmd.startswith("search ") or cmd == "search" or "సెర్చ్" in cmd:
    query = cmd.replace("search", "", 1).replace("సెర్చ్", "", 1).strip()
    if not query:
      speak("What would you like me to search for?")
      query = listen_command(CURRENT_LANGUAGE)
    if query:
      speak(f"Searching Google for {query}.")
      open_google_search(query)
    return True

  # Weather
  if "weather" in cmd or "temperature" in cmd or "వెదర్" in cmd:
    speak("Which city's weather would you like to know?")
    city = listen_command(CURRENT_LANGUAGE)
    if city:
      get_weather(city)
    return True

  # Exit / stop
  if any(word in cmd for word in ("stop", "exit", "quit", "goodbye", "bye", "ఆపు")):
    speak("Goodbye! Have a great day.")
    return False

  # General / open-ended questions
  answer_open_question(raw_command)
  return True


def main():
  speak("Assistant is online. How can I help you?")
  while True:
    command = listen_command(CURRENT_LANGUAGE)
    if not command:
      continue
    if not handle_command(command):
      break


if __name__ == "__main__":
  main()