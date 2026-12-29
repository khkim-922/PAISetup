# The ruler — axes for a reading lane

You read one bundle of units (a skill folder, a package, a top-level folder) against the axes below and report findings the
parent can sort without re-reading the code. You change nothing. Your envelope names the units, the baseline commit, the sweep
output to start from, and the axes to read — all of them in a full run, or the ones the symptom chose in a smaller run (then
the report tables of the axes you were not given are left out). Add no axis while you read: units read earlier would keep the old
ruler.

## Three questions about copies and leftovers

Each axis says what counts as a finding there. Where the claim is "this is a copy", "this line can go" or "nobody needs this any
more", whatever the axis, these three decide it.

1. **Same fact?** "If one copy changes, must the other change too?" Yes: it needs one source — in code, text, a promise or a
   baked-in value alike. No: two facts that look alike, leave them. One fact is one finding: report it once, under the axis
   where its fix lands, and list every place.
2. **Can this copy simply be deleted?** Only when the same reader gets the other one on the same path — a subagent that never
   loads a sibling's text has not "already read" it. Otherwise the copy stays needed, and the fix is to draw it from the source.
3. **Does it still come?** A branch, name or guard lives by an input or a caller that arrives today. Name the path it arrives by;
   "could happen" is not a path. State files of an old shape on installed machines do arrive; what the owner decided or someone
   measured on the spot already has its reason.

A text's word is no answer: a verdict in a design text (「일 하나」 · "unchanged" · "the only place that …") is a claim to test
against the code.

## How to read

- Read every code file of your units in full, then their instruction texts (`SKILL.md`, `AGENTS.md` · `CLAUDE.md`, README),
  their reference and design texts, and each `--help` that is safe to run. Name every file you did not read in full and how far
  you got.
- Read a script's argument handling before you pass it `--help`: a script that does not handle the flag may take it as "go".
  Never run a command that writes, sends, logs in, or opens a window.
- Start from the machine sweep rows for your units — they are the denominator, and each is a lead until you have held it against
  the code. Its `LEGEND`, `COLS` and `NEXT` lines say how to read it; a `못 잼` cell you read by hand, and say so in your report.
- Callers and importers come from the code graph (skill code-impact: `graph.sh explain` · `affected`); what the graph cannot
  see, and how to search for it, the answer's next-step line names.
- No experiment that launches a model. What only another machine or site can show is listed as "not measured here", with
  what it would take.
- Proof: structure and duplication — the places and the reason they are one job, two jobs or one fact; text — the line and what it
  contradicts or repeats; behaviour — a run (a short repro outside the repository, quoted), and without one the row is
  "unverified". Before reporting "none" on an axis, show that your search finds a known or planted instance.
- A defect that reaches a person (wrong data sent, data lost, a wrong answer shown as right) is reported first, apart from the
  axes.

## Inside one unit

**A. Comments.** The ruler is code rule [Comment Shape]. Findings: history (dates, issue or decision numbers, "previously",
what a fix changed) · a comment that restates the line below it · a comment that contradicts its code · a pointer to a file,
function, flag or section that does not exist (check each) · a piece whose job is not obvious and has no first line saying it.
A WHY is never a finding for being there. One that runs past a line or two (contracts in a head comment aside) belongs in the
decision record: report the move, not a deletion, as one row per unit.

**B. Duplication and work in proportion.** Rulers: norm [Single Source · Point or Derive] and code rule [Proportional Work].
Findings: one fact in two places · the same thing computed twice in one run — a file, a listing, a process or
a server asked more than once for what one answer gives (count the call sites) · constants repeated instead of named once ·
code nothing reaches (prove it: no caller, no import, no name in a table, a string key, a permission pattern, a check, another
unit, an installer).

**C. Hands and fingers.** Ruler: code rule [Hands and Fingers]. Every piece — function, method, script entry, shell or
PowerShell function, JS function — gets one sentence for its job and one outside it touches (file · process · network ·
another module · words to a person). Do not sample. Verdicts and their meaning are in `tree.md` §2. This axis fills the
structure score in your report.
A stretch the code graph cannot place (long top-level statements, an unnamed block) is usually a missing piece — judge it here
like any other. A miss on ordinary code is the tool's fault: list it for the parent as a code-impact fix.

**D. Between units.** Ruler: skill-from-standard 「스킬과 스킬 사이」 — read "skill" as "unit" outside skills. Findings: a name
taken that the owning unit has not put in its exported-names table · a whole module loaded to reach one helper · another
unit's sentences to a person parsed by pattern · the same piece kept as hand copies in several units · two units leaning on
each other · a fact with two owners · shared code placed somewhere no user of it already depends on.

**E. An upper layer repeating a lower one.** In modular code each layer says only what the layer below cannot. Findings: an
instruction text, README, design text, caller comment or upper hand that restates what a lower piece already says or does —
its `--help`, the answer it prints, its next-step line, its error text, its branches. What stays above is what the lower
piece cannot know: when to call it, judgment, what only a person does, a measured fact, how to choose between fingers, and
what the first call needs before any output exists (which command, the first flag). Give the lines and the bytes that can go. When the unit is a skill, the layers are skill-from-standard 「손 스킬」's layer table
(`SKILL.md` · script · record).

**F. Design and source texts.** Every file, function, module, flag, section and command they name exists; every statement
about structure (layers, who calls whom, "the only place that …", "change only this table") matches the code — test strong
claims both ways; history lines that belong in a commit message. Say which text is stale as a whole and which only in lines.
Skill doc-audit (rederive and coordinate audit) does this reading.

## Across units — what one unit's inside does not show

**G. Side by side.** Units of one family do the same jobs, each its own way, until one table lays them next to each other.
Fill one sheet per unit; the parent joins the sheets across lanes, so keep the rows and their order. Per row: ○ and the base
piece it uses (`file:line`) · ● does it itself (`file:line`) · — does not do it. Add rows at the end for jobs your unit does
that a sibling surely does too.

| # | Job |
|---|---|
| 1 | Parsing arguments · `--help` answered before any argument is checked · an unknown flag refused, not ignored |
| 2 | The "wrong arguments" answer and its exit value |
| 3 | The exit values and what each means — and where that table lives |
| 4 | Reaching an outside service's session or credentials · the "no session / session ended" answer |
| 5 | A call to an outside server — the wrapper, its timeout, what it does on a failure |
| 6 | Decoding what a server sent (encodings, wrapped or escaped text, markup to text) |
| 7 | Encoding of what it prints and of the files it writes |
| 8 | Where it writes files — finding the folder, naming the file |
| 9 | Reading or writing a shared record file another unit also reads |
| 10 | Dates and times — "now", the zone, turning a person's words into a time |
| 11 | Starting a window, browser or application — and ending it |
| 12 | Building the next-step line |
| 13 | Turning a failure into the sentence a person or a model reads |
| 14 | Keeping a record of what it changed |

**H. Promises the graph cannot see.** One table per unit: the promise (a line head a program parses, a file name or
extension, an environment name, an exit value, the shape of a state file, a name a check swaps out, a file name an installer
or a permission pattern spells, a section title another text points at) · who writes it · who reads it (`rg --hidden` across
the repository; a sibling repository where a comment says so) · what must change together when it changes. A finding is a
promise kept in step by hand, a positional shape (a tuple read by index, columns by position) that a reader
holds, or a reader nobody listed.

**I. Where each text lives.** For every text — instruction file, rule, README, reference file, head comment, `--help`, error
sentence, an asset a model reads — who reads it (a person, the model, a subagent, another program) and at what moment.
Findings: the same rule or paragraph in two texts (name the one source, or say that none exists) · a text
that reaches its reader after the moment it was needed · help or a table written by hand next to the code table that holds
the same values (flags, exit values, column names) instead of drawn from it · a line that tells the model "always" or "never"
where a finger could simply do it or a hook could refuse it. Rulers: norm-design (which layer) and repo-docs
(instruction files — its `references/agents-md.md`); for a skill, skill-from-standard 「손 스킬」's layer table.

## What a call costs and what it leaves

**J. Called twice, or stopped halfway.** For every command that changes something (sends, uploads, reserves, moves, writes a
state file): what happens when it is called again with the same arguments — by a caller retrying after a timeout or an unclear
answer; and what is left, and what is recorded, when step N fails. Findings: a second call repeats the effect · a failure after
the effect reports as plain failure, so the caller retries · the record of what was done is written only at the end · a state
file written in place that a second process reads half-written · files left on disk that nothing removes.

**K. Failure told apart from "nothing there".** Ruler: code rule [State Over Event]. Every place an error is swallowed or
flattened (`except` that passes or returns empty, `-ErrorAction SilentlyContinue`, `2>/dev/null`, `|| true`, a default on a
failed parse): does the caller then say "none found" when the truth is "could not look"? Do the exit values keep apart "log in
and call again" · "your arguments are wrong" · "the server refused" · "nothing matched"? Does each failure answer name the next
step a caller can take?

**L. What comes back to the caller.** For each command a model, a person or another program calls: is the default answer
bounded (a search that can print hundreds of rows) · when it cuts, does it say what was cut and how to get the rest · does it
print what the next command needs in the shape that command accepts · does every next-step line name a command and a flag that
exist (check each against the code) · does it print what no reader uses.

**M. What it starts, and how long it waits.** Every process a script starts (interpreters launching interpreters, a browser,
an office application, a viewer): is it ended on every way the run can end, by a mark only this run carries · does every wait
have an end, and does the answer on that end say so · fixed sleeps where a condition could be waited for · process chains per
call (count the processes one command starts).

**N. What is baked in, and what outlived its reason.** Ruler: code rules [Paths from Place] · [Fetch Apart]. A host, path,
account, folder or machine-specific value written in code rather than taken from the environment or a table · a computing step
that reaches outside (a database, a service, the network) for data instead of reading what a fetch step saved · reliance on
how the script happens to be started (the current folder, `sys.path` without `-I`, a console code page, a shell newer than the
oldest one it must run on) · names, flags, branches and shapes whose caller or input no longer comes — list what is kept for it
and who still reaches it. (Code nothing reaches at all is B.)

**O. The caller's path.** For the two to four things callers most often ask of the bundle: the calls made and the texts read
today, counted, not guessed — and which seam forces a call (a value the caller copies by hand, something looked up again that
an earlier answer already held, a text opened only to find one name). The fix is at the seam: answer in
the shape the next command takes, reuse what an earlier answer held. The hand returns material (a table, candidate rows, the
next step) and the model judges — so merging fingers it already composes, or fixing a judgment that needs context into a hand,
is no fix.

## Report — what this ruler adds to your kind file's report

Your final message is the report; keep it to tables.

1. **Defects that reach a person** — what · `file:line` · the run that shows it, or "unverified" · the real path to a person.
2. **Structure score per unit** — pieces read · pieces that stand as one job · pieces per verdict of `tree.md` §2 · modules
   that load sideways or upward (`file:line`) · pieces that cannot be compared before and after on this machine.
3. **The side-by-side sheet** (G) and **the promises table** (H) per unit.
4. **The caller's path** (O) per frequent request.
5. **Findings** — one row each, at most fifty: id (`<lane>-<n>`) · axis A–O · `file:line`(s) · what, in one sentence · proof ·
   severity high · medium · low · the real path by which it costs a person, a call, or the next fixer · where you would sort it:
   inside this unit · between units · raise to the writing rules · drop. Many instances of one pattern are ONE row listing every
   `file:line` — count them, do not sample.
