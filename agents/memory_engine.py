# agents/memory_engine.py
"""
Local Vector Memory Engine for Delta AI Assistant.

Uses SQLite for persistence + sentence-transformers (all-MiniLM-L6-v2, 23MB)
for semantic embeddings. Stores all interactions and retrieves the top-k most
semantically similar past exchanges as context for natural conversation.

Fully local, zero cloud, zero GPU. Uses ~50MB RAM.
Falls back to keyword-based retrieval gracefully if sentence-transformers not installed.
"""
import os
import sqlite3
import json
import time
import logging
from typing import List, Tuple, Optional, Dict

logger = logging.getLogger("memory_engine")

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "delta_memory.db")


def _cosine_sim(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    mag = (sum(x * x for x in a) ** 0.5) * (sum(x * x for x in b) ** 0.5)
    return dot / mag if mag > 0 else 0.0


class MemoryEngine:
    """
    Persistent local vector memory using SQLite + optional MiniLM embeddings.
    Provides semantic retrieval of past user interactions for conversational context.
    """

    def __init__(self):
        self._encoder = None
        self._init_db()
        self._load_encoder()

    def _init_db(self):
        """Create SQLite database and interactions table if not exists."""
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True) if os.path.dirname(DB_PATH) else None
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                user_text TEXT NOT NULL,
                delta_response TEXT NOT NULL,
                embedding TEXT,
                tags TEXT
            )
        """)
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON interactions(timestamp)")
        self.conn.commit()
        logger.info("Memory database initialized at: %s", DB_PATH)

    def _load_encoder(self):
        """Load sentence-transformers encoder. Gracefully degrade if not available."""
        try:
            from sentence_transformers import SentenceTransformer
            self._encoder = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("Semantic encoder loaded: all-MiniLM-L6-v2")
        except ImportError:
            logger.warning("sentence-transformers not installed — using keyword memory fallback.")
            self._encoder = None
        except Exception as e:
            logger.warning("Could not load encoder: %s — using keyword fallback.", e)
            self._encoder = None

    def _encode(self, text: str) -> Optional[List[float]]:
        """Encode text to vector embedding. Returns None if encoder unavailable."""
        if self._encoder is None:
            return None
        try:
            vec = self._encoder.encode(text, normalize_embeddings=True)
            return vec.tolist()
        except Exception:
            return None

    def store(self, user_text: str, delta_response: str, tags: Optional[List[str]] = None):
        """Store a user↔Delta interaction with optional semantic embedding."""
        embedding = self._encode(user_text)
        embedding_json = json.dumps(embedding) if embedding else None
        tags_json = json.dumps(tags) if tags else None

        self.conn.execute(
            "INSERT INTO interactions (timestamp, user_text, delta_response, embedding, tags) VALUES (?, ?, ?, ?, ?)",
            (time.time(), user_text, delta_response, embedding_json, tags_json)
        )
        self.conn.commit()

    def retrieve_similar(self, query: str, top_k: int = 3, max_age_days: int = 30) -> List[Dict]:
        """
        Retrieve top-k semantically similar past interactions.
        Falls back to recency-based retrieval if no encoder available.
        """
        cutoff = time.time() - (max_age_days * 86400)
        rows = self.conn.execute(
            "SELECT id, timestamp, user_text, delta_response, embedding FROM interactions WHERE timestamp > ? ORDER BY timestamp DESC LIMIT 200",
            (cutoff,)
        ).fetchall()

        if not rows:
            return []

        query_vec = self._encode(query)

        if query_vec is not None:
            # Semantic similarity retrieval
            scored = []
            for row_id, ts, user_text, delta_response, emb_json in rows:
                if emb_json:
                    try:
                        emb = json.loads(emb_json)
                        score = _cosine_sim(query_vec, emb)
                        scored.append((score, ts, user_text, delta_response))
                    except Exception:
                        pass
            scored.sort(key=lambda x: -x[0])
            return [
                {"score": s, "user_text": u, "delta_response": d, "timestamp": ts}
                for s, ts, u, d in scored[:top_k]
                if s > 0.35  # only return meaningfully similar memories
            ]
        else:
            # Keyword fallback: most recent interactions
            return [
                {"score": 1.0, "user_text": r[2], "delta_response": r[3], "timestamp": r[1]}
                for r in rows[:top_k]
            ]

    def build_context_prompt(self, query: str, top_k: int = 2) -> str:
        """
        Build a short natural-language context string from similar past memories.
        This is injected into Delta's response generation to enable natural references.
        """
        memories = self.retrieve_similar(query, top_k=top_k)
        if not memories:
            return ""

        ctx_parts = []
        for m in memories:
            when = _format_relative_time(m["timestamp"])
            ctx_parts.append(f"[{when}] You asked: \"{m['user_text']}\" → I responded: \"{m['delta_response'][:120]}\"")

        return "Recent context from memory:\n" + "\n".join(ctx_parts)

    def get_recent(self, n: int = 5) -> List[Dict]:
        """Return n most recent interactions."""
        rows = self.conn.execute(
            "SELECT timestamp, user_text, delta_response FROM interactions ORDER BY timestamp DESC LIMIT ?",
            (n,)
        ).fetchall()
        return [{"timestamp": r[0], "user_text": r[1], "delta_response": r[2]} for r in rows]

    def clear_old(self, older_than_days: int = 90):
        """Remove interactions older than specified days."""
        cutoff = time.time() - (older_than_days * 86400)
        c = self.conn.execute("DELETE FROM interactions WHERE timestamp < ?", (cutoff,))
        self.conn.commit()
        return c.rowcount


def _format_relative_time(ts: float) -> str:
    """Format a timestamp as human-readable relative time."""
    delta = time.time() - ts
    if delta < 60:
        return "just now"
    elif delta < 3600:
        return f"{int(delta/60)} min ago"
    elif delta < 86400:
        return f"{int(delta/3600)} hr ago"
    elif delta < 604800:
        return f"{int(delta/86400)} day(s) ago"
    else:
        return f"{int(delta/604800)} week(s) ago"


# Singleton instance shared across modules
memory_engine = MemoryEngine()
