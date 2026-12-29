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
   skeleton's outside-the-graph lines and `rg --hidden -w`). When your envelope hands you a reading lane's report, its promises,
   caller's path and findings are your start: check the rows your tree leans on against the code, do not build the tables again — nor when you filled axis H yourself.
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

1. **A piece holds what changes together**, so the next change touches one piece (code rule [Hands and Fingers]). Write its job
   in one sentence: if the sentence needs "and", or two parts of the body change for different reasons, they are two jobs —
   split. Computing a state and putting that state into words are the commonest such pair: the word piece takes the state and
   reads no file or process. Cut only at a seam: each new piece is named by what it does, not as a part or a "helper".
2. **Every layer adds something of its own.** Stop splitting when one job touches one outside (several of the same kind count as
   one); a wrapper that only passes on, re-raises or adds a phrase goes. What a caller reads and calls stays shallow (instruction
   text → command, a unit calling a unit) because each layer there costs a reading; the inside goes as deep as rule 1 asks. No
   numeric limits.
3. **One fact has one place** — "if one copy changes, must the other change too?" Yes: merge before you split, and what two hands
   borrow lives in the base, under neither. Different frames over one fact keep their frames and share the fact. More condition
   branches than answers means the finger that computes the state once is missing (code rule [State Over Event]).
4. **Files come last** — once the tree stands, bundle each hand (or the base) into a file; a file name in the tree is an example.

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

A mark belongs to a job, not to a piece: "keep" on a piece covers the jobs no other mark names.

## 5. The tree document

A full run writes all eight parts. A smaller run writes the goal tree's changed pieces (part 3), what subtracts (part 6) and what
stays (part 7) — the texts (part 4) and the caller's path (part 5) when the symptom is there, and part 8 whenever something is
undecided or unverified.

1. **One line** — what this unit does for the one who calls it.
2. **Tree as it stands** — §2 pieces with verdicts, from entries down. Spend words where the verdict is not "one job": a subtree
   whose pieces all stand as one job is one line with its count; detail goes to pieces that do several jobs, only pass things
   on, sit in the wrong place, or hold a fact that lives in two places.
3. **Goal tree** — §4 marks, one sentence per changed piece, each with its evidence (sweep row, search, or the two places). A
   finding you could not hold against the code goes under "unverified" in part 8, not on the tree.
4. **Texts** — the instruction text, each reference text the caller is told to open, and every text the code hands to another
   model (a system prompt, a delegation sheet, a classifier's guide — a file or a string in the code), in groups of lines with
   bytes. A line stays when its reader can get what it says nowhere else on the same path: when to call · judgment · what only a
   person does · measured facts · how to choose. Verdicts: **keep** · **drop** — name who already says or does it: a lower layer
   (help text, answer, next-step line) or the code (it fills in what is left out, checks or strips it, says it at the moment it
   matters, or holds the names and numbers the line copies) · **tail** — what hangs after the line has said its
   thing: a repeat goes, a reason or caveat goes only when it is held elsewhere or measured · **measure** — the model probably does it unasked; name the question that would show it, the parent runs it and only the
   result drops the line · **bundle** — no unit's job; name the place the whole bundle reads, where it is rebuilt in order, not
   pasted.
5. **The caller's path** — for the two to four most frequent requests: calls made and texts read now, and after the goal tree.
   Count, do not guess.
6. **What subtracts** — code lines, text bytes and calls per item of 3 and 4, with how you counted (an estimate says so). Lines a
   split adds are counted apart: a split buys a seam, not fewer lines. Any other added line names the place that loses more.
7. **What stays** — names others read: commands, flags, exit values, line heads, file fields, state words — each with its
   reader (`rg --hidden` across the repository, the checks, an installer in a sibling repository).
8. **What you could not decide** — where the rulers do not decide, with your reading. These go to the parent, not the person.
