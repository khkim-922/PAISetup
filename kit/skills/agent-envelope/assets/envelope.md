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
  issue opens with its top section (「완성형」 or 「다 됐을 때」 — skill issue-write §2), take it from there. Copy this line
  verbatim into every lane of the same work>
- Owner's words: <what the owner said about this work, verbatim and in their language — the wish and the complaint. Your
  reading of them goes after, marked as yours. The owner said nothing on it: write "none">
- This lane delivers: <the stretch of the finished form this lane builds or measures — the lane draws up the list of parts.
  Pin only three things: what the owner decided, what belongs to another lane, what cannot be undone — an errand also pins its
  scope and how it is measured. Before writing any other constraint, ask whether the work fails without it: a lane that gets a list fills the list and stops>
- Ours: <the one or two things that make it ours, if the owner named any — else "find one and propose it in the report">
- Kind: <common | build | restructure | acceptance — the file the first line points at. For acceptance, fill "Acceptance"
  below instead of Task to Materials>
- Done is judged by: <acceptance lane — whenever anything a person sees or does changes (SKILL.md §3) | structure reader —
  whenever code is restructured: Kind restructure, and the lane closes the reader itself | checks only — nothing a person
  sees or does changes and no code structure changes | the owner's eye on drafts — then drafts come before the engine>
- Weight: <deep — name the judgment the lane must make that this envelope leaves open | errand — the envelope has decided
  what, where and how it is measured, even when the lane builds new files (SKILL.md §1 「무게」)>
- Review: <triage — the lane asks the three questions of rule [Review Triage] when its change is done (its kind file carries
  them) | yes — you already asked those questions for this work; name the one that decided | no — the reason, by the same
  rule. Parent: "it edits code" is not a reason — a review finds something whenever it is asked; what decides is whether it
  sees what the maker could not. For triage or yes, write here the call of this harness's own review feature from the 「리뷰」
  line of `carriers.py`, as that line gives it. Whoever decides, the lane runs the review itself — except where that line
  gives the review to the parent; then write "no in-lane review: the parent runs its own harness's review feature on this tree after harvest">
- Carrier · model: <e.g. Claude subagent · sonnet | agy | Codex --write. Parent: this field is text the lane reads — it
  sets nothing. The model is set by the launch itself: the `model` argument of the launch call (Claude `Agent` · Copilot
  `task`), or the runner's `--model`.
  A launch without it falls silently to a default you did not pick (a subagent takes the launching session's model; a
  runner's `--help` names its own) — take the model from the weight's line of
  `carriers.py` and pass it every time, also when it is the session's own model. Run `carriers.py` again as you fill
  this — its lines are the state right now (which server is up, what each line is for); which line takes this errand, and
  when to ask the user first: SKILL.md §1 「맡길 곳」>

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
- Skills to name (the lane gets its rulers only through this envelope): <norm-design when the lane edits norms, rules,
  skills or memory · check-design when it edits code or checks · the review-fix ruler (norm-review-fix — the skill the
  report's last line names) when it reviews its own commits · borrow-spec-as-pair when it carries another repository's spec
  here · adr-and-source-together when it leans a verdict on a decision record — or "none">

## Acceptance (Kind acceptance only — in place of Task to Materials)
<Parent: this lane sits in the owner's seat. It gets the finished form and the running product, nothing else. Do not paste
the build lane's envelope, report or diff here, and do not name the files that changed — a judge who knows where the work was
done looks there and nowhere else. When to launch it: SKILL.md §3. When again: `assets/harvest.md`.>
- Finished form: <the same one or two lines the build lanes got, verbatim — what the person sees and does when the whole
  work is done, at the level people customarily expect of a finished one>
- The owner's own bar: <bar lines the owner set for this product, beyond the one in the kind file — or delete this line>
- Reach it here: <URL, command to start it, or path — the lane starts it itself if it must>
- Enter as: <the account or role the person would use — test values only, from the project's own seed or fixture files>
- Tools you have: <browser · screen · shell — whatever using it as the owner takes>
- Label or anchor: <lane-name>
- Report file: <path>

## This run only
<instructions that apply to this envelope alone — never rules for every lane; those are changed in the kind files>
