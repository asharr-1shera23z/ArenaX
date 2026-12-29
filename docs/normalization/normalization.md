# Normalization workbook · ArenaX 1.0

## Evidence boundary

Toornament's [registration guide](https://help.toornament.com/organizer/manage-your-registrations) describes time and volume controls. Its [export guide](https://help.toornament.com/organizer/export-your-participants-and-registrations) documents participant and status-filtered registration exports. The [participant guide](https://help.toornament.com/participant/play-your-matches) describes match reporting with scores and attachments. The [dispute guide](https://help.toornament.com/match/participant-match-reporting) explains competing reports and adjudication.

These are sources for the workflow. Neither submitted reference contains an actual Toornament export or match screen. Two captures are still required for §4.4. No source columns or FDs below are claimed as observed. The following are worked ArenaX design hypotheses to reconcile with the evidence.

1. Ashar should obtain one permitted event's registration list or CSV through Participants → Export or Registrations → Export if available. Preserve the real headers, status filter, event heading and at least two entries including a team roster if shown. Redact contacts and private IDs consistently. Record which fields repeat, which are absent and which only appear on drill-down.
2. Zarak should capture a completed multi-game match report or result detail from the same platform with the event, competing sides, actual score lines and visible report status. Capture revision information only if visible. Keep the full screen context and strip private information.
3. For each, store the redacted capture privately under evidence, note page URL, event, acquisition date, access role and caption. Transcribe actual data items in display order. Map visible identifiers to aliases. Never infer uniqueness from a single screenshot. Mark ArenaX-only columns separately, revise the determinant sets and closures below, then include the redacted originals and revised derivations in chapter 5.

## A · Registration and roster

Scope is a confirmed lineup. Use T for event, C competitor, R registration, P player, G game title, O organiser, X receipt. Assume a given player appears once per event and the fee snapshot is the agreed historical price. A captain can change between events.

**UNF** — Entry(R,T,eventName,G,titleName,O,organisation,C,feeSnapshot,state,{P,tag,role},{X,reference,amount}). Repeating player and payment groups cannot be queried atomically. Editing a title in some rows causes inconsistent names, adding an unpaid player requires dummy receipt values and deleting the last entry would erase the event.

**1NF** — Split independent lists at R before flattening. Line(R,P,T,C,eventName,G,titleName,O,organisation,feeSnapshot,state,tag,role) and Receipt(X,R,reference,amount). One player and one receipt per respective row. Do not inner-join away entries without payments. For a full reconstruction start from Entry and attach each optional list independently. Include a separate header for entries without a roster.

Minimal determinant groups (split right sides into individual FDs for a canonical cover):

- R → T,C,feeSnapshot,state. TC → R. The event and competitor identify one application.
- T → eventName,G,O. G → titleName. O → organisation.
- P → tag and tag → P. RP → role. TP → R for confirmed snapshots.
- X → R,reference,amount. reference → X. R does not determine an attempt.

**Closure** — RP⁺ first adds T,C,feeSnapshot,state,tag,role, then eventName,G,O, then titleName and organisation. R alone cannot yield P. P alone cannot yield R. TP⁺ also derives R, so RP and TP are minimal. Replacing P by unique tag gives R-tag and T-tag. Receipt has X and reference. Names and amounts repeat.

**2NF** — R → entry facts and P → tag are partial dependencies. Project Player(P,tag), EntryWide(R,T,C,feeSnapshot,state,eventName,G,titleName,O,organisation), Lineup(R,P,role) and Receipt. Also move T → event information out of EntryWide because T is part of candidate TC. This yields Entry(R,T,C,feeSnapshot,state) and EventWide(T,eventName,G,titleName,O,organisation). Preserve event-wide lineup uniqueness with the controlled T copy described below.

**3NF** — T → G → titleName and T → O → organisation are transitive. Split EventWide into Event(T,eventName,G,O), Title(G,titleName), Organiser(O,organisation). Current entry price resides in Event. The price agreed at application remains an independent historical fact.

**BCNF and losslessness** — In the minimal projections every listed nontrivial determinant is a candidate key. Splitting on R, P, T, G and O is lossless because each intersection determines its extracted side. For example Entry ∩ Event = T, a key of Event. The strict Lineup projection loses local enforcement of TP → R. A join back to Entry is needed to check it. Physical registered_roster retains T with the composite parent FK (R,T) and unique (T,P). R → T violates BCNF but T is prime in TP, so this exception is 3NF under these FDs. The duplicate T costs space and an extra key. All stated dependencies can now be enforced locally or via that FK.

**4NF** — With independent roster and receipt sets R ↠ player-with-role and R ↠ receipt, combining both lists creates m×n rows per registration. Projecting to RP-role and RX plus the header is lossless under independence because every allowed combination is reconstructed. Keep no artificial language or game-preference lists. If receipts become player-specific the independence assumption fails and the payer must be modeled.

## B · Match score and review

Use M match, S stage, T event, N revision, V result, K game ordinal, W winner registration, F verifying referee and D dispute. Assume the displayed version can be related to an internal key even if a public screen omits it.

**UNF** — Report(M,S,T,eventName,round,bestOf,{V,N,W,F,certificate,reason,{K,A,B},{D,actor,caseState}}). A correction would overwrite evidence in a one-row-per-match design. Repeating referee data risks inconsistent credentials. Removing a case must not erase a game.

**1NF** — ScoreLine(V,K,M,S,T,eventName,round,bestOf,N,W,F,certificate,reason,A,B) with atomic A and B and separate Case(D,V,actor,caseState). A disputed revision has zero or many cases. Keeping them separate avoids repeated games per case.

- M → S,round,bestOf. S → T. T → eventName.
- V → M,N,W,F,reason. MN → V. F → certificate.
- VK → A,B. D → V,actor,caseState. Current working scores use MK → A,B only until revision capture.

**Closure** — VK⁺ yields both scores, M,N,W,F,reason, then certificate,S,round,bestOf, then T,eventName. MNK derives V and reaches the same closure. Neither V nor MN determines K. MK cannot determine N under correction. Keys are VK and MNK. Case has key D.

**2NF** — V → verdict facts and M → match facts are partial dependencies. Split History(V,K,A,B), VerdictWide(V,M,N,W,F,certificate,reason), MatchWide(M,S,T,eventName,round,bestOf) and Case. N only orders revisions within M. Keep MN unique.

**3NF** — V → F → certificate requires Referee(F,certificate) and Verdict(V,M,N,W,F,reason). M → S → T and S → T → eventName require Match(M,S,round,bestOf), Stage(S,T) and Event(T,eventName).

**BCNF and preservation** — Every stated determinant now keys its own projection. Intersections V, M, F, S and T each determine an extracted relation, so successive binary splits are lossless. Each listed FD is preserved in a projection. The physical case additionally carries M to enforce same-match membership through (M,V). V → M is transitive from D and breaks 3NF in that physical exception. An alternative stores V alone and joins for match lookup. The composite FK trades one redundant value for immediate mismatch rejection. Dispute lists and game lists are independent per V, so separating them also removes their 4NF cross product.

## Final relations and other exceptions

Use the [complete relation and key table](../design/relational_schema.md) as the final set. For every row each listed candidate determines the remaining attributes. ID-only bridges have no nontrivial non-key determinants under the stated business rules. Conditional uniqueness (one active captain, one confirmed receipt) applies to a subset only. Prize payouts have one place per recipient because one registration has one official rank and each rank pays once. The allocation amount is checked by a composite FK. A view derives roster counts. Snapshots and the optional materialized summary are refreshable projections outside the normalized source. These checks are conditional on the listed FDs and require revision if either real artifact reveals additional dependencies.
