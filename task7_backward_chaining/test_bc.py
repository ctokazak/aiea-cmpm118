"""Tests for bc.py. Run: ../.venv/bin/python test_bc.py

The SWI-Prolog checks need `swipl` on the PATH (SWI-Prolog 11.0.0 was used).
"""
import subprocess
from pathlib import Path

from bc import KB, DepthLimitExceeded, Parser, Struct, Var, format_proof, resolve, unify

HERE = Path(__file__).parent
TASK4_KB = HERE.parent / "task4_kb" / "courses.pl"

COURSE_QUERIES = [
    ("prereq(cse101, P)", "P"),
    ("requires(cse140, P)", "P"),
    ("can_take(colby, C)", "C"),
    ("can_take(maya, C)", "C"),
    ("missing(jordan, cse101, P)", "P"),
    ("can_take(S, cse101)", "S"),
    ("student(S)", "S"),
    ("requires(cse130, cse20)", None),
    ("requires(cse101, cse140)", None),
]


def swipl_answers(program, goal, var):
    """Sorted, distinct answers to goal from SWI-Prolog, as strings ('true'/'false' if no variable)."""
    template = var or "yes"
    script = (f"findall({template}, ({goal}), L0), sort(L0, L), "
              f"forall(member(X, L), (print(X), nl)), halt.")
    out = subprocess.run(["swipl", "-q", "-g", f"consult('{program}')", "-g", script, "-t", "halt(1)"],
                         capture_output=True, text=True, timeout=30).stdout.split()
    if var is None:
        return ["true"] if out else ["false"]
    return sorted(out)


def bc_answers(kb, goal, var):
    answers = kb.ask(goal)
    if var is None:
        return ["true"] if answers else ["false"]
    return sorted(repr(a[var]) for a, _, _ in answers)


def term(text):
    return Parser(text + ".").term({})


def test_unification():
    x, y = Var("X"), Var("Y")
    s = unify(Struct("f", [x, Struct("b")]), Struct("f", [Struct("a"), y]), {})
    assert repr(resolve(x, s)) == "a" and repr(resolve(y, s)) == "b"
    assert unify(x, Struct("f", [x]), {}) is None                     # occurs check
    assert unify(term("f(a)"), term("g(a)"), {}) is None             # functor clash
    assert unify(term("f(a, b)"), term("f(a)"), {}) is None          # arity clash


def test_course_kb_matches_swi_prolog():
    """Same answers as SWI-Prolog on the original Task 4 courses.pl, for all 9 queries."""
    kb = KB.from_text((HERE / "examples" / "courses.pl").read_text())
    for goal, var in COURSE_QUERIES:
        mine, prolog = bc_answers(kb, goal, var), swipl_answers(TASK4_KB, goal, var)
        assert mine == prolog, (goal, mine, prolog)


def test_function_symbols_match_swi_prolog():
    """First-order terms: Peano addition, including running add/3 backward."""
    program = HERE / "examples" / "peano.pl"
    kb = KB.from_text(program.read_text())
    for goal, var in [("add(s(s(z)), s(z), Z)", "Z"), ("add(X, s(z), s(s(s(z))))", "X"),
                      ("add(X, Y, s(s(z)))", "X-Y")]:
        if var == "X-Y":
            mine = sorted(f"{a['X']!r}-{a['Y']!r}" for a, _, _ in kb.ask(goal))
        else:
            mine = bc_answers(kb, goal, var)
        assert mine == swipl_answers(program, goal, var), goal
    assert len(kb.ask("add(X, Y, s(s(z)))")) == 3


def test_variables_are_renamed_apart():
    """The query reuses the rule's own variable names (C, P), and requires/2 calls itself."""
    kb = KB.from_text((HERE / "examples" / "courses.pl").read_text())
    answers = {repr(a["P"]) for a, _, _ in kb.ask("requires(cse130, P)")}
    assert answers == {"cse101", "cse30", "cse13s", "cse16", "cse20", "cse12"}


def test_negation_is_closed_world():
    """\\+ means 'not provable', so a missing record blocks can_take (the Task 3 caveat)."""
    kb = KB.from_text((HERE / "examples" / "courses.pl").read_text())
    assert kb.ask("can_take(maya, cse101)") == []
    assert {repr(a["P"]) for a, _, _ in kb.ask("missing(maya, cse101, P)")} == {"cse30", "cse13s"}


def test_proof_tree():
    kb = KB.from_text((HERE / "examples" / "courses.pl").read_text())
    (bindings, proofs, s), = kb.ask("requires(cse130, cse20)", limit=1)
    lines = [line.split("[")[0].strip() for line in format_proof(proofs, s)]
    assert lines == ["requires(cse130, cse20)", "prereq(cse130, cse101)", "requires(cse101, cse20)",
                     "prereq(cse101, cse30)", "requires(cse30, cse20)", "prereq(cse30, cse20)"]


def test_left_recursion_hits_depth_limit():
    """Depth-first backward chaining can't handle left recursion; it stops instead of hanging."""
    kb = KB.from_text((HERE / "examples" / "left_recursion.pl").read_text(), max_depth=200)
    try:
        kb.ask("path(a, Y)")
    except DepthLimitExceeded:
        return
    raise AssertionError("expected DepthLimitExceeded")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("passed:", t.__name__)
    print(f"All {len(tests)} tests passed.")
