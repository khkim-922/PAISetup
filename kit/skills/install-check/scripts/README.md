# 코드 지도 — 무엇을 고치려면 어느 파일인가

**먼저 글인가 코드인가를 가른다.** 받은 사실을 어떻게 읽고 판정을 올리거나 내리나 · 판정 한 장의 꼴은 `SKILL.md` 가 정하고, 어디서 무엇을 받나 · 어느 값부터 막음 · 주의 · 알림인가는 코드가 정한다.

## 파일마다 맡은 일

<!-- drawn:file-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `vet.py` | 설치 전 점검의 입구 — 대상을 하나씩 차례로 재어(``collect``) 사실 파일로 남기고, 그 파일에서 신호를 뽑아(``signals``) 사람이 읽을 줄로 찍는다. |  |
| `collect.py` | 대상 하나의 사실을 원천마다 받아 모으고, 원천마다 닿았나를 적어 한 사전으로 낸다 — 받아 오는 손이다. | 라이선스 표제를 찾는 앞 글자 수(`LICENSE_TITLE_SPAN`) |
| `artifact.py` | 설치에 쓰일 압축본 하나를 **실행 없이** 새 빈 폴더에 받고 풀어, 설치 때 도는 글과 의심 자리를 뽑는다. | 설치 때 도는 글 하나를 모델에게 넘기는 길이(`TEXT_LIMIT`) · 이보다 큰 파일은 AI 에게 하는 말을 찾지 않는다(`SCAN_TEXT_MAX`) |
| `depsdev.py` | deps.dev 에서 패키지 한 판의 SPDX 라이선스와, 그 판을 깔면 함께 오는 의존성 판 목록을 받는다. |  |
| `github_repo.py` | GitHub 저장소 하나의 사실을 받는다 — 라이선스(SPDX) · 별 · 만든 날 · 마지막 push · 보관 여부 · 최신 릴리스의 내려받을 파일. |  |
| `licenses.py` | 라이선스 이름 · 문구를 회사 사용의 갈래(무료 · 카피레프트 · 비상용 전용 · 유료 · 모름)로 가른다. |  |
| `npm_registry.py` | npm 레지스트리에서 패키지 한 판의 사실을 받는다 — 판 풀기 · 라이선스 · 설치 때 도는 스크립트 · 공개일 · 관리자 · 내려받기 · 압축본. |  |
| `osv.py` | OSV 에 여러 패키지 판을 한 번에 묻고, 걸린 취약점 · 악성 판정을 패키지마다 줄로 낸다. |  |
| `pypi_registry.py` | PyPI 에서 패키지 한 판의 사실을 받는다 — 판 풀기 · 라이선스 칸 · 철회 · 프로젝트 상태 · 파일 꼴 · 내려받기 · 압축본. |  |
| `scorecard.py` | OpenSSF Scorecard 에서 GitHub 저장소 하나의 보안 관행 점수를 받는다. | 이 점수 이하인 항목을 이름으로 든다(`LOW_CHECK`) |
| `signals.py` | 모은 사실(``collect.gather`` 의 사전)을 정한 규칙으로 판정한다 — 취약점 등급 · 공개된 때 · 서명 · 게시자 · 라이선스마다 몇 줄로 말하고 막음 · 확인 · 참고 가운데 무엇인지와 그 문장을 짓고, 그 신호만으로 바탕 판정을 낸다. |  |
| `vscode_market.py` | VS Code 마켓플레이스에서 확장 하나의 사실을 받는다 — 게시자 인증 · 가격 · 설치 수 · 최신 판 · 라이선스 글 · VSIX. |  |
| `winget_manifest.py` | winget 패키지 하나의 사실을 공개 매니페스트 저장소(microsoft/winget-pkgs)에서 받는다 — 댄 판이나 가장 높은 판을 골라 게시자 · 라이선스 문구 · 설치 파일 주소와 SHA256 을 읽는다. |  |
| `localscan.py` | 받은 파일 · 폴더를 이 PC 에서 잰다 — SHA256 · 디지털 서명(Authenticode) · Microsoft Defender 사용자 지정 검사. |  |
| `net.py` | 바깥 원천에 HTTP 로 묻는 한 자리 — 답을 JSON 이나 바이트로 내고, 못 닿거나 요청이 많다고 막히면 다시 묻지 않고 형 있는 예외로 알린다. |  |
| `targets.py` | 사람이 댄 대상을 점검할 대상 목록으로 푼다 — 종류 머리를 단 이름 · GitHub 주소 · 받은 파일 · 의존성 목록 파일(안의 어느 줄을 재고, 어느 줄을 왜 못 재나까지)을 알아본다. |  |
| `consts.py` | 설치 전 점검이 쓰는 이름 붙은 값 — 원천 주소 · 시한 · 문턱 · 높은 취약점 등급 · 흔한 라이선스 이름의 다른 표기 · 의심 낱말을 한 자리에 둔다. | 질의 칸 종류(`VSMARKET_FILTER_NAME`) · 이보다 큰 압축본은 받지 않는다(`ARTIFACT_MAX_BYTES`) · 받아 둔 라이선스 목록을 다시 안 받고 쓰는 날(`LICENSEDB_DAYS`) · 처음 공개된 지 이보다 짧으면 「새 패키지」(`NEW_PACKAGE_DAYS`) · 마지막 판이 이보다 오래면 「손 놓은 듯」(`STALE_DAYS`) · OpenSSF Scorecard 가 이보다 낮으면 참고로 올린다(`LOW_SCORECARD`) · 위협 없음(`DEFENDER_CLEAN`) · 위협을 찾았다(`DEFENDER_FOUND`) · 초(`DEFENDER_TIMEOUT`) |

<!-- /drawn:file-map -->

## 돌려 보기

```bash
python -X utf8 -I vet.py npm:event-stream@3.3.6          # 악성으로 내려간 판 — 「깔지 말 것」
python -X utf8 -I vet.py winget:IrfanSkiljan.IrfanView   # 라이선스가 낱말뿐이라 확인 — 약관을 읽어 가린다
python -X utf8 -I vet.py pypi:requests==2.19.0 npm:esbuild@0.24.0   # 고친 판이 있는 취약점 · 설치 스크립트
python -X utf8 -I vet.py "C:/path/setup.exe"             # 받은 설치 파일 — 해시 · 서명 · Defender
python -X utf8 -I vet.py requirements.txt                # 목록 파일 — 안의 패키지마다 한 대상
```

출력의 끝 줄은 늘 「다음: …」 이고, 대상마다 「사실 파일」 경로가 선다 — 모은 사실 · 신호 · 바탕 판정이 다 그 JSON 에 있다.
