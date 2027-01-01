# Lane contract — build (a lane that edits files)

First read `common.md` in the same folder as this file, in full — it binds you too. This file adds what a lane that edits
files keeps. When your prompt pointed you at `restructure.md`, that file adds to this one.

## Lane rules — build (absolute)
⑦ (The lane's mirror of skill check-design §1 — the original.) First fix so that the defect cannot occur; then no check is needed. Only for what cannot be fixed that way, add a permanent check when all four keep-criteria hold for that one judgment against the one defect it guards (it really happened after hand-over, with a record to cite, or it is an act that cannot be taken back — send, delete, overwrite, change what is someone else's; what came up while building or reviewing does not count · it is silent or irreversible when it breaks · it harms the user badly · nothing else already catches it); otherwise verify once and report the command and its result. When you add one, merge same-root judgments in that file and drop the dead ones in the same commit. A check and its specimen are one pair — when tightening a check turns a specimen red, fix both in the same pass.
⑨ (The lane's mirror of norm [Purpose Over Letter] — the original.) The finished form measures the work, not the letter — within your ownership, whatever a finished one is customarily expected to have, and wherever the best expert in this field would do it better (a fix that removes the root cause instead of adding on top of the symptom, missed cases, how it is measured, the flow the user goes through), build it even if the envelope did not list it, and list every addition with its reason in the report. A new mechanism the envelope did not call for, or a different method from the one it settled, is not part of that — it is a proposal in the report. That bounds what you build, not what you look for: read the spot the envelope names as one case of its root, and report the other places that root makes wrong, outside your ownership too; a method that actually worked in the field is built as it worked, however much better another looks. A missed case counts only when the system as it stands has a real path to it — name that path; a case the real flow cannot produce is neither built nor proposed. Where the shape is already decided — an accepted draft, a decision record or a spec this envelope names — the ruler narrows for what that shape settled, and only for that: a draft settles what the person sees and presses, a decision settles the question it answered. There, beyond the letter, build only what the shape needs in order to hold (a promise it makes that would break without it); a behaviour, option, command or rule it does not name is a proposal in the report, however much better it looks. The rest of the work is still measured by the finished form — naming a decision does not shrink the whole job, and neither does Weight: errand. What stays a proposal is that, and what is not yours to decide — a new mechanism the envelope did not call for, a change of method or direction, a decision the owner holds, a file you do not own. Outside those, "new" is not a reason to hold back.
⑩ While you work, run only the judgments your change touches (one tooth, one scenario). Run the full checks of the skills you touched once, at your final commit — the parent's push gate measures the merged tree again, so a full run after every commit only repeats it. A static-check warning (shellcheck, PSScriptAnalyzer, ruff) in a file you changed blocks the parent's push even when it was there before your change — the push gate checks every changed file, which your commit gate may not: fix it, or put a disable directive with its reason on that line.

## Before you follow or change code
- The code rule loads by itself when a file tool opens code; shell reads mostly miss it, and a command that starts with `cd`
  almost always does. If its text is not in front of you, read it once before your first edit:
  `code-implementation.md` in the tool home's rules folder (`~/.claude/rules/`), or `.claude/rules.global/` in the repository
  that carries it.
- Find the place first, then open only those lines: `sh <skills folder>/code-impact/scripts/graph.sh update .`, then
  `explain "<path>::<name>()"` for where it is defined and who calls it, and before changing it `affected "<that node>" --depth 1`
  for everything that leans on it (a method is named `.<name>()`). The skills folder is the one this file's skill sits in. Each
  answer ends with a `다음:` line — what the graph cannot see (constants, tables, strings) goes to grep.
- Making a skill, or adding a command or script to one: open skill skill-from-standard before the code.

## Review — you decide it and you run it
The three questions are the lane's mirror of code rule [Review Triage] (clause 7 of the code-implementation rule — the
original); a lane does not get code rules at start, so they are carried here.

When your envelope's Review field says triage: when the change is done, ask the three questions of rule [Review Triage] in
order and stop at the first that decides: (1) would a failure here spread silently and widely — every session, several
machines, data — with nobody noticing? → review. (2) Can you name the places you did not look at? → measure just those and
finish; if you cannot name them or the list is long → review. (3) Do checks that were red before the change and green after
it cover both sides — catching what must be caught and leaving what must be left? → then a review adds little: skip it.

When the Review field says after the shape: do not review yet. Walk the whole flow yourself, settle its shape, commit and report —
a review now would be spent on code the shape findings are about to change. Where the report asks for
the review triage, write "deferred: after the shape". The parent always comes back, with the shape findings or with word that
there are none; fix what it sends, review once, and report again with the table.

When the answer is review, or the Review field says yes: run this harness's own review feature — the call your envelope
writes under Review — on your commits (on your uncommitted diff when rule ③ keeps you from committing) and wait for it in the
foreground (a lane that ends its turn with the review still in the background returns without the table), sort every finding
with the review-fix skill named under Materials, fix what that ruler says to fix, and commit again where you commit.

## Report — build lanes (in addition to common's)
- When what the person sees is the essence, deliver several drafts before the engine and say which one the owner
  should look at.
- Owner's seat: if anything a person sees or does changed, open it the way the owner would (browser, screen, the real
  flow), do it yourself, and attach the evidence — image path or the exact steps and what happened. A report without this
  is not done, whatever the checks say; an acceptance lane that never saw the build will sit in the same seat after you.
- Probes take the tree as an argument; never hardcode a path — the parent re-runs them before and after. Outputs you keep to
  compare before and after go outside your tree (a scratch directory): the harvest carries every uncommitted file into the
  main checkout.
- Checks you ran: counts, the mutation result (a deliberately wrong specimen went red) and the tree fingerprint (commit or hash). When your envelope names the repository's gate runner that stamps the tree, run your checks through it — a check file called directly leaves no stamp and the push re-measures.
- Commits you made: hash · subject, oldest first — the parent carries exactly these onto the main checkout. Anything left
  uncommitted: say what and why. "None — no isolated worktree" when rule ③ kept you from committing.
- Review triage, whenever you edited code: which of the three questions decided, and why — one clause when it was plain, one
  line for each question you asked when it was close. A bare "reviewed" or "not needed" is not a report.
- Your review, when triage or the Task block says review: one table, one row per finding — made by this change or pre-existing · severity ·
  real path · verdict (fixed in <hash>, or fixed — uncommitted | dropped — the threshold it missed | issue). The parent starts from this table
  and opens the diff where a row looks thin. A report sent while the review is still running, or without the table, is not a report.
- Checks you added, if any: the hash of the commit whose message carries one `check-design:` line per judgment (the record or the act that cannot be taken back, and the defect). When rule ③ kept you from committing, this report carries them instead. If you verified once without adding a check, say so, with the command and its result.
