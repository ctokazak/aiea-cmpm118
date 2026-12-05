"""Backward chaining for first-order Horn clauses (a small Prolog-style prover).

Usage:  python bc.py FILE.pl          answer every ?- query in the file
        python bc.py FILE.pl --why    also print a proof tree for each query's first answer

A program is a list of clauses written in Prolog syntax:
    fact.                    e.g.  prereq(cse101, cse30).
    head :- g1, g2, ...      e.g.  requires(C, P) :- prereq(C, Mid), requires(Mid, P).
    ?- goal, goal.           a query
Terms are constants (lowercase or numbers), variables (Uppercase or _), and compound
terms f(t1, ..., tn). Body goals may be negated with \\+ (negation as failure).

To prove a goal, the prover finds every clause whose head unifies with it (after
renaming the clause's variables apart), then proves that clause's body goals left to
right, depth first. Python standard library only.
"""
import itertools
import re
import sys


# ------------------------------------------------------------------ terms
class Var:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return "_" if self.name.startswith("_") else self.name


class Struct:
    """A compound term f(args) or a constant (a Struct with no args)."""
    __slots__ = ("functor", "args")

    def __init__(self, functor, args=()):
        self.functor, self.args = functor, tuple(args)

    def key(self):
        return (self.functor, len(self.args))

    def __eq__(self, other):
        return isinstance(other, Struct) and self.functor == other.functor and self.args == other.args

    def __hash__(self):
        return hash((self.functor, self.args))

    def __repr__(self):
        if not self.args:
            return self.functor
        if self.functor == NOT:
            return f"\\+ {self.args[0]!r}"
        return f"{self.functor}({', '.join(map(repr, self.args))})"


NOT = "\\+"


# ------------------------------------------------------------------ parser
TOKEN = re.compile(r"\s*(?:(%[^\n]*)|(:-|\?-|\\\+)|([A-Z_][A-Za-z0-9_]*)|([a-z][A-Za-z0-9_]*|\d+|'[^']*')|([(),.]))")


def tokenize(text):
    pos, out = 0, []
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise SyntaxError(f"unexpected text at {pos}: {text[pos:pos + 20]!r}")
        pos = m.end()
        comment, op, var, atom, punct = m.groups()
        if comment:
            continue
        if op:
            out.append(("op", op))
        elif var:
            out.append(("var", var))
        elif atom:
            out.append(("atom", atom))
        elif punct:
            out.append(("p", punct))
    return out


class Parser:
    def __init__(self, text):
        self.toks, self.i = tokenize(text), 0
        self.anon = itertools.count()

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self, value=None):
        tok = self.peek()
        if tok[0] is None or (value is not None and tok[1] != value):
            raise SyntaxError(f"expected {value!r}, got {tok[1]!r}")
        self.i += 1
        return tok

    def term(self, names):
        kind, text = self.take()
        if kind == "var":
            if text == "_":
                return Var(f"_G{next(self.anon)}")       # each _ is a fresh variable
            return names.setdefault(text, Var(text))
        if kind != "atom":
            raise SyntaxError(f"expected a term, got {text!r}")
        if self.peek() == ("p", "("):
            self.take("(")
            args = [self.term(names)]
            while self.peek() == ("p", ","):
                self.take(",")
                args.append(self.term(names))
            self.take(")")
            return Struct(text, args)
        return Struct(text)

    def goal(self, names):
        if self.peek() == ("op", NOT):
            self.take(NOT)
            return Struct(NOT, [self.goal(names)])
        return self.term(names)

    def goals(self, names):
        out = [self.goal(names)]
        while self.peek() == ("p", ","):
            self.take(",")
            out.append(self.goal(names))
        return out

    def program(self):
        clauses, queries = [], []
        while self.peek()[0] is not None:
            names = {}
            if self.peek() == ("op", "?-"):
                self.take("?-")
                queries.append(self.goals(names))
            else:
                head = self.term(names)
                body = []
                if self.peek() == ("op", ":-"):
                    self.take(":-")
                    body = self.goals(names)
                clauses.append((head, body))
            self.take(".")
        return clauses, queries


# ------------------------------------------------------------------ unification
def walk(t, s):
    while isinstance(t, Var) and t in s:
        t = s[t]
    return t


def occurs(v, t, s):
    t = walk(t, s)
    if t is v:
        return True
    return isinstance(t, Struct) and any(occurs(v, a, s) for a in t.args)


def unify(a, b, s):
    """Return a substitution extending s that makes a and b equal, or None."""
    a, b = walk(a, s), walk(b, s)
    if a is b:
        return s
    if isinstance(a, Var):
        return None if occurs(a, b, s) else {**s, a: b}
    if isinstance(b, Var):
        return None if occurs(b, a, s) else {**s, b: a}
    if a.key() != b.key():
        return None
    for x, y in zip(a.args, b.args):
        s = unify(x, y, s)
        if s is None:
            return None
    return s


def resolve(t, s):
    """Apply substitution s to t all the way down."""
    t = walk(t, s)
    if isinstance(t, Struct) and t.args:
        return Struct(t.functor, [resolve(a, s) for a in t.args])
    return t


def variables(t, out=None):
    out = [] if out is None else out
    if isinstance(t, Var):
        if t not in out:
            out.append(t)
    elif isinstance(t, Struct):
        for a in t.args:
            variables(a, out)
    return out


# ------------------------------------------------------------------ the prover
class DepthLimitExceeded(RuntimeError):
    pass


class KB:
    def __init__(self, clauses=(), max_depth=500):
        self.index = {}
        self.max_depth = max_depth
        self.fresh = itertools.count()
        for head, body in clauses:
            self.add(head, body)

    @classmethod
    def from_text(cls, text, **kw):
        clauses, _ = Parser(text).program()
        return cls(clauses, **kw)

    def add(self, head, body=()):
        rules = self.index.setdefault(head.key(), [])
        rules.append((head, list(body), len(rules) + 1))

    def rename(self, head, body):
        """Standardize apart: give the clause's variables names no other goal uses."""
        n = next(self.fresh)
        mapping = {}

        def r(t):
            if isinstance(t, Var):
                return mapping.setdefault(t, Var(f"{t.name}_{n}"))
            if isinstance(t, Struct) and t.args:
                return Struct(t.functor, [r(a) for a in t.args])
            return t
        return r(head), [r(g) for g in body]

    def solve(self, goals, s, depth=0):
        """Yield (substitution, proofs) for every way to prove all goals, depth first.

        proofs has one entry per goal: (goal, clause_number, sub_proofs).
        """
        if not goals:
            yield s, []
            return
        if depth > self.max_depth:
            raise DepthLimitExceeded(f"proof deeper than {self.max_depth} steps")
        goal, rest = goals[0], goals[1:]
        g = walk(goal, s)
        if g.functor == NOT:                              # negation as failure
            if next(self.solve([g.args[0]], s, depth + 1), None) is None:
                for s2, proofs in self.solve(rest, s, depth + 1):
                    yield s2, [(goal, "not provable", [])] + proofs
            return
        for head, body, number in self.index.get(g.key(), []):
            head, body = self.rename(head, body)
            s1 = unify(g, head, s)
            if s1 is None:
                continue
            for s2, body_proofs in self.solve(body, s1, depth + 1):
                for s3, rest_proofs in self.solve(rest, s2, depth + 1):
                    yield s3, [(goal, number, body_proofs)] + rest_proofs

    def ask(self, goals, limit=None):
        """Distinct answers to a query, in the order they are found.

        Each answer is (bindings, proofs, substitution) for the query's named variables.
        """
        if isinstance(goals, str):
            goals = Parser(goals.rstrip(" .") + ".").goals({})
        qvars = [v for g in goals for v in variables(g) if not v.name.startswith("_")]
        qvars = list(dict.fromkeys(qvars))
        seen, out = set(), []
        for s, proofs in self.solve(goals, {}):
            key = tuple(repr(resolve(v, s)) for v in qvars)
            if key in seen:
                continue
            seen.add(key)
            out.append(({v.name: resolve(v, s) for v in qvars}, proofs, s))
            if limit and len(out) >= limit:
                break
        return out


def format_proof(proofs, s, indent=0):
    """Indented proof tree: each goal, with the clause that proved it."""
    lines = []
    for goal, number, sub in proofs:
        if number == "not provable":
            how = "negation: not provable"
        elif sub:
            how = f"clause {number}"
        else:
            how = f"clause {number}, a fact"
        lines.append("  " * indent + f"{resolve(goal, s)}   [{how}]")
        lines += format_proof(sub, s, indent + 1)
    return lines


def answer_text(answers):
    if not answers:
        return "false"
    if not answers[0][0]:
        return "true"
    return "; ".join(", ".join(f"{k}={v}" for k, v in a.items()) for a, _, _ in answers)


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    text = open(argv[0]).read()
    clauses, queries = Parser(text).program()
    kb = KB(clauses)
    for q in queries:
        label = "?- " + ", ".join(map(repr, q)) + "."
        try:
            answers = kb.ask(q)
        except DepthLimitExceeded as e:
            print(f"{label}  stopped: {e}")
            continue
        print(f"{label}  {len(answers)} answer(s): {answer_text(answers)}" if answers and answers[0][0]
              else f"{label}  {answer_text(answers)}")
        if "--why" in argv and answers:
            _, proofs, s = answers[0]
            for line in format_proof(proofs, s, 1):
                print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
