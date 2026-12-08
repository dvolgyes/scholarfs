----------------------------- MODULE JobQueue -----------------------------
(***************************************************************************)
(* Queue and Planner (scholarfs/jobs): one planner thread runs the jobs,   *)
(* and filesystem threads add them.                                        *)
(*                                                                         *)
(* Queue.add takes the lock, adds the names that have no slot and saves,   *)
(* then wakes the planner for each.  Queue.perform runs a job; a success   *)
(* removes its slot, a failure counts an attempt and plans a retry until   *)
(* ATTEMPTS.  Every save replaces data/jobs.json and can raise.  A job     *)
(* makes a file exist; a name is wanted while its file is missing.         *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Names, ATTEMPTS, MaxAdds, SaveCanFail, Deletes, Fixed

VARIABLES
    slots,      \* name -> attempts, for the names in the queue
    due,        \* Planner.due
    waking,     \* names that Queue.add saved but has not woken yet
    worker,     \* the planner thread: [pc, name]
    file,       \* the names whose file exists
    adds,       \* the number of add calls
    owed        \* names added since their file was last written

vars == <<slots, due, waking, worker, file, adds, owed>>

Queued == DOMAIN slots
Exhausted(n) == n \in Queued /\ slots[n] >= ATTEMPTS

Init ==
    /\ slots = [n \in {} |-> 0]
    /\ due = {}
    /\ waking = {}
    /\ worker = [pc |-> "take", name |-> "none"]
    /\ file = {}
    /\ adds = 0
    /\ owed = {}

Put(f, n, v) == [m \in DOMAIN f \cup {n} |-> IF m = n THEN v ELSE f[m]]
Drop(f, n) == [m \in DOMAIN f \ {n} |-> f[m]]

(* Queue.add([n]) under the lock, for a name whose file is missing.      *)
AddLocked(n) ==
    /\ adds < MaxAdds
    /\ n \notin file
    /\ adds' = adds + 1
    /\ owed' = owed \cup {n}
    /\ IF n \notin Queued
         THEN /\ slots' = Put(slots, n, 0)
              /\ waking' = waking \cup {n}
         ELSE UNCHANGED <<slots, waking>>
    /\ UNCHANGED <<due, worker, file>>

(* Queue.add after the lock: Planner.wake.                               *)
Wake(n) ==
    /\ n \in waking
    /\ waking' = waking \ {n}
    /\ due' = due \cup {n}
    /\ UNCHANGED <<slots, worker, file, adds, owed>>

(* Another process deletes the file of a positive paper, when Deletes.   *)
Lose(n) ==
    /\ Deletes
    /\ adds < MaxAdds
    /\ n \in file
    /\ file' = file \ {n}
    /\ adds' = adds + 1
    /\ UNCHANGED <<slots, due, waking, worker, owed>>

(* Planner.take: some due name; time is abstract.                        *)
Take ==
    /\ worker.pc = "take"
    /\ \E n \in due :
        /\ due' = due \ {n}
        /\ worker' = [pc |-> "run", name |-> n]
    /\ UNCHANGED <<slots, waking, file, adds, owed>>

(* work(name) returns after it wrote the file.                           *)
Succeed ==
    /\ worker.pc = "run"
    /\ file' = file \cup {worker.name}
    /\ worker' = [worker EXCEPT !.pc = "done"]
    /\ owed' = owed \ {worker.name}
    /\ UNCHANGED <<slots, due, waking, adds>>

(* Queue.perform after the work: the slot goes under the lock.           *)
Pop ==
    /\ worker.pc = "done"
    /\ slots' = Drop(slots, worker.name)
    /\ worker' = [worker EXCEPT !.pc = "take"]
    /\ UNCHANGED <<file, due, waking, adds, owed>>

(* Queue.fail under the lock; when the save raises, the exception leaves *)
(* perform before Planner.later.  After the fix, Planner.later runs in a *)
(* "finally" clause, so a failed save plans the retry too.               *)
Fail ==
    /\ worker.pc = "run"
    /\ LET n == worker.name
           a == (IF n \in Queued THEN slots[n] ELSE 0) + 1
       IN /\ slots' = Put(slots, n, a)
          /\ \/ worker' = [worker EXCEPT !.pc = IF a < ATTEMPTS THEN "later"
                                                 ELSE "take"]
             \/ /\ SaveCanFail
                /\ worker' = [worker EXCEPT !.pc = IF Fixed /\ a < ATTEMPTS
                                                 THEN "later" ELSE "take"]
    /\ UNCHANGED <<due, waking, file, adds, owed>>

Later ==
    /\ worker.pc = "later"
    /\ due' = due \cup {worker.name}
    /\ worker' = [worker EXCEPT !.pc = "take"]
    /\ UNCHANGED <<slots, waking, file, adds, owed>>

Next ==
    \/ \E n \in Names : AddLocked(n) \/ Wake(n) \/ Lose(n)
    \/ Take \/ Succeed \/ Pop \/ Fail \/ Later

Spec == Init /\ [][Next]_vars /\ WF_vars(Take) /\ WF_vars(Later) /\ WF_vars(Pop)
        /\ WF_vars(\E n \in Names : Wake(n))
        /\ SF_vars(Succeed)

-----------------------------------------------------------------------------

Running(n) == worker.pc \in {"run", "done", "later"} /\ worker.name = n

(* Every queued job is planned, running, about to be planned, or has    *)
(* used all its attempts.                                                *)
Planned ==
    \A n \in Queued :
        n \in due \/ n \in waking \/ Running(n) \/ Exhausted(n)

(* The planner never holds a job that has no slot.                       *)
Owned == \A n \in due : n \in Queued

(* A name added since its file was last written keeps a slot.          *)
Kept == \A n \in owed : n \in Queued

(* Every wanted file eventually exists, unless its job used all its     *)
(* attempts.                                                             *)
Served == \A n \in Names :
    (n \in owed) ~> (n \notin owed \/ Exhausted(n))
=============================================================================
