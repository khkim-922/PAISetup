# 깔기 전 점검 손

## 돌려 보기

```bash
python -X utf8 -I vet.py npm:event-stream@3.3.6          # 악성으로 내려간 판 — 「깔지 말 것」
python -X utf8 -I vet.py winget:IrfanSkiljan.IrfanView   # 개인 · 비상용만 무료 — 회사 기준에 걸림
python -X utf8 -I vet.py pypi:requests==2.19.0 npm:esbuild@0.24.0   # 고친 판이 있는 취약점 · 설치 스크립트
python -X utf8 -I vet.py "C:/path/setup.exe"             # 받은 설치 파일 — 해시 · 서명 · Defender
python -X utf8 -I vet.py requirements.txt                # 목록 파일 — 안의 패키지마다 한 대상
```

출력의 끝 줄은 늘 「다음: …」 이고, 대상마다 「사실 파일」 경로가 선다 — 모은 사실 · 신호 · 바탕 판정이 다 그 JSON 에 있다. 조각마다 하는 일은
각 파일의 머리말이 든다 — 입구는 `vet.py`, 받아 오는 손은 `collect.py`, 셈하는 손은 `signals.py` 다.
