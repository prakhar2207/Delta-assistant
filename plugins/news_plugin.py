# plugins/news_plugin.py
import webbrowser
import requests
import json

def register(brain):
    brain.register_keyword(["news", "headlines", "latest news"], get_news)
    brain.register_keyword(["tech news", "technology news"], get_tech_news)

def get_news(text):
    """Get latest news headlines"""
    try:
        # Open a news website
        webbrowser.open("https://news.google.com")
        return "Opening Google News with the latest headlines!"
    except Exception as e:
        return "I can open news websites for you. Try saying 'open news'."

def get_tech_news(text):
    """Get technology news"""
    try:
        webbrowser.open("https://techcrunch.com")
        return "Opening TechCrunch with the latest technology news!"
    except Exception as e:
        return "I can show you technology news. Try saying 'tech news'."