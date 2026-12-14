"""Knowledge that Atlas Genesis gathers by research and refines with feedback.

No network code: documents arrive parsed from a host (``atlas_research``).
See :mod:`.base` (storage, ranking, learning from errors) and :mod:`.lesson`
(question analysis and lesson composition).
"""

from .base import KnowledgeBase, build_passages, domain_of, is_official, USER_DOMAIN
from .lesson import analyze, compose, lesson_text, detect_intent

__all__ = ["KnowledgeBase", "build_passages", "domain_of", "is_official", "USER_DOMAIN",
           "analyze", "compose", "lesson_text", "detect_intent"]
