"""Tests for the experimental hyperdimensional representation (v5.0 Phase 0)."""
import random
import unittest

from atlas_genesis.representation.hdc import (HDSpace, NearestNeighbour,
                                              PrototypeClassifier, popcount)


def brute_majority(vectors, dim, tie):
    out = 0
    k = len(vectors)
    for i in range(dim):
        ones = sum((v >> i) & 1 for v in vectors)
        bit = 1 if 2 * ones > k else (((tie >> i) & 1) if 2 * ones == k else 0)
        out |= bit << i
    return out


class HDCTests(unittest.TestCase):
    def test_bundle_is_the_bitwise_majority(self):
        space = HDSpace(dim=64, seed="t")
        rng = random.Random(5)
        for k in range(1, 12):
            for _ in range(20):
                vs = [rng.getrandbits(64) for _ in range(k)]
                expected = vs[0] if k == 1 else brute_majority(vs, 64, space._tie)
                self.assertEqual(space.bundle(vs), expected, k)

    def test_bind_and_permute_are_invertible(self):
        space = HDSpace(dim=1024)
        a, b = space.item("a"), space.item("b")
        self.assertEqual(space.bind(space.bind(a, b), b), a)
        self.assertEqual(space.permute(space.permute(a, 37), 1024 - 37), a)
        self.assertNotEqual(space.permute(a, 1), a)

    def test_random_vectors_are_quasi_orthogonal(self):
        space = HDSpace()
        sims = [space.similarity(space.item(i), space.item(i + 1)) for i in range(50)]
        for s in sims:
            self.assertAlmostEqual(s, 0.5, delta=0.03)
        self.assertAlmostEqual(space.cosine(space.item("x"), space.item("x")), 1.0)

    def test_bundle_resembles_its_members(self):
        space = HDSpace()
        members = [space.item(i) for i in range(5)]
        b = space.bundle(members)
        outsider = space.item("outsider")
        for m in members:
            self.assertGreater(space.similarity(b, m), space.similarity(b, outsider) + 0.1)

    def test_text_encoding_is_deterministic_and_order_sensitive(self):
        s1, s2 = HDSpace(seed="same"), HDSpace(seed="same")
        self.assertEqual(s1.encode_text("palavra"), s2.encode_text("palavra"))
        self.assertNotEqual(s1.encode_text("roma"), s1.encode_text("amor"))
        close = s1.similarity(s1.encode_text("computador"), s1.encode_text("computadro"))
        far = s1.similarity(s1.encode_text("computador"), s1.encode_text("bicicleta"))
        self.assertGreater(close, far)
        self.assertNotEqual(s1.encode_text("avó", unit="byte"), s1.encode_text("avô", unit="byte"))

    def test_nearest_neighbour_prefers_the_exact_key(self):
        space = HDSpace()
        nn = NearestNeighbour(space)
        for w in ("servidor", "política", "dispositivo", "atualização"):
            nn.add(w)
        self.assertEqual(nn.lookup("dispositivo")[0], ("dispositivo", 1.0))
        self.assertEqual(nn.lookup("dispositvo")[0][0], "dispositivo")

    def test_prototype_classifier(self):
        space = HDSpace()
        clf = PrototypeClassifier(space, lambda x: space.encode_text(str(x)))
        clf.fit(["aaaa", "aaab", "bbbb", "bbba"], [True, True, False, False])
        self.assertTrue(clf.predict("aaaa"))
        self.assertFalse(clf.predict("bbbb"))
        with self.assertRaises(ValueError):
            PrototypeClassifier(space, str).predict("x")

    def test_popcount(self):
        self.assertEqual(popcount(0b1011), 3)
        self.assertEqual(popcount(0), 0)


if __name__ == "__main__":
    unittest.main()
