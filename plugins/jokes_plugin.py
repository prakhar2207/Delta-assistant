# plugins/jokes_plugin.py
import random

def register(brain):
    brain.register_keyword(["joke", "tell me a joke", "make me laugh"], tell_joke)
    brain.register_keyword(["funny", "another joke"], tell_joke)

def tell_joke(text):
    """Tell a random joke"""
    jokes = [
        "Why don't scientists trust atoms? Because they make up everything!",
        "Why did the scarecrow win an award? He was outstanding in his field!",
        "Why don't eggs tell jokes? They'd crack each other up!",
        "What do you call a fake noodle? An impasta!",
        "Why did the math book look so sad? Because it had too many problems!",
        "What do you call a bear with no teeth? A gummy bear!",
        "Why don't skeletons fight each other? They don't have the guts!",
        "What do you call a sleeping bull? A bulldozer!",
        "Why did the coffee file a police report? It got mugged!",
        "What do you call a fish wearing a crown? A king fish!",
        "Why don't programmers like nature? It has too many bugs!",
        "How does a computer get drunk? It takes screenshots!",
        "Why do Java developers wear glasses? Because they can't C#!",
        "I told my computer I needed a break, and now it won't stop sending me Kit-Kats!",
        "Why was the computer cold? It left its Windows open!"
    ]
    
    joke = random.choice(jokes)
    return f"Here's a joke for you: {joke}"