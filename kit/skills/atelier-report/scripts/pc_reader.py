"""로그인하면 창 없이 떠서 아뜰리에 화면에 붙인 잠긴(DRM) 문서를 읽고 고칠 지면을 찍어 서버에 돌려준다 — 작업 스케줄러에 저를 걸고, 서버에 못 닿으면 쉬었다 다시 묻고, 새 판이 깔리면 물러난다.

브라우저는 이 PC 의 오피스를 못 부른다. 서버가 대신 열면 서버 PC 에 로그온한 사람의 권한으로 열린다. 그래서 붙인 사람의 PC 가 읽는다. 지면은 서버도
찍을 수 있지만 한 대가 모두의 몫을 찍으면 줄이 선다.

    python -X utf8 -I pc_reader.py adopt     # (설치가 스킬을 놓은 뒤 부른다) 작업을 걸고 바로 띄운다 — 끝 줄 하나를 낸다
    pythonw -X utf8 -I pc_reader.py listen   # (작업이 부른다) 이 파일들이 새 판으로 바뀌거나 사라질 때까지 묻는다

종료 값 — 0 됐다(꺼 둔 작업은 안 건드리고 0) · 1 작업을 못 걸었다. 서버는 ``door.py`` 가 고른 하나뿐이고 일감이 다른 주소를 못 준다 —
읽는 코드를 거기서 받아 돌리기 때문이다. 일감은 같은 주소의 PC 가 연 화면의 것만 온다(atelier ``app/pcline.py``).
기록은 ``HOME`` 의 ``LOG`` 하나다 — 문서의 이름 · 글은 안 적는다.
"""

from __future__ import annotations

import argparse
import base64
import os
import pathlib
import sys
import tempfile
import threading
import time
from datetime import datetime
from xml.sax.saxutils import escape

HERE = pathlib.Path(__file__).resolve().parent
BRIEF = HERE.parents[1] / "daily-brief"          # 작업 정의의 틀과 작업 스케줄러를 부르는 몸 — 같은 묶음으로 깔린다
sys.path[:0] = [str(HERE)]

import door as doors  # noqa: E402
import eye  # noqa: E402
import locked  # noqa: E402
from stop import Stop  # noqa: E402

TASK_NAME = r"\atelier-pc-reader"        # 작업 폴더를 안 짓는다 — 지울 때 빈 폴더가 남는다
DESCRIPTION = "아뜰리에 — 화면에 붙인 잠긴(DRM) 문서를 이 PC 의 오피스로 읽고, 고칠 지면을 이 PC 의 브라우저로 찍는다"
AGAIN_MIN = 5                            # 물러났거나 꺼진 손을 다시 띄우는 간격(분) — 떠 있으면 작업 스케줄러가 겹쳐 안 띄운다
SINCE = "2026-01-01T00:00:00"            # 되풀이의 시작 — 지난 때면 거는 순간부터 돈다
NO_LIMIT = 0                             # 한 판의 시한(분) — 0 은 시한 없음
HOME = pathlib.Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "atelier-pc-reader"
LOG, LOG_BYTES = "reader.log", 200_000  # 기록 파일의 이름과 크기의 한도(바이트) — 넘으면 새로 쓴다
BEAT_S = 15                              # 하는 중임을 알리는 간격 — 서버가 꺼진 것으로 치는 시한(`PC_GONE_S`)보다 넉넉히 짧다
RETRY_S = 30                             # 서버에 못 닿았을 때 쉬는 초
LOOK_S = 2                               # 쉬는 동안 새 판이 놓였나 보는 간격 — 설치가 새 판을 띄우기 전에 물러나야 한다
SAY = "[읽는 손 — {}]"                   # 끝 줄의 꼴 — 설치기가 읽는다


def note(text: str) -> None:
    """기록 한 줄 — 커지면 새로 쓴다. 못 써도 일은 한다."""
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        path = HOME / LOG
        mode = "w" if path.is_file() and path.stat().st_size > LOG_BYTES else "a"
        with path.open(mode, encoding="utf-8") as out:
            out.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {text}\n")
    except OSError:
        pass


def print_of_code() -> list | None:
    """지금 놓인 이 스킬의 판 — 파일마다 고친 때. 걷혔으면 None."""
    try:
        return [(p.name, p.stat().st_mtime_ns) for p in sorted(HERE.glob("*.py"))] or None
    except OSError:
        return None


def read(door: doors.Door, job: dict) -> dict:
    """잠긴 문서 하나를 읽은 답 — 글(``text``) · 센 사실 · 그림."""
    with tempfile.TemporaryDirectory(prefix="atelier-attached-", ignore_cleanup_errors=True) as home:
        path = pathlib.Path(home) / f"attached{pathlib.Path(job['name']).suffix}"
        path.write_bytes(base64.b64decode(job["data"]))      # 암호 덩이인 봉투 그대로다
        return locked.look(door, path, job["start"], not job["text_only"])


def kind_of(job: dict) -> str:
    """일감의 갈래 — 안 적는 서버는 문서 읽기만 맡긴다."""
    return job.get("kind", "read")


def told(kind: str, answer: dict) -> str:
    """기록에 적을 한 일 — 못 했으면 그 까닭까지."""
    if kind == "shoot":
        return "지면 하나" + ("" if answer.get("shot") else f" · 까닭 {answer.get('why') or '모름'}")
    return "문서 하나" + ("" if answer.get("text") is not None else f" · 까닭 {(answer.get('stat') or {}).get('com_fail') or '오피스 길이 없다'}")


# 일감의 갈래마다 하는 손과, 넘어졌을 때의 답(까닭을 받는다)
HANDS = {"read": (read, lambda why: {"text": None, "stat": {}, "figures": []}),
         "shoot": (eye.shoot, lambda why: {"why": why})}


def do(door: doors.Door, job: dict) -> dict:
    """일감 하나를 해 답을 낸다 — 넘어져도 답은 낸다. 하는 동안 서버에 살아 있음을 알린다."""
    act, failed = HANDS[kind_of(job)]
    got = {}

    def work():
        try:
            got.update(act(door, job))
        except Exception as exc:      # noqa: BLE001 — 한 일감에서 넘어져도 다음 일감은 한다
            why = str(exc) if isinstance(exc, Stop) else f"{type(exc).__name__}: {exc}"
            note(f"못 했다 — {why}")
            got.update(failed(why))

    hand = threading.Thread(target=work, daemon=True)
    hand.start()
    while hand.is_alive():
        hand.join(BEAT_S)
        try:
            door.reading_beat()
        except Stop:
            pass                      # 서버가 잠깐 안 닿는다 — 하던 것은 마저 한다
    return got


def rest(seconds: float, born: list | None) -> None:
    """쉰다 — 새 판이 놓이면 바로 그친다."""
    until = time.monotonic() + seconds
    while (left := until - time.monotonic()) > 0 and print_of_code() == born:
        time.sleep(min(LOOK_S, left))


def listen() -> int:
    """새 판이 놓이거나 스킬이 걷힐 때까지 묻고 한다 — 물러나면 작업 스케줄러가 새 판을 띄운다."""
    door, born, away = doors.from_env(), print_of_code(), ""
    note(f"떴다 — {door.base} · 지면은 {'찍는다' if eye.ready() else '못 찍는다(' + ' · '.join(eye.PARTS) + ' 이 다 있어야 한다)'}")
    while print_of_code() == born:
        try:
            said = door.reading_next(eye.ready())
            job = said.get("job")
            if away:
                note("서버에 다시 닿았다")
                away = ""
            if not job:
                rest(float(said["wait"]), born)
                continue
            began = time.monotonic()
            answer = do(door, job)
            kept = door.reading_done(job["id"], answer)
            note(f"{told(kind_of(job), answer)} · {time.monotonic() - began:.0f}초{'' if kept else ' · 기다리던 쪽이 떠났다'}")
        except Exception as exc:      # noqa: BLE001 — 답이 도중에 끊기거나 꼴이 어긋나도 손은 산다. 창이 없어 죽으면 아무도 모른다
            why = str(exc) if isinstance(exc, Stop) else f"{type(exc).__name__}: {exc}"
            if why != away:
                away = why
                note(away)
            rest(RETRY_S, born)
    if print_of_code():               # 걷힌 PC 에 기록 폴더를 되살리지 않는다
        note("새 판이 놓였다 — 물러난다")
    return 0


def adopt() -> int:
    """작업을 이 판으로 걸고 바로 띄운다 — 사람이 작업 스케줄러에서 꺼 둔 것은 안 건드린다."""
    sys.path += [str(BRIEF / "scripts"), str(BRIEF / "unattended")]   # 이 차례다 — 두 폴더에 같은 이름의 파일이 있다
    import task_base as TB
    hung = TB.ask(TB.query_command(TASK_NAME))
    if hung.code < 0:                 # 못 물었다 — 꺼 둔 것일 수 있어 덮어 걸지 않는다
        print(f"못 했다: 작업 스케줄러에 못 물었다 — {hung.err}")
        return 1
    if hung.code == 0 and not TB.is_enabled(TB.read_definition(hung.out)):
        print(SAY.format("이 PC 에서 꺼 둠"))
        return 0
    path = HOME / "task.xml"
    TB.write_xml(path, TB.DEFINITION.format(
        description=escape(DESCRIPTION), every=AGAIN_MIN, start=SINCE, user=escape(TB.user_id()), logon_delay=0, enabled="true",
        limit=NO_LIMIT, pythonw=escape(str(TB.windowless_python())), arguments=escape(f'-X utf8 -I "{HERE / pathlib.Path(__file__).name}" listen'),
        workdir=escape(str(pathlib.Path.home()))))      # 떠 있는 동안 쥐는 폴더다 — 스킬이나 기록 폴더면 설치가 못 옮기고 못 지운다
    try:
        done = TB.ask(TB.register_command(TASK_NAME, path))
    finally:
        path.unlink(missing_ok=True)
    if done.code == 0:
        done = TB.ask([TB.SCHTASKS, "/Run", "/TN", TASK_NAME])
    if done.code != 0:
        print(f"못 했다: 작업을 못 걸었다 — {(done.err or done.out).strip() or done.code}")
        return 1
    print(SAY.format("켬 · 로그인하면 창 없이 뜬다"))
    return 0


def main() -> int:
    if sys.stdout is None:            # 창 없는 파이썬에는 찍을 데가 없다
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    ap = argparse.ArgumentParser(description="아뜰리에 화면에 붙인 잠긴 문서를 읽고 고칠 지면을 찍는 이 PC 의 손")
    ap.add_argument("cmd", choices=("adopt", "listen"))
    return {"adopt": adopt, "listen": listen}[ap.parse_args().cmd]()


if __name__ == "__main__":
    sys.exit(main())
