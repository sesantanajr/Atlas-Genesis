"""Dialogue: talk to Atlas Genesis and give it commands, in Portuguese or English.

Deterministic and symbolic like the rest of the core - no language model, no
tokens, no network. See :class:`~atlas_genesis.dialogue.agent.Conversation`
and ``docs/conversation.md``.
"""
from .agent import Conversation, detect_lang

__all__ = ["Conversation", "detect_lang"]
