import unittest

from atlas_genesis.compiler.abstraction import (CorpusItem, anti_unify, propose_abstractions,
                                                rewrite, to_template)
from atlas_genesis.compiler.library import Library, make_abstraction
from atlas_genesis.core.task import Task
from atlas_genesis.reasoning.enumerator import Enumerator
from atlas_genesis.representation import types as T
from atlas_genesis.representation.expr import parse_sexpr, to_sexpr
from atlas_genesis.representation.interpreter import run

P = parse_sexpr
LI, LC, LLI = T.parse("[int]"), T.parse("[char]"), T.parse("[[int]]")


def corpus(*items):
    return [CorpusItem(f"t{i}", P(src), (ty,)) for i, (src, ty) in enumerate(items)]


class AntiUnificationTests(unittest.TestCase):
    def test_lgg(self):
        a = P("(take 2 (reverse (sort x0)))")
        b = P("(take 3 (reverse (sort x0)))")
        self.assertEqual(to_sexpr(to_template(anti_unify(a, b, {}))),
                         "(take ?0 (reverse (sort ?1)))")

    def test_rewrite_preserves_semantics(self):
        lib = Library()
        tpl = P("(reverse (sort ?0))")
        op = make_abstraction(tpl, [T.parse("[a]")], T.parse("[a]"), lib)
        lib2 = lib.with_abstraction(op)
        prog = P("(take 2 (reverse (sort (map &square x0))))")
        new = rewrite(prog, tpl, op.name, 1)
        self.assertNotEqual(new, prog)
        x = (3, -1, 4, 1, -5)
        self.assertEqual(run(prog, [x], lib), run(new, [x], lib2))


class ProposalTests(unittest.TestCase):
    def test_discovers_shared_structure_with_polymorphic_type(self):
        items = corpus(("(reverse (sort x0))", LI),
                       ("(take 2 (reverse (sort x0)))", LI),
                       ("(reverse (sort (map &upper x0)))", LC),
                       ("(length (reverse (sort x0)))", LC))
        props, _ = propose_abstractions(items, Library(), max_new=1)
        self.assertEqual(len(props), 1)
        self.assertEqual(props[0].text, "(reverse (sort ?0))")
        self.assertEqual(T.show(props[0].params[0]), "[a]")  # works for ints AND chars

    def test_single_task_patterns_are_not_abstractions(self):
        items = corpus(("(sum (map &square (filter &is_pos x0)))", LI),
                       ("(length x0)", LI))
        props, _ = propose_abstractions(items, Library(), max_new=2, min_tasks=2)
        self.assertEqual(props, [])

    def test_abstraction_reduces_search_effort(self):
        lib = Library()
        op = make_abstraction(P("(reverse (sort ?0))"), [T.parse("[a]")], T.parse("[a]"), lib)
        richer = lib.with_abstraction(op)
        task = Task.from_pairs("top2-sq", [([3, 1, 2], [9, 4]), ([5, -9, 0, 7], [81, 49]),
                                           ([1, 4, 2, 2], [16, 4])])
        base = Enumerator(lib, task)
        self.assertTrue(base.run(2_000_000))
        learned = Enumerator(richer, task, operator_order=[op] + lib.base)
        self.assertTrue(learned.run(2_000_000))
        self.assertLess(learned.candidates * 3, base.candidates)

    def test_abstraction_transfers_to_another_domain(self):
        """A 'mirror' abstraction compiled from list/string experience becomes a
        unary operator usable *inside* map, so the grid task "mirror every row"
        is a 3-node program. With the innate library the only route is a
        7-node detour through transpose (transpose, append, transpose)."""
        lib = Library()
        task = Task.from_pairs("h-mirror", [([[1, 2], [3, 4]], [[1, 2, 2, 1], [3, 4, 4, 3]]),
                                            ([[5, 6, 7]], [[5, 6, 7, 7, 6, 5]]),
                                            ([[0], [9]], [[0, 0], [9, 9]])])
        op = make_abstraction(P("(append ?0 (reverse ?0))"), [T.parse("[a]")],
                              T.parse("[a]"), lib)
        richer = Enumerator(lib.with_abstraction(op), task, operator_order=[op] + lib.base)
        self.assertTrue(richer.run(20_000))
        self.assertEqual(to_sexpr(richer.solutions[0][0]), f"(map &{op.name} x0)")
        base = Enumerator(lib, task)
        base.run(50 * richer.candidates)
        if base.solutions:  # if found at all, it is a much longer program
            self.assertGreaterEqual(len(to_sexpr(base.solutions[0][0])), 40)
        self.assertGreater(base.candidates, 10 * richer.candidates)

    def test_library_persistence_roundtrip(self):
        lib = Library()
        a = make_abstraction(P("(reverse (sort ?0))"), [T.parse("[a]")], T.parse("[a]"), lib)
        lib = lib.with_abstraction(a)
        b = make_abstraction(P(f"(take 2 ({a.name} ?0))"), [T.parse("[a]")], T.parse("[a]"), lib)
        lib = lib.with_abstraction(b)
        again = Library.from_records(lib.to_records())
        self.assertEqual(again.version, lib.version)
        self.assertEqual(run(P(f"({b.name} x0)"), [(1, 5, 3)], again), (5, 3))


if __name__ == "__main__":
    unittest.main()
