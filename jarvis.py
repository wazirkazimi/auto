"""
JARVIS-like AI Voice Assistant
A local voice assistant that wakes on custom phrase and executes tasks
"""

import speech_recognition as sr
import pyttsx3
import threading
import queue
import time
from datetime import datetime
import subprocess
import os
import webbrowser
import requests
import json

class JarvisAssistant:
    def __init__(self, wake_word="jarvis"):
        self.wake_word = wake_word.lower()
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # Initialize text-to-speech
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 180)  # Speed of speech
        self.engine.setProperty('volume', 0.9)
        
        # Set voice (try to find a suitable voice)
        voices = self.engine.getProperty('voices')
        for voice in voices:
            if 'david' in voice.name.lower() or 'male' in voice.name.lower():
                self.engine.setProperty('voice', voice.id)
                break
        
        self.is_awake = False
        self.listening = True
        
        # Adjust for ambient noise
        print("Calibrating for ambient noise... Please wait.")
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=2)
        print("Calibration complete!")
        
    def speak(self, text):
        """Convert text to speech"""
        print(f"JARVIS: {text}")
        self.engine.say(text)
        self.engine.runAndWait()
    
    def listen(self):
        """Listen for audio and convert to text"""
        try:
            with self.microphone as source:
                print("Listening..." if not self.is_awake else "Ready for command...")
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
            
            text = self.recognizer.recognize_google(audio)
            print(f"You said: {text}")
            return text.lower()
        
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except sr.RequestError as e:
            print(f"Could not request results; {e}")
            return ""
        except Exception as e:
            print(f"Error: {e}")
            return ""
    
    def query_grok(self, prompt):
        """
        Query Grok API - You'll need to set up Grok API access
        For now, this is a placeholder. Replace with actual Grok API call
        """
        # Example structure for Grok API (adjust based on actual API)
        try:
            # Placeholder - replace with actual Grok API endpoint
            api_key = "YOUR_GROK_API_KEY"  # Set your API key
            
            # If using local LLM instead, you might use:
            # - Ollama (ollama.ai)
            # - LM Studio
            # - GPT4All
            
            # For demonstration, returning a simple response
            return "I'm ready to help. Please configure the Grok API connection."
            
        except Exception as e:
            return f"Error querying AI: {str(e)}"
    
    def execute_command(self, command):
        """Execute commands based on user input"""
        
        # Time queries
        if "time" in command:
            current_time = datetime.now().strftime("%I:%M %p")
            self.speak(f"The current time is {current_time}")
        
        # Date queries
        elif "date" in command:
            current_date = datetime.now().strftime("%B %d, %Y")
            self.speak(f"Today is {current_date}")
        
        # Open applications
        elif "open" in command:
            if "browser" in command or "chrome" in command:
                self.speak("Opening browser")
                webbrowser.open("https://www.google.com")
            
            elif "notepad" in command:
                self.speak("Opening notepad")
                subprocess.Popen("notepad.exe")
            
            elif "calculator" in command:
                self.speak("Opening calculator")
                subprocess.Popen("calc.exe")
        
        # Search queries
        elif "search" in command or "google" in command:
            search_query = command.replace("search", "").replace("google", "").strip()
            self.speak(f"Searching for {search_query}")
            webbrowser.open(f"https://www.google.com/search?q={search_query}")
        
        # System commands
        elif "shutdown" in command:
            self.speak("Shutting down the system. Goodbye, sir.")
            os.system("shutdown /s /t 1")
        
        elif "restart" in command:
            self.speak("Restarting the system")
            os.system("shutdown /r /t 1")
        
        # AI-powered responses
        elif "who are you" in command or "introduce yourself" in command:
            self.speak("I am JARVIS, your personal AI assistant, at your service sir.")
        
        elif "how are you" in command:
            self.speak("All systems operational, sir. Ready to assist.")
        
        # Sleep/Wake commands
        elif "sleep" in command or "go to sleep" in command:
            self.speak("Going to sleep mode. Say my name to wake me up.")
            self.is_awake = False
        
        elif "stop listening" in command or "goodbye" in command:
            self.speak("Shutting down. It has been a pleasure serving you, sir.")
            self.listening = False
        
        # Default: Use AI for complex queries
        else:
            self.speak("Let me think about that")
            response = self.query_grok(command)
            self.speak(response)
    
    def run(self):
        """Main loop for the assistant"""
        self.speak(f"Hello sir. {self.wake_word.upper()} is now online and ready to assist.")
        
        while self.listening:
            try:
                command = self.listen()
                
                if not command:
                    continue
                
                # Check for wake word
                if not self.is_awake:
                    if self.wake_word in command:
                        self.is_awake = True
                        self.speak("Yes sir, how may I help you?")
                else:
                    # Execute the command
                    self.execute_command(command)
            
            except KeyboardInterrupt:
                self.speak("Shutting down")
                break
            except Exception as e:
                print(f"Error in main loop: {e}")
                continue

def main():
    # You can change the wake word here
    assistant = JarvisAssistant(wake_word="jarvis")
    
    print("=" * 50)
    print("JARVIS AI Assistant - Ready")
    print("=" * 50)
    print(f"Wake word: {assistant.wake_word}")
    print("Say the wake word to activate")
    print("Press Ctrl+C to exit")
    print("=" * 50)
    
    assistant.run()

if __name__ == "__main__":
    main()