"""Compare the two in-memory engines on identical synthetic data. No user files."""
from __future__ import annotations

import statistics
import time

from atlas_genesis.reasoning.studio import portable
from atlas_research.policy import load_policy


def samples():
    for line_count in (12, 48, 96):
        lines = [f"alternativa {i} custou {7*i} reais durante {1+i%7} dias de observação. "
                 f"o tempo de resposta foi de {30+i*23} milissegundos na região {i%4}."
                 for i in range(line_count)]
        yield f"rank_{line_count}", 1, "\n".join(["tempo de resposta", *lines])
    yield "matrix_20x12", 3, "\n".join(",".join(str((i*j+17) % 99+1) for i in range(12)) for j in range(21))
    yield "remix", 2, "À noite a lua ilumina a praça.\nDe dia o sol ilumina a cidade."


def measure(engine, op, payload):
    runs = []
    for _ in range(31):
        start = time.perf_counter_ns()
        engine(op, payload, 17)
        runs.append(time.perf_counter_ns() - start)
    return statistics.median(runs)/1000


if __name__ == "__main__":
    native = load_policy().studio
    for name, op, payload in samples():
        if native(op, payload, 17) != portable(op, payload, 17):
            raise AssertionError(name)
        a, b = measure(portable, op, payload), measure(native, op, payload)
        print(f"{name:<15} Python {a:10.2f} µs  Rust {b:10.2f} µs  Python/Rust {a/b:5.2f}")
