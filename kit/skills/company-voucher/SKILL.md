---
name: company-voucher
description: "사내 전자전표 시스템(eacc)에서 전표를 찾고, 전표 한 건의 결재 흐름 · 적요 · 금액 · 첨부(세금계산서 · 견적서 · 명세서)를 보고 받을 때 부른다 — 전표번호(열 자리 · 19… 로 시작)를 쥐었거나, 비용 · 법인카드 사용의 근거 서류를 찾아야 하는 순간이다. 「이 전표 첨부 받아 줘」 · 「1900992705 누가 결재했어」 · 「지난주 행거 구매 전표 찾아 줘」. 읽기만 한다."
metadata:
  work-kinds: 회사 · 결재 · 숫자
  needs-skills: ep-login
  reads-mine: 전표
---

# 전자전표는 전표번호로 잇는다

<!-- drawn:fix-line · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 고치는 일 — 이 스킬의 동작을 고치거나 코드를 찾는 일이면 `scripts/README.md` 한 장만 읽는다. 글을 고칠 일인지 코드를 고칠 일인지, 어느 파일의 어느 값인지가 거기서 정해진다
<!-- /drawn:fix-line -->

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

전자전표 시스템은 법인카드 · 세금계산서 · 일반비용 전표를 결재에 올려 SAP 에 넘긴다. 넘긴 전표번호는 SAP 전표번호 그대로라, BI 나 메일에서
받은 열 자리 번호로 이 시스템의 결재 흐름과 첨부를 찾는다.

```bash
V="<이 스킬>/scripts/voucher.py"
python -X utf8 -I "$V" find --text 행거 --site 세종캠퍼스 --posted-from 2026-11-01 --posted-to 2026-11-30   # 화면 상세 검색의 칸을 아무 조합으로 — 칸은 find --help
python -X utf8 -I "$V" find --dept <부서> --posted-from 2026-01-01 --posted-to 2026-12-31 --out <파일.json>   # 걸린 전표 전부와 상태마다의 합
python -X utf8 -I "$V" show 1900992705 1900992706                           # 전표마다 줄 · 결재 라인 · 전표내역 · 첨부 이름
python -X utf8 -I "$V" save 1900992705 1900992706 --out <폴더>              # 첨부를 다 받는다
```

- 물음에 든 조건은 한 `find` 에 다 싣는다 — 넓게 받아 줄을 눈으로 거르지 않는다. 기간을 안 주면 전기일이 지난 한 해와 앞날인 전표만 찾으니, 답의 `period` 를 사용자에게
  함께 말한다
- 건수가 아니라 줄 전부나 합이 드는 물음은 `--out` 으로 받는다 — 답에 실린 줄은 앞의 일부다. 계정 · 부서의 비용 합계처럼 결재와 상관없는 숫자는
  전자전표가 아니라 스킬 bi-matrix-data 가 낸다
- 전표가 여럿이면 한 명령에 다 준다 — 부를 때마다 새로 로그인한다
- 받은 첨부는 그 파일을 열어 읽는다 — PDF · 그림은 바로, DRM 이 감싼 오피스 파일은 스킬 drm-office-read 로
- 목록은 쓰는 사람의 모니터링 권한만큼 보인다. 남의 결재 · 첨부를 사람에게 옮길 때는 물음에 든 것만 옮긴다
