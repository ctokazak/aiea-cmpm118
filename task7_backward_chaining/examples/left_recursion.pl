% Backward chaining's weak spot: a left-recursive rule on a cyclic graph.
% Forward chaining (Task 3) and Datalog (Task 6) reach a fixed point here;
% a depth-first backward chainer keeps calling path/2 and never gets to edge/2.

edge(a, b). edge(b, c). edge(c, a).
path(X, Y) :- path(X, Z), edge(Z, Y).
path(X, Y) :- edge(X, Y).

?- path(a, Y).
