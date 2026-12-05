% First-order terms with a function symbol: natural numbers as z, s(z), s(s(z)), ...
% add(X, Y, Z) means X + Y = Z. Unification lets the same rules run "backward".

add(z, Y, Y).
add(s(X), Y, s(Z)) :- add(X, Y, Z).

?- add(s(s(z)), s(z), Z).
?- add(X, Y, s(s(z))).
?- add(X, s(z), s(s(s(z)))).
