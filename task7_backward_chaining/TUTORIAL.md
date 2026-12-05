# Backward chaining in one page

**Backward chaining** proves a goal by working backward from it: find a rule whose conclusion matches the goal, then prove that rule's conditions as new subgoals, until everything bottoms out in facts. **Forward chaining** (Task 3's `infer()`, Task 6's Datalog) goes the other way: it starts from the facts and fires rules until nothing new appears. Prolog answers queries by backward chaining, and `bc.py` is a small version of it for first-order Horn clauses.

| | Forward chaining | Backward chaining |
|---|---|---|
| Starts from | the facts | the goal (query) |
| Work done | derives everything, relevant or not | only what the goal needs |
| Risk | many irrelevant facts | loops on left-recursive rules |

## 1. The algorithm (`KB.solve` in `bc.py`)

To prove a list of goals `[G, rest...]` under substitution `s`:

1. If there are no goals, succeed with `s`.
2. For each clause `Head :- Body` whose name and arity match `G`, **rename its variables apart** (fresh names, so the rule's `C` can't clash with the query's `C`), then **unify** `G` with `Head`.
3. If they unify, prove `Body + rest` under the extended substitution, depth first, and try the next clause when backtracking.
4. A goal `\+ G` succeeds only if `G` has **no** proof (negation as failure, i.e. closed world).

**Unification** is what makes this first-order. It finds variable bindings that make two terms identical, e.g. `requires(cse140, P)` with `requires(C, P2)` binds `C = cse140, P = P2`. The **occurs check** refuses `X = f(X)`.

## 2. A proof, step by step

```text
requires(C, P) :- prereq(C, P).                    % clause 1
requires(C, P) :- prereq(C, M), requires(M, P).    % clause 2

?- requires(cse130, cse20).
requires(cse130, cse20)    [clause 2]
  prereq(cse130, cse101)   [fact]
  requires(cse101, cse20)  [clause 2]
    prereq(cse101, cse30)  [fact]
    requires(cse30, cse20) [clause 1]
      prereq(cse30, cse20) [fact]
```

Clause 1 fails at the top (`prereq(cse130, cse20)` isn't a fact), so the prover backtracks to clause 2. `--why` prints this tree.

## 3. Try it

```bash
cd task7_backward_chaining
../.venv/bin/python bc.py examples/courses.pl          # the Task 4 course KB
../.venv/bin/python bc.py examples/peano.pl --why      # function symbols: s(s(z)), with proofs
../.venv/bin/python test_bc.py                         # 7 tests, incl. SWI-Prolog checks
```

`add(X, Y, s(s(z)))` runs `add/3` "backward": it returns every pair that adds up to 2 (z + 2, 1 + 1, 2 + z), because unification works in both directions. From Python: `KB.from_text(text).ask("add(X, Y, s(s(z)))")`.

## 4. Pitfalls

- **Left recursion loops.** `path(X, Y) :- path(X, Z), edge(Z, Y).` calls `path` forever before it checks `edge`. `bc.py` stops at a depth limit, and plain Prolog hangs. On a cyclic graph, reordering the goals isn't enough. *Fix:* tabling (Task 6) or forward chaining.
- **`\+` is closed-world.** `\+ passed(maya, cse30)` is true when the KB has no record, not when Maya failed.
- **`\+` with unbound variables** only asks "is there *any* proof?". Bind variables before negating them, as `can_take` does with `student(S)` first.
