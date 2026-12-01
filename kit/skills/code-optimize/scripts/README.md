# 돌려 보기

조각이 무엇을 하나는 `../references/DESIGN.md` 의 조각 지도가, 줄의 꼴과 못 보는 것은 각 파일의 머리말이 든다. 표준 라이브러리만 쓴다.

## 훑기

```sh
python -X utf8 -I sweep.py <뿌리>                       # 모든 축
python -X utf8 -I sweep.py <뿌리> --axis unreached --axis loads
python -X utf8 -I sweep.py <뿌리> --refs <저장소 뿌리>   # 닿음을 찾을 나무를 따로 줄 때
python -X utf8 -I sweep.py --self-check                 # 심은 대조만
```

줄은 탭으로 가른 칸이고 첫 칸이 갈래다 — 표로 옮기려면 표준 출력을 파일로 받는다. 끝의 `CONTROL` 줄에 `FAIL` 이 하나라도 서면 그 축의
셈은 믿지 않는다. `NEXT` 줄이 다음 걸음을 댄다.

## 뼈대

```sh
sh <code-impact 스킬>/scripts/graph.sh update .     # 그래프를 지금 트리에 맞춘다(저장소 뿌리에서)
python -X utf8 -I tree.py <단위 폴더>
```

## 대조를 물려 보기

표본(`fixtures/<축>/`)을 한 군데 고쳐 결함을 빼거나(양성) 심고(음성) `--self-check --axis <축>` 을 돌리면 그 대조가 `FAIL` 로 선다.
고친 표본은 되돌린다.
