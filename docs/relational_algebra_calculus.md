# Query semantics

Notation uses set semantics and range-restricted variables. Let E(t,c) project tournament and competitor from registrations, R(i,t,c,s) project ID, tournament, competitor and status, T(t,n) project event and name. Required D(t) is a nonempty set of existing events. L(t,p) projects registered_roster. Named predicates are projections, with all omitted columns existentially bound.

| ID | Relational algebra | TRC | DRC |
|---|---|---|---|
| Q05 IDs | πi σt=a ∧ s=CONFIRMED R | {r.i ∣ R(r) ∧ r.t=a ∧ r.s=CONFIRMED} | {i ∣ ∃c R(i,a,c,CONFIRMED)} |
| Q14 entry and event core | πi,n (R ⋈ T) | {⟨r.i,x.n⟩ ∣ R(r) ∧ T(x) ∧ r.t=x.t} | {⟨i,n⟩ ∣ ∃t,c,s (R(i,t,c,s) ∧ T(t,n))} |
| Q28 | L ÷ D | {l.p ∣ L(l) ∧ ∀d(D(d) ⇒ ∃u(L(u) ∧ u.p=l.p ∧ u.t=d.t))} | {p ∣ ∃x L(x,p) ∧ ¬∃t(D(t) ∧ ¬L(t,p))} |
| Q39 | πc σt=a E ∪ πc σt=b E | {r.c ∣ E(r) ∧ (r.t=a ∨ r.t=b)} | {c ∣ E(a,c) ∨ E(b,c)} |
| Q40 | πc σt=a E ∩ πc σt=b E | {r.c ∣ E(r) ∧ r.t=a ∧ ∃u(E(u) ∧ u.t=b ∧ u.c=r.c)} | {c ∣ E(a,c) ∧ E(b,c)} |
| Q41 | πc σt=a R − πc σt=a ∧ s=CONFIRMED R | {r.c ∣ R(r) ∧ r.t=a ∧ ¬∃u(R(u) ∧ u.t=a ∧ u.c=r.c ∧ u.s=CONFIRMED)} | {c ∣ E(a,c) ∧ ¬∃i R(i,a,c,CONFIRMED)} |

Q18 renames two match copies as ρA(M) and ρB(M) and joins A.id = link.source and B.id = link.target. Q31 uses extended algebra γt,count(i)(T ⟕ σs=CONFIRMED R). Classical calculus has no aggregate primitive. Sorting, display names, duplicate-preserving ledger union and null substitution are performed by SQL.
