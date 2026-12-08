----------------------------- MODULE MemoHeld -----------------------------
(***************************************************************************)
(* held (scholarfs/nodes/held.py): a paper directory from memory while    *)
(* the stat marks of its inputs are those of the build.                    *)
(*                                                                         *)
(* One input file.  A writer replaces it (scholarfs/disk/replace.py): a    *)
(* new inode takes the new content, and the rename frees the old inode,    *)
(* which a later file can get again.  The kernel stamps ctime and mtime    *)
(* from a coarse clock that ticks.  A reader takes the marks, reads the    *)
(* content (the build), and keeps both; later it returns the kept build    *)
(* when the marks are equal.                                               *)
(*                                                                         *)
(* Fixed = TRUE keeps a build only when the file changed in an earlier     *)
(* tick than the marks: a later change then has a later ctime.             *)
(***************************************************************************)
EXTENDS Naturals

CONSTANTS Inodes, Sizes, MaxTick, MaxWrites, Fixed

VARIABLES
    tick,       \* the coarse kernel clock
    file,       \* [ino, ctime, size, data]
    free,       \* the free inode numbers
    writes,     \* the content version
    pc,         \* reader: "idle", "built", "check"
    marks,      \* the marks the reader took
    build,      \* the content the reader built from
    memo        \* the kept build: [on, marks, data]

vars == <<tick, file, free, writes, pc, marks, build, memo>>


Marks(f) == [ino |-> f.ino, ctime |-> f.ctime, size |-> f.size]

Init ==
    /\ tick = 0
    /\ \E i \in Inodes, s \in Sizes :
        /\ file = [ino |-> i, ctime |-> 0, size |-> s, data |-> 0]
        /\ free = Inodes \ {i}
    /\ writes = 0
    /\ pc = "idle" /\ marks = Marks(file) /\ build = 0
    /\ memo = [on |-> FALSE, marks |-> Marks(file), data |-> 0]

Tick ==
    /\ tick < MaxTick
    /\ tick' = tick + 1
    /\ UNCHANGED <<file, free, writes, pc, marks, build, memo>>

(* replace(): mkstemp takes a free inode; the rename frees the old one.  *)
Replace ==
    /\ writes < MaxWrites
    /\ \E i \in free, s \in Sizes :
        /\ file' = [ino |-> i, ctime |-> tick, size |-> s, data |-> writes + 1]
        /\ free' = (free \ {i}) \cup {file.ino}
    /\ writes' = writes + 1
    /\ UNCHANGED <<tick, pc, marks, build, memo>>

(* held, on a miss: marks, then the build.                               *)
Mark ==
    /\ pc = "idle"
    /\ marks' = Marks(file)
    /\ pc' = "built"
    /\ UNCHANGED <<tick, file, free, writes, build, memo>>

Build ==
    /\ pc = "built"
    /\ build' = file.data
    /\ memo' = [on |-> ~(Fixed /\ marks.ctime >= tick), marks |-> marks,
                 data |-> file.data]
    /\ pc' = "idle"
    /\ UNCHANGED <<tick, file, free, writes, marks>>

(* held, on a hit: the kept build, when the marks are equal now.         *)
Hit ==
    /\ pc = "idle"
    /\ memo.on
    /\ memo.marks = Marks(file)
    /\ build' = memo.data
    /\ pc' = "check"
    /\ UNCHANGED <<tick, file, free, writes, marks, memo>>

Checked ==
    /\ pc = "check"
    /\ pc' = "idle"
    /\ UNCHANGED <<tick, file, free, writes, marks, build, memo>>

Next == Tick \/ Replace \/ Mark \/ Build \/ Hit \/ Checked

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------

(* A build that held would return from memory now is the content of    *)
(* the file now.                                                         *)
Current == (memo.on /\ memo.marks = Marks(file)) => memo.data = file.data
=============================================================================
