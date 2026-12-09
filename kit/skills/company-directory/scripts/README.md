# 주소록 손

**회사 PC 의 스크립트 · 스킬이 사내 주소록 · 조직도에서 사람을 찾고, 찾은 사람을 다른 손에 넘길 파일로 쓰는 자리다.**

대화에서 쓰는 절차는 스킬 `company-directory` 가 든다. 부르는 꼴 · 내는 것 · 사람 파일의 꼴은 `directory.py` 머리말이, 회사에서 잰 꼴은
`../references/SOURCES.md` 가, 설계의 까닭은 `../references/DESIGN.md` 가 든다 — 여기 옮겨 적지 않는다.

## 돌려 보기

```bash
python -X utf8 -I _check/skills/company-directory/check_directory.py      # 가짜 메일 서버 · 세션 손 대역 위에서 잰다 — node 가 든다
```

검사는 설정 저장소에 있다 — 깔린 스킬 폴더에는 없다. 설정 저장소 루트에서 돌린다. 끝 줄이 「통과 N/N」이면 선 것이다. 실물 주소록과
전화(사규 앱)는 회사 PC 에서 잰다 — 잴 것은 `../references/SOURCES.md` 「회사에서 잴 것」 이 든다.
