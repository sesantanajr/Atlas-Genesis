"""Binary hyperdimensional computing (HDC / VSA) - an auxiliary representation.

Status: **experimental (v5.0 Phase 0)**. Nothing in the solve path uses this
module. It exists to test the hyperdimensional premises of the v4.0 / v5.0
programme with measurements (see ``research/v5-phase0/hypotheses.md``, H13 and
H14), as a baseline in the concept-formation experiment and as a candidate for
typo-tolerant lookup.

Model: binary spatter codes (Kanerva 1994; Kanerva 2009). A hypervector is a
dense random binary vector of ``dim`` bits, stored as one Python ``int``:

* **bind**      XOR - self-inverse, the result is dissimilar to both inputs;
* **bundle**    bitwise majority (ties broken by a fixed random vector) - the
                result is similar to each input;
* **permute**   cyclic rotation - encodes order.

Item vectors are derived from a seed with SHAKE-256, so they are reproducible
across runs and machines without any global random state.

Similarity is reported two ways, because the literature and the programme
documents mix them:

* :meth:`HDSpace.similarity` = 1 - d/D (normalised Hamming similarity):
  unrelated vectors score about **0.5**;
* :meth:`HDSpace.cosine` = 1 - 2d/D (cosine of the equivalent bipolar
  vectors): unrelated vectors score about **0**.

Neither is a measure of meaning: strings that share letters are similar
whatever they mean, and synonyms that share no letters are not.
"""
from __future__ import annotations

import hashlib
from typing import Callable, Dict, Hashable, Iterable, List, Optional, Sequence

DEFAULT_DIM = 10_000

if hasattr(int, "bit_count"):  # Python 3.10+
    def popcount(x: int) -> int:
        return x.bit_count()
else:  # pragma: no cover - Python 3.9
    def popcount(x: int) -> int:
        return bin(x).count("1")

BOS = "\u0002"  # start-of-sequence marker (a control character never typed)
EOS = "\u0003"  # end-of-sequence marker


class HDSpace:
    """A space of ``dim``-bit binary hypervectors with a fixed seed."""

    def __init__(self, dim: int = DEFAULT_DIM, seed: str = "atlas-hdc"):
        if dim < 64 or dim % 8:
            raise ValueError("dim must be a multiple of 8 and at least 64")
        self.dim = dim
        self.mask = (1 << dim) - 1
        self.seed = seed
        self._items: Dict[Hashable, int] = {}
        self._tie = self.random_vector(("tie-breaker",))

    # ------------------------------------------------------------- vectors
    def random_vector(self, key: Hashable) -> int:
        """A pseudo-random hypervector determined by (seed, key)."""
        data = repr((self.seed, key)).encode("utf-8")
        return int.from_bytes(hashlib.shake_256(data).digest(self.dim // 8), "little")

    def item(self, symbol: Hashable) -> int:
        """The (cached) atomic hypervector of a symbol."""
        v = self._items.get(symbol)
        if v is None:
            v = self.random_vector(("item", symbol))
            self._items[symbol] = v
        return v

    # ---------------------------------------------------------- operations
    def permute(self, v: int, k: int = 1) -> int:
        k %= self.dim
        if not k:
            return v
        return ((v << k) | (v >> (self.dim - k))) & self.mask

    @staticmethod
    def bind(*vectors: int) -> int:
        out = 0
        for v in vectors:
            out ^= v
        return out

    def bundle(self, vectors: Iterable[int]) -> int:
        """Bitwise majority of the vectors (a multiset: repeats count).

        Implemented with bit-sliced counters - one ``int`` per bit of the
        per-position count - so the cost is O(k log k) big-integer operations
        instead of O(k * dim) Python steps.
        """
        vs = list(vectors)
        if not vs:
            raise ValueError("cannot bundle an empty set of vectors")
        if len(vs) == 1:
            return vs[0]
        planes: List[int] = []
        for v in vs:
            carry = v
            for i in range(len(planes)):
                p = planes[i]
                planes[i] = p ^ carry
                carry = p & carry
                if not carry:
                    break
            if carry:
                planes.append(carry)
        k = len(vs)
        threshold = k // 2
        gt, eq = 0, self.mask
        for b in range(max(len(planes), threshold.bit_length()) - 1, -1, -1):
            pb = planes[b] if b < len(planes) else 0
            if (threshold >> b) & 1:
                eq &= pb
            else:
                gt |= eq & pb
                eq &= ~pb & self.mask
        # count > k/2 wins; an exact tie (only possible for even k) uses the
        # fixed tie-breaking vector, so the result stays deterministic.
        return gt | (eq & self._tie) if k % 2 == 0 else gt

    # ---------------------------------------------------------- similarity
    def hamming(self, a: int, b: int) -> int:
        return popcount(a ^ b)

    def similarity(self, a: int, b: int) -> float:
        """Normalised Hamming similarity, 1 - d/D (random pairs: about 0.5)."""
        return 1.0 - self.hamming(a, b) / self.dim

    def cosine(self, a: int, b: int) -> float:
        """Cosine of the bipolar equivalents, 1 - 2d/D (random pairs: about 0)."""
        return 1.0 - 2.0 * self.hamming(a, b) / self.dim

    # ------------------------------------------------------------ encoders
    def ngram(self, symbols: Sequence[Hashable]) -> int:
        """Order-sensitive binding of a short sequence: rho^(n-1)(s0) ^ ... ^ s(n-1)."""
        n = len(symbols)
        out = 0
        for i, s in enumerate(symbols):
            out ^= self.permute(self.item(s), n - 1 - i)
        return out

    def encode_sequence(self, symbols: Sequence[Hashable], n: int = 3,
                        boundaries: bool = True) -> int:
        """Bundle of the n-grams of a sequence (with start/end markers)."""
        if n < 1:
            raise ValueError("n must be at least 1")
        seq: List[Hashable] = list(symbols)
        if boundaries:
            seq = [BOS] + seq + [EOS]
        if not seq:
            raise ValueError("cannot encode an empty sequence without boundaries")
        if len(seq) <= n:
            return self.ngram(seq)
        return self.bundle(self.ngram(seq[i:i + n]) for i in range(len(seq) - n + 1))

    def encode_text(self, text: str, n: int = 3, unit: str = "char") -> int:
        """Encode text as n-grams of characters (``unit="char"``) or of UTF-8
        bytes (``unit="byte"``, the "no tokeniser" reading of the programme)."""
        if unit == "char":
            return self.encode_sequence(list(text), n)
        if unit == "byte":
            return self.encode_sequence(list(text.encode("utf-8")), n)
        raise ValueError("unit must be 'char' or 'byte'")


class NearestNeighbour:
    """Exhaustive nearest-neighbour lookup over encoded items.

    ``lookup`` returns the stored key most similar to the query, with its
    similarity; callers decide what similarity is enough (and should ask the
    user rather than silently accept a fuzzy match).
    """

    def __init__(self, space: HDSpace, encode: Optional[Callable[[str], int]] = None):
        self.space = space
        self.encode = encode or (lambda s: space.encode_text(s))
        self.keys: List[str] = []
        self.vectors: List[int] = []

    def add(self, key: str) -> None:
        self.keys.append(key)
        self.vectors.append(self.encode(key))

    def lookup(self, query: str, k: int = 1) -> List[tuple]:
        q = self.encode(query)
        dists = sorted((popcount(q ^ v), i) for i, v in enumerate(self.vectors))
        return [(self.keys[i], 1.0 - d / self.space.dim) for d, i in dists[:k]]


class PrototypeClassifier:
    """Classic HDC classifier: one bundled prototype per class.

    ``encode`` maps an example to a hypervector (for example the byte n-grams
    of its printed form). Prediction is the class whose prototype is nearest;
    ties go to the class seen first.
    """

    def __init__(self, space: HDSpace, encode: Callable[[object], int]):
        self.space = space
        self.encode = encode
        self.prototypes: Dict[Hashable, int] = {}

    def fit(self, xs: Sequence[object], ys: Sequence[Hashable]) -> "PrototypeClassifier":
        groups: Dict[Hashable, List[int]] = {}
        for x, y in zip(xs, ys):
            groups.setdefault(y, []).append(self.encode(x))
        self.prototypes = {y: self.space.bundle(vs) for y, vs in groups.items()}
        return self

    def predict(self, x: object) -> Hashable:
        if not self.prototypes:
            raise ValueError("classifier has not been fitted")
        v = self.encode(x)
        return min(self.prototypes.items(),
                   key=lambda item: popcount(v ^ item[1]))[0]
