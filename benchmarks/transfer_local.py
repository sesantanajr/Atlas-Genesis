"""Small synthetic transfer probes. Labels belong to the scorer, never the engine."""
from __future__ import annotations

import json
import random
import time

from atlas_genesis.core.atlas import AtlasGenesis, AtlasConfig
from atlas_genesis.dialogue.text import fold
from atlas_genesis.representation.hdc import HDSpace
from atlas_genesis.world_model.model import WorldModel

SEED = 1853
LIMIT = 2.0
# Training records expose elapsed minutes and a contract threshold.
SYNC = (((42, 60), False), ((95, 90), True), ((35, 30), True), ((10, 15), False),
        ((45, 45), False), ((30, 90), False), ((132, 120), True), ((60, 60), False),
        ((112, 90), True), ((44, 45), False), ((46, 45), True), ((50, 70), False))


def cases():
    rng = random.Random(SEED)
    for domain, base in (("backup", 240), ("report", 720)):
        for i in range(60):
            contract = base + rng.randrange(180)
            delta = rng.choice([-1, 0, 1]) if i % 3 == 0 else rng.randint(-100, 100)
            yield domain, (contract + delta, contract), delta > 0


def score(method):
    start = time.perf_counter()
    meta = {}
    with AtlasGenesis(config=AtlasConfig(profile="test")) as atlas:
        if method == "fixed":
            predict = lambda x: x[0] > x[1]
        elif method == "nearest":
            predict = lambda x: min(SYNC, key=lambda pair: sum(abs(a-b) for a, b in zip(pair[0], x)))[1]
        else:
            model = WorldModel(atlas, "sync")
            for state, label in SYNC:
                model.observe(state, "late", label)
            result = model.induce("late")
            meta = {"program": result.program_text, "candidates": result.candidates,
                    "learning_cpu_s": result.cpu_s, "competing": result.behaviours}
            predict = lambda x: model.predict(x, "late") if result.solved else None
        correct = {"backup": 0, "report": 0}
        abstain = 0
        for domain, state, expected in cases():
            got = predict(state) if time.perf_counter() - start < LIMIT else None
            correct[domain] += got == expected
            abstain += got is None
        return dict(meta, correct=correct, abstained=abstain, total_wall_s=time.perf_counter()-start)


def retrieval():
    corpus = ["servidor de produção", "atualização de relatório", "falha de backup",
              "problema de rede", "cópia de relatório", "servidor de teste"]
    probes = [("falha no backup", 2), ("pane na rede", 3), ("servidr de producao", 0),
              ("atualizacao de relatorio", 1), ("host de homologação", 5), ("copia relatorio", 4),
              ("erro na cópia de segurança", 2), ("falha de conectividade", 3)]
    results = {}
    for mode in ("hdc", "trigrams", "lexicon"):
        start = time.perf_counter()
        space = HDSpace(dim=2048, seed=str(SEED))
        def encode(text):
            s = fold(text)
            if mode == "hdc":
                return space.encode_text(s)
            if mode == "trigrams":
                return {s[i:i+3] for i in range(len(s)-2)}
            for a, b in (("copia de seguranca", "backup"), ("conectividade", "rede"),
                         ("host", "servidor"), ("homologacao", "teste"), ("erro", "falha")):
                s = s.replace(a, b)
            return set(s.split()) - {"de", "na", "no"}
        def distance(a, b):
            return space.hamming(a, b) if mode == "hdc" else 1 - len(a & b)/max(1, len(a | b))
        index = list(map(encode, corpus))
        correct = 0
        for query, expected in probes:
            q = encode(query)
            correct += min(range(len(index)), key=lambda i: distance(q, index[i])) == expected
        results[mode] = dict(correct=correct, total=len(probes), wall_s=time.perf_counter()-start)
    return results


if __name__ == "__main__":
    print(json.dumps(dict(seed=SEED, budget_wall_s=LIMIT, train=len(SYNC), per_domain=60,
                          methods={m: score(m) for m in ("fixed", "nearest", "procedure")},
                          retrieval=retrieval()), indent=2))
