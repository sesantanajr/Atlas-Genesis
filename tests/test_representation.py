import unittest

from atlas_genesis.representation import types as T
from atlas_genesis.representation.expr import (app, canonical_holes, concept_id, const, fval,
                                               hole, inp, parse_sexpr, size, to_sexpr)
from atlas_genesis.representation.interpreter import run
from atlas_genesis.compiler.library import Library


class TypeTests(unittest.TestCase):
    def test_show_parse_roundtrip(self):
        for s in ["int", "[int]", "[[char]]", "a -> bool", "(a -> b) -> [a] -> [b]",
                  "[a -> b]"]:
            self.assertEqual(T.show(T.parse(s)), s)

    def test_unify_and_substitute(self):
        s = T.unify(T.parse("[a] -> a"), T.parse("[[int]] -> b"), {})
        self.assertIsNotNone(s)
        self.assertEqual(T.show(T.substitute(T.tvar("b"), s)), "[int]")

    def test_occurs_check(self):
        self.assertIsNone(T.unify(T.tvar("a"), T.tlist(T.tvar("a")), {}))

    def test_generalize_signatures(self):
        sigs = [(T.parse("[int]"), T.parse("[int]")), (T.parse("[char]"), T.parse("[char]"))]
        self.assertEqual([T.show(t) for t in T.generalize_signatures(sigs)], ["[a]", "[a]"])

    def test_type_of_value(self):
        self.assertEqual(T.type_of_value((1, 2)), T.tlist(T.INT))
        self.assertEqual(T.type_of_value(("a", "b")), T.tlist(T.CHAR))
        self.assertEqual(T.type_of_value(True), T.BOOL)
        self.assertEqual(T.type_of_value(((1,), (2, 3))), T.tlist(T.tlist(T.INT)))


class ExprTests(unittest.TestCase):
    def test_sexpr_roundtrip(self):
        e = app("map", app("plus_k", const(-3)),
                app("filter", app("eq_k", const(" ")), app("cons", const("'"), inp(0))))
        self.assertEqual(parse_sexpr(to_sexpr(e)), e)
        e2 = app("and", const(True), app("eq", inp(0), inp(1)))
        self.assertEqual(parse_sexpr(to_sexpr(e2)), e2)

    def test_size_and_holes(self):
        e = app("sum", app("map", fval("square"), inp(0)))
        self.assertEqual(size(e), 4)
        self.assertEqual(canonical_holes(app("add", hole(5), hole(2))),
                         app("add", hole(0), hole(1)))

    def test_concept_id_is_stable(self):
        e = parse_sexpr("(reverse (sort x0))")
        self.assertEqual(concept_id(e), concept_id(parse_sexpr("(reverse  (sort x0))")))

    def test_interpreter(self):
        lib = Library()
        self.assertEqual(run(parse_sexpr("(sum (map &square (filter &is_pos x0)))"),
                             [(1, -2, 3)], lib), 10)
        self.assertEqual(run(parse_sexpr("(map &reverse (transpose x0))"),
                             [((1, 2), (3, 4))], lib), ((3, 1), (4, 2)))
        self.assertEqual(run(parse_sexpr("(map &upper x0)"), [tuple("ab")], lib), ("A", "B"))


if __name__ == "__main__":
    unittest.main()
