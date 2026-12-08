"""봉투와 손잡이 — 계약 셋의 봉투가 규격대로 서고, 변수로 연 손잡이가 실제로 봉투를 바꾸나.

    python -X utf8 _check/envelope_check.py

내는 것 — 0 맞다(근거를 대고 뺀 자리가 있어도) · 1 어긋났다 · 2 못 쟀다(접두어 · 봉투 예산을 못 찾았다 ·
`[no_handle]` 줄에 까닭이 없다 · 표에 그 계약의 갈래가 없다 · 한도 손잡이가 배관에 없다 · 값을 되읽는 자식이
졌다). 끝까지 돈 판에서는 어긋남이 못 잰 자리보다 먼저다(1).
바깥으로 안 나간다 — 봉투를 짓기까지만 한다(`providers.envelope` 는 순수 함수다).

이 시험이 지키는 계약 여섯:
  ① anthropic — 캐시 경계가 층 사이마다 서고 예산(`SYSTEM_MARKS_BUDGET`)을 안 넘는다 ·
     수명이 기본이 아니면 `ttl` 이 함께 실린다 · 베타 낱말은 갈래 표의 칸이 든다
  ② gemini — 생각 손잡이(`GEMINI_THOUGHTS`)가 켜면 `thinkingConfig` 가 실리고 끄면 아예
     안 실린다(빈 표를 보내지 않는다)
  ③ openai — 출력 상한이 그 계약의 이름(`max_output_tokens`)으로 앉고 `store` 가 꺼져 있다
  ④ 캐시 수명은 한 손잡이다 — `5m` 이면 `ttl` 필드도 그 수명을 여는 베타 낱말도 함께
     안 나간다. 한쪽만 꺼지면 「1시간을 열어 달라」 말해 놓고 5분 봉투를 보내는 어긋난
     요청이 되고 게이트웨이는 안 운다
  ⑤ 한도는 변수로 열려 있다 — 시간 벽 · 이어받기 바퀴 · 봉투 상한 · 출력 상한.
     손잡이마다 판정 하나다: 넷을 한 줄로 묶으면 하나가 안 서도 넷이 함께 빨강이라
     어느 것이 없는지가 화면에서 안 갈린다
  ⑥ 기본 갈래에 모르는 이름을 적으면 불러오기는 서되 첫 자격(`creds`)과 `configure()` 가 그 이름을
     말하며 선다 — 오타가 조용히 딴 갈래로 안 가고, 남의 틀린 손잡이가 불러오기를 안 넘어뜨린다
  ⑦ 부르는 쪽이 넘긴 값이 이긴다 — 차례는 `configure(...)` → 환경 → 기본. 환경에 틀린 손잡이가 걸려
     있어도 불러오기가 서고, 넘긴 값(출력 상한 · 기본 갈래 · 모델 표 · 캐시 수명 · 기록 자리)이 그대로
     자격에 앉는다. 모르는 손잡이 이름은 그 자리에서 선다

⚠ 환경 → 기본 길(④⑤⑥⑦)은 불러올 때 도는 길이라 새 프로세스에 손잡이를 주고 되읽는다 — 재는 자리가
  매번 같아야 해서다. `configure` 는 이 프로세스에서도 값을 바꾸지만 같은 까닭으로 자식에서 잰다.

그 앱이 안 여는 손잡이는 「뺀 자리」다. 한도를 상수로 박고 기본 갈래를 환경변수로 안 여는 앱이
있다 — 곁 선언 `_check/gateway.conf` 의 `[no_handle]` 이 그 까닭을 들면 ⑤의 그 한도와 ⑥ 셋이
근거를 대고 뺀 자리로 내려간다: 이름과 까닭을 판정 자리에 찍고 종료 `0` 이다. 빨강도 「못 쟀다」(2)도
아니다 — 재려던 자리가 빈 것이 아니라 **잴 것이 애초에 없다.** 선언이 비면 「손잡이가 다 있다」가
기본이라, 선언을 안 채운 저장소는 다 잰다.
"""
import functools
import json
import os
import sys
from pathlib import Path

from _verdict import (EXIT_MISMATCH, EXIT_UNMEASURED, Unmeasured, edge, fails, passes, show,
                      unmeasured, unmeasureds)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from _plumb import (NO_HANDLE, Missing, blank_reasons, first_lane, gateway, get,  # noqa: E402 — 배관은 선언이 고른다
                    providers, run_child, slot)
from _plumb import cut_off as _cut_off  # noqa: E402 — 부르는 모양은 아래 `cut_off(이름, 손잡이)`

# 이 둘만 `get` 으로 문다 — 형제 사이에서 이름이 갈리는 자리다. 접두어는 배관에 속성으로
# 없는 저장소가 둘이고(선언 `[values]` 가 값을 든다), 봉투 예산은 이름이 갈린 저장소가 있다
# (`CACHE_MARK_CAP`). 나머지는 어느 저장소나 같은 이름으로 살아 모듈에서 그대로 나온다.
# ⚠ **못 찾으면 「못 쟀다」(2)다 — 기본값을 지어내지 않는다.** 접두어를 지어내면 자식이 아무
#   손잡이도 안 받은 채 돌아 절 셋이 「비운 판」으로 초록이 되고, 예산을 지어내면 경계 판정이
#   그 앱의 예산이 아니라 씨앗의 수를 잰다.
try:
    P = get("ENV_PREFIX")
    MARKS_BUDGET = get("SYSTEM_MARKS_BUDGET")
except Missing as why:
    raise Unmeasured(f"⚠ 봉투를 재는 재료를 못 찾았다 — {why}") from why

ASK = [{"role": "user", "content": "묻는다"}]

# 절 [5] 가 재는 한도 넷 — `(이름, 얹어 볼 값, 사람 말)`. 손잡이마다 판정 하나다.
# ⚠ 얹는 값은 그 앱의 기본값과 겹치지 않을 만큼만 낮다 — 겹치면 손잡이가 안 서는 판도
#   초록이 된다. 이 넷은 형제 어느 앱에서도 기본값이 이 수가 아니다.
LIMITS = (("TIMEOUT_S", "7", "시간 벽"),
          ("MAX_CONTINUE", "2", "이어받기 바퀴"),
          ("MAX_ENVELOPE_CHARS", "123", "봉투 상한"),
          ("WALL_MAX_TOKENS", "99", "출력 상한"))
# 이 검사가 무는 손잡이 — 선언의 `[no_handle]` 에서 이 이름들만 본다. 남의 판정을 여는
# 줄까지 여기서 들면 이 검사가 안 재는 자리의 결함으로 나가떨어진다.
HANDLES = ("PROVIDER",) + tuple(name for name, _, _ in LIMITS)
# 까닭이 빈 선언은 「못 쟀다」(2)다 — 「근거를 대고」가 뺌의 조건이라 까닭이 곧 그 근거다.
# 빈 채로 받으면 판정이 「」 하나를 달고 사라지고, 말없이 안 받으면 적은 사람은 왜 그대로
# 빨강인지 모른다. 둘 다 조용하므로 그 자리에서 말하고 나간다.
_blank = blank_reasons(HANDLES)
if _blank:
    raise Unmeasured(f"⚠ 선언 `[no_handle]` 에 까닭이 없는 줄이 있다 — {' · '.join(_blank)}. "
                     "뺄 근거가 곧 그 까닭이라 빈 줄로는 못 뺀다. 이 앱이 왜 그 손잡이를 안 "
                     "여나를 적거나, 손잡이가 있으면 그 줄을 지운다")
CUT_OFF = []
cut_off = functools.partial(_cut_off, prefix=P, cut=CUT_OFF)       # `cut_off(판정 이름, 손잡이 이름)`


def creds_of(contract):
    """그 계약을 쓰는 첫 갈래(로컬 빼고)의 자격 — 키를 실어 봉투가 실제 꼴로 서게.

    표에 그 계약의 갈래가 없으면 `Unmeasured` 로 그 자리에서 나간다(종료 2).
    """
    pid = first_lane(contract)
    if pid is None:
        raise Unmeasured(f"표에 {contract} 계약의 갈래가 없다")
    return gateway.creds(provider=pid, token="k")


def peek(code, **env_over):
    """새 프로세스에 손잡이를 얹어 값을 되읽는다 — 굳는 값은 이 길로만 잰다.

    받는 것: 자식이 돌 코드(`gateway` · `providers` 가 올라 있다) · 얹을 환경변수. 부모 환경의 `{P}_` 손잡이는 걷고 얹는다.
    내는 것: (종료 값, stdout 앞뒤 공백 걷은 것, stderr). 자식이 120초를 넘기면 `TimeoutExpired` 가 그대로 오른다.
    """
    env = {k: v for k, v in os.environ.items() if not k.startswith(P + "_")}
    env.update(env_over)
    return run_child(code, env)


def section_anthropic():
    """[1] anthropic — 캐시 경계 · 수명 · 베타 낱말."""
    print("[1] anthropic — 경계 · 수명 · 베타 낱말")
    c = creds_of(gateway.CONTRACT_ANTHROPIC)
    for n, want in ((1, 1), (2, 1), (3, 2), (6, MARKS_BUDGET)):
        env = providers.envelope([f"층{i}" for i in range(n)], ASK, c)
        marks = [b for b in env.body["system"] if b.get("cache_control")]
        show(f"층 {n} — 경계 {want} (예산 {MARKS_BUDGET} 안)", len(marks), want)
    env = providers.envelope(["층0", "층1"], ASK, c)
    show("수명이 기본(5m)이 아니면 ttl 이 실린다",
         env.body["system"][0]["cache_control"].get("ttl"), gateway.CACHE_TTL)
    show("베타 낱말은 갈래 표의 칸이 든다 — 손글자가 아니다",
         env.headers.get("anthropic-beta"), ",".join(c.betas))


def section_gemini():
    """[2] gemini — 생각 손잡이."""
    print("\n[2] gemini — 생각 손잡이")
    c = creds_of(gateway.CONTRACT_GEMINI)
    env = providers.envelope(["층"], ASK, c)
    show("켠 판 — thinkingConfig 가 실린다",
         env.body["generationConfig"].get("thinkingConfig"), {"includeThoughts": True})
    show("출력 상한은 그 곁에 그대로 선다 — 다른 겹이다",
         "maxOutputTokens" in env.body["generationConfig"], True)
    show("출력 상한 = 답 크기 + 생각 몫 — 생각이 maxOutputTokens 를 먹는다(실측 · 배관 `GEMINI_THINK_TOKENS` 곁말)",
         env.body["generationConfig"]["maxOutputTokens"], c.max_tokens + gateway.GEMINI_THINK_TOKENS)
    big = providers.envelope(["층"], ASK, c._replace(max_tokens=10**6))
    show("  모델 상한은 못 넘긴다", big.body["generationConfig"]["maxOutputTokens"], gateway.model_cap(c.model))
    was = gateway.GEMINI_THOUGHTS
    gateway.GEMINI_THOUGHTS = False
    try:
        off = providers.envelope(["층"], ASK, c)
    finally:
        gateway.GEMINI_THOUGHTS = was
    show("끄면 그 낱말을 아예 안 싣는다 (양성 대조)",
         "thinkingConfig" in off.body["generationConfig"], False)


def section_openai():
    """[3] openai — 상한 이름과 `store`."""
    print("\n[3] openai — 상한 이름과 store")
    c = creds_of(gateway.CONTRACT_OPENAI)
    env = providers.envelope(["층"], ASK, c)
    show("출력 상한이 그 계약의 이름으로 앉는다", env.cap_field, c.max_tokens_field)
    show("  그 이름에 값이 실린다", env.body.get(env.cap_field), c.max_tokens)
    show("저쪽에 대화를 안 남긴다", env.body.get("store"), False)


def section_cache_ttl():
    """[4] 캐시 수명은 한 손잡이다 — 5m 이면 필드도 낱말도 안 나간다."""
    print("\n[4] 캐시 수명은 한 손잡이다")
    code = ("import json; "
            "print(json.dumps([providers._cache_ctl().get('ttl'), "
            "[b for r in gateway._GATEWAY.values() for b in r.get('betas', ()) "
            "if b == gateway.CACHE_TTL_BETA]]))")
    rc, out, err = peek(code, **{f"{P}_CACHE_TTL": "5m"})
    if rc == 0:
        ttl_off = json.loads(out)
        show("5m 이면 ttl 필드가 안 나간다", ttl_off[0], None)
        show("  그 수명을 여는 낱말도 어느 갈래에도 안 실린다", ttl_off[1], [])
    else:
        for label in ("5m 이면 ttl 필드가 안 나간다", "그 수명을 여는 낱말도 어느 갈래에도 안 실린다"):
            unmeasured(label, f"값을 되읽는 자식이 졌다 — {err.strip()[-200:]}")
    show("기본에서는 낱말이 실린다 (양성 대조)",
         any(gateway.CACHE_TTL_BETA in r.get("betas", ()) for r in gateway._GATEWAY.values()), True)


def section_limits():
    """[5] 한도는 손잡이마다 판정 하나 — 그 앱이 여는 한도 `[(이름, 모듈, 속성, 얹은 값, 말)]` 를 낸다([7] 이 쓴다)."""
    print("\n[5] 한도는 변수로 열려 있다 — 손잡이마다 판정 하나")
    # 넷을 한 줄로 묶지 않는다 — 묶으면 한 손잡이가 안 서도 넷이 통째로 빨강이라 어느 것이
    # 없는지가 화면에서 안 갈린다. 판정이 갈려야 그 앱이 고칠 자리도 갈린다.
    # 좌표는 선언이 푼다(`slot`) — 같은 이름이 배관에 사는 저장소도 말하기에 사는 저장소도 있다.
    # 자식은 `_plumb` 을 못 무므로(`_PLUMB` 곁말), 여기서 푼 좌표를 글자로 건네 제 손으로 그 모듈을
    # 올리게 한다.
    live = []
    for name, want, label in LIMITS:
        if name in NO_HANDLE:
            cut_off(f"{label} — {P}_{name} 가 값을 바꾼다", name)
            continue
        try:
            mod, attr = slot(name)
            get(name)                    # 그 자리에 실제로 있나 — 없으면 `Missing` 이 까닭을 든다
        except Missing as why:
            unmeasured(f"{label}({P}_{name})", str(why))
            continue
        live.append((name, mod.__name__, attr, want, label))
    if live:
        code = ("import importlib, json; "
                "print(json.dumps({n: str(getattr(importlib.import_module(m), a)) "
                "for n, m, a in " + repr([row[:3] for row in live]) + "}))")
        rc, out, err = peek(code, **{f"{P}_{name}": want for name, _, _, want, _ in live})
        if rc == 0:
            got = json.loads(out)
            for name, _, _, want, label in live:
                show(f"{label} — {P}_{name} 가 값을 바꾼다", got.get(name), want)
        else:
            # 자식이 통째로 졌으면 넷 다 안 잰 것이다 — 어긋났다고 말하면 배관이 성한데도
            # 빨강이 나간다. 까닭은 자식의 stderr 가 든다.
            for name, _, _, _, label in live:
                unmeasured(f"{label}({P}_{name})", f"값을 되읽는 자식이 졌다 — {err.strip()[-200:]}")
    return live


def section_unknown_default():
    """[6] 기본 갈래에 모르는 이름 — 불러오기는 서고 첫 자격이 그 이름을 말한다."""
    print("\n[6] 기본 갈래에 모르는 이름")
    if "PROVIDER" in NO_HANDLE:
        # 뺀 자리에서는 자식도 안 올린다 — 손잡이를 안 읽는 앱에서는 모르는 이름을 실어도 자식이
        # 안 서, 잴 것이 없는 자리가 빨강으로 선다.
        cut_off("불러오기는 선다 — 틀린 이름이 import 를 안 넘어뜨린다", "PROVIDER")
        cut_off("첫 자격에서 서고 그 이름과 손잡이 이름을 말한다", "PROVIDER")
        cut_off("  뜰 때 죽이는 길 — configure() 가 그 자리에서 같은 말로 선다", "PROVIDER")
        cut_off("아는 이름이면 그것이 기본이 된다 (양성 대조)", "PROVIDER")
    else:
        # 배관을 무는 것(자식의 머리말 `_PLUMB`)으로는 안 죽는다 — 사용자 환경에 걸린 남의 손잡이가 상주를
        # 못 뜨게 하던 자리다. 세우는 자리는 첫 자격이고, 뜰 때 죽이고 싶은 앱은 뜰 때 `configure()` 를 부른다.
        rc, out, err = peek("print('alive')", **{f"{P}_PROVIDER": "antropic"})
        show("불러오기는 선다 — 틀린 이름이 import 를 안 넘어뜨린다", (rc, out), (0, "alive"))
        rc, out, err = peek("gateway.creds()", **{f"{P}_PROVIDER": "antropic"})
        show("첫 자격에서 서고 그 이름과 손잡이 이름을 말한다",
             rc != 0 and "antropic" in err and f"{P}_PROVIDER" in err, True)
        rc, out, err = peek("gateway.configure()", **{f"{P}_PROVIDER": "antropic"})
        show("  뜰 때 죽이는 길 — configure() 가 그 자리에서 같은 말로 선다",
             rc != 0 and "antropic" in err and f"{P}_PROVIDER" in err, True)
        rc, out, err = peek("print(gateway.DEFAULT_PROVIDER)",
                            **{f"{P}_PROVIDER": list(gateway._GATEWAY)[-1]})
        show("아는 이름이면 그것이 기본이 된다 (양성 대조)", out, list(gateway._GATEWAY)[-1])


def section_configure(live):
    """[7] 부르는 쪽이 넘긴 값이 이긴다 — `live` 는 [5] 가 낸 한도 손잡이들."""
    print("\n[7] 부르는 쪽이 넘긴 값이 이긴다 — configure → 환경 → 기본")
    # 제작자의 앱이 잰 결함이다 — 씨앗을 깔린 자리에서 불러오면 사용자 환경의 `{P}_WALL_MAX_TOKENS=64000` 이
    # 앱이 4000 으로 닫은 출력 상한을 열고, `{P}_PROVIDER=bogus` 가 불러오기를 넘어뜨려 상주가 안 떴다.
    # 둘 다 조용하다 — 상한은 열린 줄 모르고 열리고, 상주는 뜨다 죽는다. 그래서 넷을 잰다: 틀린 환경 위에서
    # 불러오기가 서나 · 넘긴 값이 환경을 이기나 · 다른 접두어를 넘기면 이 접두어 손잡이를 안 읽나 · 박힌 값
    # 넷(접두어 · 모델 표 · 캐시 수명 · 기록 자리)이 넘긴 대로 앉나. 한도 손잡이는 [5] 가 푼 `live` 에서 쓴다
    # — 그 앱이 여는 손잡이만 넘길 수 있어서다.
    rc, out, err = peek("print(hasattr(gateway, 'configure'))")
    if out != "True":
        unmeasured("configure 가 배관에 있다", "이 배관에는 `configure` 가 없다 — 받는 꼴 앞 판의 사본이다")
    elif not live:
        unmeasured("넘긴 값이 환경을 이긴다", "[5] 의 한도 손잡이가 하나도 안 열려 넘길 값이 없다")
    else:
        first, last = next(iter(gateway._GATEWAY)), list(gateway._GATEWAY)[-1]
        # 불러오기를 넘어뜨리던 꼴 둘 — 숫자가 아닌 한도 · 모르는 갈래. 이 판은 「서나」만 본다.
        bad_env = {f"{P}_{live[0][0]}": "글자"}
        if "PROVIDER" not in NO_HANDLE:
            bad_env[f"{P}_PROVIDER"] = "antropic"
        rc, out, err = peek("print('alive')", **bad_env)
        show("환경에 틀린 손잡이가 걸려 있어도 불러오기가 선다", (rc, out), (0, "alive"))
        # 남의 손잡이가 **멀쩡한 값**으로 걸린 판 — 제작자의 앱이 잰 그 꼴(64000 이 닫은 상한을 연다). 틀린 값을
        # 섞지 않는 까닭: 섞으면 넘긴 값을 안 읽는 배관이 `configure` 에서 넘어져 「못 쟀다」로 빠지고 빨강이
        # 안 선다. 여기는 값을 읽어 견줘야 무는 자리다.
        bad_env = {f"{P}_{name}": "64000" for name, *_ in live}
        if "PROVIDER" not in NO_HANDLE:
            bad_env[f"{P}_PROVIDER"] = last
        given = {name: want for name, _, _, want, _ in live}
        if "PROVIDER" not in NO_HANDLE:
            given["PROVIDER"] = first
        code = ("import importlib, json; "
                f"gateway.configure(prefix={P!r}, **{given!r}); "
                "print(json.dumps({n: str(getattr(importlib.import_module(m), a)) "
                "for n, m, a in " + repr([row[:3] for row in live]) + "} | "
                "{'PROVIDER': gateway.DEFAULT_PROVIDER, 'creds': gateway.creds(provider=" + repr(first) + ").max_tokens}))")
        rc, out, err = peek(code, **bad_env)
        if rc == 0:
            got = json.loads(out)
            for name, _, _, want, label in live:
                show(f"{label} — configure({name}=…) 가 환경의 틀린 값을 이긴다", got.get(name), want)
            if "PROVIDER" not in NO_HANDLE:
                show("기본 갈래 — configure(PROVIDER=…) 가 환경이 고른 다른 갈래를 이긴다", got.get("PROVIDER"), first)
            wall = [row for row in live if row[0] == "WALL_MAX_TOKENS"]
            if wall and gateway._GATEWAY[first]["site"] == gateway.SITE_POSCO:
                show("  그 상한이 자격에 앉는다 — 회사 갈래의 max_tokens", got.get("creds"), int(wall[0][3]))
        else:
            for name, _, _, _, label in live:
                unmeasured(f"{label} — configure", f"값을 되읽는 자식이 졌다 — {err.strip()[-200:]}")
        # 다른 접두어를 넘기면 이 접두어의 손잡이는 한 줄도 안 읽는다 — 값은 손잡이 없이 올린 판과 같다.
        probe = ("import importlib, json; "
                 "print(json.dumps({n: str(getattr(importlib.import_module(m), a)) "
                 "for n, m, a in " + repr([row[:3] for row in live]) + "}))")
        rc0, bare, err0 = peek(probe)
        rc, out, err = peek(f"gateway.configure(prefix={P + '_OTHER'!r}); " + probe,
                            **{f"{P}_{name}": want for name, _, _, want, _ in live})
        if rc0 == 0 and rc == 0:
            show("다른 접두어를 넘기면 이 접두어의 손잡이를 안 읽는다 — 손잡이 없이 올린 판과 같다",
                 json.loads(out), json.loads(bare))
        else:
            unmeasured("다른 접두어를 넘기면 이 접두어의 손잡이를 안 읽는다",
                       f"값을 되읽는 자식이 졌다 — {(err or err0).strip()[-200:]}")
        # 박힌 값 넷 — 모델 표 · 캐시 수명 · 기록 자리(접두어는 위에서 섰다). 넘긴 대로 자격과 봉투에 앉는다.
        code = ("import json, pathlib; "
                f"gateway.configure(prefix={P!r}, models={{{first!r}: ('m-given', 'm-2')}}, "
                "CACHE_TTL='5m', LOGS_DIR=pathlib.Path('given-logs')); "
                "print(json.dumps({'model': gateway.creds(provider=" + repr(first) + ").model, "
                "'ttl_word': [b for r in gateway._GATEWAY.values() for b in r.get('betas', ()) "
                "if b == gateway.CACHE_TTL_BETA], 'ttl': providers._cache_ctl().get('ttl'), "
                "'logs': str(gateway.LOGS_DIR)}))")
        rc, out, err = peek(code)
        if rc == 0:
            got = json.loads(out)
            show("모델 표 — 넘긴 표의 첫 항이 그 갈래의 기본 모델이다", got["model"], "m-given")
            show("캐시 수명 — 넘긴 5m 이면 ttl 도 그 낱말도 안 나간다", (got["ttl"], got["ttl_word"]), (None, []))
            show("기록 자리 — 넘긴 자리가 LOGS_DIR 다", got["logs"], "given-logs")
        else:
            for label in ("모델 표", "캐시 수명", "기록 자리"):
                unmeasured(f"{label} — configure", f"값을 되읽는 자식이 졌다 — {err.strip()[-200:]}")
        # 모르는 이름은 그 자리에서 선다 — 오타가 말없이 아무것도 안 바꾸는 것이 제일 비싸다.
        rc, out, err = peek("gateway.configure(WALL_MAX_TOKEN=1)")
        show("모르는 손잡이 이름은 configure 가 그 자리에서 세우고 이름을 말한다",
             rc != 0 and "WALL_MAX_TOKEN" in err, True)
        rc, out, err = peek("gateway.configure(models={'no-such-lane': ('m',)})")
        show("표에 없는 갈래의 모델 표도 그 자리에서 선다", rc != 0 and "no-such-lane" in err, True)


def section_not_measured():
    """[8] 안 잰 것 — 경계 줄."""
    print("\n[8] 안 잰 것")
    edge("게이트웨이가 이 봉투를 실제로 받나 — 실호출 프로브 몫이다. 여기는 **꼴**만 잰다")
    edge("환산비(자/토큰)와 층 셋 이상 봉투의 캐시 적중 — `live_probe.py` 가 재고, 잰 값은 씨앗 `README.md` "
         "「안 잰 자리」 표가 든다")


def main():
    section_anthropic()
    section_gemini()
    section_openai()
    section_cache_ttl()
    live = section_limits()
    section_unknown_default()
    section_configure(live)
    section_not_measured()

    print()
    bad = fails()
    if bad:
        print(f"❌ {len(bad)}건 어긋남 — {', '.join(bad)}")
        sys.exit(EXIT_MISMATCH)
    # ⚠ **마지막 줄이 뺀 자리 수와 못 잰 자리 수를 함께 든다** — 안 적으면 「판정 몇 건」이 전부로
    #   읽혀, 손잡이가 없다고 선언한 앱에서 한도와 기본 갈래 난간이 조용히 사라진다.
    cut = (f" · 근거를 대고 뺀 자리 {len(CUT_OFF)}건(까닭은 위 ⚠ 줄이 든다)" if CUT_OFF else "")
    if unmeasureds():
        print(f"판정 {len(passes())}건 초록{cut} · 못 잰 자리 {len(unmeasureds())} — 초록이 아니다")
        sys.exit(EXIT_UNMEASURED)
    print(f"✅ 전부 통과 (판정 {len(passes())}건{cut} — 봉투와 손잡이 계약)")


if __name__ == "__main__":
    main()
