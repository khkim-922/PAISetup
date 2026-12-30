"""measure.sh 의 runs/*.jsonl 에서 판마다 — 연 스킬 · 읽은 파일 · 끝 글 — 을 뽑아 runs/<열쇠>.<팔>.txt 로 쓰고 한 줄 요약을 찍는다.

    python -X utf8 -I extract.py <결과 폴더>

요약 한 줄 — 열쇠.팔 · 표지 · 연 스킬 · 읽은 파일 수 · 끝 글의 길이 · 비용. 표지는 결과 폴더의 물음 사본(questions.tsv — measure.sh 가
둔다)의 「걸려야 할 스킬」에서 뽑는다 — with 팔은 그 스킬을 열었나(걸림), without 팔은 홈의 그 스킬 옛 사본을 읽었나(옛사본 — 있으면
그 판은 「없을 때」가 아니라 「옛 판 대 새 판」이다). 사본이 없으면 `?`. 끝 결과가 없거나 실패로 끝난 판(시한 · 한도)은 두 팔 다 표지 대신
`못 쟀다(<까닭>)` 이고 .txt 머리에도 선다 — 안 걸린 것도 옛 사본이 없는 것도 아니다. 마지막 줄 `다음: …` 이 .txt 를 어디에 대나를 댄다.
"""
import json, pathlib, sys

out = pathlib.Path(sys.argv[1]).resolve()
expected = {}
questions = out / "questions.tsv"
if questions.is_file():
    for row in questions.read_text(encoding="utf-8", errors="replace").splitlines():
        cols = row.split("\t")
        if len(cols) >= 3:
            expected[cols[0]] = cols[1].strip()


def mark(key: str, arm: str, skills: list[str], full_reads: list[str]) -> str:
    """판의 표지 — with 팔은 걸렸나, without 팔은 그 스킬의 옛 사본을 읽었나. 걸려야 할 스킬을 모르면 `?`."""
    want = expected.get(key)
    if arm == "with":
        return "걸림=" + ("?" if want is None else "✓" if want in skills else "✗")
    if want is None:
        return "옛사본=?"
    return "옛사본=" + ("있다" if any(f"skills/{want}/" in path for path in full_reads) else "없다")


def unmeasured(end: dict | None, stem: str) -> str:
    """판이 못 재인 까닭 — 끝 결과(`result` 이벤트)가 없거나 실패(`is_error`)다. 다 돈 판이면 빈 글."""
    if end is None:
        return f"끝 결과가 없다 — runs/{stem}.err 를 본다"
    if end.get("is_error"):
        return next(iter((end.get("result") or "").splitlines()), "") or str(end.get("subtype") or "실패")
    return ""


for f in sorted((out / "runs").glob("*.jsonl")):
    key, _, arm = f.stem.rpartition(".")
    skills, reads, full_reads, end = [], [], [], None
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "assistant":
            for b in d.get("message", {}).get("content", []):
                if b.get("type") == "tool_use":
                    name, inp = b.get("name"), b.get("input", {})
                    if name == "Skill":
                        skills.append(inp.get("skill") or inp.get("name") or "?")
                    elif name == "Read":
                        path = str(inp.get("file_path", "")).replace("\\", "/")
                        full_reads.append(path)
                        # 폴더 하나를 붙인다 — 문 스킬의 갈래 안내는 다 GUIDE.md 라 이름만으로는 어느 갈래인지 안 갈린다
                        reads.append("/".join(pathlib.PurePosixPath(path).parts[-2:]))
        elif d.get("type") == "result":
            end = d
    result, cost = (end or {}).get("result") or "", float((end or {}).get("total_cost_usd") or 0)
    why = unmeasured(end, f.stem)
    label, head = (f"못 쟀다({why})", f"못 쟀다: {why}\n") if why else (mark(key, arm, skills, full_reads), "")
    (out / "runs" / (f.stem + ".txt")).write_text(
        f"# {f.stem}\n{head}스킬: {', '.join(skills) or '없음'}\n읽음: {', '.join(reads) or '없음'}\n\n{result}\n", encoding="utf-8")
    print(f"{f.stem:16s} {label:10s} 스킬={','.join(skills) or '-':24s} "
          f"읽음={len(reads):2d} 글={len(result):5d}자 ${cost:.2f}")
print(f"다음: {out / 'runs'} 의 <열쇠>.<팔>.txt 를 돌리기 전에 적어 둔 기준에 댄다(스킬 skill-from-standard 「잰다」)")
