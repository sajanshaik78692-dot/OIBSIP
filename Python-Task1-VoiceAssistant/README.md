# Task 1: Python Voice Assistant

This project is part of my **Python Programming Internship** at **Oasis Infobyte** (`OIB/N2/IP3092`), implemented and documented by **Shaik Shajin**.

## Overview
A hands-free voice assistant built in Python that captures microphone audio, converts speech to text, responds using text-to-speech, switches between English (`en-IN`), Telugu (`te-IN`), and Hindi (`hi-IN`) voice recognition, and answers everyday commands or general questions.

## Key Features
* **Voice Input & Speech Output:** Uses `SpeechRecognition` (Google Speech Recognition) for listening and `pyttsx3` for spoken responses.
* **Multi-Language Speech Recognition:** Supports switching voice recognition between English (`en-IN`), Telugu (`te-IN`), and Hindi (`hi-IN`).
* **Everyday Assistant Actions:**
  * Tells the current time and date (`datetime`).
  * Opens Google searches (`webbrowser`) or plays songs/videos on YouTube.
  * Fetches real-time city weather via OpenWeatherMap (`requests`).
  * Includes an SMTP email sender helper (`smtplib` / `EmailMessage`).
* **General Question Answering:** Answers open-ended questions using Gemini (`google-genai` when `GEMINI_API_KEY` is configured), falling back to Wikipedia summaries (`wikipedia`) or a Google search.

## Tech Stack
* **Language:** Python 3
* **Libraries:** `speech_recognition`, `pyttsx3`, `requests`, `wikipedia` (optional), `google-genai` (optional)
* **Built-in Modules:** `datetime`, `smtplib`, `webbrowser`, `email.message`, `os`, `time`, `urllib.parse`

## How to Run
1. Navigate to the project folder:
   ```cmd
   cd C:\project\OIBSIP\Python-Task1-VoiceAssistant
