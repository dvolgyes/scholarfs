# TLA+ models of scholarfs

These models check the concurrency and crash behavior of five parts of scholarfs with the TLC model checker. Each model
is a small abstraction of the code that its header names. A model checks only the behavior that it states, within the
bounds of its `.cfg` file.

## Tools

The models were checked with TLC 1.8.0 (`tla2tools.jar` from the `v1.8.0` release of `tlaplus/tlaplus` on GitHub). The
SHA-256 of that jar is `28db9aefb82351b746c3d87cfab58a9c82ae704ebcc9ee7544b79e68462d6f1b`. TLC needs Java 11 or later.

Parse a model:

```sh
java -cp tla2tools.jar tla2sany.SANY StoreCommit.tla
```

Check a model with its configuration, from this directory:

```sh
java -cp tla2tools.jar tlc2.TLC -noGenerateSpecTE -workers 8 -config StoreCommit.cfg StoreCommit.tla
```

TLC stops at the first violation, so a check of several invariants reports only one of them.

## Models

| Model | Code | What it checks |
| -- | -- | -- |
| `StoreCommit` | `state/store.py`, `disk/extend.py`, `state/recover.py`, `state/trim.py`, `state/scan.py` | Commits with partial writes, failed fsyncs, failed replacements of `library.json`, crashes and remounts. `Mountable`: a mount never meets an unreadable line before the last one. `Agreement`: a mount recovers every returned commit and no refused one. `UniqueIds`: event IDs never repeat. `DiskMatchesMemory`: between commits, a mount would recover the state in memory. |
| `JobQueue` | `jobs/queue.py`, `jobs/planner.py` | Adds, runs, failures, retries and failed saves of `jobs.json`. `Planned`: every queued job is planned, running or out of attempts. `Owned`: the planner plans only queued jobs. `Kept` and `Served`: a job that was asked for after its file was written keeps a slot and eventually runs. |
| `Gate` | `net/gate.py` | Admission of urgent and background requests with slots, a start interval, deadlines, timeouts and spurious wakeups. `Capacity` and `Counted` are the counters. `Priority`: no background request starts while an urgent one waits. `Progress` and `Finishes`: every request starts or gives up at its deadline. |
| `SearchFlight` | `search/searches.py`, `net/flight.py` | Concurrent `get` calls of one search, with expiry and failed refreshes. `Single`: one fetch at a time. `KeepsHits`: a failed refresh does not hide earlier hits. `NoWaste`: a fetch starts only for a stale snapshot. |
| `MemoHeld` | `nodes/held.py`, `nodes/marks.py` | The in-memory paper directories against atomic replacements of an input that reuse inode numbers within one tick of a coarse file clock. `Current`: a kept build that `held` would return is the content of the file now. |

## The constant `Fixed`

`StoreCommit`, `JobQueue`, `SearchFlight` and `MemoHeld` have a constant `Fixed`. `Fixed = TRUE` models the code now,
and the configurations set it. `Fixed = FALSE` models the code before the fixes that these models found, and each such
check fails:

- `StoreCommit`: a failed write left bytes in `history.jsonl`, and a failed replacement of `library.json` left a refused
  commit that came back at the next mount and reused revisions and event IDs.
- `JobQueue`: a failed save skipped the plan of the retry, so the job stayed queued without a plan until the next mount.
- `SearchFlight`: a caller that shared a search after another run had ended ran the search again.
- `MemoHeld`: equal stat marks of different content gave a stale directory.

## Known behavior that the models show

`JobQueue` with `Deletes = TRUE` violates `Kept` and `Served`. The sequence is: a job writes its file, another process
deletes the file, `Queue.add` ignores the name because the job is still queued, and the job then leaves the queue. The
mount itself never deletes job output, and the next mount derives the jobs again, so the code keeps this behavior.

In `Gate`, the check with `Deadlines = {u2}` also passes; with that setting, a change that removes the notification when
a waiter gives up violates `Progress`.
