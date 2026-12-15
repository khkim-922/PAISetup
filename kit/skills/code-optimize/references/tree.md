# The tree — how a tree lane draws one unit

A tree lane reads one unit and draws two trees of its pieces: the tree as it stands, with a verdict per piece, and the goal
tree that subtracts. You change no code and no instruction text; you write only the tree document your envelope names. The
person and the parent read the tree instead of the code, so write it in words a reader who never opens the code follows —
one sentence per piece, its purpose first.

## 1. Order of work

1. **Draw the skeleton** with the skill's `scripts/tree.py` (its `--help` gives the call) from the code graph at
   `<repo root>/graphify-out/graph.json`. When it says the graph is missing or stale, run the update command it prints and say
   so. Entries, call chains, pieces nothing calls, and what lies outside the graph come from it — do not redraw calls by hand.
2. **Read every function body.** A head comment and a function list are enough to invent a sentence; the body shows which
   lines do which job.
3. **Write each piece** in the form of §2.
4. **Write the promises table** — text, file names, patterns and fields the graph cannot see, by writer and reader (the
   skeleton's outside-the-graph lines and `rg --hidden -w`).
5. **Draw the goal tree** — the same form with the marks of §4.
6. **Write what stays and what you could not decide.**

## 2. One piece

```
- **<number> <job name> `<code name>`** `<file>:<first>-<last>` (<n> lines — only when long)
  - job: <one sentence — what it is for comes first>
  - outside: <file · process · network · another module · another unit · words to a person · shared in-memory state · none>
  - verdict: <word> — <for several jobs, ① ② … with each job's line range>
  - fingers
    - <pieces below>
```

- **Number** — dotted per hand layer (1 → 1.3 → 1.3.2), so a reader can say "split 1.3.2". It lives only in this tree.
- **When one sentence will not form**, write "job: does not fit one sentence" and split it in the verdict — never a chained
  sentence ("does … and … and …").
- Short fingers may be one table (group · finger · outside · verdict). A piece called from several places is unfolded at its
  first place; later places point back ("↑ 3.4").
- Put the commit the skeleton came from at the head of the tree.

| Verdict | Meaning | Write with it |
|---|---|---|
| **one job** | its job fits one sentence and it touches one outside (or none) | — |
| **several jobs** | its job does not fit one sentence | ① ② … each job and its lines |
| **pass-through** | it only hands what it got down to another piece | what it passes |
| **misplaced** | one job, but another hand's or the base's | where it belongs and why (others borrow it · its owner is elsewhere) |

Two side marks — **one fact, two places** (the same rule, sentence or write in two places — name both) · **model** (a piece
that fits the stop rules well enough for others to copy).

## 3. Rulers — splitting and stopping

1. **One job** — a piece holds what changes together, so the next change touches one piece (code rule [Hands and Fingers]).
   Write its job in one sentence: if the sentence needs "and", or two parts of the body change for different reasons, they
   are two jobs — split. Cut only at a seam: each new piece is named by what it does, not as a part or a "helper".
2. **One outside** — stop when one job touches one outside. Several outsides of the same kind count as one.
3. **Pass-through goes** — a wrapper that only re-raises one exception or adds one phrase is removed.
4. **Merge before you split** — the same judgment or the same write in two places is one, by the same-fact test ("if one copy
   changes, must the other change too?"); different frames over one fact keep their frames and share the fact.
5. **Count apart from words** — a piece that computes a state and a piece that turns that state into words are two; the word
   piece takes the state and reads no file or process. More condition branches than answers is the sign that a "compute the
   state once" finger is missing (code rule [State Over Event]).
6. **What two hands borrow lives in the base** — under neither hand.
7. **Files come last** — once the tree stands, bundle each hand (or the base) into a file; a file name in the tree is an example.
8. **Depth** — keep the surface shallow (the layers a caller reads and calls: instruction text → command, a unit calling a
   unit); split the inside until each piece is one job. No numeric limits.

## 4. Marks — the goal tree

| Mark | Meaning |
|---|---|
| **split** | several jobs become fingers — the jobs inside a function are divided |
| **move** | the job stays, its place changes. Moving is not splitting: a piece marked only "move" that does several jobs means the tree is unfinished |
| **merge** | two copies become one — say which copy stays |
| **drop** | pass-through pieces and code nothing reaches go (with the sweep row or your own search) |
| **new finger** | one place that computes what several places now compute each — list every place that will use it; done means none of them computes it itself any more |
| **to base** | a hand copy that belongs to the shared base — mark the copy, do not design the base's interface |
| **keep** | untouched |
| **candidate** | a split or a new unit worth considering — not decided; give the reason and what it costs |

When marks clash on one piece — "keep" on the piece, and "merge" · "new finger" · "the only place" on a job it does — the mark
that names one copy wins; "keep" covers the rest of the piece.

## 5. The tree document

A full run writes all eight parts. A small run writes only the goal tree's changed pieces with their marks and evidence (part 3)
and what stays (part 7); a middle run adds the texts (part 4) and what subtracts (part 6).

1. **One line** — what this unit does for the one who calls it.
2. **Tree as it stands** — §2 pieces with verdicts, from entries down. Spend words where the verdict is not "one job": a subtree
   whose pieces all stand as one job is one line with its count; detail goes to pieces that do several jobs, only pass things
   on, sit in the wrong place, or hold a fact that lives in two places.
3. **Goal tree** — §4 marks, one sentence per changed piece, each with its evidence (sweep row, search, or the two places). A
   finding you could not hold against the code goes under "unverified" in part 8, not on the tree.
4. **Texts** — the instruction text and each reference text the caller is told to open, in groups of lines with bytes: **keep**
   (what the code cannot know: when to call · judgment · what only a person does · measured facts · how to choose) · **drop — a
   lower layer already says it** (name the help text, answer or next-step line, and that the same reader gets it on the same
   path) · **tail** (a reason, repeat or caveat hanging after what the line had to say) · **belongs to the bundle** (text that
   is no unit's job — it goes to the place the whole bundle reads, rebuilt there in order, not pasted).
5. **The caller's path** — for the two to four most frequent requests: calls made and texts read now, and after the goal tree.
   Count, do not guess.
6. **What subtracts** — code lines, text bytes and calls per item of 3 and 4, with how you counted (an estimate says so). A
   change that adds lines is allowed only where it removes more elsewhere — say where. Splitting is not such a change — it
   buys a seam, not fewer lines; count it apart (the skill's 「끝은 줄었나다」).
7. **What stays** — names others read: commands, flags, exit values, line heads, file fields, state words — each with its
   reader (`rg --hidden` across the repository, the checks, an installer in a sibling repository).
8. **What you could not decide** — where the rulers do not decide, with your reading. These go to the parent, not the person.
