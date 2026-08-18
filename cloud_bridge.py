# cloud_bridge.py
"""
Portfolio Cloud Sync Bridge for Delta AI Assistant.
Enables Delta Assistant to sync with your Render-hosted portfolio website concierge agent.
Supports live API connections & local mock mode for testing before deployment.
"""
import os
import json
import logging
import requests
import time
from typing import Dict, List, Any, Optional

logger = logging.getLogger("cloud_bridge")

CONFIG_FILE = "cloud_bridge_config.json"

class PortfolioCloudBridge:
    def __init__(self, config_path: str = CONFIG_FILE):
        self.config_path = config_path
        self.cloud_url: str = ""
        self.api_key: str = ""
        self.mock_mode: bool = True
        self.last_sync_time: float = 0
        
        self.load_config()
        
        # Local mock visitor store for pre-deployment testing
        self._mock_visitors = [
            {"name": "Sarah Miller", "company": "Tech Ventures", "time": "10 mins ago", "message": "Impressed by your voice assistant project! Interested in scheduling a call."},
            {"name": "David Chen", "company": "Recruiter @ Innovate Labs", "time": "1 hour ago", "message": "Reviewed your portfolio. Would love to connect regarding a Senior AI role."},
            {"name": "Anonymous Visitor", "company": "Direct Visit", "time": "2 hours ago", "message": "Explored your projects page for 5 minutes."}
        ]

    def load_config(self):
        """Load API configuration from config file."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    cfg = json.load(f)
                    self.cloud_url = cfg.get("cloud_url", "")
                    self.api_key = cfg.get("api_key", "")
                    self.mock_mode = cfg.get("mock_mode", True)
            except Exception as e:
                logger.error(f"Error loading cloud bridge config: {e}")

    def save_config(self, cloud_url: str, api_key: str = "", mock_mode: bool = True):
        """Save API settings to configuration file."""
        self.cloud_url = cloud_url
        self.api_key = api_key
        self.mock_mode = mock_mode
        try:
            with open(self.config_path, "w") as f:
                json.dump({
                    "cloud_url": self.cloud_url,
                    "api_key": self.api_key,
                    "mock_mode": self.mock_mode,
                    "updated_at": time.ctime()
                }, f, indent=2)
            logger.info("Cloud bridge configuration saved.")
        except Exception as e:
            logger.error(f"Error saving cloud bridge config: {e}")

    def get_visitor_insights(self) -> Dict[str, Any]:
        """Fetch summary of portfolio website visitors and messages."""
        if self.mock_mode or not self.cloud_url:
            return {
                "status": "mock",
                "total_visitors_today": len(self._mock_visitors) + 12,
                "recent_messages": self._mock_visitors,
                "sync_time": "Just now (Mock Mode)"
            }
        
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
            response = requests.get(f"{self.cloud_url.rstrip('/')}/api/visitors/summary", headers=headers, timeout=5)
            if response.status_code == 200:
                data = response.json()
                data["status"] = "online"
                return data
            else:
                logger.warning(f"Cloud API returned status {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to connect to cloud portfolio endpoint: {e}")

        # Fallback to mock mode if connection fails
        return {
            "status": "error_fallback",
            "total_visitors_today": len(self._mock_visitors),
            "recent_messages": self._mock_visitors,
            "sync_time": "Offline (Local Fallback)"
        }

    def format_voice_summary(self) -> str:
        """Format visitor insights into a natural voice spoken summary for Delta."""
        insights = self.get_visitor_insights()
        total = insights.get("total_visitors_today", 0)
        messages = insights.get("recent_messages", [])
        
        if not messages:
            return f"Your portfolio website has received {total} visitors today, but no direct messages were left."

        summary = f"Your portfolio website has received {total} visitors today! You have {len(messages)} key inquiries. "
        top_msg = messages[0]
        summary += f"The latest is from {top_msg.get('name', 'a visitor')} from {top_msg.get('company', 'Direct visit')}, who said: '{top_msg.get('message', '')}'"
        return summary
