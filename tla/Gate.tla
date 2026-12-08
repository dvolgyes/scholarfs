------------------------------- MODULE Gate -------------------------------
(***************************************************************************)
(* Gate (scholarfs/net/gate.py): the admission of the requests of one      *)
(* provider.                                                               *)
(*                                                                         *)
(* Each thread makes Rounds requests.  Gate.enter counts an urgent         *)
(* request, waits while pause() is not 0, uncounts it in "finally" with    *)
(* notify_all, then takes a slot and moves "start" one interval on.  The   *)
(* body sends the request; the exit frees the slot with notify_all.        *)
(*                                                                         *)
(* Time is a number that moves on while threads wait.  A wait without a   *)
(* timeout ends only by a notify; a timed wait also ends when its time     *)
(* comes; any wait can end spuriously.                                     *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Threads, Urgent, Slots, Interval, Rounds, Deadlines

NoTime == 1000

VARIABLES
    now, start, busy, urgent,
    pc,         \* thread -> "idle", "check", "wait", "body", "gone"
    until,      \* thread -> the end of a timed wait, or NoTime
    deadline,   \* thread -> the deadline of the request, or NoTime
    rounds      \* thread -> the requests made

vars == <<now, start, busy, urgent, pc, until, deadline, rounds>>

Max(a, b) == IF a > b THEN a ELSE b
Min(a, b) == IF a < b THEN a ELSE b

(* Gate.pause, with NoTime for None.                                     *)
Pause(t) ==
    IF busy >= Slots \/ (t \notin Urgent /\ urgent > 0) THEN NoTime
    ELSE IF start > now THEN start - now ELSE 0

Init ==
    /\ now = 0 /\ start = 0 /\ busy = 0 /\ urgent = 0
    /\ pc = [t \in Threads |-> "idle"]
    /\ until = [t \in Threads |-> NoTime]
    /\ deadline = [t \in Threads |-> NoTime]
    /\ rounds = [t \in Threads |-> 0]

(* Gate.enter: count an urgent request and pick a deadline.              *)
Enter(t) ==
    /\ pc[t] = "idle" /\ rounds[t] < Rounds
    /\ \E d \in IF t \in Deadlines THEN {now + 1, now + 2} ELSE {NoTime} :
        deadline' = [deadline EXCEPT ![t] = d]
    /\ urgent' = urgent + (IF t \in Urgent THEN 1 ELSE 0)
    /\ rounds' = [rounds EXCEPT ![t] = @ + 1]
    /\ pc' = [pc EXCEPT ![t] = "check"]
    /\ UNCHANGED <<now, start, busy, until>>

(* notify_all: every waiter checks again.                                *)
Notify(p) == [t \in Threads |-> IF p[t] = "wait" THEN "check" ELSE p[t]]

(* One pass of the while loop, under the lock.  Leaving the loop, with a *)
(* slot or with the deadline error, runs the "finally" clause:           *)
(* notify_all.                                                           *)
Check(t) ==
    /\ pc[t] = "check"
    /\ LET p == Pause(t)
           left == IF deadline[t] = NoTime THEN NoTime ELSE deadline[t] - now
       IN IF p = 0
            THEN /\ urgent' = urgent - (IF t \in Urgent THEN 1 ELSE 0)
                 /\ busy' = busy + 1
                 /\ start' = Max(start, now) + Interval
                 /\ pc' = [Notify(pc) EXCEPT ![t] = "body"]
                 /\ until' = until
          ELSE IF deadline[t] /= NoTime /\ deadline[t] <= now
            THEN /\ urgent' = urgent - (IF t \in Urgent THEN 1 ELSE 0)
                 /\ pc' = [Notify(pc) EXCEPT ![t] = "idle"]
                 /\ UNCHANGED <<busy, start, until>>
            ELSE /\ pc' = [pc EXCEPT ![t] = "wait"]
                 /\ LET w == Min(p, left)
                    IN until' = [until EXCEPT ![t] =
                                   IF w = NoTime THEN NoTime ELSE now + w]
                 /\ UNCHANGED <<busy, start, urgent>>
    /\ UNCHANGED <<now, deadline, rounds>>


Exit(t) ==
    /\ pc[t] = "body"
    /\ busy' = busy - 1
    /\ pc' = [Notify(pc) EXCEPT ![t] = "idle"]
    /\ UNCHANGED <<now, start, urgent, until, deadline, rounds>>

(* A timed wait ends when its time comes.                                *)
Timeout(t) ==
    /\ pc[t] = "wait" /\ until[t] <= now
    /\ pc' = [pc EXCEPT ![t] = "check"]
    /\ UNCHANGED <<now, start, busy, urgent, until, deadline, rounds>>

Spurious(t) ==
    /\ pc[t] = "wait"
    /\ pc' = [pc EXCEPT ![t] = "check"]
    /\ UNCHANGED <<now, start, busy, urgent, until, deadline, rounds>>

(* Time moves on while a thread is in a timed wait.                      *)
Tick ==
    /\ \E t \in Threads : pc[t] = "wait" /\ until[t] /= NoTime
    /\ \A t \in Threads : pc[t] = "wait" => until[t] > now
    /\ now' = now + 1
    /\ UNCHANGED <<start, busy, urgent, pc, until, deadline, rounds>>

Done ==
    /\ \A t \in Threads : pc[t] = "idle" /\ rounds[t] = Rounds
    /\ UNCHANGED vars

Next ==
    \/ \E t \in Threads :
        Enter(t) \/ Check(t) \/ Exit(t) \/ Timeout(t) \/ Spurious(t)
    \/ Tick
    \/ Done

Fairness == \A t \in Threads :
    WF_vars(Enter(t)) /\ WF_vars(Check(t)) /\ WF_vars(Exit(t))
    /\ SF_vars(Timeout(t))

Spec == Init /\ [][Next]_vars /\ Fairness /\ SF_vars(Tick)

-----------------------------------------------------------------------------

Waiting == {t \in Threads : pc[t] \in {"check", "wait"}}

Capacity == busy <= Slots /\ busy = Cardinality({t \in Threads : pc[t] = "body"})

Counted == urgent = Cardinality(Waiting \cap Urgent)

(* No background request starts while an urgent one waits.               *)
Priority == [][\A t \in Threads \ Urgent :
    (pc[t] = "check" /\ pc'[t] = "body") => Waiting \cap Urgent = {}]_vars

(* Every request ends: it gets a slot or gives up at its deadline.       *)
Progress == \A t \in Threads : (pc[t] = "check") ~> (pc[t] \in {"body", "idle"})

Finishes == <>(\A t \in Threads : rounds[t] = Rounds /\ pc[t] = "idle")
=============================================================================
