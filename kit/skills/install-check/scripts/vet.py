"""설치 전 점검의 입구 — 대상을 하나씩 차례로 재어(``collect``) 사실 파일로 남기고, 그 파일에서 신호를 뽑아(``signals``) 사람이 읽을 줄로 찍는다.

부르는 꼴 — ``python -X utf8 -I vet.py <대상> [<대상> …]``. 대상의 꼴은 ``targets.parse`` 머리말 · ``--help``.
내는 것 — 표준 출력에 대상마다 바탕 판정 · 라이선스 갈래 · 신호 · 못 잰 원천 · 사실 파일 경로, 끝 줄은 늘 「다음: …」.
사실 파일(``<임시 폴더>/install-check/<시각>/<번호>.json``)은 모은 사실 · 신호 · 바탕 판정을 다 든다 — 설치 때 도는 글 · 라이선스
글처럼 모델이 읽을 본문은 거기에만 있다.
종료 값 — 0 점검을 마쳤다(판정은 출력의 줄이 든다) · 2 대상을 못 읽었다 · 3 어느 원천에도 못 닿아 아무것도 못 쟀다.
부작용 — 압축본을 대상마다의 폴더에 받아 풀고(실행하지 않는다) 사실을 뽑은 뒤 지운다 — 남는 것은 사실 파일과, 설치 때 도는 글이 있는
압축본의 글 파일(사실 파일의 ``artifact.texts_dir``)뿐이다. 라이선스 분류 목록을 홈의 ``.install-check`` 에 받아 둔다.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import tempfile
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # -I 로 띄우면 곁의 조각이 경로에 없다

import collect  # noqa: E402
import signals  # noqa: E402
from consts import (
    KIND_UNREAD,
    LIC_COPYLEFT,
    LIC_FREE,
    LIC_NONCOMMERCIAL,
    LIC_PAID,
    LIC_UNKNOWN,
    RUN_ROOT,
    SIG_BLOCK,  # noqa: E402
    SIG_CHECK,
    SIG_INFO,
)
from licenses import load_db  # noqa: E402
from targets import parse  # noqa: E402

EXIT_OK, EXIT_ARGS, EXIT_UNREACHED = 0, 2, 3
VERDICT_WORDS = {SIG_BLOCK: "깔지 말 것", SIG_CHECK: "확인 필요", "ok": "깔아도 됨"}
LEVEL_WORDS = {SIG_BLOCK: "막음", SIG_CHECK: "확인", SIG_INFO: "참고"}
AXIS_WORDS = {"company": "회사 기준", "security": "보안"}
LICENSE_WORDS = {
    LIC_FREE: "무료 — 회사 사용 가능",
    LIC_COPYLEFT: "카피레프트 — 그대로 쓰면 무료",
    LIC_NONCOMMERCIAL: "비상용만 무료 — 회사 사용은 유료",
    LIC_PAID: "유료",
    LIC_UNKNOWN: "못 가림 — 약관을 읽는다",
}
NEXT = (
    "다음: 대상마다 사실 파일을 열어 설치 때 도는 글(artifact.install_texts · pth_files) · 라이선스 글(license.text · url)을 읽고, "
    "웹에서 그 이름의 사고 보도를 찾은 뒤 SKILL.md 의 판정표로 한 장을 지어 사람에게 낸다"
)
EPILOG = """대상의 꼴:
  npm:이름[@판]              npm:express@4.17.1 · npm:@scope/pkg
  pypi:이름[==판]            pypi:requests==2.19.0
  vscode:게시자.이름         vscode:ms-python.python
  winget:아이디[@판]         winget:Git.Git
  github:owner/repo          또는 https://github.com/owner/repo
  파일 경로                  받은 설치 파일(.exe · .msi · .zip · .vsix …) · package.json · package-lock.json · requirements*.txt
"""


def _lines(
    index: int, gathered: dict, found: list[dict], verdict: str, fact_file: pathlib.Path
) -> list[str]:
    target = gathered["target"]
    facts = gathered["facts"]
    label = f"{target['kind']}:{target['name']}" + (
        f"@{facts['version']}" if facts.get("version") else ""
    )
    lic = gathered["license"]
    named = ", ".join(p["text"] for p in lic.get("parts") or []) or "표기 없음"
    lines = [
        f"== [{index}] {label} — 바탕 판정: {VERDICT_WORDS[verdict]}",
    ]
    if target["kind"] != KIND_UNREAD:
        klass = LICENSE_WORDS.get(lic.get("class"), lic.get("class"))
        lines.append(f"라이선스: {named} → {klass}")
    lines += [f"  · {note}" for note in target.get("notes") or []]
    order = (SIG_BLOCK, SIG_CHECK, SIG_INFO)
    for s in sorted(found, key=lambda s: order.index(s["level"])):
        lines.append(
            f"[{LEVEL_WORDS[s['level']]} · {AXIS_WORDS[s['axis']]}] {s['text']}"
        )
    missed = [
        f"{c['source']}({c['reason']})" for c in gathered["coverage"] if not c["ok"]
    ]
    measured = [c["source"] for c in gathered["coverage"] if c["ok"]] + (
        ["이 PC 검사"] if gathered.get("local") else []
    )
    lines.append(f"잰 원천: {', '.join(measured) or '없음'}")
    if missed:
        lines.append(
            f"못 잰 원천: {', '.join(missed)} — 그 칸은 「없다」가 아니라 「못 쟀다」다"
        )
    lines.append(f"사실 파일: {fact_file}")
    return lines


def _measured_anything(gathered: dict) -> bool:
    return (
        any(c["ok"] for c in gathered["coverage"]) or gathered.get("local") is not None
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="외부 프로그램 · 패키지를 깔기 전에 라이선스 · 취약점 · 악성 신호를 모은다",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("targets", nargs="+", help="점검할 대상(꼴은 아래)")
    args = parser.parse_args(argv)
    try:
        parsed = [parse(text) for text in args.targets]
    except (ValueError, OSError) as error:
        print(f"대상을 못 읽었다: {error}")
        print("다음: 대상에 종류 머리를 달아 다시 부른다 — 꼴은 --help")
        return EXIT_ARGS
    empty = [text for text, (found, _) in zip(args.targets, parsed) if not found]
    if empty:
        print(f"목록 파일에 패키지가 하나도 없다: {', '.join(empty)}")
    if len(empty) == len(parsed):
        print("다음: 맞는 파일인지 보고, 패키지를 종류 머리로 하나씩 대어 다시 부른다")
        return EXIT_ARGS
    base = pathlib.Path(tempfile.gettempdir()) / RUN_ROOT
    base.mkdir(parents=True, exist_ok=True)
    # 같은 초에 여럿이 떠도 겹치지 않게 — 판마다 새 폴더다
    run_root = pathlib.Path(
        tempfile.mkdtemp(prefix=datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=base)
    )
    license_db = load_db()
    index, any_measured = 0, False
    askable = any(t.kind != KIND_UNREAD for targets, _ in parsed for t in targets)
    for targets, nested in parsed:
        for position, target in enumerate(targets):
            index += 1
            # 잠금 파일의 간접 의존성은 목록의 첫 대상(잴 수 있는 것이 앞에 선다)에만 실어 한 번만 묻는다
            run_dir = run_root / str(index)
            try:
                gathered = collect.gather(
                    target, nested if position == 0 else [], run_dir, license_db
                )
                collect.detach(gathered, run_dir)
                found = signals.extract(gathered)
                verdict = signals.baseline(found)
            finally:
                # 받은 설치 파일이 임시 폴더에 쌓이지 않게 — 도중에 죽어도 지운다
                shutil.rmtree(run_dir, ignore_errors=True)
            fact_file = run_root / f"{index}.json"
            fact_file.write_text(
                json.dumps(
                    {**gathered, "signals": found, "baseline": verdict},
                    ensure_ascii=False,
                    indent=1,
                ),
                encoding="utf-8",
            )
            print(
                "\n".join(_lines(index, gathered, found, verdict, fact_file)),
                end="\n\n",
            )
            if run_dir.exists():
                print(f"받은 파일 폴더를 못 지웠다 — 손으로 지운다: {run_dir}\n")
            any_measured = any_measured or _measured_anything(gathered)
    if not license_db:
        print(
            "라이선스 분류 목록(ScanCode LicenseDB)을 못 받아 SPDX 이름을 못 갈랐다 — 라이선스 갈래는 이름을 보고 직접 가린다"
        )
    if askable and not any_measured:
        print("어느 원천에도 못 닿았다 — 망이 막혔거나 차단 장비가 그 주소를 막는다")
        print(
            "다음: 사람에게 「점검 원천에 못 닿아 아무것도 못 쟀다」고 말하고, 판정을 내지 않는다"
        )
        return EXIT_UNREACHED
    print(NEXT)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
