# Datalog in one page

**Datalog** is logic programming with facts and if-then rules over relations, and no function symbols. It's essentially a subset of Prolog. A program's meaning is the set of every fact its rules can derive, called the **least fixed point**. That set is always finite, and there is exactly one answer.

## 1. Facts, rules, queries

```prolog
parent(ann, bob).  parent(bob, cara).              % facts: lowercase constants
ancestor(X, Y) :- parent(X, Y).                    % rule: if parent, then ancestor
ancestor(X, Z) :- parent(X, Y), ancestor(Y, Z).    % recursion is allowed
?- ancestor(ann, W).                               % query: W = bob ; W = cara
```

Variables are uppercase. A comma in a body means *and*; several rules with the same head mean *or*.

## 2. Two restrictions that keep every program finite

1. **Safety.** Every variable in the head, or in a negated atom, must appear in a positive body atom. `p(X, Y) :- q(X).` is rejected because `Y` could be anything.
2. **Stratified negation.** You can use `not p(...)` only if `p` can be fully computed first. `p(X) :- n(X), not q(X).  q(X) :- n(X), not p(X).` is rejected because each depends negatively on the other.

## 3. How it runs: bottom-up, to a fixed point

Start from the facts, apply every rule, add the new facts, and repeat until a round adds nothing. **Semi-naive** evaluation only joins against facts new in the previous round, so no work is repeated. On `examples/graph.dl` (cycle a → b → c → a):

```prolog
% examples/graph.dl (excerpt)
edge(a, b). edge(b, c). edge(c, a). edge(c, d). edge(e, f).
path(X, Y) :- edge(X, Y).
path(X, Y) :- path(X, Z), edge(Z, Y).            % left-recursive on purpose
?- path(a, Y).   % a, b, c, d                 ?- path(e, a).   % false
```

| Round | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| New `path` facts | a→b, b→c, c→a, c→d, e→f | a→c, b→a, b→d, c→b | a→a, a→d, b→b, c→c | none: fixed point |

With no function symbols, only finitely many facts can exist, so evaluation always stops, even for this left-recursive rule, where plain Prolog loops forever. In SWI-Prolog, `:- table path/2.` (tabling) gives the same answers.

## 4. Try it

```bash
cd task6_other_logics
../.venv/bin/python datalog.py examples/graph.dl     # the graph above
../.venv/bin/python datalog.py examples/courses.dl   # the Task 4 course KB, in Datalog
../.venv/bin/python test_datalog.py                  # 5 tests, incl. SWI-Prolog checks
```

## 5. Common mistakes

- **A head variable that isn't in the body** is rejected as unsafe. *Fix:* bind it with a positive atom, e.g. `node(Y)`.
- **Negating a relation that depends on itself** isn't stratifiable. *Fix:* move it into a separate predicate in a lower stratum.
- **Reading `not p` as "p is false."** It means "p was not derived" (closed world). *Fix:* state missing facts explicitly.

## 6. Why it matters for LLMs and logic

Datalog is a safe target for an LLM to translate text into: programs never loop, have no side effects, and don't depend on rule order. It's close to SQL, which LLMs already write well, and it's used in neuro-symbolic work such as Scallop (differentiable Datalog). Limits: no arithmetic or function symbols, and no recursion through negation. *Reference:* [Datalog primer (UMONS)](https://informatique.umons.ac.be/ssi/teaching/bdIImons/primerDatalog.pdf).
