# 손 — code-impact

| 손 | 하는 일 |
|---|---|
| `graph.sh` | graphify(판은 스크립트 머리)를 지금 저장소의 뿌리에서 LLM 없이 부르고, 끝에 「다음:」 한 줄을 낸다. 부르는 꼴은 `sh graph.sh --help` |
| `graph_fill.py` | `graph.sh update` 가 그래프를 지은 뒤 부른다 — 파이썬의 곁 모듈 부름을 더하고, 파일 싣기로 읽힌 파워셸 점 부름은 진짜 함수로 가는 부름 간선으로 이어 단다. 지역 이름을 남의 함수로 이은 간선은 걷는다. `affected` 의 줄에 채운 부름의 표시를 붙이고, 바로 부르는 파일마다 그 파일의 다른 부름 줄을 단다. 무엇을 채우나는 머리말 |
| `version_diff.py` | `graph.sh --probe <판>` 이 부른다 — 같은 나무를 두 판으로 지은 그래프의 부름 간선을 견줘 잃은 것을 댄다. 판을 올리는 차례는 `references/SOURCES.md` 「판 고르기」 |

## 산출물과 준비

그래프는 저장소 뿌리의 `graphify-out/` 에 산다 — 그 저장소의 `.gitignore` · markdownlint 무시 목록이 빼야 한다. 채우기가 걷은
간선 · 더한 간선의 기록 `graph-fill.json` 도 그 곁에 산다. `uv` 와 `python` 이 PATH 에 있어야 한다 — 패키지는 uv 캐시에만 받고 PC 에
설치하지 않으며, 채우기는 표준 라이브러리만 쓴다.

## 잰 것

무엇이 노드가 되고 무엇을 놓치나, 갱신 시간은 `references/SOURCES.md` 의 「잰 값」이 든다.
