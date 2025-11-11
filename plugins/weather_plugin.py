# plugins/weather_plugin.py
import webbrowser
import requests

def register(brain):
    brain.register_keyword(["weather", "forecast", "temperature"], get_weather)
    brain.register_keyword(["weather today", "today's weather"], get_weather_today)

def get_weather(text):
    """Get weather information"""
    try:
        # Open weather website
        webbrowser.open("https://weather.com")
        return "Opening Weather.com for current weather and forecast!"
    except Exception as e:
        return "I can show you weather information. Try saying 'weather' or 'forecast'."

def get_weather_today(text):
    """Get today's weather specifically"""
    try:
        webbrowser.open("https://weather.com/today")
        return "Showing today's weather forecast!"
    except Exception as e:
        return "I can show today's weather. Try saying 'weather today'."