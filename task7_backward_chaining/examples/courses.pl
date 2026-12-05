% Task 4 course KB, for the Task 7 backward chainer (bc.py).
% Same 26 facts and the same requires, missing and can_take rules as task4_kb/courses.pl.
% Two changes, because bc.py has no built-in predicates:
%   student(S) uses passed/2 directly instead of setof/3 + member/2 (same set of students);
%   depth/2 is left out, because it needs aggregate_all/3 and arithmetic.

% course(Code, Title)
course(cse20,  'Beginning Programming in Python').
course(cse30,  'Programming Abstractions').
course(cse12,  'Computer Systems and Assembly').
course(cse13s, 'Computer Systems and C Programming').
course(cse16,  'Applied Discrete Mathematics').
course(cse101, 'Data Structures and Algorithms').
course(cse130, 'Principles of Computer Systems Design').
course(cse140, 'Artificial Intelligence').

% prereq(Course, Prerequisite): Prerequisite must be passed before Course.
prereq(cse30,  cse20).
prereq(cse12,  cse20).
prereq(cse13s, cse12).
prereq(cse101, cse30).
prereq(cse101, cse13s).
prereq(cse101, cse16).
prereq(cse130, cse101).
prereq(cse140, cse101).

% passed(Student, Course)
passed(colby, cse20).
passed(colby, cse30).
passed(colby, cse12).
passed(colby, cse13s).
passed(colby, cse16).
passed(maya,  cse20).
passed(maya,  cse12).
passed(maya,  cse16).
passed(jordan, cse20).
passed(jordan, cse30).

% requires(C, P): P is a direct or indirect prerequisite of C.
requires(C, P) :- prereq(C, P).
requires(C, P) :- prereq(C, Mid), requires(Mid, P).

% missing(S, C, P): student S has not passed prerequisite P of course C.
missing(S, C, P) :- prereq(C, P), \+ passed(S, P).

% can_take(S, C): S has passed every direct prerequisite of C and hasn't taken C yet.
can_take(S, C) :-
    student(S), course(C, _),
    \+ passed(S, C),
    \+ missing(S, C, _).

% student(S): anyone who has passed at least one course.
student(S) :- passed(S, _).

?- prereq(cse101, P).
?- requires(cse140, P).
?- can_take(colby, C).
?- can_take(maya, C).
?- missing(jordan, cse101, P).
?- can_take(S, cse101).
?- requires(cse130, cse20).
?- requires(cse101, cse140).
