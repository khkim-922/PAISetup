"""판정 한 벌 — 검사마다 사본을 뜨던 `report`·`show`·`edge` 와 종료코드 계약을 모은다.

좌표 — AI-prompt-helper (이 판이 난 저장소) · 아뜰리에 `_check/_verdict.py`.
⚠ **빌려 온 자다** — 진본은 claude-config `seeds/check/_check/_verdict.py`(같은 저장소 · 같은 판)이고,
  고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

부르는 꼴 — 검사 머리의 `from _verdict import …` 한 줄. `python -X utf8 _check/<검사>.py` 로 돌면 이
폴더가 이미 경로에 있다. 사본을 뜨지 않는다 — 베끼면 판정 손이 파일마다 갈린다.

찍는 손은 넷이고 축이 달라 다 산다:

  report(이름, ok, 상세=())  계약 판정 — 상세는 실패에만 찍힌다
  show(라벨, 실측, 기대)     값 대조 — 실측값을 늘 찍는다
  edge(문구)                 통과할 때도 보여야 하는 경계 — 실패 상세에 실으면 정작 경고가
                             필요한 통과 화면에서 안 보인다
  unmeasured(이름, 까닭)     판정이 아니다 — 아예 안 잰 자리. 초록에도 빨강에도 안 든다

내는 것 — 계수(`fails()`·`passes()`·`unmeasureds()`) · 종료코드 상수 셋 · 그 자리에서 2 로 나가는 손
(`Unmeasured`) · 자검이 그 「못 쟀다」 길을 재는 손(`refusal`) · 끝 갈림 손(`finish`). 모듈은 스스로 안 나간다 —
검사의 끝은 `return finish(범위)` 한 줄이고, `sys.exit(main())` 이 그 값으로 나간다. 끝 줄의 꼴과
종료코드 차례는 `finish` 가 들고, 파일마다 다른 것은 초록 줄에 다는 범위(무엇을 쟀나) 하나다 —
「전부 통과」는 *여기까지* 통과인데 범위를 안 적으면 전부로 읽힌다.

⚠ **건수를 손으로 적지 않는다** — `finish` 가 이번 판에서 실제로 선 판정을 센다. 범위 글에 따로 적는
  건수도 계수(`len(passes())` 따위)에서 짓는다. 손으로 적은 수는 판정이 늘어도 절이 통째로 사라져도
  그대로라, 마지막 줄만 낡은 말을 하고 종료코드는 글자 하나 안 바뀐다.

부작용 — 무는 순간 `sys.stdout` 을 utf-8 로 다시 잡는다. 까닭은 그 줄의 곁주석이 든다.
"""
import contextlib
import io
import sys

# ⚠ **이 줄을 걷으면 리디렉션·파이프에서만 검사가 죽는다.** 한글 Windows 는 stdout 을 cp949·strict
#   로 잡는데, 판정 기호(`show` 의 ✅·❌ · `edge` 의 경고표 · `unmeasured` 의 긴 줄표)는 그 표에 없어
#   검사를 다 끝내고 찍다가 죽는다 — 통과한 검사가 실패로 읽힌다. 진짜 콘솔은 무사해 `> log` 나 `| head`
#   를 거는 순간에만 보이고, 리눅스 CI 도 못 잡는다.
# 여기 서는 까닭 — 판정을 찍는 검사가 다 이 모듈을 문다. 진입점마다 손으로 붙이면 새 검사가 날 때마다
# 빠지고, 빠진 자리는 아무 뜻도 없는 빨강으로만 보인다.
# stderr 는 파이썬이 `backslashreplace` 로 잡아 애초에 안 죽으므로 안 든다.
sys.stdout.reconfigure(encoding="utf-8")

# 종료코드 계약 — 숫자의 진본은 이 셋이고, 뜻은 곁 `README.md` §종료코드 가 든다.
# 훅도 CI 도 화면 문구를 안 읽고 코드만 보므로 이 갈림이 곧 계약이다.
EXIT_OK = 0             # 쟀고 맞다
EXIT_MISMATCH = 1       # 어긋났다
EXIT_UNMEASURED = 2     # 못 쟀다 — 초록이 아니다. 아예 안 잰 자리다

FAILS = []
PASSES = []
UNMEASURED = []


class Unmeasured(SystemExit):
    """「못 쟀다」로 그 자리에서 나가는 손 — `raise Unmeasured(까닭)` 이 까닭을 stdout 에 찍고 2 로 나간다.

    `str(예외)` 는 그 까닭을 그대로 낸다 — 부름이 서나를 묻는 검사가 그 말로 문다.
    까닭을 짓는 자리에서 찍는 것은 종료코드를 숫자로 줘야 2 로 나가기 때문이다 — 숫자를 주면 파이썬이
    아무것도 안 찍어 사람이 까닭을 잃는다.

    ⚠ **`raise SystemExit("글자")` 를 쓰지 않는다.** 파이썬은 그 글자를 stderr 로 찍고 무조건 1 로 나가,
      화면은 「[안 잼]」이라고 맞는 말을 하는데 훅·CI 만 조용히 「어긋났다」로 읽는다.
    """

    def __init__(self, why):
        super().__init__(EXIT_UNMEASURED)
        self.why = str(why)
        print(self.why)

    def __str__(self):
        return self.why


def report(name, ok, detail=()):
    """계약 판정 — 이름을 맞음 · 어긋남 계수에 올리고 한 줄 찍는다.

    상세(줄들)는 실패에만 찍는다. 통과에도 보여야 하는 말은 `edge()` 로.
    """
    (PASSES if ok else FAILS).append(name)
    print(f"[{'OK ' if ok else 'NG '}] {name}")
    for row in detail if not ok else ():
        print(f"       {row}")


def show(label, got, want):
    """값 대조 — `got == want` 로 계수에 올리고 실측값을 늘 찍는다. 초록이어도 무엇을 봤는지가 남는다."""
    ok = got == want
    (PASSES if ok else FAILS).append(label)
    print(f"  {'✅' if ok else '❌'} {label}: {got!r}" + ("" if ok else f"  ← 기대 {want!r}"))


def edge(text):
    """통과할 때도 보여야 하는 경계 문구를 찍는다 — 판정이 아니라 범위의 고지라 계수에 안 든다."""
    print(f"  ⚠ {text}")


def unmeasured(name, why):
    """재려던 자리가 비었다 — 못 잰 계수에 올리고 찍는다. 판정을 안 낸 것이지 통과가 아니다.

    나가지는 않는다 — 종료코드 2 는 부르는 쪽이 `unmeasureds()` 를 보고 세운다.
    """
    UNMEASURED.append(name)
    print(f"[?  ] {name} — 못 쟀다: {why}")


def refusal(call, *args):
    """`call(*args)` 가 「못 쟀다」(`Unmeasured`)로 나가면 그 예외를, 그냥 돌아오면 None 을 낸다.

    자검이 「못 읽으면 2 로 나간다」는 길을 재는 자리용이다 — 나가며 찍는 까닭 글은 삼켜 화면에 안 섞이고, 그 글은
    `str(예외)` 가 든다. 계수는 건드리지 않는다.
    """
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            call(*args)
        except Unmeasured as exc:
            return exc
    return None


def fails():
    """어긋난 판정의 이름들(사본) — 요약·종료코드는 부르는 쪽이 이걸로 세운다."""
    return list(FAILS)


def passes():
    """맞은 판정의 이름들(사본) — 초록 줄의 건수가 여기서 나온다.

    `edge()` 는 안 든다 — 판정이 아니라 범위의 고지라, 세면 「몇 건을 쟀나」가 부풀어 도로 거짓말이 된다.
    """
    return list(PASSES)


def unmeasureds():
    """못 잰 자리의 이름들(사본) — 하나라도 있으면 초록이 아니다(`EXIT_UNMEASURED`)."""
    return list(UNMEASURED)


def finish(scope=""):
    """검사의 마지막 갈림 — 계수를 셈해 끝 줄을 stdout 에 찍고 종료코드를 낸다. 나가지는 않는다.

    차례 — 어긋남이 있으면 1(못 잰 자리가 함께 있으면 그 이름도 한 줄 더) · 없고 못 잰 자리가 있으면 2 ·
    판정이 한 건도 안 섰으면 2(아무것도 안 잰 초록은 거짓말이다) · 아니면 0 과 초록 줄. `scope` 는 초록 줄에
    「무엇을 쟀나」로 붙는다.
    끝 줄도 판정 줄과 같은 stdout 이다 — 파이프에서 stdout 은 모였다 나가고 stderr 는 바로 나가, 둘로 가르면
    끝 줄이 판정 줄보다 먼저 찍힌다.
    """
    if FAILS:
        print(f"❌ {len(FAILS)}건 어긋남 — {' · '.join(FAILS)}")
        if UNMEASURED:
            print(f"   그 밖에 {len(UNMEASURED)}건은 못 쟀다 — {' · '.join(UNMEASURED)}")
        return EXIT_MISMATCH
    if UNMEASURED:
        print(f"⚠ {len(UNMEASURED)}건 못 쟀다 — {' · '.join(UNMEASURED)} (판정 {len(PASSES)}건은 통과)")
        return EXIT_UNMEASURED
    if not PASSES:
        print("⚠ 판정이 한 건도 안 섰다 — 못 쟀다" + (f" ({scope})" if scope else ""))
        return EXIT_UNMEASURED
    print(f"✅ 전부 통과 (판정 {len(PASSES)}건" + (f" — {scope}" if scope else "") + ")")
    return EXIT_OK
