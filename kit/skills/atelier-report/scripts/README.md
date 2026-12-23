# 아뜰리에 손

**이 PC 의 스크립트가 아뜰리에 서버의 문을 밟아 보고를 짓고 · 고치고 · 판을 받아, 그 HTML 을 메일 손에 건네는 파일이다.**

조각마다 맡은 일과 사람의 동작마다 밟는 서버 문은 `../references/DESIGN.md`(조각 지도 · 남이 읽는 이름 표 포함), 빌린 서버 계약과
회사에서 잴 것은 `../references/SOURCES.md`, 대화에서 쓰는 차례는 스킬 `atelier-report` 가 든다.

- **검사** — 영구 검사는 없다. 깨지는 길(목록에 없는 디자인 · 추천을 못 읽음 · 드라이런 · 넘김 표 없음 · 그림 파일 없음 · 블록 하나로 안
  맞는 그림 자리 · 그림이 지면에서 빠짐)이 다 종료 값과 「다음:」 줄로 시끄럽고, 지은 HTML 은 보내기 전에 사람이 본다

## 돌려 보기

로컬 아뜰리에 서버를 `ATELIER_URL` 로 가리키고(안 떴으면 `atelier.py serve` 가 띄운다), 그 서버에서 닿는 갈래를 `ATELIER_REPORT_PROVIDER` 로 준다(안 주면
부른 앱과 든 키로 고른다 — 회사 갈래는 회사 게이트웨이에 닿는 망에서만 열린다). 서버 PC 의 구독 갈래(`claude-cli`)는 키 없이 간다.

```bash
python -X utf8 -I atelier.py designs                                    # 모델 없음
python -X utf8 -I atelier.py make --source-file 글.md --design futurem-internal
python -X utf8 -I atelier.py fix <문서>                                  # 그림 형편 — 모델 없음 · 종료 2
python -X utf8 -I atelier.py fix <문서> --figure "1:width=150%"          # 그림 문 — 모델 없음
python -X utf8 -I atelier.py fix <문서> --ask "요청" --attach 바뀐글.md --attach "그림.png@after=글자"   # 바뀐 원문 · 그림을 실은 말로 고치기
```

서버 없이 그림 박기만 볼 때는 atelier 의 파이썬으로 `source.embed_images` 가 낸 글을 `app.assemble.fold_data_images` ·
`assemble.assemble` 에 댄다 — 그림 수만큼 자리표가 제 줄에 서고 `unfoldable` 이 비면 선 것이다.
