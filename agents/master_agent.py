# agents/master_agent.py
"""
Master Orchestrator Agent for Delta AI Assistant.

Architecture:
  1. NLU Engine classifies intent + extracts slots from raw voice input.
  2. Based on NLU intent, the matching sub-agent is invoked with structured slots.
  3. Memory Engine provides conversational context from past interactions.
  4. Sub-agents: MessagingAgent, SystemAgent, BrowserAgent, FileAgent.

This enables complex natural-language commands like:
  - "close all apps except Chrome and Spotify"
  - "send a message to John on WhatsApp saying I'll be late"
  - "delete temp files older than a week"
  - "find the 10 largest files in Downloads"
"""
import logging
from typing import Optional

from agents.nlu_engine import NLUEngine
from agents.messaging_agent import MessagingAgent
from agents.system_agent import SystemAgent
from agents.browser_agent import BrowserAgent
from agents.file_agent import FileAgent
from agents.vision_agent import VisionAgent

logger = logging.getLogger("master_agent")

# ── Intent → Sub-agent routing map ──────────────────────────────────────────
SYSTEM_INTENTS = {
    "CLOSE_APP", "CLOSE_ALL_EXCEPT", "OPEN_APP", "CALIBRATE_VOICE",
    "LOCK_SCREEN", "SIGN_OUT", "SHUTDOWN_PC", "RESTART_PC", "CLOSE_DELTA",
    "VOLUME_UP", "VOLUME_DOWN", "MUTE", "SHOW_DESKTOP",
}

BROWSER_INTENTS = {
    "OPEN_EMAIL", "OPEN_BROWSER", "OPEN_YOUTUBE", "SEARCH_WEB",
}

MESSAGING_INTENTS = {
    "SEND_MESSAGE",
}

FILE_INTENTS = {
    "CLEANUP_TEMP", "FIND_DUPLICATES", "LARGE_FILES",
    "CLEAR_RECYCLE_BIN", "FIND_OLD_FILES",
}

VISION_INTENTS = {
    "ANALYZE_SCREEN", "VISUAL_CLICK", "DEBUG_SCREEN",
}


class MasterAgent:
    def __init__(self):
        logger.info("Master Orchestrator Agent initializing sub-agents...")
        self.nlu = NLUEngine()
        self.messaging_agent = MessagingAgent()
        self.system_agent = SystemAgent()
        self.browser_agent = BrowserAgent()
        self.file_agent = FileAgent()
        self.vision_agent = VisionAgent()
        logger.info("All sub-agents ready.")

    def route_and_execute(self, text: str) -> Optional[str]:
        """
        Full NLU pipeline:
          1. Always check if a sub-agent has a pending multi-turn state (e.g. confirmation).
          2. Run NLU classification to get intent + slots.
          3. Route to appropriate sub-agent.
          4. Fall through to plugin system if no confident match.
        """
        if not text:
            return None

        lower = text.lower().strip()
        logger.info("Master Agent evaluating: '%s'", lower)

        # ── Priority 0: Check active multi-turn states first ─────────────────
        if self.messaging_agent.has_pending_state():
            res = self.messaging_agent.process(lower)
            if res:
                logger.info("Delegated to MessagingAgent (multi-turn state)")
                return res

        if self.file_agent._pending_action:
            res = self.file_agent.process(lower)
            if res:
                logger.info("Delegated to FileAgent (confirmation state)")
                return res

        # ── Priority 0.5: FR-3.1 Multi-step Goal Decomposition ───────────────
        if any(kw in lower for kw in [" and then ", " then ", " and also "]):
            multi_res = self._decompose_and_execute_multi_step(lower)
            if multi_res:
                return multi_res

        # ── Priority 1: NLU intent classification ────────────────────────────
        intent = self.nlu.classify(lower)

        if intent:
            logger.info("NLU classified: %s (%.2f) slots=%s", intent.name, intent.confidence, intent.slots)

            # ── Messaging ────────────────────────────────────────────────────
            if intent.name in MESSAGING_INTENTS:
                # Pass structured slots directly to MessagingAgent
                if intent.has_slot("contact") and intent.has_slot("message"):
                    res = self.messaging_agent.send_direct(
                        contact=intent.slots["contact"],
                        message=intent.slots["message"],
                        platform=intent.slots.get("platform")
                    )
                else:
                    # Fall into interactive multi-turn
                    res = self.messaging_agent.process(lower)
                if res:
                    logger.info("Delegated to MessagingAgent via NLU")
                    return res

            # ── System Control ───────────────────────────────────────────────
            elif intent.name in SYSTEM_INTENTS:
                # For CLOSE_ALL_EXCEPT, pass the exceptions list
                if intent.name == "CLOSE_ALL_EXCEPT":
                    exceptions = intent.slots.get("exceptions", [])
                    res = self.system_agent._close_all_except(exceptions)
                else:
                    res = self.system_agent.process(lower)
                if res:
                    logger.info("Delegated to SystemAgent via NLU: %s", intent.name)
                    return res

            # ── Browser / Web ────────────────────────────────────────────────
            elif intent.name in BROWSER_INTENTS:
                if intent.name == "OPEN_EMAIL":
                    idx = intent.slots.get("account_index", 0)
                    url = f"https://mail.google.com/mail/u/{idx}/#inbox"
                    label = "second Gmail account" if idx == 1 else "Gmail inbox"
                    self.browser_agent._launch(url)
                    return f"Opening your {label} directly in Chrome."
                elif intent.name == "SEARCH_WEB" and intent.has_slot("query"):
                    q = intent.slots["query"].replace(" ", "+")
                    self.browser_agent._launch(f"https://www.google.com/search?q={q}")
                    return f"Searching Google for \"{intent.slots['query']}\"."
                else:
                    res = self.browser_agent.process(lower)
                    if res:
                        logger.info("Delegated to BrowserAgent via NLU: %s", intent.name)
                        return res

            # ── File Cleanup ─────────────────────────────────────────────────
            elif intent.name in FILE_INTENTS:
                res = self.file_agent.process(lower)
                if res:
                    logger.info("Delegated to FileAgent via NLU: %s", intent.name)
                    return res

            # ── Multimodal Screen Vision & Visual Grounding ─────────────────
            elif intent.name in VISION_INTENTS:
                res = self.vision_agent.process(lower)
                if res:
                    logger.info("Delegated to VisionAgent via NLU: %s", intent.name)
                    return res

        # ── Priority 2: Direct keyword fallback for each sub-agent ──────────
        # (catches things NLU missed but sub-agents can handle)
        for agent_name, agent in [
            ("VisionAgent", self.vision_agent),
            ("SystemAgent", self.system_agent),
            ("BrowserAgent", self.browser_agent),
            ("FileAgent", self.file_agent),
            ("MessagingAgent", self.messaging_agent),
        ]:
            try:
                res = agent.process(lower)
                if res:
                    logger.info("Delegated to %s (keyword fallback)", agent_name)
                    return res
            except Exception as e:
                logger.exception("Error in %s: %s", agent_name, e)

        return None  # Fall through to assistant_brain plugin system

    def _decompose_and_execute_multi_step(self, text: str) -> Optional[str]:
        """FR-3.1 Goal Decomposition: Multi-step plan execution across sub-agents."""
        import re
        parts = [p.strip() for p in re.split(r"\b(?:and then|then|and also)\b", text) if p.strip()]
        if len(parts) > 1:
            logger.info("FR-3.1 Goal Decomposition steps: %s", parts)
            results = []
            for step in parts:
                res = self._route_single_task(step)
                if res:
                    results.append(res)
            if results:
                return ". ".join(results)
        return None

    def _route_single_task(self, text: str) -> Optional[str]:
        """Route a single step within a multi-step plan."""
        lower = text.lower().strip()
        intent = self.nlu.classify(lower)
        if intent:
            if intent.name in SYSTEM_INTENTS:
                return self.system_agent.process(lower)
            elif intent.name in BROWSER_INTENTS:
                return self.browser_agent.process(lower)
            elif intent.name in MESSAGING_INTENTS:
                return self.messaging_agent.process(lower)
            elif intent.name in FILE_INTENTS:
                return self.file_agent.process(lower)
            elif intent.name in VISION_INTENTS:
                return self.vision_agent.process(lower)

        for agent in [self.vision_agent, self.system_agent, self.browser_agent, self.file_agent, self.messaging_agent]:
            res = agent.process(lower)
            if res:
                return res
        return None
