--------------------------- MODULE SearchFlight ---------------------------
(***************************************************************************)
(* Searches.get with Flight.share (scholarfs/search, scholarfs/net).      *)
(*                                                                         *)
(* A caller reads the kept snapshot under the lock and, outside it,        *)
(* decides whether it is stale.  A stale or absent snapshot goes through   *)
(* Flight.share: the first caller of a key is the leader and runs          *)
(* Searches.execute, the others wait for its future.  execute fetches,     *)
(* then under the lock keeps the result; a failed refresh keeps the old    *)
(* hits.  The leader removes the key from the flight table after it sets   *)
(* the future.                                                             *)
(*                                                                         *)
(* Time: a snapshot is fresh until Expire makes the clock pass its age.    *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Callers, MaxFetches, Fixed

VARIABLES
    kept,       \* the snapshot: [n, ok, failed]; n = 0 when absent
    age,        \* the fetch number up to which kept snapshots are stale
    flight,     \* the future in the flight table: a fetch number, or 0
    futures,    \* fetch number -> the snapshot it set; n = 0 while pending
    fetches,    \* the fetches started
    pc,         \* caller -> "idle", "read", "share", "lead", "store",
                \*           "remove", "wait", "back"
    seen,       \* caller -> the snapshot it read
    mine,       \* caller -> the fetch it leads or waits for
    result,     \* caller -> the result of the fetch it leads
    got,        \* caller -> the snapshot that get returned
    stale       \* fetches started for a snapshot that was not stale then

vars == <<kept, age, flight, futures, fetches, pc, seen, mine, result, got,
          stale>>

None == [n |-> 0, ok |-> FALSE, failed |-> FALSE]

Stale(s) == s.n <= age

Init ==
    /\ kept = None /\ age = 0 /\ flight = 0
    /\ futures = [i \in {} |-> None] /\ fetches = 0
    /\ pc = [c \in Callers |-> "idle"]
    /\ seen = [c \in Callers |-> None]
    /\ mine = [c \in Callers |-> 0]
    /\ result = [c \in Callers |-> None]
    /\ got = [c \in Callers |-> None]
    /\ stale = 0

Put(f, k, v) == [x \in DOMAIN f \cup {k} |-> IF x = k THEN v ELSE f[x]]

(* get: read kept under the lock.                                         *)
Read(c) ==
    /\ pc[c] = "idle"
    /\ seen' = [seen EXCEPT ![c] = kept]
    /\ pc' = [pc EXCEPT ![c] = "read"]
    /\ UNCHANGED <<kept, age, flight, futures, fetches, mine, result, got,
                   stale>>

(* get: stale(snap) outside the lock.                                     *)
Decide(c) ==
    /\ pc[c] = "read"
    /\ IF Stale(seen[c])
         THEN pc' = [pc EXCEPT ![c] = "share"] /\ got' = got
         ELSE /\ pc' = [pc EXCEPT ![c] = "back"]
              /\ got' = [got EXCEPT ![c] = seen[c]]
    /\ UNCHANGED <<kept, age, flight, futures, fetches, seen, mine, result,
                   stale>>

(* Flight.share under its lock.                                           *)
Share(c) ==
    /\ pc[c] = "share"
    /\ IF flight = 0
         THEN /\ fetches < MaxFetches
              /\ fetches' = fetches + 1
              /\ flight' = fetches + 1
              /\ futures' = Put(futures, fetches + 1, None)
              /\ mine' = [mine EXCEPT ![c] = fetches + 1]
              /\ pc' = [pc EXCEPT ![c] = "lead"]
         ELSE /\ mine' = [mine EXCEPT ![c] = flight]
              /\ pc' = [pc EXCEPT ![c] = "wait"]
              /\ UNCHANGED <<fetches, flight, futures>>
    /\ UNCHANGED <<kept, age, seen, result, got, stale>>

(* execute: after the fix, the leader first takes the kept snapshot     *)
(* under the lock and returns it while it is fresh.                       *)
Lead(c) ==
    /\ pc[c] = "lead"
    /\ IF Fixed /\ ~Stale(kept)
         THEN /\ result' = [result EXCEPT ![c] = kept]
              /\ pc' = [pc EXCEPT ![c] = "remove"]
              /\ UNCHANGED stale
         ELSE /\ stale' = stale + (IF ~Stale(kept) THEN 1 ELSE 0)
              /\ \E ok \in BOOLEAN :
                    result' = [result EXCEPT ![c] =
                                 [n |-> mine[c], ok |-> ok, failed |-> FALSE]]
              /\ pc' = [pc EXCEPT ![c] = "store"]
    /\ UNCHANGED <<kept, age, flight, futures, fetches, seen, mine, got>>

(* execute under the lock: a failure after hits keeps the hits.          *)
Store(c) ==
    /\ pc[c] = "store"
    /\ LET r == result[c]
           s == IF ~r.ok /\ kept.ok
                  THEN [kept EXCEPT !.failed = TRUE, !.n = r.n]
                  ELSE r
       IN /\ kept' = s
          /\ result' = [result EXCEPT ![c] = s]
    /\ pc' = [pc EXCEPT ![c] = "remove"]
    /\ UNCHANGED <<age, flight, futures, fetches, seen, mine, got, stale>>

(* share: set the future, then remove the key under the lock.            *)
Remove(c) ==
    /\ pc[c] = "remove"
    /\ futures' = [futures EXCEPT ![mine[c]] = result[c]]
    /\ flight' = 0
    /\ got' = [got EXCEPT ![c] = result[c]]
    /\ pc' = [pc EXCEPT ![c] = "back"]
    /\ UNCHANGED <<kept, age, fetches, seen, mine, result, stale>>

Wait(c) ==
    /\ pc[c] = "wait"
    /\ futures[mine[c]].n /= 0
    /\ got' = [got EXCEPT ![c] = futures[mine[c]]]
    /\ pc' = [pc EXCEPT ![c] = "back"]
    /\ UNCHANGED <<kept, age, flight, futures, fetches, seen, mine, result,
                   stale>>

Back(c) ==
    /\ pc[c] = "back"
    /\ pc' = [pc EXCEPT ![c] = "idle"]
    /\ UNCHANGED <<kept, age, flight, futures, fetches, seen, mine, result,
                   got, stale>>

(* The clock passes the age of every kept snapshot.                      *)
Expire ==
    /\ age < fetches
    /\ age' = fetches
    /\ UNCHANGED <<kept, flight, futures, fetches, pc, seen, mine, result,
                   got, stale>>

Next ==
    \/ \E c \in Callers :
        Read(c) \/ Decide(c) \/ Share(c) \/ Lead(c) \/ Store(c) \/ Remove(c)
        \/ Wait(c) \/ Back(c)
    \/ Expire

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------

(* At most one fetch of the key runs.                                    *)
Single == Cardinality({c \in Callers : pc[c] \in {"lead", "store"}}) <= 1

(* A caller gets hits whenever a search ever returned hits before it    *)
(* asked: a failed refresh does not hide them.                           *)
KeepsHits == \A c \in Callers :
    (pc[c] = "back" /\ seen[c].ok) => got[c].ok

(* A fetch starts only when the kept snapshot is stale.                  *)
NoWaste == stale = 0
=============================================================================
