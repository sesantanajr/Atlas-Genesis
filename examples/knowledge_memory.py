"""Semantic memory with provenance, contradictions and time.

    python examples/knowledge_memory.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from atlas_genesis.memory.store import Memory  # noqa: E402

m = Memory(":memory:")
m.ucs.declare_predicate("capital", functional=True)        # one value at a time

m.assert_fact("brazil", "capital", "salvador", status="verified", confidence=0.9,
              source="history book", valid_from=1549)
m.assert_fact("brazil", "capital", "rio", status="verified", confidence=0.9,
              source="history book", valid_from=1763)       # succession, not contradiction
m.assert_fact("brazil", "capital", "brasilia", status="verified", confidence=0.95,
              source="atlas", valid_from=1960)
print("capital in 1800:", m.query("brazil", "capital", at=1800)[0]["object"])
print("capital in 2000:", m.query("brazil", "capital", at=2000)[0]["object"])

m.ucs.declare_predicate("population_rank", functional=True)
m.assert_fact("sao_paulo", "population_rank", "1", status="reported", confidence=0.8,
              source="website A")
out = m.assert_fact("sao_paulo", "population_rank", "2", status="hypothesis",
                    confidence=0.4, source="forum post")
print("contradiction detected:", out["contradiction"])
print("contested facts kept side by side:",
      [(f["object"], f["status"], f["source"]) for f in m.contradictions()])
winner = m.resolve("sao_paulo", "population_rank")
print("resolved by weight of evidence ->", winner["object"], "from", winner["source"])
print("audit log intact:", m.ucs.verify_audit())
m.close()
