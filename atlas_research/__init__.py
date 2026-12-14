"""Research for Atlas Genesis: searching and reading the public web.

This is host code, kept out of the cognitive core on purpose: the core
(``atlas_genesis``) still has no network code. Here live the careful HTTP
client (:mod:`.net`), the search engines (:mod:`.engines`), the page reader
(:mod:`.extract`) and the research runner and host (:mod:`.research`).
"""

from .research import Researcher, ResearchHost

__all__ = ["Researcher", "ResearchHost"]
