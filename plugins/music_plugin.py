# plugins/advanced_music_plugin.py
import webbrowser
import random
import urllib.parse
import requests
from bs4 import BeautifulSoup

def register(brain):
    brain.register_regex(r"play song (.+)", play_specific_song)
    brain.register_regex(r"play music (.+)", play_specific_song)
    brain.register_regex(r"play (.+) song", play_specific_song)
    brain.register_regex(r"play (.+) on youtube", play_specific_song)
    brain.register_keyword(["play song", "play music"], play_random_song)

def play_specific_song(text):
    """Play a specific song directly on YouTube"""
    try:
        # Extract song name
        song_name = extract_song_name(text)
        
        if not song_name:
            return "Which song would you like me to play? Say 'play song [song name]'"
        
        # Method 1: Direct YouTube search (opens first result)
        direct_url = get_youtube_video_url(song_name)
        
        if direct_url:
            webbrowser.open(direct_url)
            return f"Playing '{song_name}' on YouTube! Enjoy the music!"
        else:
            # Fallback to search
            search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(song_name)}"
            webbrowser.open(search_url)
            return f"Searching YouTube for '{song_name}'. Please select a video from the results!"
        
    except Exception as e:
        print(f"Music play error: {e}")
        return f"Sorry, I couldn't play '{song_name}'. Please try again."

def extract_song_name(text):
    """Extract song name from various command patterns"""
    patterns = [
        ("play song", "play song"),
        ("play music", "play music"), 
        ("song", "play"),
        ("on youtube", "play")
    ]
    
    for pattern, replace_with in patterns:
        if pattern in text.lower():
            return text.lower().replace(pattern, "").replace(replace_with, "").strip()
    
    return text.replace("play", "").strip()

def get_youtube_video_url(song_name):
    """Get direct YouTube video URL for a song (simplified)"""
    # For simplicity, we'll use predefined mappings for common songs
    # In a real app, you'd use YouTube API
    song_mappings = {
        "shape of you": "https://www.youtube.com/watch?v=JGwWNGJdvx8",
        "despacito": "https://www.youtube.com/watch?v=kJQP7kiw5Fk",
        "bohemian rhapsody": "https://www.youtube.com/watch?v=fJ9rUzIMcZQ",
        "bad guy": "https://www.youtube.com/watch?v=QcIy9NiNbmo",
        "faded": "https://www.youtube.com/watch?v=60ItHLz5WEA",
        "tum hi ho": "https://www.youtube.com/watch?v=6FURuLYrR_Q",
        "channa mereya": "https://www.youtube.com/watch?v=JWHV6rBTvOc",
        "gerua": "https://www.youtube.com/watch?v=FYH5Bb3ZL6c",
        "main parwana": "https://www.youtube.com/watch?v=abc123",  # Replace with actual URL
        "see you again": "https://www.youtube.com/watch?v=RgKAFK5djSk",
        "uptown funk": "https://www.youtube.com/watch?v=OPf0YbXqDm0",
        "blinding lights": "https://www.youtube.com/watch?v=4NRXx6U8ABQ"
    }
    
    # Check if we have a direct mapping
    for song_key, url in song_mappings.items():
        if song_key in song_name.lower():
            return url
    
    # If no direct mapping, return None to use search
    return None

def play_random_song(text):
    """Play a random popular song"""
    popular_songs = [
        "https://www.youtube.com/watch?v=JGwWNGJdvx8",  # Shape of You
        "https://www.youtube.com/watch?v=kJQP7kiw5Fk",  # Despacito  
        "https://www.youtube.com/watch?v=fJ9rUzIMcZQ",  # Bohemian Rhapsody
        "https://www.youtube.com/watch?v=QcIy9NiNbmo",  # Bad Guy
        "https://www.youtube.com/watch?v=60ItHLz5WEA",  # Faded
        "https://www.youtube.com/watch?v=RgKAFK5djSk",  # See You Again
        "https://www.youtube.com/watch?v=OPf0YbXqDm0"   # Uptown Funk
    ]
    
    selected_song = random.choice(popular_songs)
    webbrowser.open(selected_song)
    return "Playing a popular song on YouTube! Enjoy the music!"