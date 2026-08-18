# assistant_brain.py
import os
import re
import logging
import importlib.util
from datetime import datetime, timedelta
import webbrowser
import random
import math
import json
import time
import requests
from typing import Callable, Optional, List, Pattern, Any
from agents.master_agent import MasterAgent
try:
    from agents.memory_engine import memory_engine as _mem
except Exception:
    _mem = None

logger = logging.getLogger("delta_brain")
logger.addHandler(logging.NullHandler())

Handler = Callable[[str], Optional[str]]

class DeltaBrain:
    def __init__(self):
        self._handlers: List[Handler] = []
        self.master_agent = MasterAgent()
        self.memory = _mem  # local vector memory engine (may be None if unavailable)
        
        # Enhanced memory and context
        self.conversation_history = []
        self.max_history = 10
        self.user_preferences = {}
        self.game_state = None
        self.reminders = []
        
        # API configurations
        self.weather_api_key = os.getenv('OPENWEATHER_API_KEY', 'a201655e97c349c993883936250411')
        self.news_api_key = os.getenv('NEWS_API_KEY', '0530443142104c65965ccb122f9395a4')
        
        # Cache for API responses
        self.weather_cache = {"data": None, "timestamp": None, "location": None}
        self.news_cache = {"data": None, "timestamp": None}
        
        self.shutdown_requested = False
        
        # Register handlers in order of priority - weather/news FIRST
        self._register_news_weather_handlers()  # Register FIRST for highest priority
        self._register_basic_handlers()
        self._register_conversational_handlers()
        self._register_app_handlers()
        self._register_file_handlers()
        self._register_web_handlers()
        self._register_conversion_handlers()
        self._register_reminder_handlers()
        self._register_math_handlers()  # Math after weather/news
        self._register_advanced_math_handlers()  # Advanced math LAST
        self._register_game_handlers()
        self._register_health_handlers()
        self._register_productivity_handlers()
        
        # Load external plugins from plugins/ directory
        self.load_plugins()

    # ========== HANDLER REGISTRATION METHODS ==========
    def add_handler(self, handler: Handler) -> None:
        """Add a handler function to the list of handlers"""
        self._handlers.append(handler)
    # In the DeltaBrain class in assistant_brain.py, add this:

    def _register_conversational_handlers(self):
        """Register conversational handlers"""
        self.register_keyword(["joke", "tell me a joke", "make me laugh"], self._tell_joke)
        self.register_keyword(["what can you do", "your capabilities", "help me", "what do you do"], self._capabilities)
        self.register_keyword(["who are you", "what are you", "introduce yourself"], self._introduction)
        
        # Add goodbye handler
        self.register_keyword(["goodbye", "bye", "exit", "quit", "see you", "farewell", "goodbye delta", "bye delta"], self._goodbye)
        
        # Conversational patterns
        self.register_regex(r"can you (.+)", self._can_you_handler)
        self.register_regex(r"how do i (.+)", self._how_to_handler)
        self.register_regex(r"what is (.+)", self._what_is_handler)

    def _goodbye(self, text: str) -> str:
        """Handle goodbye command and signal application to close"""
        farewells = [
            "Goodbye! It was great helping you! 👋",
            "Farewell! Have a wonderful day! 😊", 
            "See you later! Don't hesitate to call me again! 🌟",
            "Bye! Looking forward to our next conversation! 🎯"
        ]
        
        # Set a flag to indicate shutdown
        self.shutdown_requested = True
    
        return random.choice(farewells)
    

    def register_keyword(self, keywords: List[str], handler_fn: Handler) -> None:
        """Register a handler for specific keywords"""
        if isinstance(keywords, str):
            keywords = [keywords]
            
        kws = [k.lower() for k in keywords]

        def predicate(text: str) -> Optional[str]:
            for k in kws:
                if k in text.lower():
                    return handler_fn(text)
            return None

        self.add_handler(predicate)

    def register_regex(self, pattern: str, handler_fn: Handler, flags: int = re.IGNORECASE) -> None:
        """Register a handler for regex pattern matches"""
        compiled: Pattern = re.compile(pattern, flags)

        def predicate(text: str) -> Optional[str]:
            match = compiled.search(text)
            if match:
                return handler_fn(text)
            return None

        self.add_handler(predicate)

    # ========== HANDLER REGISTRATION METHODS ==========
    def _register_news_weather_handlers(self):
        """Register news and weather handlers with HIGHEST priority"""
        # Weather handlers - register these FIRST
        self.register_keyword(["weather in", "forecast for", "temperature in"], self._get_weather_in_city)
        self.register_keyword(["weather details", "humidity", "wind speed", "weather report"], self._get_weather_details)
        self.register_keyword(["today's weather", "current weather", "weather today", "weather now"], self._get_weather)
        self.register_keyword(["weather", "forecast", "temperature"], self._get_weather)
        
        # News handlers
        self.register_keyword(["tech news", "technology news"], self._get_tech_news)
        self.register_keyword(["sports news", "sports headlines"], self._get_sports_news)
        self.register_keyword(["latest news", "current news", "today's news"], self._get_news)
        self.register_keyword(["news", "headlines"], self._get_news)

    def _register_basic_handlers(self):
        """Register basic information handlers"""
        self.register_keyword(["hello", "hi", "hey", "how are you"], self._greeting)
        self.register_keyword(["time", "what time", "current time", "tell me the time"], self._time)
        self.register_keyword(["date", "today's date", "what date", "current date"], self._date)
        self.register_keyword(["thank you", "thanks", "appreciate"], self._thanks)

    def _register_conversational_handlers(self):
        """Register conversational handlers"""
        self.register_keyword(["joke", "tell me a joke", "make me laugh"], self._tell_joke)
        self.register_keyword(["what can you do", "your capabilities", "help me", "what do you do"], self._capabilities)
        self.register_keyword(["who are you", "what are you", "introduce yourself"], self._introduction)
        
        # Conversational patterns
        self.register_regex(r"can you (.+)", self._can_you_handler)
        self.register_regex(r"how do i (.+)", self._how_to_handler)
        self.register_regex(r"what is (.+)", self._what_is_handler)

    def _register_app_handlers(self):
        """Register application handlers"""
        self.register_keyword(["notepad", "open notepad", "start notepad"], self._open_notepad)
        self.register_keyword(["browser", "open browser", "web browser", "internet"], self._open_browser)
        self.register_keyword(["calculator", "open calculator"], self._open_calculator)

    def _register_file_handlers(self):
        """Register file operation handlers"""
        self.register_keyword(["list files", "show files", "directory", "current folder", "ls"], self._handle_file_operations)
        self.register_keyword(["current directory", "working directory", "pwd"], self._handle_directory)

    def _register_web_handlers(self):
        """Register web search handlers"""
        self.register_keyword(["search for", "google", "look up"], self._web_search)
        self.register_keyword(["wikipedia", "wiki"], self._wikipedia_search)

    def _register_conversion_handlers(self):
        """Register unit conversion handlers"""
        self.register_keyword(["convert", "conversion", "degrees to", "meters to"], self._handle_conversions)

    def _register_reminder_handlers(self):
        """Register reminder handlers"""
        self.register_keyword(["remind me", "set reminder", "remember to"], self._handle_reminders)
        self.register_keyword(["my reminders", "show reminders"], self._show_reminders)

    def _register_math_handlers(self):
        """Register mathematical operation handlers"""
        # Basic arithmetic
        self.register_regex(r'(\d+)\s*\+\s*(\d+)', self._add_numbers)
        self.register_regex(r'(\d+)\s*plus\s*(\d+)', self._add_numbers)
        self.register_regex(r'add\s+(\d+)\s+and\s+(\d+)', self._add_numbers)
        self.register_regex(r'(\d+)\s*\-\s*(\d+)', self._subtract_numbers)
        self.register_regex(r'(\d+)\s*minus\s*(\d+)', self._subtract_numbers)
        self.register_regex(r'subtract\s+(\d+)\s+from\s+(\d+)', self._subtract_numbers)
        self.register_regex(r'(\d+)\s*\*\s*(\d+)', self._multiply_numbers)
        self.register_regex(r'(\d+)\s*into\s*(\d+)', self._multiply_numbers)
        self.register_regex(r'(\d+)\s*x\s*(\d+)', self._multiply_numbers)
        self.register_regex(r'multiply\s+(\d+)\s+by\s+(\d+)', self._multiply_numbers)
        self.register_regex(r'(\d+)\s*\/\s*(\d+)', self._divide_numbers)
        self.register_regex(r'(\d+)\s*divided by\s*(\d+)', self._divide_numbers)
        self.register_regex(r'divide\s+(\d+)\s+by\s+(\d+)', self._divide_numbers)
        
        # Math operations
        self.register_keyword(["calculate", "compute", "solve", "what is"], self._handle_calculation)

    def _register_advanced_math_handlers(self):
        """Register advanced math handlers with more specific patterns"""
        # More specific patterns to avoid conflicts
        self.register_regex(r'\b(square root of|sqrt of)\s+([\d\.]+)', self._square_root)
        self.register_regex(r'\b(cube root of|cbrt of)\s+([\d\.]+)', self._cube_root)
        self.register_regex(r'\b(\d+)(?:st|nd|rd|th)? root of\s+([\d\.]+)', self._nth_root)
        self.register_regex(r'\b(\d+)\s+to the power of\s+(\d+)', self._power)
        self.register_regex(r'\b(\d+)\s*\^\s*(\d+)', self._power)
        self.register_regex(r'\b(\d+)\s+raised to\s+(\d+)', self._power)
        self.register_regex(r'\b(square of|squared)\s+([\d\.]+)', self._square)
        self.register_regex(r'\b(cube of|cubed)\s+([\d\.]+)', self._cube)
        self.register_regex(r'\b(factorial of)\s+(\d+)', self._factorial)
        self.register_regex(r'\b(\d+)!', self._factorial)
        self.register_regex(r'\b(logarithm|log)\s+of\s+([\d\.]+)', self._logarithm)
        self.register_regex(r'\b(natural log|ln)\s+of\s+([\d\.]+)', self._natural_log)
        self.register_regex(r'\b(sine|sin)\s+of\s+([\d\.]+)', self._trig_sine)
        self.register_regex(r'\b(cosine|cos)\s+of\s+([\d\.]+)', self._trig_cosine)
        self.register_regex(r'\b(tangent|tan)\s+of\s+([\d\.]+)', self._trig_tangent)
        self.register_regex(r'\b(absolute value of|abs of)\s+([\d\.\-]+)', self._absolute_value)
        self.register_regex(r'\b(\d+)\s+mod(?:ulo)?\s+(\d+)', self._modulo)
        self.register_regex(r'\b(\d+)\s*%\s*(\d+)', self._modulo)
        
        # Math constants - make these VERY specific
        self.register_regex(r'\b(pi|π)\b', self._math_constant_pi)
        self.register_regex(r'\b(euler\'s number|euler\'s constant)\b', self._math_constant_e)
        self.register_regex(r'^e$', self._math_constant_e)  # Only match standalone "e"
        self.register_regex(r'\be\s+number\b', self._math_constant_e)  # Only "e number"
        
        self.register_keyword(["factorial", "prime number", "average", "mean", "statistics"], self._advanced_math)

    def _register_game_handlers(self):
        """Register game handlers"""
        self.register_keyword(["play game", "guess number", "rock paper scissors", "rps"], self._handle_games)
        self.register_keyword(["guess", "number game"], self._handle_guess_game)

    def _register_health_handlers(self):
        """Register health and fitness handlers"""
        self.register_keyword(["bmi", "body mass", "calories", "health"], self._health_tracker)

    def _register_productivity_handlers(self):
        """Register productivity tool handlers"""
        self.register_keyword(["decide", "choose between", "flip coin", "random number"], self._productivity_tools)

    # ========== REAL WEATHER API INTEGRATION ==========
    def _get_weather(self, text: str) -> str:
        """Get current weather using OpenWeatherMap API"""
        try:
            # Extract city name if specified
            city = self._extract_city_from_text(text)
            if city:
                return self._get_weather_for_city(city)
            
            # Default to current location
            return self._get_current_weather()
        except Exception as e:
            logger.error(f"Weather API error: {e}")
            return " Sorry, I couldn't fetch weather data. Please check your API key or try again later."

    def _get_weather_details(self, text: str) -> str:
        """Get detailed weather information"""
        try:
            city = self._extract_city_from_text(text)
            if not city:
                city = "London"  # Default city
            
            weather_data = self._fetch_weather_data(city)
            if not weather_data:
                return f" Could not fetch weather details for {city}"
            
            return self._format_weather_details(weather_data)
        except Exception as e:
            return f" Error fetching weather details: {str(e)}"

    def _get_weather_in_city(self, text: str) -> str:
        """Get weather for specific city"""
        try:
            city = self._extract_city_from_text(text)
            if city:
                return self._get_weather_for_city(city)
            return "Please specify a city. Try 'weather in London' or 'forecast for New York'"
        except Exception as e:
            return f" Could not fetch weather for that city: {str(e)}"

    def _get_current_weather(self) -> str:
        """Get current weather for default location"""
        try:
            default_city = "London"
            weather_data = self._fetch_weather_data(default_city)
            if weather_data:
                return self._format_weather_response(weather_data, default_city)
            else:
                return " Could not fetch current weather data"
        except Exception as e:
            return f" Error fetching current weather: {str(e)}"

    def _get_weather_for_city(self, city: str) -> str:
        """Get weather for specific city using OpenWeatherMap API"""
        try:
            weather_data = self._fetch_weather_data(city)
            if weather_data:
                return self._format_weather_response(weather_data, city)
            else:
                return f" Could not find weather data for {city}. Please check the city name."
        except Exception as e:
            return f" Error fetching weather for {city}: {str(e)}"

    def _fetch_weather_data(self, city: str) -> Optional[dict]:
        """Fetch weather data from OpenWeatherMap API"""
        # Check cache first (5-minute cache)
        if (self.weather_cache["location"] == city and 
            self.weather_cache["timestamp"] and 
            (datetime.now() - self.weather_cache["timestamp"]).seconds < 300):
            return self.weather_cache["data"]
        
        try:
            # OpenWeatherMap API call
            url = f"http://api.openweathermap.org/data/2.5/weather"
            params = {
                'q': city,
                'appid': self.weather_api_key,
                'units': 'metric',  # For Celsius
                'lang': 'en'
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                # Cache the response
                self.weather_cache = {
                    "data": data,
                    "timestamp": datetime.now(),
                    "location": city
                }
                return data
            else:
                logger.error(f"Weather API error: {response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Weather API request failed: {e}")
            return None

    def _format_weather_response(self, weather_data: dict, city: str) -> str:
        """Format weather API response into user-friendly text"""
        try:
            main = weather_data['main']
            weather = weather_data['weather'][0]
            wind = weather_data.get('wind', {})
            
            temp = main['temp']
            feels_like = main['feels_like']
            humidity = main['humidity']
            description = weather['description'].title()
            wind_speed = wind.get('speed', 'N/A')
            
            return (f" Weather in {city.title()}:\n"
                   f"• Temperature: {temp}°C (feels like {feels_like}°C)\n"
                   f"• Conditions: {description}\n"
                   f"• Humidity: {humidity}%\n"
                   f"• Wind: {wind_speed} m/s")
        except KeyError as e:
            return f" Error parsing weather data: {str(e)}"

    def _format_weather_details(self, weather_data: dict) -> str:
        """Format detailed weather information"""
        try:
            main = weather_data['main']
            weather = weather_data['weather'][0]
            wind = weather_data.get('wind', {})
            sys = weather_data.get('sys', {})
            
            temp = main['temp']
            feels_like = main['feels_like']
            temp_min = main['temp_min']
            temp_max = main['temp_max']
            pressure = main['pressure']
            humidity = main['humidity']
            description = weather['description'].title()
            wind_speed = wind.get('speed', 'N/A')
            wind_deg = wind.get('deg', 'N/A')
            country = sys.get('country', '')
            
            return (f" Detailed Weather Report:\n"
                   f"• Temperature: {temp}°C (feels like {feels_like}°C)\n"
                   f"• Range: {temp_min}°C to {temp_max}°C\n"
                   f"• Conditions: {description}\n"
                   f"• Humidity: {humidity}%\n"
                   f"• Pressure: {pressure} hPa\n"
                   f"• Wind: {wind_speed} m/s at {wind_deg}°\n"
                   f"• Country: {country}")
        except KeyError as e:
            return f" Error parsing detailed weather data: {str(e)}"

    # ========== REAL NEWS API INTEGRATION ==========
    def _get_news(self, text: str) -> str:
        """Get latest news headlines using NewsAPI"""
        try:
            news_data = self._fetch_news_data()
            if news_data:
                return self._format_news_response(news_data, "general")
            else:
                return " Could not fetch news headlines. Please check your API key."
        except Exception as e:
            return f" Error fetching news: {str(e)}"

    def _get_tech_news(self, text: str) -> str:
        """Get technology news"""
        try:
            news_data = self._fetch_news_data(category="technology")
            if news_data:
                return self._format_news_response(news_data, "technology")
            else:
                return " Could not fetch technology news."
        except Exception as e:
            return f" Error fetching tech news: {str(e)}"

    def _get_sports_news(self, text: str) -> str:
        """Get sports news"""
        try:
            news_data = self._fetch_news_data(category="sports")
            if news_data:
                return self._format_news_response(news_data, "sports")
            else:
                return " Could not fetch sports news."
        except Exception as e:
            return f"   Error fetching sports news: {str(e)}"
 
    def _fetch_news_data(self, category: str = "general") -> Optional[dict]:
        """Fetch news data from NewsAPI"""
        # Check cache first (10-minute cache for news)
        if (self.news_cache["timestamp"] and 
            (datetime.now() - self.news_cache["timestamp"]).seconds < 600):
            return self.news_cache["data"]
        
        try:
            # NewsAPI call
            url = "https://newsapi.org/v2/top-headlines"
            params = {
                'apiKey': self.news_api_key,
                'country': 'us',
                'pageSize': 5,
                'category': category
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                # Cache the response
                self.news_cache = {
                    "data": data,
                    "timestamp": datetime.now()
                }
                return data
            else:
                logger.error(f"News API error: {response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"News API request failed: {e}")
            return None

    def _format_news_response(self, news_data: dict, category: str) -> str:
        """Format news API response into user-friendly text"""
        try:
            articles = news_data.get('articles', [])
            if not articles:
                return f" No {category} news articles found."
            
            category_titles = {
                "general": " Latest News Headlines",
                "technology": " Technology News", 
                "sports": " Sports News"
            }
            
            title = category_titles.get(category, "📰 News Headlines")
            news_text = f"{title}:\n\n"
            
            for i, article in enumerate(articles[:5], 1):
                title = article.get('title', 'No title').strip()
                source = article.get('source', {}).get('name', 'Unknown source')
                news_text += f"{i}. {title}\n     Source: {source}\n\n"
            
            news_text += "For full stories, visit your favorite news website."
            return news_text
        except Exception as e:
            return f" Error formatting news: {str(e)}"

    def _extract_city_from_text(self, text: str) -> str:
        """Extract city name from weather-related queries"""
        patterns = [
            r'weather in (.+?)(?:$|\.|\?|,)',
            r'forecast for (.+?)(?:$|\.|\?|,)', 
            r'temperature in (.+?)(?:$|\.|\?|,)',
            r'humidity in (.+?)(?:$|\.|\?|,)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                return match.group(1).strip()
        
        return ""

    # ========== ENHANCED MEMORY & CONTEXT ==========
    def remember_context(self, user_input: str, response: str):
        """Remember conversation context for better responses"""
        self.conversation_history.append({
            "user": user_input, 
            "delta": response,
            "timestamp": datetime.now().isoformat()
        })
        if len(self.conversation_history) > self.max_history:
            self.conversation_history.pop(0)

    def get_context_summary(self) -> str:
        """Get recent conversation context"""
        if not self.conversation_history:
            return "No previous context"
        recent = self.conversation_history[-3:]
        return " | ".join([f"User: {c['user'][:30]}..." for c in recent])

    def learn_user_preference(self, category: str, preference: str):
        """Learn user preferences over time"""
        if category not in self.user_preferences:
            self.user_preferences[category] = []
        if preference not in self.user_preferences[category]:
            self.user_preferences[category].append(preference)

    def get_personalized_response(self, category: str) -> Optional[str]:
        """Get personalized responses based on learned preferences"""
        if category in self.user_preferences and self.user_preferences[category]:
            prefs = self.user_preferences[category]
            return f"I remember you like {random.choice(prefs)}!"
        return None

    def _adjust_personality(self, text: str) -> str:
        """Adjust response based on user emotion"""
        positive_words = ["great", "awesome", "amazing", "love", "happy", "excellent", "wonderful"]
        negative_words = ["sad", "angry", "frustrated", "hate", "terrible", "awful", "bad"]
        
        if any(word in text for word in positive_words):
            return random.choice(["That's wonderful! ", "I'm glad to hear that! ", "Awesome! "])
        elif any(word in text for word in negative_words):
            return random.choice(["I'm sorry to hear that. ", "That sounds difficult. ", "I understand. "])
        
        return ""

    def process_input(self, text: str) -> str:
        """Alias for ask() method."""
        return self.ask(text)

    # ========== ENHANCED ASK METHOD ==========
    def ask(self, text: str) -> str:
        if text is None:
            text = ""
        t = text.strip()
        if t == "UNAUTHORIZED_ACCESS" or t == "UNAUTHORIZED_SPEAKER":
            try:
                import ctypes
                from minimal_tts import minimal_tts
                minimal_tts.speak("Unauthorised access detected!")
                ctypes.windll.user32.LockWorkStation()
            except Exception as e:
                logger.error(f"Error locking workstation: {e}")
            return "Unauthorised access detected! Locking laptop."
        if not t:
            return "I didn't catch anything — please type or speak something."
        lower = t.lower()
        
        logger.info(f"Processing command: '{t}'")

        # ── Recall memory command ─────────────────────────────────────────────
        if any(kw in lower for kw in ["what did i say", "what did i ask", "remind me what", "recall", "what did we talk"]):
            if self.memory:
                recent = self.memory.get_recent(3)
                if recent:
                    lines = [f"- You said: \"{r['user_text']}\"" for r in recent]
                    return "Here's what we talked about recently:\n" + "\n".join(lines)
            return "I don't have any memory of past conversations yet."

        # ── Retrieve semantic memory context ──────────────────────────────────
        mem_context = ""
        if self.memory:
            try:
                mem_context = self.memory.build_context_prompt(t, top_k=2)
            except Exception:
                mem_context = ""

        # ── Priority 1: Master Orchestrator Sub-Agent Delegation ──────────────
        master_res = self.master_agent.route_and_execute(lower)
        if master_res:
            self.remember_context(t, master_res)
            if self.memory:
                try:
                    self.memory.store(t, master_res)
                except Exception:
                    pass
            return master_res

        personality_prefix = self._adjust_personality(lower)

        for h in self._handlers:
            try:
                result = h(lower)
            except Exception as e:
                logger.exception("Handler raised exception")
                result = None
            if result:
                full_response = personality_prefix + result
                self.remember_context(t, full_response)
                if self.memory:
                    try:
                        self.memory.store(t, full_response)
                    except Exception:
                        pass
                return full_response

        fallback_response = self._smart_fallback(t, mem_context)
        full_fallback = personality_prefix + fallback_response
        self.remember_context(t, full_fallback)
        if self.memory:
            try:
                self.memory.store(t, full_fallback)
            except Exception:
                pass
        return full_fallback

    def _smart_fallback(self, text: str, mem_context: str = "") -> str:
        """Provide intelligent fallback responses with memory context."""
        text_lower = text.lower()

        math_indicators = ['+', '-', '*', '/', 'plus', 'minus', 'times', 'divided by', 'multiply', 'add', 'subtract']
        if any(indicator in text_lower for indicator in math_indicators):
            return "I can help with calculations! Try saying '2 + 2' or 'calculate 5 times 3'."

        context = self.get_context_summary()
        if "reminder" in context.lower():
            return "Would you like me to set another reminder?"

        return "I'm not sure how to handle that yet. Try saying 'what can you do?' for a list of commands."

    # ========== ENHANCED MATH HANDLERS ==========
    def _add_numbers(self, text: str) -> str:
        match = re.search(r'(\d+)\s*\+\s*(\d+)', text) or re.search(r'(\d+)\s*plus\s*(\d+)', text)
        if match:
            a, b = int(match.group(1)), int(match.group(2))
            result = a + b
            self.learn_user_preference("math_operations", "addition")
            return f"{a} + {b} = {result}"
        return None

    def _subtract_numbers(self, text: str) -> str:
        match = re.search(r'(\d+)\s*\-\s*(\d+)', text) or re.search(r'(\d+)\s*minus\s*(\d+)', text)
        if match:
            a, b = int(match.group(1)), int(match.group(2))
            result = a - b
            return f"{a} - {b} = {result}"
        return None

    def _multiply_numbers(self, text: str) -> str:
        match = re.search(r'(\d+)\s*\*\s*(\d+)', text) or re.search(r'(\d+)\s*into\s*(\d+)', text) or re.search(r'(\d+)\s*x\s*(\d+)', text)
        if match:
            a, b = int(match.group(1)), int(match.group(2))
            result = a * b
            return f"{a} × {b} = {result}"
        return None

    def _divide_numbers(self, text: str) -> str:
        match = re.search(r'(\d+)\s*\/\s*(\d+)', text) or re.search(r'(\d+)\s*divided by\s*(\d+)', text)
        if match:
            a, b = int(match.group(1)), int(match.group(2))
            if b == 0:
                return "I can't divide by zero!"
            result = a / b
            return f"{a} ÷ {b} = {result:.2f}"
        return None

    def _square_root(self, text: str) -> str:
        match = re.search(r'square root of\s*([\d\.]+)', text) or re.search(r'sqrt of\s*([\d\.]+)', text)
        if match:
            num = float(match.group(1))
            if num < 0:
                return " I can't calculate square root of negative numbers!"
            result = math.sqrt(num)
            return f"√{num} = {result:.6f}"
        return None

    def _cube_root(self, text: str) -> str:
        match = re.search(r'cube root of\s*([\d\.]+)', text) or re.search(r'cbrt of\s*([\d\.]+)', text)
        if match:
            num = float(match.group(1))
            result = num ** (1/3)
            return f"³√{num} = {result:.6f}"
        return None

    def _nth_root(self, text: str) -> str:
        match = re.search(r'(\d+)(?:st|nd|rd|th)? root of\s*([\d\.]+)', text)
        if match:
            n = int(match.group(1))
            num = float(match.group(2))
            if n == 0:
                return " Cannot calculate 0th root!"
            if num < 0 and n % 2 == 0:
                return " Even root of negative number is not real!"
            result = num ** (1/n)
            return f"{n}√{num} = {result:.6f}"
        return None

    def _power(self, text: str) -> str:
        match1 = re.search(r'(\d+)\s*to the power\s*of\s*(\d+)', text)
        match2 = re.search(r'(\d+)\s*\^\s*(\d+)', text)
        match3 = re.search(r'(\d+)\s*raised to\s*(\d+)', text)
        
        match = match1 or match2 or match3
        if match:
            base = float(match.group(1))
            exponent = float(match.group(2))
            result = base ** exponent
            
            if exponent == 0:
                return f"{base}⁰ = 1 (any number to power 0 is 1)"
            elif exponent == 1:
                return f"{base}¹ = {base} (any number to power 1 is itself)"
            elif exponent == 2:
                return f"{base}² = {result} (square)"
            elif exponent == 3:
                return f"{base}³ = {result} (cube)"
            else:
                return f"{base}^{exponent} = {result}"
        return None

    def _square(self, text: str) -> str:
        match = re.search(r'square of\s*([\d\.]+)', text) or re.search(r'([\d\.]+)\s*squared', text)
        if match:
            num = float(match.group(1))
            result = num ** 2
            return f"{num}² = {result}"
        return None

    def _cube(self, text: str) -> str:
        match = re.search(r'cube of\s*([\d\.]+)', text) or re.search(r'([\d\.]+)\s*cubed', text)
        if match:
            num = float(match.group(1))
            result = num ** 3
            return f"{num}³ = {result}"
        return None

    def _factorial(self, text: str) -> str:
        match = re.search(r'factorial of\s*(\d+)', text) or re.search(r'(\d+)!', text)
        if match:
            n = int(match.group(1))
            if n < 0:
                return " Factorial is not defined for negative numbers!"
            if n > 50:
                return f"  Factorial of {n} would be astronomically large!"
            if n == 0:
                return "0! = 1 (by definition)"
            
            result = math.factorial(n)
            return f"{n}! = {result:,}"
        return None

    def _logarithm(self, text: str) -> str:
        match = re.search(r'log(?:arithm)? of\s*([\d\.]+)', text)
        if match:
            num = float(match.group(1))
            if num <= 0:
                return " Logarithm is only defined for positive numbers!"
            result = math.log10(num)
            return f"log₁₀({num}) = {result:.6f}"
        return None

    def _natural_log(self, text: str) -> str:
        match = re.search(r'natural log of\s*([\d\.]+)', text) or re.search(r'ln of\s*([\d\.]+)', text)
        if match:
            num = float(match.group(1))
            if num <= 0:
                return " Natural log is only defined for positive numbers!"
            result = math.log(num)
            return f"ln({num}) = {result:.6f}"
        return None

    def _trig_sine(self, text: str) -> str:
        match = re.search(r'sin(?:e)? of\s*([\d\.]+)', text)
        if match:
            angle = float(match.group(1))
            result = math.sin(angle)
            return f"sin({angle}) = {result:.6f} radians"
        return None

    def _trig_cosine(self, text: str) -> str:
        match = re.search(r'cos(?:ine)? of\s*([\d\.]+)', text)
        if match:
            angle = float(match.group(1))
            result = math.cos(angle)
            return f"cos({angle}) = {result:.6f} radians"
        return None

    def _trig_tangent(self, text: str) -> str:
        match = re.search(r'tan(?:gent)? of\s*([\d\.]+)', text)
        if match:
            angle = float(match.group(1))
            if math.cos(angle) == 0:
                return f" tan({angle}) is undefined (cos({angle}) = 0)"
            result = math.tan(angle)
            return f"tan({angle}) = {result:.6f} radians"
        return None

    def _absolute_value(self, text: str) -> str:
        match = re.search(r'absolute value of\s*([\d\.\-]+)', text) or re.search(r'abs of\s*([\d\.\-]+)', text)
        if match:
            num = float(match.group(1))
            result = abs(num)
            return f"|{num}| = {result}"
        return None

    def _modulo(self, text: str) -> str:
        match = re.search(r'(\d+)\s*mod(?:ulo)?\s*(\d+)', text) or re.search(r'(\d+)\s*%\s*(\d+)', text)
        if match:
            dividend = int(match.group(1))
            divisor = int(match.group(2))
            if divisor == 0:
                return " Cannot divide by zero in modulo operation!"
            result = dividend % divisor
            return f"{dividend} mod {divisor} = {result}"
        return None

    def _math_constant_pi(self, text: str) -> str:
        """Provide mathematical constant pi - only when specifically mentioned"""
        if re.search(r'\b(pi|π)\b', text.lower()):
            return f"π (pi) = {math.pi:.10f}..."
        return None

    def _math_constant_e(self, text: str) -> str:
        """Provide mathematical constant e - only when specifically mentioned"""
        # Only respond to very specific patterns to avoid matching "e" in other words
        patterns = [
            r'^e$',  # Only standalone "e"
            r'\beuler\'s number\b',
            r'\beuler\'s constant\b', 
            r'\be\s+number\b',
            r'what is e\b',
            r'tell me about e\b'
        ]
        
        for pattern in patterns:
            if re.search(pattern, text.lower()):
                return f"e (Euler's number) = {math.e:.10f}..."
        return None

    def _percentage(self, text: str) -> str:
        match = re.search(r'(\d+)% of (\d+)', text) or re.search(r'(\d+) percent of (\d+)', text)
        if match:
            percentage = int(match.group(1))
            number = int(match.group(2))
            result = (percentage / 100) * number
            return f"{percentage}% of {number} = {result}"
        return None

    def _handle_calculation(self, text: str) -> str:
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['square root', 'sqrt', 'root']):
            return self._square_root(text) or "Try: 'square root of 16'"
        elif 'cube root' in text_lower or 'cbrt' in text_lower:
            return self._cube_root(text) or "Try: 'cube root of 27'"
        elif 'power' in text_lower or '^' in text or 'exponent' in text_lower:
            return self._power(text) or "Try: '2 to the power of 8' or '3^4'"
        elif 'square' in text_lower or 'squared' in text_lower:
            return self._square(text) or "Try: 'square of 5' or '6 squared'"
        elif 'cube' in text_lower and 'root' not in text_lower:
            return self._cube(text) or "Try: 'cube of 3' or '4 cubed'"
        elif 'factorial' in text_lower or '!' in text:
            return self._factorial(text) or "Try: 'factorial of 5' or '7!'"
        elif 'log' in text_lower and 'natural' not in text_lower:
            return self._logarithm(text) or "Try: 'log of 100'"
        elif 'natural log' in text_lower or 'ln' in text_lower:
            return self._natural_log(text) or "Try: 'natural log of 10'"
        elif 'sin' in text_lower:
            return self._trig_sine(text) or "Try: 'sine of 1.57'"
        elif 'cos' in text_lower:
            return self._trig_cosine(text) or "Try: 'cosine of 0'"
        elif 'tan' in text_lower:
            return self._trig_tangent(text) or "Try: 'tangent of 0.785'"
        elif 'absolute' in text_lower or 'abs' in text_lower:
            return self._absolute_value(text) or "Try: 'absolute value of -5'"
        elif 'mod' in text_lower or '%' in text:
            return self._modulo(text) or "Try: '17 mod 5'"
        elif 'pi' in text_lower or 'π' in text_lower:
            return self._math_constant_pi(text)
        elif 'euler' in text_lower or ' e ' in text_lower:
            return self._math_constant_e(text)
        else:
            if 'plus' in text_lower or '+' in text:
                return self._add_numbers(text)
            elif 'minus' in text_lower or '-' in text:
                return self._subtract_numbers(text)
            elif any(word in text_lower for word in ['times', 'multiply', 'into', 'x', '*']):
                return self._multiply_numbers(text)
            elif any(word in text_lower for word in ['divide', 'divided by', '/']):
                return self._divide_numbers(text)
        
        return "I can calculate: square roots, powers, factorials, logarithms, trigonometry, and more! Try 'square root of 16' or '2 to the power of 10'"

    def _advanced_math(self, text: str) -> str:
        fact_match = re.search(r'factorial of\s*(\d+)', text, re.IGNORECASE)
        if fact_match:
            n = int(fact_match.group(1))
            if n > 20:
                return f" Factorial of {n} would be too large!"
            result = math.factorial(n)
            return f" {n}! = {result}"
        
        prime_match = re.search(r'is\s*(\d+)\s*prime', text, re.IGNORECASE)
        if prime_match:
            n = int(prime_match.group(1))
            if n < 2:
                return f" {n} is not prime"
            for i in range(2, int(math.sqrt(n)) + 1):
                if n % i == 0:
                    return f" {n} is not prime (divisible by {i})"
            return f"✅ {n} is prime!"
        
        if "average" in text or "mean" in text:
            numbers = re.findall(r'\d+', text)
            if len(numbers) >= 2:
                nums = [int(n) for n in numbers]
                avg = sum(nums) / len(nums)
                return f" Average of {nums} = {avg:.2f}"
        
        return "I can calculate factorials, check primes, and find averages!"

    # ========== FILE OPERATIONS ==========
    def _handle_file_operations(self, text: str) -> str:
        try:
            files = os.listdir(".")
            file_list = ", ".join(files[:8])
            return f"Files in current directory: {file_list}" + ("..." if len(files) > 8 else "")
        except Exception as e:
            return f"Could not list files: {str(e)}"

    def _handle_directory(self, text: str) -> str:
        return f"Current directory: {os.getcwd()}"

    # ========== WEB SEARCH ==========
    def _web_search(self, text: str) -> str:
        query = text.replace("search for", "").replace("google", "").replace("look up", "").strip()
        if query:
            webbrowser.open(f"https://www.google.com/search?q={query}")
            return f" Searching the web for: '{query}'"
        return "What would you like me to search for?"

    def _wikipedia_search(self, text: str) -> str:
        query = text.replace("wikipedia", "").replace("wiki", "").strip()
        if query:
            webbrowser.open(f"https://en.wikipedia.org/wiki/{query}")
            return f" Searching Wikipedia for: '{query}'"
        return "What would you like me to find on Wikipedia?"

    # ========== UNIT CONVERSIONS ==========
    def _handle_conversions(self, text: str) -> str:
        temp_match = re.search(r'(\d+)\s*(degrees?\s*)?(celsius|fahrenheit|C|F)\s+to\s+(celsius|fahrenheit|C|F)', text, re.IGNORECASE)
        if temp_match:
            value, from_unit, to_unit = int(temp_match.group(1)), temp_match.group(3).lower(), temp_match.group(4).lower()
            if 'celsius' in from_unit or 'c' in from_unit:
                result = (value * 9/5) + 32
                return f" {value}°C = {result:.1f}°F"
            else:
                result = (value - 32) * 5/9
                return f" {value}°F = {result:.1f}°C"
        
        return "I can convert temperatures (Celsius/Fahrenheit). Try 'convert 25 celsius to fahrenheit'"

    # ========== REMINDERS ==========
    def _handle_reminders(self, text: str) -> str:
        reminder_text = text.replace("remind me to", "").replace("set reminder", "").replace("remember to", "").strip()
        if reminder_text:
            self.reminders.append({
                "text": reminder_text,
                "created": datetime.now().isoformat()
            })
            return f"✅ Reminder set: '{reminder_text}'"
        return "What would you like me to remind you about?"

    def _show_reminders(self, text: str) -> str:
        if not self.reminders:
            return "You have no reminders set."
        reminder_list = "\n".join([f"• {r['text']}" for r in self.reminders[-5:]])
        return f"Your reminders:\n{reminder_list}"

    # ========== GAMES ==========
    def _handle_games(self, text: str) -> str:
        if "guess the number" in text or "number game" in text:
            self.game_state = {"type": "number_guess", "number": random.randint(1, 100), "attempts": 0}
            return "🎮 I'm thinking of a number between 1 and 100. Try to guess it!"
        
        elif any(word in text for word in ["rock", "paper", "scissors"]):
            choices = ["rock", "paper", "scissors"]
            user_choice = next((word for word in text.split() if word in choices), None)
            if user_choice:
                ai_choice = random.choice(choices)
                return self._determine_rps_winner(user_choice, ai_choice)
        
        return "🎮 I have number guessing and rock-paper-scissors games! Try 'play game'"

    def _handle_guess_game(self, text: str) -> str:
        if self.game_state and self.game_state["type"] == "number_guess":
            numbers = re.findall(r'\d+', text)
            if numbers:
                guess = int(numbers[0])
                self.game_state["attempts"] += 1
                actual = self.game_state["number"]
                
                if guess == actual:
                    attempts = self.game_state["attempts"]
                    self.game_state = None
                    return f" Correct! You guessed it in {attempts} attempts!"
                elif guess < actual:
                    return " Too low! Try a higher number."
                else:
                    return " Too high! Try a lower number."
        
        return "Say a number to play the guessing game!"

    def _determine_rps_winner(self, user: str, ai: str) -> str:
        if user == ai:
            return f" Both chose {user}. It's a tie!"
        elif (user == "rock" and ai == "scissors") or (user == "scissors" and ai == "paper") or (user == "paper" and ai == "rock"):
            return f" You chose {user}, I chose {ai}. You win!"
        else:
            return f" You chose {user}, I chose {ai}. I win!"

    # ========== HEALTH & FITNESS ==========
    def _health_tracker(self, text: str) -> str:
        bmi_match = re.search(r'BMI.*?(\d+).*?(\d+)', text)
        if bmi_match:
            weight, height = float(bmi_match.group(1)), float(bmi_match.group(2)) / 100
            bmi = weight / (height * height)
            category = "underweight" if bmi < 18.5 else "normal" if bmi < 25 else "overweight" if bmi < 30 else "obese"
            return f"🏥 BMI: {bmi:.1f} ({category})"
        
        elif "calories in" in text:
            food = text.replace("calories in", "").strip()
            calorie_db = {"apple": 95, "banana": 105, "pizza": 285, "burger": 354, "rice": 130, "chicken": 165}
            if food in calorie_db:
                return f" Approximately {calorie_db[food]} calories in {food}"
        
        return "I can calculate BMI and estimate calories! Try 'BMI 70 175' or 'calories in apple'"

    # ========== PRODUCTIVITY TOOLS ==========
    def _productivity_tools(self, text: str) -> str:
        if "decide between" in text or "choose between" in text:
            options = [opt.strip() for opt in text.split("between")[1].split("and")] if "between" in text else []
            if len(options) >= 2:
                choice = random.choice(options)
                return f" I choose: {choice}!"
        
        elif "flip a coin" in text or "coin flip" in text:
            return f" {random.choice(['Heads!', 'Tails!'])}"
        
        elif "random number" in text:
            match = re.search(r'between\s*(\d+)\s*and\s*(\d+)', text)
            if match:
                low, high = int(match.group(1)), int(match.group(2))
                return f" Random number: {random.randint(low, high)}"
        
        return "I can help you decide, flip coins, or generate random numbers!"

    # ========== BASIC HANDLERS ==========
    def _greeting(self, text: str) -> str:
        greetings = [
            "Hello! I'm Delta, your AI assistant. How can I help you today?",
            "Hi there! Ready to assist with calculations, weather, news, or anything else!",
            "Hey! Delta here. What would you like me to do for you?",
            "Greetings! I'm Delta, at your service. What can I help you with?"
        ]
        return random.choice(greetings)

    def _time(self, text: str) -> str:
        current_time = datetime.now().strftime("%H:%M:%S")
        return f" The current time is {current_time}"

    def _date(self, text: str) -> str:
        current_date = datetime.now().strftime("%A, %B %d, %Y")
        return f"📅 Today is {current_date}"

    def _thanks(self, text: str) -> str:
        responses = [
            "You're welcome! Happy to help.",
            "Anytime! Let me know if you need anything else.",
            "Glad I could assist!",
            "No problem! That's what I'm here for."
        ]
        return random.choice(responses)

    def _tell_joke(self, text: str) -> str:
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything!",
            "Why did the scarecrow win an award? He was outstanding in his field!",
            "Why don't skeletons fight each other? They don't have the guts!",
            "What do you call a fake noodle? An impasta!",
            "Why did the math book look so sad? Because it had too many problems!"
        ]
        return f" {random.choice(jokes)}"

    def _capabilities(self, text: str) -> str:
        return (
            " My Enhanced Capabilities:\n"
            "• Real Weather: Live weather data for any city worldwide\n"
            "• Live News: Latest headlines, tech news, and sports news\n"
            "• Advanced Math: Square roots, powers, factorials, trigonometry\n"
            "• File Operations: List files, show directory\n"
            "• Web Search: Google, Wikipedia integration\n"
            "• Unit Conversions: Temperature conversions\n"
            "• Reminders: Set and show personal reminders\n"
            "• Games: Number guessing, rock-paper-scissors\n"
            "• Health: BMI calculator, calorie estimates\n"
            "• Productivity: Decision maker, coin flip, random numbers\n"
            "• Applications: Open Notepad, Browser, Calculator\n"
            "• Fun: Tell jokes, conversational AI with memory\n\n"
            "Try: 'weather in London', 'latest news', 'calculate square root of 16', or 'play game'"
        )

    def _introduction(self, text: str) -> str:
        return (
            " I'm Delta  - Your intelligent AI assistant!\n\n"
            "I can help you with real-time weather, live news, advanced calculations, "
            "file operations, web searches, games, health tracking, and much more!\n\n"
            "Say 'what can you do' to see all my capabilities, or try a command like "
            "'weather in Tokyo' or 'calculate 15 * 8' ."
        )

    def _can_you_handler(self, text: str) -> str:
        action_match = re.search(r'can you (.+)', text)
        if action_match:
            action = action_match.group(1)
            return f"I can certainly help with {action}! Please give me a specific command or ask 'what can you do' to see all my capabilities."
        return "I'm here to help! What would you like me to do?"

    def _how_to_handler(self, text: str) -> str:
        action_match = re.search(r'how do i (.+)', text)
        if action_match:
            action = action_match.group(1)
            return f"For {action}, I can help guide you or perform related tasks. Try being more specific about what you'd like to accomplish!"
        return "I'd be happy to help! Could you clarify what you'd like to know how to do?"

    def _what_is_handler(self, text: str) -> str:
        subject_match = re.search(r'what is (.+)', text)
        if subject_match:
            subject = subject_match.group(1)
            return f"Regarding {subject}, I can help with calculations, look up information, or provide explanations. Try a web search for detailed information!"
        return "I can help answer questions! What would you like to know more about?"

    def _open_notepad(self, text: str) -> str:
        try:
            os.system("notepad.exe")
            return "📝 Opening Notepad..."
        except:
            return " Could not open Notepad"

    def _open_browser(self, text: str) -> str:
        try:
            webbrowser.open("https://www.google.com")
            return " Opening web browser..."
        except:
            return " Could not open browser"

    def _open_calculator(self, text: str) -> str:
        try:
            os.system("calc.exe")
            return " Opening Calculator..."
        except:
            return " Could not open Calculator"

    def load_plugins(self, plugins_dir: Optional[str] = None) -> None:
        """Load plugin modules from plugins directory"""
        base = plugins_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "plugins")
        if not os.path.isdir(base):
            logger.debug("Plugins folder does not exist: %s", base)
            return
        for fname in os.listdir(base):
            if not fname.endswith(".py") or fname.startswith("_"):
                continue
            path = os.path.join(base, fname)
            try:
                spec = importlib.util.spec_from_file_location(f"delta_plugin_{fname[:-3]}", path)
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    register = getattr(mod, "register", None)
                    if callable(register):
                        register(self)
                        logger.info("Loaded plugin: %s", fname)
                    else:
                        logger.debug("No register(brain) in plugin: %s", fname)
            except Exception:
                logger.exception("Failed loading plugin %s", path)