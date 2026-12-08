---------------------------- MODULE StoreCommit ----------------------------
(***************************************************************************)
(* Store.commit, recover, trim and scan (scholarfs/state).                 *)
(*                                                                         *)
(* A commit appends its events to history.jsonl (one write, then fsync),   *)
(* then replaces library.json.  Each step can fail with an exception, and  *)
(* the process can crash at any point.  A mount recovers the state from    *)
(* library.json and replays the events above its revision.                 *)
(*                                                                         *)
(* A change is a distinct number; a state is the sequence of the changes   *)
(* applied to it.  history.jsonl is a sequence of complete lines, each an  *)
(* event or garbage, and "tail" says whether it ends in an unterminated    *)
(* fragment.  Bytes appended after a fragment join it into one garbage     *)
(* line.                                                                   *)
(*                                                                         *)
(* Fixed = FALSE models the code before the fix.  Fixed = TRUE models     *)
(* the fix: the store knows the committed size of history.jsonl and       *)
(* writes each commit at that offset, after cutting whatever follows it;   *)
(* a failed write is cut back.  A commit is done once its events are       *)
(* synced; a failed replace of library.json only leaves the file behind,   *)
(* and the next commit writes it first.                                    *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS K, MaxCrash, MaxFail, Fixed

Garbage == [kind |-> "garbage"]
Ev(r, i, c) == [kind |-> "event", rev |-> r, id |-> i, chg |-> c]
Empty == [rev |-> 0, st |-> <<>>, last |-> 0]

VARIABLES
    log, tail,      \* history.jsonl
    lib,            \* library.json
    mem,            \* Store.state
    pc,             \* "idle", "append", "replace", "down"
    draft, lines,   \* the commit in progress
    size,           \* Store.size: the lines that hold committed events
    next,           \* the next unused change
    acked,          \* changes whose commit returned
    refused,        \* changes whose commit raised with nothing kept
    unsure,         \* changes whose commit raised or crashed undecided
    crashes, fails,
    broken,         \* a mount stopped with LibraryError
    verdict         \* the result of the last recovery check

vars == <<log, tail, lib, mem, pc, draft, lines, size, next, acked, refused,
          unsure, crashes, fails, broken, verdict>>

Range(s) == {s[i] : i \in DOMAIN s}

(* Append the lines ls to (l, t): the first line joins a fragment.         *)
Write(l, t, ls) ==
    IF Len(ls) = 0 THEN l
    ELSE IF t THEN l \o <<Garbage>> \o Tail(ls) ELSE l \o ls

(* The file that a write of the first k lines leaves, with a fragment    *)
(* of the next when t: before the fix at the end of the file, after the  *)
(* fix at the committed size.                                            *)
Base == IF Fixed THEN SubSeq(log, 1, size) ELSE log
BaseTail == IF Fixed THEN FALSE ELSE tail
Part(k) == Write(Base, BaseTail, SubSeq(lines, 1, k))
PartTail(k, t) == IF k = 0 THEN BaseTail \/ t ELSE t

IsEvent(e) == e.kind = "event"

(* scan: garbage before the last complete line stops the mount.          *)
Unreadable(l) == \E i \in 1..(Len(l) - 1) : l[i].kind = "garbage"
Torn(l, t) == t \/ (Len(l) > 0 /\ l[Len(l)].kind = "garbage")

(* recover: apply, in file order, every event above the revision of     *)
(* library.json as it was loaded.                                        *)
RECURSIVE Apply(_, _)
Apply(s, evs) ==
    IF evs = <<>> THEN s
    ELSE LET e == Head(evs)
         IN Apply([rev |-> e.rev, st |-> s.st \o <<e.chg>>,
                   last |-> IF e.id > s.last THEN e.id ELSE s.last], Tail(evs))

Replay(s, evs) == Apply(s, SelectSeq(evs, LAMBDA e : e.rev > s.rev))

(* trim: on a torn tail, keep only events at or below the written       *)
(* revision, and cut the file after the last of them.                    *)
Kept(l, t, r) ==
    LET evs == SelectSeq(l, IsEvent)
    IN IF Torn(l, t) THEN SelectSeq(evs, LAMBDA e : e.rev <= r) ELSE evs

RECURSIVE LastAt(_, _, _)
LastAt(l, r, i) ==
    IF i = 0 THEN 0
    ELSE IF IsEvent(l[i]) /\ l[i].rev <= r THEN i ELSE LastAt(l, r, i - 1)

Trimmed(l, t, r) ==
    IF Torn(l, t) THEN SubSeq(l, 1, LastAt(l, r, Len(l))) ELSE l

Recovered(l, t, s) == Replay(s, Kept(l, t, s.rev))

Ids(l) == LET evs == SelectSeq(l, IsEvent) IN [i \in DOMAIN evs |-> evs[i].id]

Changes == Range([k \in 1..Len(lines) |-> lines[k].chg])

-----------------------------------------------------------------------------

Init ==
    /\ log = <<>> /\ tail = FALSE
    /\ lib = Empty /\ mem = Empty
    /\ pc = "idle" /\ draft = Empty /\ lines = <<>>
    /\ size = 0
    /\ next = 1
    /\ acked = {} /\ refused = {} /\ unsure = {}
    /\ crashes = 0 /\ fails = 0
    /\ broken = FALSE /\ verdict = "ok"

(* After the fix, a commit first writes library.json when it is behind;  *)
(* when that fails, the commit raises before it plans.                   *)
CatchUp ==
    /\ Fixed /\ pc = "idle" /\ lib.rev < mem.rev
    /\ \/ lib' = mem /\ fails' = fails
       \/ fails < MaxFail /\ fails' = fails + 1 /\ lib' \in {lib, mem}
    /\ UNCHANGED <<log, tail, mem, pc, draft, lines, size, next, acked,
                   refused, unsure, crashes, broken, verdict>>

(* Store.commit takes the mutex and plans n changes.                     *)
Begin(n) ==
    /\ pc = "idle"
    /\ Fixed => lib.rev = mem.rev
    /\ next + n - 1 <= K
    /\ LET chs == [k \in 1..n |-> next + k - 1]
       IN /\ draft' = [rev |-> mem.rev + 1, st |-> mem.st \o chs,
                       last |-> mem.last + n]
          /\ lines' = [k \in 1..n |-> Ev(mem.rev + 1, mem.last + k, chs[k])]
    /\ next' = next + n
    /\ pc' = "append"
    /\ UNCHANGED <<log, tail, lib, mem, size, acked, refused, unsure,
                   crashes, fails, broken, verdict>>

AppendOk ==
    /\ pc = "append"
    /\ log' = Part(Len(lines)) /\ tail' = FALSE
    /\ size' = Len(Part(Len(lines)))
    /\ pc' = "replace"
    /\ UNCHANGED <<lib, mem, draft, lines, next, acked, refused, unsure,
                   crashes, fails, broken, verdict>>

(* The write stops after k complete lines and part of the next, or all   *)
(* lines are written and fsync fails; the commit raises.  Before the fix *)
(* the bytes stay.  After the fix the file is cut back to the committed  *)
(* size; when that cut fails too, the bytes stay and the outcome is      *)
(* unknown.  After the fix, the cut before the write can fail as well,   *)
(* which leaves the file as it was.                                      *)
AppendFails ==
    /\ pc = "append" /\ fails < MaxFail
    /\ fails' = fails + 1
    /\ pc' = "idle"
    /\ \/ \E k \in 0..Len(lines), t \in BOOLEAN :
            /\ (k = Len(lines)) <=> ~t
            /\ \/ /\ ~Fixed
                  /\ log' = Part(k) /\ tail' = PartTail(k, t)
                  /\ refused' = refused \cup Changes
                  /\ unsure' = unsure
               \/ /\ Fixed
                  /\ log' = Base /\ tail' = FALSE
                  /\ refused' = refused \cup Changes
                  /\ unsure' = unsure
               \/ /\ Fixed
                  /\ log' = Part(k) /\ tail' = PartTail(k, t)
                  /\ unsure' = unsure \cup Changes
                  /\ refused' = refused
       \/ /\ Fixed
          /\ UNCHANGED <<log, tail>>
          /\ refused' = refused \cup Changes
          /\ unsure' = unsure
    /\ UNCHANGED <<lib, mem, draft, lines, size, next, acked, crashes, broken,
                   verdict>>

Done ==
    /\ mem' = draft
    /\ acked' = acked \cup Changes
    /\ pc' = "idle"
    /\ UNCHANGED <<log, tail, draft, lines, size, next, refused, unsure,
                   crashes, broken, verdict>>

ReplaceOk ==
    /\ pc = "replace"
    /\ lib' = draft
    /\ fails' = fails
    /\ Done

(* replace() fails before the rename (library.json unchanged) or after it *)
(* (the folder fsync).  Before the fix the commit raises.  After the fix  *)
(* the commit is done.                                                   *)
ReplaceFails ==
    /\ pc = "replace" /\ fails < MaxFail
    /\ fails' = fails + 1
    /\ \E renamed \in BOOLEAN :
        /\ lib' = IF renamed THEN draft ELSE lib
        /\ IF Fixed
             THEN Done
             ELSE /\ pc' = "idle"
                  /\ refused' = refused \cup Changes
                  /\ UNCHANGED <<log, tail, mem, draft, lines, size, next,
                                 acked, unsure, crashes, broken, verdict>>

(* A crash; during an append, any prefix of the lines may be on disk,    *)
(* and after the fix the cut may not have happened yet.                  *)
Crash ==
    /\ pc /= "down" /\ crashes < MaxCrash
    /\ \/ /\ pc = "append"
          /\ \E k \in 0..Len(lines), t \in BOOLEAN :
                /\ log' = Part(k)
                /\ tail' = PartTail(k, t)
       \/ UNCHANGED <<log, tail>>
    /\ unsure' = IF pc \in {"append", "replace"} THEN unsure \cup Changes
                 ELSE unsure
    /\ crashes' = crashes + 1
    /\ pc' = "down"
    /\ UNCHANGED <<lib, mem, draft, lines, size, next, acked, refused, fails,
                   broken, verdict>>

(* A clean unmount: the process ends between commits.                    *)
Unmount ==
    /\ pc = "idle" /\ crashes < MaxCrash
    /\ crashes' = crashes + 1
    /\ pc' = "down"
    /\ UNCHANGED <<log, tail, lib, mem, draft, lines, size, next, acked,
                   refused, unsure, fails, broken, verdict>>

Check(s) ==
    LET have == Range(s.st)
    IN IF ~(acked \subseteq have) THEN "lost an acknowledged change"
       ELSE IF have \cap refused /= {} THEN "a refused change came back"
       ELSE IF Cardinality(have) /= Len(s.st) THEN "a change applied twice"
       ELSE "ok"

Recover ==
    /\ pc = "down" /\ ~broken
    /\ IF Unreadable(log)
         THEN /\ broken' = TRUE
              /\ UNCHANGED <<log, tail, lib, mem, pc, acked, unsure, size,
                             verdict>>
         ELSE LET s == Recovered(log, tail, lib)
                  l == Trimmed(log, tail, lib.rev)
              IN /\ log' = l
                 /\ tail' = FALSE
                 /\ size' = Len(l)
                 /\ lib' = s /\ mem' = s
                 /\ verdict' = Check(s)
                 /\ acked' = Range(s.st)
                 /\ unsure' = unsure \ Range(s.st)
                 /\ pc' = "idle"
                 /\ broken' = FALSE
    /\ UNCHANGED <<draft, lines, next, refused, crashes, fails>>

Next ==
    \/ CatchUp
    \/ \E n \in 1..2 : Begin(n)
    \/ AppendOk \/ AppendFails
    \/ ReplaceOk \/ ReplaceFails
    \/ Crash \/ Unmount \/ Recover

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------

Mountable == ~broken
Agreement == verdict = "ok"
UniqueIds == LET ids == Ids(log) IN Cardinality(Range(ids)) = Len(ids)

(* Between commits, with no bytes past the committed size, a mount now  *)
(* would recover exactly the state in memory.                            *)
DiskMatchesMemory ==
    (pc = "idle" /\ Len(log) = size /\ ~tail /\ ~Unreadable(log)) =>
        Recovered(log, tail, lib).st = mem.st
=============================================================================
