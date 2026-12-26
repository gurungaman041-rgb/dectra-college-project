"""
DECTRA AI — Grounded Knowledge Base Retrieval Service
Loads structured documentation from backend/knowledge/dectra_kb.json and retrieves
the most relevant entries for the user's query and current page endpoint.
"""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional


class KnowledgeBaseService:
    KB_FILE = Path(__file__).resolve().parent.parent / "knowledge" / "dectra_kb.json"
    _cache: Optional[List[Dict]] = None
    _mtime: float = 0.0

    @classmethod
    def load_entries(cls) -> List[Dict]:
        if not cls.KB_FILE.exists():
            return []
        mtime = cls.KB_FILE.stat().st_mtime
        if cls._cache is None or mtime != cls._mtime:
            cls._cache = json.loads(cls.KB_FILE.read_text(encoding='utf-8'))
            cls._mtime = mtime
        return cls._cache

    @staticmethod
    def _tokenize(text: str) -> set:
        return set(re.findall(r'[a-z0-9]{2,}', (text or '').lower()))

    @classmethod
    def retrieve(cls, query: str, page_endpoint: Optional[str] = None, top_k: int = 4) -> List[Dict]:
        entries = cls.load_entries()
        if not entries:
            return []
        q_tokens = cls._tokenize(query)
        q_low = (query or '').lower()

        scored = []
        for entry in entries:
            score = 0.0
            title_tokens = cls._tokenize(entry.get('title', ''))
            body_tokens = cls._tokenize(entry.get('content', ''))
            tags = [t.lower() for t in entry.get('tags', [])]

            # Boost when current page matches entry endpoint
            if page_endpoint and page_endpoint in entry.get('endpoints', []):
                score += 6.0

            # Tag phrase and token overlap
            for tag in tags:
                if tag in q_low:
                    score += 4.0
                else:
                    tag_toks = cls._tokenize(tag)
                    if tag_toks and (tag_toks & q_tokens):
                        score += 1.5 * len(tag_toks & q_tokens)

            score += 2.0 * len(title_tokens & q_tokens)
            score += 0.5 * len(body_tokens & q_tokens)

            if score > 0:
                scored.append((score, entry))

        scored.sort(key=lambda item: item[0], reverse=True)
        selected = [e for _, e in scored[:top_k]]

        # Always include Dashboard overview as lightweight fallback if nothing matched
        if not selected:
            for e in entries:
                if e.get('id') in ('kb_dashboard', 'kb_glossary_troubleshooting'):
                    selected.append(e)
        return selected

    @classmethod
    def format_for_prompt(cls, entries: List[Dict]) -> str:
        if not entries:
            return "No matching documentation entries found."
        parts = []
        for e in entries:
            parts.append(f"[{e['title']}]\n{e['content']}")
        return "\n\n".join(parts)
