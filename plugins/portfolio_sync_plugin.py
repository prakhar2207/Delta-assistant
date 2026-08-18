# plugins/portfolio_sync_plugin.py
"""
Portfolio Sync Plugin for Delta AI Assistant.
Provides voice commands to query visitor insights, message logs,
and cloud agent connection status.
"""
from cloud_bridge import PortfolioCloudBridge

cloud_bridge = PortfolioCloudBridge()

def register(brain):
    """Register portfolio cloud sync voice handlers with DeltaBrain."""
    brain.register_keyword([
        "check portfolio visitors", "portfolio visitors", "who visited my website",
        "who visited my portfolio", "did anyone visit my portfolio",
        "portfolio messages", "check website messages"
    ], handle_portfolio_query)
    
    brain.register_keyword([
        "portfolio status", "cloud bridge status", "check portfolio sync"
    ], handle_status_query)


def handle_portfolio_query(text: str) -> str:
    """Return spoken natural voice summary of portfolio visitor activity."""
    return cloud_bridge.format_voice_summary()


def handle_status_query(text: str) -> str:
    """Check cloud connection status."""
    insights = cloud_bridge.get_visitor_insights()
    status = insights.get("status", "unknown")
    if status == "mock":
        return "Portfolio Cloud Bridge is running in local Mock Mode. Ready for connection when your Render website is deployed."
    elif status == "online":
        return "Portfolio Cloud Bridge is online and connected to your Render cloud concierge agent!"
    else:
        return "Portfolio Cloud Bridge is operating in local fallback mode."
