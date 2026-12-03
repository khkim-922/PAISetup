# Lane contract — restructure (a lane that restructures code)

First read `build.md` in the same folder as this file, in full — it sends you on to `common.md`, and both bind you too. This
file adds the structure reader, which you close yourself.

## The structure reader
Green checks are the floor, not the end: a reader who did not build it holds each piece against the target tree. The reader
judges only what no tool measures — does each piece's job fit one sentence · does a hand only compose its fingers · does a
piece merely pass its input on · does each name say the job. Call direction, cycles, length and complexity belong to tools
(the gates, the code-optimize sweep): the reader cites their output on this tree and does not re-judge them by eye — only
where this tree has no such output does it read that by eye and mark the row so. When your build is committed and green,
start ONE fresh agent that gets none of your reasoning — only the tree path, the target tree, the ruler, the list of changed
files and the tool output you have on this tree — which reads every piece you created or changed in full, edits nothing, and
returns one table (piece · file:line · passes | fails · for a fail the ruler line and the lines that show it · what it did
not read). Fix the failing rows the ruler supports, once — one reading, one round of fixes — and report the table. If your
harness cannot start an agent, say so at the top of your report, and the parent starts the reader.

## Report — restructure lanes (in addition to build's and common's)
- Structure reading, whenever you restructured code: the reader's table verbatim and, for each failing row, what you did (fixed
  in <hash> | not fixed — the reason against the ruler line). The parent re-judges only the rows you did not fix. A report of
  restructured code without this table, or without the line saying your harness cannot start an agent, is not a report.
