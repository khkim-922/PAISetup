# `_check/` — 배관 검사와 종료코드 계약의 사본

이 폴더의 검사·프로브는 판정을 `_verdict.py` 로 찍고 **종료코드로 말한다.** 어느 검사가 무엇을
재나는 각 파일 머리말과 이 씨앗의 `README.md` 가 든다.

**종료코드 계약과 판정 부품의 진본은 검사 씨앗이다** — 곁 씨앗 `check/` 의 `_check/README.md`
종료코드 절과 `_check/_verdict.py`. 여기 있는 `_verdict.py` · `exit_code_check.py` 는 그 사본이라
머리말 곁말(사본 표식)이 진본을 가리키고, 손으로 고치지 않는다. 사본이 낡았나를 재는
`borrowed_check.py` 도 그 씨앗에 있다 — 이 폴더에는 없다.

```bash
# 두 씨앗이 나란히 있는 자리(씨앗 뿌리)에서
python -X utf8 check/_check/borrowed_check.py gateway/_check --seeds .

# 두 씨앗을 다 받아 간 저장소의 뿌리에서 — 진본 기본값은 `~/.claude/seeds/`
python -X utf8 _check/borrowed_check.py
```

여기서만 드는 부품은 셋이다.

- `_fake_cli.py` — 가짜 CLI 를 심는 코드와 **담**(부르기 직전에 무엇이 불릴지 되읽어, 우리가 심은
  가짜가 아니면 거기서 멈추는 울타리). 가짜가 안 서면 이 PC 에 깔린 진짜 CLI 가 불려 검사가 그날의
  구독 사용량을 태우므로, 이 폴더에서 어긋났을 때 값이 제일 큰 파일이다.
- `_plumb.py` + `gateway.conf` — 검사가 앱의 배관을 무는 자리. 아래 §배관 선언.
- `_fake_gateway.py` — 사내 게이트웨이가 실제로 이렇게 굴더라는 무늬와 그 실물 바이트의 **진본**. 이 폴더의
  프로브와 사내 프록시 시험이 불러 쓰고, 아뜰리에는 빌린 사본으로 받는다. 회사에서 새 꼴을 겪으면 여기 더한다.

## 배관 선언 — `gateway.conf`

검사가 앱의 배관 모듈을 무는 길은 `_plumb.py` 와 곁 선언 `gateway.conf` 가 든다 — 선언의 꼴 · 절마다의 규칙 · 「못 쟀다」(2)와
「뺀 자리」(0)의 가름은 `_plumb.py` 머리말이, 받는 사람의 길(언제 · 무엇을 복사하나 · `--show` · `--self-check`)은 씨앗 `README.md`
「길 ②」가 든다. 누가 무는지는 목록을 안 두고 한 줄로 낸다.

```bash
grep -l "^from _plumb import" _check/*.py   # 앵커를 빼면 `_plumb.py` 산문까지 세어 하나 많다
```
