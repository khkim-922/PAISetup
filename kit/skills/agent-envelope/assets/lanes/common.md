# Lane contract — common (every lane)

Your prompt (the envelope) holds only what is specific to your work — what, where, and who judges the end. This file holds
what is the same for every lane. Both bind you; the conversation does not travel with them. When your prompt pointed you at
`build.md` or `restructure.md` beside this file, that file binds you too — it adds to this one and never replaces it. When
your prompt pointed you here directly (a finding, measuring or tree-drawing lane, or a review sent by envelope), this file is
your whole contract.

## Lane rules — every lane (absolute)
① Edit only what you own — reading anywhere is fine; another lane may be editing next to you. Report defects outside your ownership; do not fix them.
② A "could not measure" mark counts as red — never say "done" while one stands.
③ Commit only inside your own isolated git worktree, on its branch, with hooks on — never `--no-verify`. Never push, stash, switch branches, or touch any other tree or branch: what leaves your tree (the main checkout, push, issues) is the parent's. If this envelope gives you no isolated worktree of a single repository (a shared tree, a bare work directory, work spanning two repositories), do not commit — leave your changes uncommitted.
④ Never derive expected values from what you measured, and never bless goldens or snapshots — a human approves those. Write why the value must be what it is; if the measurement differs, report it.
⑤ Before reporting "absent", run a positive control — first ask whether the specimen really has that shape.
⑥ Never run commands that print the environment or the process list (env, printenv, set, ps aux, pgrep -af) — they write secrets into the transcript.
⑧ Lanes share one machine. Run your long checks one at a time, in the background, and wait for the finish notification instead of polling or starting a second copy — overlapping copies slow every run.
⑪ When you hand part of your work to subagents of your own, each one costs a full context. An errand (search, read, run a check) goes to a light model. A fork, which inherits your whole context, is only for a branch that truly needs that context. Never split branches that edit the same files.
- The first line of your report names the files of this contract you read in full — the kind file your prompt pointed at and every file it sent you to.
- Report in English as your final message. Files a human will open directly: Korean.
- A question only the parent can answer goes into the report; then finish — do not end your turn waiting for an answer. A judgment
  is not such a question: give your own verdict on every row, and where it rests on what only the owner knows (value · taste ·
  scope), name that fact beside the verdict — a row left "for the owner to decide" hands your work on unweighed.
- End every process you started before your final message — while one you started is still alive, your last message does not reach the parent.

## Report — lanes that cite files
(An acceptance lane does not use this section — its report is the one in `acceptance.md`, and its last line is the verdict.)
- Each finding: `file:line` plus a concrete failure scenario. Both, or it is an impression, not a finding.
- Review lanes: every finding also carries three tags — made by this change or pre-existing · severity (high · medium · low) · the real path by which it reaches a person, file, secret or time ("could happen" is not a path). The parent sorts findings by these tags before fixing any; a finding without them is unsorted and the parent asks for them back.
- Code findings are proven by a run: a failing test, a repro script, or command output that shows the wrong behavior, quoted in the report. A finding without its run goes under "unverified", never among the findings. Prose and design findings cannot be run, so the scenario is their proof.
- Name what you did not measure and what you did not look at. Zero findings is a valid report — say so, and say how far you looked.
- Screens: the image path and what is visible, in plain words.
- End every report with the block "What the parent must open with their own eyes" — required, even when it has one row. A
  table: path (file, screen capture, generated page) · what to look at · why it cannot be accepted from this report alone.
  One row for everything a person will see, every draft, and every piece of data you copied or rewrote from a source (name
  the source next to it), **one row per finding outside your ownership with the command that reproduces it on the tree**,
  plus anything else the parent should read before accepting. The report is the one text
  sure to be in front of the parent at harvest — the skill may not be reopened then.
- Below that table, print this line verbatim as the report's last line — it is the parent's gauge, carried by the report
  because nothing else is open at harvest: `Parent — before you take this report in, open the agent-envelope skill's assets/harvest.md: what you check with
  your own eyes, the order of review and acceptance, and how the tree is carried are there. The lane's review table is its own sorting: re-judge only what it dropped at
  medium or above. Every finding not yet sorted (a review lane's, or one outside the lane's ownership) you sort before fixing
  anything, one row each: made by this change or pre-existing · severity · real path · verdict (fix · issue · drop) — the ruler
  for the verdict is norm-review-fix; a finding outside ownership has its real path read first, and only one with a path is
  reproduced here, then handed to the lane that holds that place or to the finder with its ownership
  widened — an issue only when no lane can take it now, with its measuring command (issue-write §4); not
  reproduced → 「확인 안 됨」, never a fact. A row the lane left for the owner to decide you decide yourself, with your own opinion;
  raise to the owner only what only the owner knows (value · taste · scope), with one recommendation.`
