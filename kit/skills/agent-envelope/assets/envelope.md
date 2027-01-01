# Lane envelope — the parent's form: fill every field; the lane's contract lives in the kind file you point at

(Hints in angle brackets are for the parent; delete them as you fill. Everything the lane must know is in this filled form
and the kind file its first line points at — the conversation does not travel with them. Write it in English — the model's
medium is English, so a Korean envelope only adds one translation; keep paths, names and quoted literal strings verbatim, or
the lane cannot find them.)

(The output contract and the lane rules are not written here, and never pasted into a prompt: they live in this skill's
`assets/lanes/` folder, each in one place — `common.md` for every lane, `build.md` and `restructure.md` adding to it,
`acceptance.md` for the owner's seat.)

Read `<absolute path of the kind file>` in full before anything else — it binds you.
<Parent: this line opens the prompt, as written but for the path. The path is absolute — the folder of the agent-envelope
skill you loaded, then `assets/lanes/<kind>.md` — since the lane's working folder is not yours. Which kind: SKILL.md §1 「종류」.
Through a runner, also pass the kind file and every file it sends the lane to with `--attach` (one each) — the runner decides
whether its receiver gets their text ahead of the prompt or reads the path.>

## Task
- Source: <issue URL or path — the lane opens it itself; never paste its body here. Parent: open every path and
  coordinate this envelope names before sending — the source may be stale — and tell the lane to check them too. Every fact you
  hand the lane as a rule to keep (a constraint, a contract, "X never does Y") carries the file, line or check that shows it,
  or is marked "parent's belief — verify first": a lane builds on a stated rule without doubting it. The same holds for a stated
  absence ("X is missing", "there is no Y yet") — say where you looked, or a lane builds a second one beside the one that exists>
- Finished form: <one or two lines — what the person sees and does when the whole work is done, at the level people
  customarily expect of a finished one. Not a list of parts: the parts are the lane's to recall and propose. When the source
  issue opens with its top section (「완성형」 or 「다 됐을 때」 — skill issue-write, `assets/survey.md`), take it from there. Copy this line
  verbatim into every lane of the same work>
- Owner's words: <what the owner said about this work, verbatim and in their language — the wish and the complaint. Your
  reading of them goes after, marked as yours. The owner said nothing on it: write "none">
- This lane delivers: <the stretch of the finished form this lane builds or measures — the lane draws up the list of parts.
  Pin only three things: what the owner decided, what belongs to another lane, what cannot be undone — an errand also pins its
  scope and how it is measured. Before writing any other constraint, ask whether the work fails without it: a lane that gets a list fills the list and stops>
- Ours: <the one or two things that make it ours, if the owner named any — else "find one and propose it in the report">
- Kind: <common | build | restructure | acceptance — the file the first line points at. For acceptance, fill "Acceptance"
  below instead of Task to Materials>
- Done is judged by: <acceptance lane | structure reader | checks only — which one: SKILL.md §3 | the owner's eye on drafts —
  the draft lane that goes before the engine, SKILL.md §1>
- Weight: <deep — name the judgment the lane must make that this envelope leaves open | errand — the envelope has decided
  what, where and how it is measured, even when the lane builds new files (SKILL.md §1 「무게」)>
- Review: <after the shape — what this lane builds is new to the person and an acceptance lane judges it (its Stage is
  "new"): the shape is judged first, and the lane reviews once after that | triage — the lane decides when its change is done, by the three questions in `lanes/build.md` 「Review」 | yes · no —
  you already asked them for this work; name the one that decided ("it edits code" is not one). For any of these but no, write here
  the call from the 「리뷰」 line of `carriers.py <tool>`. Where that line gives the review to the parent, write "no in-lane
  review: the parent runs its own harness's review feature on this tree after harvest">
- Carrier · model: <e.g. Claude subagent · sonnet | agy | Codex --write — chosen by SKILL.md §1 「맡길 곳」. The lane only reads
  this field: the launch sets the model, by the `model` argument of the launch call or the runner's `--model`.
  Pass it every time — without it the lane silently starts on a default you did not pick>

## Ownership (writing lanes only — SKILL.md §1 「소유」)
- Files or areas you may edit: <paths>
- Resources you hold while running: <automation server · port · golden · shared check — or "none">
- Reference docs derived from those files, to update in the same pass: <paths — or "none">
- Do NOT look at: <paths another lane owns>

## Names (unique per lane — identical names overwrite each other)
- Label or anchor: <lane-name>
- Output or report file: <path>

## Materials · tools
- Open these: <paths or URLs the lane can reach. Anything it cannot reach is copied into the work directory: <path>. A
  result that already exists and the lane would otherwise re-measure — the last full run's log, timings, a baseline — goes
  here as a path with the tree it measured: a lane re-runs whatever it is not handed>
- Tools you have: <shell · edit · probes — whatever the work needs to test its own claims. A lane without hands reports guesses as findings; what the fence blocks is state change outside ownership, never writing itself. If the repository's gate runner stamps the tree, name it here (seed runner: `--run-gates --only <name>`) — a check file called directly leaves no stamp and the push re-measures>
- Work directory: <path> — it is the fence; nothing outside it changes
- Kinds of work: <every kind this lane does, `·` between them, or "none" — the lookup (`scripts/carriers.py`) prints
  the kinds with their skills — choose from that output, no second lookup. Choose kinds first and
  every kind the lane may touch: a skill you leave out is one the lane cannot use, and that costs more than one it does not
  open. Then add a skill by name or drop one with a leading `-`. `--skills envelope` loads exactly what this line says>

## Acceptance (Kind acceptance only — in place of Task to Materials)
<Parent: this lane sits in the owner's seat. It gets the finished form and the running product, nothing else. Do not paste
the build lane's envelope, report or diff here, and do not name the files that changed — a judge who knows where the work was
done looks there and nowhere else. When to launch it: SKILL.md §3. When again: `assets/harvest.md`.>
- Finished form: <the same one or two lines the build lanes got, verbatim — what the person sees and does when the whole
  work is done, at the level people customarily expect of a finished one>
- The owner's own bar: <bar lines the owner set for this product, beyond the one in the kind file — or delete this line>
- Stage: <new — nobody has used what was built yet, even when the product around it is old | in use — the person already works
  with it and this work changed it. It sets what the lane looks at first; the lane cannot tell from the screen>
- Reach it here: <URL, command to start it, or path — the lane starts it itself if it must>
- Enter as: <the account or role the person would use — test values only, from the project's own seed or fixture files>
- Tools you have: <browser · screen · shell — whatever using it as the owner takes>
- Label or anchor: <lane-name>
- Report file: <path>

## This run only
<instructions that apply to this envelope alone — never rules for every lane; those are changed in the kind files>
