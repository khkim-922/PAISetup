"""갈 곳 표를 읽어 규범 · 룰 · 에이전트 · 공용 메모리 목차 · 스킬 · Claude 훅 등록을 도구 홈에 놓는 손 하나.

    python -X utf8 tool-homes.py sync  --layer standard|personal --from <뿌리> [--dry-run] [--home <홈>] [--box <값>] [--pick <값>] [--site <값>] [--units <값>]
    python -X utf8 tool-homes.py place [--dry-run] [--home <홈>] [--box <값>] [--pick <값>] [--site <값>] [--units <값>]
    python -X utf8 tool-homes.py check [--home <홈>] [--box <값>] [--pick <값>] [--site <값>] [--units <값>]

부르는 자는 셋이다 — 설치기는 짐으로 표준 층을(`sync --layer standard --from <짐>` · 끝 검증은 `check`), 배포와 세션 훅은
설정 저장소로 개인 층을(`sync --layer personal --from <저장소>`) 채운다. 배포는 `--dry-run` 의 줄을 계획 화면에 싣고 확인
뒤 같은 명령을 돌린다. `--home`(기본 사용자 홈) · `--box` · `--pick` · `--site` · `--units`(조건 · 자리 · 부서 값을 덮는다)는 가짜 홈 시험용이라
부르는 셋은 안 준다.

**무엇이 어느 홈에 어떤 꼴로 가나는 갈 곳 표(`<뿌리>/tool-homes.conf`)만 든다.** 항목 · 길 · 옛 자리와 꼴 · 조건의 뜻은 그
표의 머리가 든다 — 여기서는 놓는 법만 든다. 손은 표를 읽어 PC 의 중립 한 벌 `~/.paisetup` 의 두 층(standard · personal)을
채우고 홈에 놓는다. 어느 도구도 그 한 벌을 스스로 안 읽어서, 제작자 칸이 도구마다 뜻을 갖는다.

sync  — 한 층을 채운다. standard 는 짐에서 표의 층 안의 자리로, personal 은 설정 저장소에서 표의 저장소 자리로. 손과
        표도 제 몸을 층 뿌리에 싣고, personal 은 원본 기록(아래 「원본이 사라진 개인 층」)도 적는다. 층에는 표의 항목과
        손 · 표(개인 층은 원본 기록도)만 든다 — 짐의 다른 것은 안 싣고, 층에 남은 다른 것은 걷는다. 개인 층도 같다.
        항목 안의 `__pycache__` 는 원본이 아니라 안 싣는다. 원본에 그 자리가
        없거나 실을 파일이 하나도 없으면(표 머리) 그 항목은 그 층에서 조용히 빠지고(층에 있었으면 걷는다) 다른 층이
        이긴다 — 짐이 안 싣는 항목(local)이 있고, 씨앗으로 만든 저장소는 제가 둔 원본만 든다. 층을 읽을 때도 파일 없는 항목
        폴더는 없는 것으로 본다. 저장소 자리가 여럿이면(폴더 항목) 그 자리들의 내용을 한 폴더로 합치고, 같은
        이름(항목 폴더 바로 밑)이 두 자리에 다 있으면 그 이름만 ERROR 를 내고 개인
        층에 안 싣는다(다른 층이 이긴다). each 항목의 뿌리에 바로 든 파일은 단위가 아니라 WARN 을 내고 안 싣는다. hook 길의
        항목은 등록 머리말을 든 껍데기와 그 껍데기가 표 머리의 꼴로 부르는 곁 파일만 싣고, 껍데기가 없으면 그 층에서 빠진다. 원본은
        읽기만 하는 자리라 링크(심볼릭 링크 · 정션)를 따라간다 — 항목 자리 자체도, 폴더 항목 안의 폴더 · 파일도. 층에는
        링크 너머의 파일이 실린다. 폴더 항목 안에서 제 조상 폴더를 가리키는 링크(고리)는 안 따라가고, 끊긴 링크는 WARN 을
        내고 그 자리만 건너뛴다. 개인 층의 저장소 자리가 있는데 꼴이 표와 다르면(파일 · 폴더가 바뀜 · 끊긴 링크) WARN 을
        내고 그 자리를 그 층에서 뺀다. 항목마다 곁에 다 지은 뒤 바꿔 끼워 반쯤 채운 항목이 이기지 않게 하고, 바꿔 끼우기가
        막히면(윈도에서 누가 안의 파일을 열어 둠) 옛 항목을 그대로 둔다. 바뀐 것이 없으면 안 쓴다. 그 뒤 놓기를 맡을 층의
        손에게 place 를 넘기고, 그 줄을 이어 끝의 CHANGED 하나로 낸다 — 출력은 한 벌이고, --dry-run 도 채울 줄 뒤에 놓을
        줄을 이어 한 벌로 낸다. 개인 층을 채우러 온 뿌리에 표가 없으면 그 저장소는
        개인 층을 안 든다 — 아무것도 안 쓰고 넘기지도 않는다(`CHANGED=0` · 종료 0). 짐에 표가 없으면 짐이 깨진 것이라
        ERROR 다.
place — 길마다 조건이 서면 항목을 그 항목의 이긴 층에서 놓고, 안 서면 우리 것만 걷는다. 그 뒤 옛 기록(was)의 이름을 가르고,
        옛 자리를 백업으로 옮기고, 옛 기록 파일을 옮기고, 받는 쪽 홈의 러너를 알리고, 원본이 사라진 개인 층을 백업으로
        옮긴다(아래 차례대로). 바뀐 것이 없으면 안 쓴다 — 같은 원본 · 같은 홈으로 다시 돌면 홈에 아무것도 안 쓰고 CHANGED=0 이다.
        import 는 한 자리에 길이 여럿일 수 있다 — 표지 사이에 조건이 서고 이긴 층이 있는 길마다 가져오기 한 줄을 표의
        차례로 두고, 줄이 하나도 없으면 블록을 걷는다. 폴더 항목의 길은 이긴 층의 항목 폴더 안 가져올 파일을 가리키고,
        그 파일이 없으면 그 줄을 빼고 WARN 을 낸다 — 없는 파일을 가리키는 가져오기는 Claude 가 말없이 건너뛴다. 줄을 둘
        파일에 표지가 없으면 옛 통째 사본으로 보고 백업 뒤 블록만 쓴다. 칸을 끄면 블록만 걷고, 표지 없는
        파일은 끈 칸에서 안 건드린다.
        block 과 include 도 한 자리에 길이 여럿일 수 있다 — block 은 이긴 층이 있는 길의 본문을 표의 차례로 이어 한 블록에
        두고(lines 의 룰 줄은 그 뒤), include 는 길마다 가리킴 한 줄을 표의 차례로 둔다. import 블록 · block · include 파일은
        맨 앞에 알림 한 줄(HOME_NOTE)을 같이 둔다 — 늘 읽히는 자리라, 사본을 고치려는 모델이 고치기 전에 그 줄을 본다.
check — place --dry-run 이 바꿀 것이 없으면 0, 있으면 그 줄과 함께 1, 층이나 표가 없으면(또는 못 재면) 2.

**이기는 단위는 항목이다** — 개인 층에 그 항목이 있으면 통째로 개인 층 것이다. 파일 단위로 섞으면 저장소에서 지운 룰이
  지난 릴리스의 표준 층에 남아 계속 깔린다. each 항목은 그 안의 폴더 하나(스킬 하나)가 단위다 — 이름마다 그 이름이 든 앞
  층(개인 → 표준)의 폴더가 통째로 간다. 저장소에서 지운 스킬이 새 짐을 깔 때까지 짐 판으로 놓이는 것은 받아들인 값이다.
**copy 놓기** — 이긴 층의 파일을 바이트 그대로 쓰고 기록에 적는다. 홈의 같은 이름이 기록에 없으면(처음 만남) 바이트가
  같을 때 받아들여 기록에 적고, 다르면 백업 뒤 쓴다. 기록에 든 파일은 원본과 같으면 두고, 다르면 기록의 해시 그대로일 때 덮고, 사람이 고쳤으면(원본에는
  아직 있다) 백업으로 떠 두고 원본 판을 쓴다. 대상 폴더의 다른 파일(놓을 이름이 아니고 기록에도 없는 것)은 안 건드린다. 원본에서 빠졌거나 칸을 끈 것은 아래 걷기가 든다.
**each 항목 놓기** — 놓을 이름은 길의 조건이 선 도구마다 두 층 이름의 합에서 그 도구의 not 과 keep 에 떨어지는 이름을 뺀
  것이다(사외면 inside 이름도 뺀다). 홈의 그 폴더가 없으면 쓰고, 링크면 백업으로 옮기고 쓰고, 기록에 그 폴더 아래 줄이 있으면 copy 그대로다. 기록에
  없으면(처음 만남) 파일 묶음과 바이트가 이긴 층과 같을 때(`__pycache__` 는 두 쪽 다 안 본다) 쓰지 않고 기록에만 올리고,
  다르면(파일이 더 있거나 모자라도) 폴더째 백업으로 옮기고 새로 쓴다 — 우리 것이 아닌 같은 이름 위에 파일 하나씩 덮으면
  사람의 파일이 우리 폴더에 섞여 남는다. 옮기기가 막히면(윈도에서 안의 파일이 열림) ERROR 를 내고 그 이름은 안 건드린다.
  처음 만남의 판정은 옛 기록과 무관하다 — 옛 기록은 걷기에만 쓰인다.
**걷기** — 기록에 있는데 이번에 안 놓는 파일(원본에서 빠졌다 · 칸을 껐다 · not 이 섰다)은 우리가 쓴 그대로면 지우고
  사람이 고쳤으면 백업으로 옮긴다. 걷은 뒤 비거나 `__pycache__` 만 남은 폴더는 copy 대상 폴더 아래에서 위로 걷는다 — 대상
  폴더 자체와 그 위는 그 도구 것이라 둔다.
**옛 기록(was)** — 손 전에 설치기 · 배포가 그 대상 폴더에 놓은 이름을 든 기록이다. place 첫머리에 한 번 읽는다. 이름만 있고
  해시가 없어 사람이 고쳤는지 못 가르므로, 옛 기록의 이름으로 걷는 것은 지우지 않고 늘 폴더째 백업으로 간다. 놓을 이름은
  처음 만남이 가르고, 아닌 이름은 —
    shared · 그 대상의 길 조건이 선다   — 폴더째 백업으로. 기록 파일을 옮긴다. 부서 값이 `keep` 이라 두는 옛 이름이면 폴더도 기록 파일도 둔다
    shared · 조건이 안 선다              — 기록 파일도 그 이름도 안 건드린다(설치기의 칸 없이 까는 걸음의 기록이다)
    shared 아님                          — 지금 어느 층의 그 항목에 있고 같은 대상의 shared 기록에 없으면 폴더째 백업으로.
                                           어느 층에도 없는 이름은 둔다(동료 저장소의 옛 배포가 민 그 사람 스킬일 수 있다) —
                                           그런 이름의 폴더가 홈에 남으면 기록 파일도 두어, 개인 층이 뒤에 서는 판에서 다음
                                           판이 마저 가른다
  기록에 그 폴더 아래 줄이 있는 이름은 손이 이미 맡아 걷기가 가르고, 링크인 대상 폴더 너머는 안 건드린다. 기록 파일은 옛
  자리까지 끝난 뒤 옮기고, 이름 하나라도 못 옮겼으면 둔다.
**옛 자리(old)** — 셋째 칸이 없으면 통째로 옮긴다. 옛 기록이면 그 기록들에 든 이름의 폴더만 옮기고(기록에 없는 것은 말없이
  둔다), 그렇게 옮겨 폴더가 비면 폴더도 옮긴다. was 에 안 든 그 기록 파일은 그 줄이 끝나면 옮긴다. list 면 목록 파일이
  우리가 써 온 꼴일 때만 옮긴다 — 맨 위 열쇠가 entries 하나 · 항목 하나 · 그 열쇠가 path 하나이고, 그 path 가 표의 다른
  old 폴더를 목록 파일 폴더 기준 상대 · `~/…` · 이 PC 홈의 절대 경로로 연다(`/` · `\\` · 끝 `/` · 대소문자 · BOM 을 안
  가린다). 그렇게 여는 항목이 다른 것과 섞였으면 WARN 을 내고 둔다 — 사람이 그 줄만 지운다.
**keep** — 남의 자리다. 그 아래를 쓰지도 · 걷지도 · 비키지도 · 기록하지도 않는다. 놓을 이름이 그 자리에 떨어지면
  WARN 을 내고 건너뛰고, keep 을 품은 copy 대상 폴더가 링크면 옮기지 않고 그 길을 ERROR 로 건너뛴다.
**받는 쪽 홈의 러너** — not 이름의 폴더가 그 도구의 홈(`*` 는 모든 홈)에 기록 밖으로 있으면 칸과 무관하게 WARN 한 줄을 내고
  둔다 — 우리 것이 아니다.
**놓는 손은 개인 층 표의 도장 줄로 가른다** — 개인 층에 손이 섰고 그 층 표에 도장 줄(`stamp` 로 여는 줄 · 뽑는 자가 짐과
  씨앗에 실리는 사본에 찍는다)이 없으면(사람이 작업하는 저장소) 저장소의 손이, 있으면(씨앗에서 복사한 저장소) 짐의 손이
  놓는다. 도장 줄은 「배포본의 사본」이라는 표시라 값을 안 읽고, 표의 어디에 있어도 된다 — 사본이 짐보다 새 판이어도 짐의
  손이다(새 판은 설치기를 다시 돌려 받는다). 개인 층이 없거나 그 표 파일을 못
  열거나 그 원본이 사라졌으면(아래) 짐의 손이고, 표준 층에 손이 없으면 선 손이 놓는다. 한 PC 에 짐의 손(설치기)과 저장소의
  손(배포)이 같이 있어, 부른 쪽 손으로 놓으면 둘이 홈을 번갈아 고친다. 그래서 place · check 를 다른 손이 받으면 같은 인자로 그 손을 띄워 넘기고, 그 줄을 이어
  낸다. 넘겨받은 손은 다시 고르지 않고 제가 놓는다(넘김의 표지 값은 넘긴 손의 자리다). 받을 손이 부른 손과 바이트가 같으면
  (sync 가 제 몸을 실은 층이 이길 때가 그렇다) 띄우지 않고 부른 손이 그 손의 자리에서 놓는다 — 같은 글이 같은 일을 한다. sync --dry-run 은 안 넘기고 부른 손이
  셈한다 — 채운 뒤 놓기를 맡을 층의 표로 놓을 줄을 셈하고, 그 표를 못 읽으면 ERROR 다.
  「짐의 손」은 짐 뿌리의 사본과 표준 층의 사본을, 「저장소의 손」은 저장소의 사본과 개인 층의 사본을 함께 이른다. 놓기에는
  그 손이 내는 check · place --dry-run 도 든다 — 진 쪽 손은 홈의 대상을 안 읽고 넘긴다.
**개인 층 표를 못 읽으면 그 층을 뺀다** — 놓는 손이 개인 층의 표를 못 읽으면(표가 없다 · 모르는 꼴이 든다) 그 층을 빼고
  표준 층만 놓고, 그 자리를 댄 WARN 한 줄을 낸다(ERROR 가 아니다). 씨앗 사본의 표는 만든 사람 것이라 짐의 손이 그 문법을 다
  읽어 주지 않는다 — 다만 그 사본이 같은 PC 에서 돌아도 설치기가 놓은 것은 안 망가진다.
**원본이 사라진 개인 층은 이기지 않는다** — 개인 층을 채우는 sync 는 그 층 뿌리에 원본 기록(`source.txt` — 채운
  원본 뿌리 `--from` 을 링크까지 푼 절대 자리 한 줄 · BOM 없는 UTF-8 · 끝에 줄바꿈 하나)을 적는다. `--from` 이 git 의 딸린 작업
  트리면 그 저장소의 본 작업 폴더를 적는다 — 그 폴더에 표가 없거나 git 을 못 부르면 받은 자리다. 지금 기록이 한 줄의 절대 자리이고
  그 글이 적을 글과 같으면(대소문자 · 구분자는 안 가린다) 안 쓰고, 아니면(상대 자리 · 여러 줄 · 다른 글자 꼴) 견주지 않고 갈아
  쓴다. 놓는 판(place · check · 표준 층의 sync)은 기록의 자리에 표가 없으면(원본을 지웠다 · 옮겼다 · 표를 걷었다) 그 층을 원본이
  사라진 층으로 본다 — 놓기를 안 맡고(표준 층에 손이 없을 때만 맡는다) 어느 항목에서도 이기지 않는다. 다만 그 자리의 드라이브(UNC
  면 공유) 뿌리에 REACH_WAIT 초 안에 못 닿으면 못 가린 것이라 층을 두고 그 뿌리를 댄 WARN 한 줄을 낸다 — 빠진 USB · 꺼진 공유는
  원본을 지운 것과 가려지지 않는다. place 는 끝에 원본이 사라진 층을 통째로 백업 자리로 옮기고 그 원본 자리를 댄 backup 한 줄을
  낸다(check 는 그 줄과 함께 1). 그 층의 껍데기 이름도 우리 것으로 알아봐 그 등록을 걷는다. 옮기기가 막히면 ERROR 이고 층은
  그대로이며 백업 자리에 빈 폴더를 안 남긴다. 개인 층을 채우러 온 sync 는 이 판정을 안 받는다 — 그 판이 기록을 새로 적는다.
  기록이 없는 개인 층(기록을 안 쓰는 손이 채웠다)은 원본을 못 가려 그대로 이긴다. 판정은 기록의 자리뿐이고 찾는
  자(`claude-config-path.sh`)에게 안 묻는다 — 그 후보는 세션을 연 저장소마다 달라 손이 물을 한 사실이 아니고, 배포는 제 뿌리로
  채운다.
**우리 것만 걷는다** — 표지 사이, 기록(`~/.paisetup/placed.tsv`)에 적은 해시 그대로인 파일, 우리가 써 온 옛 꼴(아래 OLD_*),
  옛 기록(was · old 의 기록 칸)이 말하는 이름의 폴더, 명령 꼴이 우리 것인 훅 등록(표 머리의 hook 꼴)만 우리 것이다. 표지가
  우리 것을 말하는 import · block 대상과 훅 등록은 기록에 안 든다. 놓을 것이 없는 도구 폴더는 짓지 않고, 칸을 꺼서 우리
  것을 걷어도 도구 폴더(`~/.gemini` 처럼 그 도구의 홈 폴더)는 안 지운다 — 그 도구 것이다.
  그 밖의 것을 덮거나 걷어야 하면 먼저 백업 자리(`~/.paisetup/backups/<시각>/<홈 기준 자리>` · 한 번 돌 때 한 자리 · 쓸 일이
  있을 때만)로 떠 두거나 옮긴다. 대상이 링크면 링크를 백업으로 옮기고 쓴다 — 링크 너머의 원본을 고치지 않는다.
  표지 짝이 안 맞으면(import · block 다) 그 파일은 안 건드리고 ERROR 를 낸다. 표지 블록을 고치는 파일(import · block)과 훅 설정은 있던
  파일의 줄끝 · BOM 을 잇고, 손이 새로 짓는 파일은 LF · BOM 없이 쓴다. 표지 없는 사람 글에는 빈 줄 하나를 두고 블록을 붙이고, 블록을 걷을 때 표지 사이와 그 빈 줄을 걷는다
  — 남은 글이 없으면 파일을 지운다(import · block 다).
**한 벌 뿌리와 기록** — 손이 `~/.paisetup/` 에 두는 것은 두 층 · 기록(`placed.tsv`) · 백업 자리(`backups/`) · 잠금 파일(`.lock`)과 표의 old
  줄이 가리키는 그 아래 옛 자리다 — 기록과 백업 자리는 층 안이 아니라 여기 한 벌이다. 기록은 한 줄에 홈 기준 자리(`~/`
  없이 · `/` 로 가른다 · 예 `.claude/rules/x.md`)와 sha256 을 탭으로 가르고, 자리의 코드 포인트 차례로 늘어놓은 BOM 없는
  UTF-8 이다. 기록에는 지금 놓인 copy · rename · include · list 파일만 든다 — 걷은 파일은 기록에서도 지운다.
**훅 등록(hook)** — 이긴 층의 껍데기 머리말로 등록을 짓고, 설정 파일을 JSON 으로 읽어(BOM 을 안 가린다) 훅 하나 단위로
  고친다. 등록 하나는 (껍데기, 거름 규칙)이다 — 머리말의 `if.<이벤트>` 규칙마다 하나씩 선다. 등록마다 우리 것의 첫 자리가
  그것을 잇고(그 항목의 matcher 가 다르면 그 바로 뒤의 새 항목으로) 나머지 우리 것은 걷는다.
  우리 것을 알아보는 껍데기 이름은 두 층에서 다 모은다 — 한 층에서 빠진 껍데기의 등록도 걷힌다. 두 층의 항목 폴더를 가리키는
  등록도 우리 것이다 — 원본에서 걷어 어느 층에도 없는 껍데기의 등록도 걷힌다. 걷은 뒤 빈 자리 · 있던 BOM ·
  줄끝 · 목록이 아닌 이벤트 값은 표 머리의 hook 꼴이 정한다 — 처음부터 비었던 항목 · 목록은 둔다. 바뀐 것이 없으면 안 쓴다.
  못 읽는 파일(JSON 이 아님 · 맨 위가 표가 아님) · hooks 가 표가 아님 · 이긴 층의 틀린 머리말은 ERROR 이고 그 파일을 안
  건드린다. 쓸 때는 두 칸 들여 쓴다. CHANGE 는 바뀐 등록마다 한 줄(write)이다.
**조건 값** — 제작자 칸(box · `PAISETUP_PERSONAL`)과 고른 제품(pick · `PAISETUP_PICK`)을 같은 꼴로 읽는다. `--box` · `--pick`
  이 없으면 사용자 값(윈도 레지스트리 `HKCU\\Environment`)을 먼저, 그다음 프로세스 값을 읽는다. 값을 바꾸기 전에 뜬 앱의
  프로세스는 옛 값을 들고 있어 사용자 값이 진본이다. 쉼표 · 빈칸으로 가르고 대소문자를 안 가린다. 빈 값(`--box ""` 도)은
  claude 만, `none` 은 아무것도 아니다. 표에 없는 도구 이름은 WARN 을 내고 건너뛴다. 표의 길이 쓰는 조건만 읽는다.
**자리 값(inside)** — 표에 inside 줄이 있으면 `PAISETUP_SITE` 를 조건 값과 같은 차례로 읽는다(`--site` 가 덮는다). 앞뒤 빈칸 ·
  대소문자를 안 가리고 `outside` 일 때만 사외다 — 그때 inside 이름은 not `*` 처럼 어느 홈에도 안 놓고, 놓았던 것은 걷기가 걷는다.
  비었거나 다른 값이면 inside 줄이 없는 것과 같다.
**부서 값(unit)** — 표에 unit 줄이 있으면 `PAISETUP_UNITS` 를 조건 값과 같은 차례로 읽는다(`--units` 가 덮는다). 쉼표 · 빈칸으로
  가르고 대소문자를 안 가린다. 그 값에 없는 부서의 unit 이름은 not `*` 처럼 어느 홈에도 안 놓고, 놓았던 것은 걷는다. `none` 은 어느 부서도
  아니라고 확인됐다는 뜻이다. `keep` 은 소속을 못 가렸다는 뜻이라 unit 이름을 새로 안 놓되 우리가 놓아 그 홈에 선 것은 그대로 둔다(판도 올린다). 사람이 둔 같은 이름의 폴더는 안 건드린다.
  이름이 바뀌어 어느 층에도 없게 된 옛 이름도 표에 unit 줄이 남아 있으면 `keep` 에서 그대로 두고, 소속이 가려진 회차에 걷는다 — 새 이름은 안 놓이는데 옛것만
  걷히면 쓰던 사람이 스킬을 잃는다.
  빈 값은 설치기를 안 거친 PC 라 unit 줄이 없는 것과 같다.
**한 번에 하나** — 잠금 파일 `~/.paisetup/.lock`. 잡혀 있으면 LOCK_WAIT 초(환경 변수 `TOOL_HOMES_LOCK_WAIT` 가 덮는다 — 가짜 홈
  시험용이라 부르는 셋은 안 준다)까지 기다리고 못 잡으면 ERROR. 아무것도 안 쓰는
  판(--dry-run · check)은 잠금을 안 잡고 그 파일도 안 만든다.
**표가 틀리면 아무것도 안 한다** — 계약과 까닭은 표 머리가 든다.

출력 계약 — 한 줄에 하나: `CHANGE=<동사> <자리> <까닭>`(세 칸은 탭으로 가른다) · `WARN=<까닭>` · `ERROR=<까닭>` · 끝에
  `CHANGED=0|1`. 동사는 fill(층을 원본으로 채운다) · drop(원본에 없는 층 항목을 걷는다) · write · remove · backup ·
  record(기록 `placed.tsv` 만 고친다)이고, 자리는 `~/` 로 연 홈 기준 자리다(`/` 로 가르고, 폴더는 `/` 로 끝난다) — 배포
  계획 화면이 그대로 싣는다. 층의 항목을 채우거나 걷는 줄과 대상 자리에 놓는 줄은 까닭 끝에 ` · 항목 <이름> → 저장소 <자리>`
  (그 대상의 항목마다 · `·` 로 잇는다)를 붙인다 — 홈 · 층에서 고친 줄을 어느 항목의 어느 저장소 자리로 옮길지가 표를 안 열고
  선다. --dry-run · check 는 바꿀 줄을 같은 꼴로 낸다. CHANGED=1 은 CHANGE 줄이 하나라도 있을 때뿐이고,
  --dry-run 의 CHANGED 는 「바꿀 것이 있다」를 뜻한다. check 는 place --dry-run 과 같은 줄을 내고 종료 코드만 다르다.
종료 — 0 됐다 · 1 ERROR 가 있었다(다른 대상은 계속 갔다). check 는 위의 0 · 1 · 2. 입력 핸들이 없는 자리(세션 훅이 부른
  배포)에서 불러도 sync · place · check 가 입력이 성한 자리와 같은 판정(종료 값 · CHANGE 줄)을 낸다 — 손이 띄우는 자식(git ·
  넘겨받는 손)에는 입력을 비워 준다.
파이썬 3.12 이상 · 표준 라이브러리만 — 원격 컨테이너의 기본 파이썬은 3.13(3.12 · 3.11 이 함께 있다) · 설치기가 까는 PC 는 3.14 다.
이 머리말(손이 무엇을 하나)과 표 머리(표의 줄이 무엇을 말하나)가 손의 계약이다 — 검사 `scripts/check-tool-homes.py` 는 손의
  코드가 아니라 이 두 머리에서 기대값을 짓는다. 정한 자리 — 결정 0112 · 0113 · 0115 · 0161.
"""
import argparse
import collections
import datetime
import fnmatch
import hashlib
import json
import os
import pathlib
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import types
import threading
import time

# ── 이름 붙인 값 — 한 벌 · 층 · 기록 · 표지 · 표의 낱말은 이 한 자리에 둔다 ─────────────────────────────────
HUB = '.paisetup'                      # 홈 아래 중립 한 벌
PERSONAL, STANDARD = 'personal', 'standard'
LAYERS = (PERSONAL, STANDARD)          # 이기는 차례 — 앞이 이긴다
TABLE = 'tool-homes.conf'              # 갈 곳 표 — 저장소 · 짐 · 층 뿌리가 다 같은 자리에 든다
HAND = 'tool-homes.py'                 # 층 뿌리에 실리는 손의 이름
LEDGER = 'placed.tsv'                  # 놓은 파일 기록 — `<홈 기준 자리>\t<sha256>` · 정렬 · BOM 없는 UTF-8
SOURCE = 'source.txt'                  # 개인 층 뿌리의 원본 기록 — 그 층을 채운 원본 뿌리의 절대 자리 한 줄 · BOM 없는 UTF-8
GIT_MARK = '.git'                      # 작업 폴더 뿌리의 git 표지 — 파일이면 딸린 작업 트리(또는 하위 모듈)이고, 공통 git 폴더의 이름이다
GIT_ENV_PREFIX = 'GIT_'                # 부른 자가 물려준 git 값 — 남기면 git 이 받은 자리가 아니라 그 값의 저장소를 답한다
GIT_WAIT = 10.0                        # 초 — git 에 한 번 묻는 데 넉넉하다. 넘기면 받은 자리를 그대로 적는다
GONE, UNREACHED = 'gone', 'unreached'  # 원본 판정 — 사라졌다 · 그 자리의 드라이브에 못 닿아 못 가린다(judge_source)
REACH_WAIT = 2.0                       # 초 — 기록 자리의 드라이브 · 공유 뿌리에 닿나를 기다린다. 꺼진 UNC 는 몇십 초를 막는다
REACHED = {}                           # 뿌리 → 닿나 — 한 판(프로세스)에 뿌리마다 한 번만 묻는다(reachable)
BACKUPS = 'backups'
BACKUP_STAMP = '%Y%m%d-%H%M%S'         # 같은 초에 두 번 돌면 `-2` · `-3` … 을 단다
LOCK = '.lock'
LOCK_WAIT = 15.0                       # 초 — 한 판은 1 초 안쪽이다. 느린 PC 에서도 남의 한 판을 넉넉히 기다리되 세션 시작을 오래 안 막는다
# 기다림(초)을 덮는 환경 변수 — 가짜 홈 시험용이라 부르는 셋은 안 준다. 인자가 아니라 환경 변수다: 넘김(launch)이 환경을 그대로
#   물려주고, 이 값을 모르는 옛 손은 그냥 지나친다(모르는 인자는 옛 손의 argparse 를 죽인다)
LOCK_WAIT_VAR = 'TOOL_HOMES_LOCK_WAIT'
LOCK_POLL = 0.2
RENAME_WAITS = (0.2, 0.5, 1.0, 2.0, 4.0)  # 초 — 방금 지은 폴더를 백신 · 색인이 잠깐 쥐어 이름 바꾸기가 WinError 5 로 지면 이만큼 쉬며 다시 한다
STAGE = '.tool-homes-'                 # 바꿔 끼우기 전에 곁에 짓는 자리의 이름 머리 — 남은 것은 다음 sync 가 걷는다
SKIP_DIRS = frozenset(['__pycache__'])
RELAYED = 'TOOL_HOMES_RELAYED'         # 넘김의 표지(환경 변수 · 값은 넘긴 손의 자리) — 있으면 다시 고르지 않고 제가 놓는다
TILDE = '~/'
BOM = b'\xef\xbb\xbf'

# 조건마다 읽는 사용자 값 — 제작자 칸(box)과 고른 제품(pick). 읽는 차례 · 꼴은 같다
COND_BOX, COND_PICK = 'box', 'pick'
COND_VARS = {COND_BOX: 'PAISETUP_PERSONAL', COND_PICK: 'PAISETUP_PICK'}
COND_LABELS = {COND_BOX: '제작자 칸', COND_PICK: '고른 제품'}
USER_ENV_KEY = 'Environment'           # HKCU 아래
NAMES_NONE = 'none'
NAMES_EMPTY = ('claude',)              # 값이 비었을 때
# 고른 제품 값에 드는데 읽는 표에 길이 없을 수 있는 제품 — 고른 제품의 낱말은 설치기가 정하고 표는 저장소마다 제 것이라
#   (씨앗으로 만든 저장소의 표는 만든 사람이 고친다), 그 도구의 길을 안 든 표에서는 모르는 이름으로 안 세고 조용히 건너뛴다.
#   길을 든 표에서는 다른 도구와 같이 읽는다
PICK_ROUTELESS = ('copilot',)
NAMES_SPLIT = re.compile(r'[,\s]+')
# 자리 — inside 줄의 이름을 놓을지 가르는 사용자 값. 설치기가 잰 자리의 낱말을 그대로 받는다. 이 낱말일 때만 사외로 읽고,
#   비었거나 다른 값이면 놓는다 — 회사 PC 에서 자리를 잘못 읽어 회사 스킬을 걷는 쪽이 집에 남기는 쪽보다 해롭다
SITE_VAR = 'PAISETUP_SITE'
SITE_OUTSIDE = 'outside'
# 부서 — unit 줄의 이름을 놓을지 가르는 사용자 값. 설치기가 이 사람의 소속을 물어 늘 글자로 심는다. 못 가린 것(keep)을 「다른 부서」(none)로
#   읽으면 로그인이 끊긴 새벽마다 쓰던 스킬이 말없이 걷힌다
UNITS_VAR = 'PAISETUP_UNITS'
UNITS_KEEP = 'keep'

KIND_ITEM, KIND_ROUTE, KIND_OLD = 'item', 'route', 'old'
KIND_STAMP = 'stamp'                   # 도장 줄 — 그 표가 배포본의 사본이라는 표시. 뒤 칸은 안 읽는다
KIND_NOT, KIND_KEEP, KIND_WAS = 'not', 'keep', 'was'
KIND_INSIDE = 'inside'                 # 사내에서만 놓는 이름 — 자리 값이 사외면 어느 홈에도 안 놓는다
KIND_UNIT = 'unit'                     # 그 부서 사람의 PC 에만 놓는 이름
LOCAL = 'local'                        # item 줄의 표지 낱말 — 짐에 안 싣는 항목(뽑는 자가 읽는다)
EACH = 'each'                          # item 줄의 표지 낱말 — 항목 폴더 안의 폴더 하나하나가 이기는 단위이자 비키는 단위다
ITEM_FLAGS = (LOCAL, EACH)             # 다섯째 칸부터 · 차례가 없다
REPO_SPLIT = ','                       # item 줄 넷째 칸 — 저장소 자리 여럿(폴더 항목만)
ANY_TOOL = '*'                         # not 줄 넷째 칸 — 어느 홈에도
SHARED = 'shared'                      # was 줄 넷째 칸 — 설치기의 칸 없이 까는 걸음이 이 기록을 아직 쓴다
OLD_LISTED = 'list'                    # old 줄 셋째 칸 — 우리가 써 온 목록 꼴일 때만 옮긴다
LEDGER_SPLIT = ','                     # old 줄 셋째 칸 — 옛 기록 여럿
NAME_BARRED = ('/', '\\', ':')         # 옛 기록의 이름이 폴더 하나를 가리키지 않게 하는 글자 — 들면 그 줄을 안 센다
LIST_TOP, LIST_PATH = 'entries', 'path'   # agy 목록의 열쇠 — 우리는 이 둘만 썼다
LIST_OURS, LIST_MIXED = 'ours', 'mixed'
RUNNER_WARN = '받는 쪽 홈에 러너가 있다 · 우리 것이 아니라 안 걷는다'
ANY_WARN = '어느 홈에도 안 놓는 이름이 있다 · 우리 것이 아니라 안 걷는다'
IMPORT, BLOCK, LINES, INCLUDE, LIST, COPY, HOOK = 'import', 'block', 'lines', 'include', 'list', 'copy', 'hook'
RENAME = 'rename'
FILE_FORMS = (IMPORT, BLOCK, LINES, INCLUDE, LIST, HOOK)
FOLDER_FORMS = (COPY, RENAME)          # 폴더 항목의 파일을 폴더에 놓고 기록에 적는 꼴

ENTRY_BARRED = ('/', '..')             # 가져올 파일 칸을 열 수 없는 글자 — 항목 폴더 안의 상대 자리라야 한다
RULE_END = '.md'                       # 룰 · 지시 글 파일의 이름 끝 — lines 가 읽는 룰과 rename 이 놓는 파일이 같은 끝이다
RENAME_BARRED = ('/', '\\')            # 바꿔 붙일 이름 끝에 못 드는 글자 — 대상 폴더 바로 밑의 이름이라야 한다

BEGIN = '<!-- paisetup:norms BEGIN -->'
END = '<!-- paisetup:norms END -->'
IMPORT_LINE = '@~/%s/%s/%s'            # HUB · 층 · 층 안의 자리(폴더 항목이면 뒤에 가져올 파일)

# 늘 읽히는 자리(import 블록 · block 블록 · include 파일)의 머리 한 줄 — 사본을 고치려는 모델을 원본으로
#   돌린다. 스킬 설명만으로는 스킬을 읽고도 사본을 고치는 도구가 있다
HOME_NOTE = '여기와 설치가 홈에 놓은 규범 · 룰 · 스킬 사본은 다음 설치가 다시 쓴다 — 고치려면 먼저 `config-repo-start` 스킬을 부른다.'

# block 블록의 글(Codex 에서 지은 이름 그대로 · block 길의 모든 도구가 쓴다) — 홈에 이미 깔린 블록과 바이트 꼴이 같아야 다시
#   놓을 때 룰 줄의 자리(이긴 층)만 바뀐다
CODEX_HEAD = '%s\n%s\n\n' % (BEGIN, HOME_NOTE)
CODEX_RULES_HEAD = ('\n## 영역 룰 — 파일을 만질 때만 걸리는 원칙\n\n'
                    '아래 파일을 만지기 전에 가리킨 룰을 읽고 따른다. 위 규범이 「룰이 든다」고 적은 자리가 이것들이다.\n\n')
CODEX_RULE_LINE = '- `%s` 를 만질 때는 `%s/%s` 를 먼저 읽는다'
CODEX_RULE_DESC = ' — '
RULE_GLOB = '*' + RULE_END
FRONT = re.compile(r'\A---\r?\n(.*?)\r?\n---\r?\n', re.S)

# agy — 앱은 목록의 `path` 로 드라이브 문자로 여는 절대 경로만 받고 CLI 는 `~/` 를 거절한다. 그래서 이 PC 홈의 절대 경로를
#   `/` 로 적고, BOM 없이 쓴다(BOM 이 붙으면 agy 가 목록을 JSON 으로 못 읽는다). 홈 경로에 `)` 가 들면 include 가 끊긴다.
INCLUDE_TEXT = '@[%s](%s)\n'
LIST_TEXT = '{\n  "entries": [\n    { "path": %s }\n  ]\n}\n'
# 우리 것으로 보는 옛 꼴 — 설치기 · 배포가 이 손을 부르기 전에 깐 글이 PC 에 남아 있다. `{home}` 은 이 PC 홈의 절대 경로(`/` 로)다
OLD_INCLUDE = ('@[norms](~/.claude/CLAUDE.md)', '@[norms](~/.paisetup/norms/norms.md)',
               '@[norms]({home}/.paisetup/norms/norms.md)')
OLD_LIST = ('../../.claude/rules', '../../.paisetup/norms/rules', '~/.paisetup/norms/rules',
            '{home}/.paisetup/norms/rules')

# hook — 등록 머리말의 꼴 · 명령 꼴 · 우리 것의 꼴은 표 머리의 hook 꼴이 든다
HEAD_LINE = re.compile(r'# ([A-Za-z]+(?:\.[A-Za-z]+)?) = (\S.*?)\s*$')
SHEBANG = '#!'
HEAD_EVENTS, HEAD_VAR, HEAD_MATCHER, HEAD_IF = 'events', 'var', 'matcher', 'if'
EVENT_SPLIT = ','
IF_SPLIT = '|'
# `if` 를 받는 이벤트 — 다른 이벤트의 `if` 든 훅은 거는 자가 영영 안 띄운다(https://code.claude.com/docs/en/hooks)
IF_EVENTS = ('PreToolUse', 'PostToolUse', 'PostToolUseFailure', 'PermissionRequest', 'PermissionDenied')
VAR_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z')
HOOK_TIMEOUT = 10
HOOK_COMMAND = '%(v)s="%(d)s"; [ -f "$%(v)s/%(s)s" ] || exit 0; . "$%(v)s/%(s)s"'
NO_MATCHER = ('UserPromptSubmit',)     # matcher 를 안 받는 이벤트 — 키가 있으면 거는 자가 항목째 걸러낸다
NOT_OURS = ('SessionStart',)           # 세션 훅 문지기의 자리 — 손은 안 건드린다
HOOKS_KEY, ENTRY_MATCHER = 'hooks', 'matcher'
OUR_HOOK = re.compile(r'\s*(?P<v>[A-Za-z_][A-Za-z0-9_]*)="(?P<d>[^"]*)";\s*'
                      r'(?:\[ -f "\$(?P=v)/(?P<g>[^"/]+)" \] \|\| exit 0;\s*)?'
                      r'\.\s+"\$(?P=v)/(?P<s>[^"/]+)"\s*(?:#[^\n]*)?\Z')
OLD_INLINE = 'j=$(cat);'
OLD_INLINE_REF = re.compile(r'/([^"/\\\s]+)"')
UNQUOTABLE = ('"', '$', '`', '\\')     # 큰따옴표 안에서 셸이 푸는 글자 — 폴더 자리에 들면 명령이 깨진다

LINK_TAGS = (getattr(stat, 'IO_REPARSE_TAG_SYMLINK', 0xA000000C), getattr(stat, 'IO_REPARSE_TAG_MOUNT_POINT', 0xA0000003))

# path — 층 안의 자리 · repos — 설정 저장소 안의 자리들 · local · each — 표지 낱말
Item = collections.namedtuple('Item', 'name path repos local each')
# tail — 길 줄의 끝 칸. 폴더 항목의 import 는 가리킬 항목 폴더 안의 파일, rename 은 바꿔 붙일 이름 끝이다. 다른 길에는
#   없다(None)
Route = collections.namedtuple('Route', 'item tool form target cond tail', defaults=(None,))
Not = collections.namedtuple('Not', 'item name tool')
Inside = collections.namedtuple('Inside', 'item name')
Unit = collections.namedtuple('Unit', 'item name unit')
Was =collections.namedtuple('Was', 'target ledger shared')
# ledgers — 옛 기록들(없으면 빈 묶음 — 통째로 옮긴다) · listed — 우리가 써 온 목록 꼴일 때만 옮긴다
Old = collections.namedtuple('Old', 'place ledgers listed')


class Busy(Exception):
    pass


# ── 출력 ─────────────────────────────────────────────────────────────────────────────────────────────────
class Out:
    def __init__(self):
        self.changed = False
        self.failed = False

    @staticmethod
    def _one(text):
        return re.sub(r'[\t\r\n]+', ' ', str(text))

    def line(self, text):
        print(text, flush=True)

    def change(self, verb, where, why):
        self.changed = True
        self.line('CHANGE=%s\t%s\t%s' % (verb, where, self._one(why)))

    def warn(self, why):
        self.line('WARN=' + self._one(why))

    def error(self, why):
        self.failed = True
        self.line('ERROR=' + self._one(why))

    def relay(self, text):
        """넘겨받은 손의 줄을 잇는다 — CHANGED 는 여기서 합쳐 끝에 한 번 낸다."""
        if text.startswith('CHANGED='):
            self.changed = self.changed or text.strip() == 'CHANGED=1'
            return
        if text.startswith('CHANGE='):
            self.changed = True
        elif text.startswith('ERROR='):
            self.failed = True
        self.line(text)

    def end(self):
        self.line('CHANGED=%d' % int(self.changed))


# ── 파일 손 ──────────────────────────────────────────────────────────────────────────────────────────────
def sha(data):
    return hashlib.sha256(data).hexdigest()


def is_link(p):
    """심볼릭 링크 · 정션 — 3.12 아래의 `islink` 는 윈도 정션을 못 본다."""
    try:
        st = os.lstat(str(p))
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    return getattr(st, 'st_reparse_tag', 0) in LINK_TAGS


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, part = tempfile.mkstemp(prefix=STAGE + path.name + '.', suffix='.part', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
        if path.is_file() and not is_link(path):
            shutil.copymode(str(path), part)
        os.replace(part, str(path))
    except BaseException:
        if os.path.exists(part):
            os.remove(part)
        raise


def walk_files(top):
    """{폴더 안 상대 자리(/ 로): 파일} — 파이썬 캐시는 원본에 없는 것이 당연해 뺀다."""
    found = {}
    for d, dirs, files in os.walk(str(top)):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for f in files:
            p = pathlib.Path(d) / f
            found[pathlib.PurePath(os.path.relpath(str(p), str(top))).as_posix()] = p
    return found


def item_files(root, item_path):
    """층 `root` 아래 항목의 파일 — {상대 자리: 파일}(파일 항목은 열쇠가 빈 글 하나). 없거나 · 파일이 하나도 없는 폴더이거나 ·
    꼴이 다르면 None — 파일 없는 자리는 없는 자리다(표 머리). 다른 판의 손이 채운 층에 빈 폴더가 남아도 그 층이 빈 채로
    이기지 않는다. 층의 링크는 손이 지은 것이 아니라 항목으로 안 본다 — 원본 읽기는 `source_tree` 다."""
    p = root / item_path.rstrip('/')
    if item_path.endswith('/'):
        return (walk_files(p) or None) if p.is_dir() and not is_link(p) else None
    return {'': p} if p.is_file() else None


def real(p):
    """링크를 다 푼 자리 — 견주기용(윈도는 대소문자를 안 가린다)."""
    return os.path.normcase(os.path.realpath(str(p)))


def fold(rel):
    """홈 기준 자리(/ 로)를 견주기용으로 — 윈도는 대소문자를 안 가린다. normcase 와 달리 / 를 그대로 둔다."""
    return rel.lower() if os.name == 'nt' else rel


def at_or_under(child, parent):
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


def source_tree(top, shown, out):
    """원본 폴더 항목의 파일 — {상대 자리(/ 로): 파일}. 링크를 따라간다(안의 폴더 · 파일도).

    제 조상 폴더(이 폴더에 이르는 길의 어느 폴더 · 그 위)를 가리키는 링크는 고리라 안 따라간다 — 같은 곳을 가리키는 두
    링크는 고리가 아니라 두 이름으로 다 선다. 끊긴 링크는 WARN 을 내고 그 자리만 건너뛴다. 파이썬 캐시는 원본에 없는 것이
    당연해 뺀다. `shown` 은 까닭 줄에 대는 항목 자리다.
    """
    found = {}
    top = pathlib.Path(os.path.abspath(str(top)))

    def visit(d, prefix, chain):
        try:
            entries = sorted(os.scandir(str(d)), key=lambda e: e.name)
        except OSError:
            return          # os.walk 와 같이 못 여는 폴더는 건너뛴다
        for e in entries:
            p, rel = pathlib.Path(e.path), prefix + e.name
            link = is_link(p)
            if link and not os.path.exists(e.path):
                out.warn('%s%s — 끊긴 링크다(가리키는 곳이 없다) · 그 자리만 건너뛴다' % (shown, rel))
            elif p.is_dir():
                where = real(p)
                if e.name in SKIP_DIRS or (link and any(at_or_under(c, where) for c in chain)):
                    continue
                visit(p, rel + '/', chain + [where])
            elif p.is_file():
                found[rel] = p
    visit(top, '', [real(top)] + [real(x) for x in top.parents])
    return found


def same_files(a, b):
    if set(a) != set(b):
        return False
    return all(a[k].read_bytes() == b[k].read_bytes() for k in a)


# ── 갈 곳 표 ─────────────────────────────────────────────────────────────────────────────────────────────
class Table:
    def __init__(self, items, routes, olds, nots=(), keeps=(), wases=(), insides=(), units=()):
        self.items, self.routes, self.olds = items, routes, olds
        self.nots, self.keeps, self.wases = list(nots), list(keeps), list(wases)
        self.insides, self.units = list(insides), list(units)
        self.groups = collections.OrderedDict()            # 대상 → 길들(표의 차례)
        for r in routes:
            self.groups.setdefault(r.target, []).append(r)
        self.tools = sorted(set(r.tool for r in routes))
        self.hook_items = set(r.item for r in routes if r.form == HOOK)   # 등록 머리말이 싣는 것을 정하는 항목

    def barred(self, item, name, tool):
        """not 줄이 그 이름을 그 도구의 홈에 안 놓게 하나."""
        return any(x.item == item and x.name == name and x.tool in (tool, ANY_TOOL) for x in self.nots)

    def shut(self, offsite, units):
        """이 PC 가 안 놓는 이름들 — {(항목, 이름): 이미 선 것은 두나}. 부서 값(units · None 이면 값이 비었다)에 없는 unit 이름은 걷되 값이
        UNITS_KEEP 이면 선 것을 두고, 사외이면 inside 이름을 다 걷는다."""
        shut = {} if units is None else dict(((x.item, x.name), UNITS_KEEP in units) for x in self.units if x.unit not in units)
        if offsite:
            shut.update(((x.item, x.name), False) for x in self.insides)
        return shut

    def route_of(self, target):
        """each 항목의 copy 길 — 그 대상 폴더로 가는 길 하나. 없으면 None."""
        for r in self.routes:
            if r.target == target and r.form == COPY and r.item in self.items and self.items[r.item].each:
                return r
        return None


def read_old(f, where, bad):
    """old 줄 — Old 하나. 꼴이 틀리면 까닭을 bad 에 더하고 None."""
    if len(f) == 2:
        return Old(f[1], (), False)
    if f[2] == OLD_LISTED:
        if f[1].endswith('/'):
            bad.append('%s — 목록 꼴(%s)을 둔 old 의 자리는 파일이다' % (where, OLD_LISTED))
            return None
        return Old(f[1], (), True)
    ledgers = tuple(f[2].split(LEDGER_SPLIT))
    if not f[1].endswith('/'):
        bad.append('%s — 옛 기록 칸을 둔 old 의 자리는 폴더다' % where)
    elif not all(x.startswith(TILDE) and not x.endswith('/') for x in ledgers):
        bad.append('%s — 옛 기록은 `~/` 로 연 파일이다' % where)
    else:
        return Old(f[1], ledgers, False)
    return None


def parse_rows(path, bad):
    """표 파일의 줄 → `(항목 · 길 · 옛 기록 · not · keep · was · inside · unit)`. 줄 하나 안에서 서는 틀림(낱말 수 · 겹침 · 꼴)을 `bad` 에 보탠다."""
    items, routes, olds = collections.OrderedDict(), [], []
    nots, keeps, wases, insides, units = [], [], [], [], []
    for n, raw in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        f = raw.split()
        if not f or f[0].startswith('#'):
            continue
        where = '%s:%d' % (path.name, n)
        flags = f[4:]
        if f[0] == KIND_ITEM and 4 <= len(f) <= 6 and set(flags) <= set(ITEM_FLAGS) and len(set(flags)) == len(flags):
            repos = tuple(f[3].split(REPO_SPLIT))
            folder = f[2].endswith('/')
            if f[1] in items:
                bad.append('%s — 항목 이름이 겹친다(%s)' % (where, f[1]))
            elif not all(repos) or len(set(repos)) != len(repos):
                bad.append('%s — 저장소 자리가 비었거나 겹친다' % where)
            elif len(repos) > 1 and not folder:
                bad.append('%s — 저장소 자리 여럿은 폴더 항목만 든다' % where)
            elif any(r.endswith('/') != folder for r in repos):
                bad.append('%s — 층 안의 자리와 저장소 자리의 꼴(파일 · 폴더)이 다르다' % where)
            elif EACH in flags and not folder:
                bad.append('%s — %s 는 폴더 항목만 든다' % (where, EACH))
            items[f[1]] = Item(f[1], f[2], repos, LOCAL in flags, EACH in flags)
        elif f[0] == KIND_ROUTE and len(f) in (6, 7):
            routes.append(Route(*f[1:]))
        elif f[0] == KIND_NOT and len(f) == 4:
            nots.append(Not(*f[1:]))
        elif f[0] == KIND_INSIDE and len(f) == 3:
            insides.append(Inside(*f[1:]))
        elif f[0] == KIND_UNIT and len(f) == 4:
            units.append(Unit(f[1], f[2], f[3].lower()))
        elif f[0] == KIND_KEEP and len(f) == 2 and f[1].startswith(TILDE):
            keeps.append(f[1])
        elif f[0] == KIND_WAS and (len(f) == 3 or (len(f) == 4 and f[3] == SHARED)):
            if not (f[1].startswith(TILDE) and f[1].endswith('/')):
                bad.append('%s — was 의 대상은 `~/` 로 연 폴더다' % where)
            elif not f[2].startswith(TILDE) or f[2].endswith('/'):
                bad.append('%s — was 의 옛 기록은 `~/` 로 연 파일이다' % where)
            else:
                wases.append(Was(f[1], f[2], len(f) == 4))
        elif f[0] == KIND_OLD and len(f) in (2, 3) and f[1].startswith(TILDE):
            old = read_old(f, where, bad)
            if old is not None:
                olds.append(old)
        elif f[0] != KIND_STAMP:
            bad.append('%s — 모르는 줄이다' % where)
    return items, routes, olds, nots, keeps, wases, insides, units


def route_faults(items, routes, bad):
    """길마다 항목 · 조건 · 대상 · 꼴이 서로 맞나 — 틀림을 `bad` 에 보탠다."""
    for r in routes:
        item = items.get(r.item)
        folder_item = item is not None and item.path.endswith('/')
        if item is None:
            bad.append('길 %s → %s — 표에 없는 항목이다' % (r.item, r.target))
        elif r.cond not in COND_VARS:
            bad.append('길 %s → %s — 모르는 조건이다(%s)' % (r.item, r.target, r.cond))
        elif not r.target.startswith(TILDE):
            bad.append('길 %s → %s — 자리는 `~/` 로 연다' % (r.item, r.target))
        elif r.form not in FILE_FORMS + FOLDER_FORMS:
            bad.append('길 %s → %s — 모르는 꼴이다(%s)' % (r.item, r.target, r.form))
        elif item.each and r.form != COPY:
            bad.append('길 %s → %s — %s 항목의 길은 copy 만 선다' % (r.item, r.target, EACH))
        elif r.form in FOLDER_FORMS and not (r.target.endswith('/') and folder_item):
            bad.append('길 %s → %s — %s 는 폴더 항목을 폴더에 놓는다' % (r.item, r.target, r.form))
        elif r.form == RENAME and (not r.tail or any(c in r.tail for c in RENAME_BARRED)):
            bad.append('길 %s → %s — rename 은 바꿔 붙일 이름 끝 칸이 서고 그 칸에 %s 가 못 든다'
                       % (r.item, r.target, ' · '.join(RENAME_BARRED)))
        elif r.form in FILE_FORMS and r.target.endswith('/'):
            bad.append('길 %s → %s — %s 의 자리는 파일이다' % (r.item, r.target, r.form))
        elif r.form == BLOCK and folder_item:
            bad.append('길 %s → %s — block 은 파일 항목을 쓴다' % (r.item, r.target))
        elif r.form in (LINES, HOOK) and not folder_item:
            bad.append('길 %s → %s — %s 는 폴더 항목을 쓴다' % (r.item, r.target, r.form))
        elif r.form == IMPORT and folder_item and r.tail is None:
            bad.append('길 %s → %s — 폴더 항목의 import 는 가져올 파일 칸이 선다' % (r.item, r.target))
        elif r.form == IMPORT and folder_item and r.tail.startswith(ENTRY_BARRED):
            bad.append('길 %s → %s — 가져올 파일은 항목 폴더 안의 상대 자리다(%s 로 열 수 없다)'
                       % (r.item, r.target, ' · '.join(ENTRY_BARRED)))
        elif r.tail is not None and not ((r.form == IMPORT and folder_item) or r.form == RENAME):
            bad.append('길 %s → %s — 끝 칸은 폴더 항목의 import 와 rename 만 쓴다' % (r.item, r.target))


def rule_faults(items, routes, nots, insides, units, bad):
    """not · inside · unit 줄이 each 항목과 표의 도구를 가리키나 — 틀림을 `bad` 에 보탠다."""
    tools = set(r.tool for r in routes)
    for x in nots:
        item = items.get(x.item)
        if item is None or not item.each:
            bad.append('not %s %s — %s 항목이 아니다' % (x.item, x.name, EACH))
        elif x.tool != ANY_TOOL and x.tool not in tools:
            bad.append('not %s %s — 표에 없는 도구다(%s)' % (x.item, x.name, x.tool))
    for kind, x in [(KIND_INSIDE, x) for x in insides] + [(KIND_UNIT, x) for x in units]:
        item = items.get(x.item)
        if item is None or not item.each:
            bad.append('%s %s %s — %s 항목이 아니다' % (kind, x.item, x.name, EACH))


def ref_faults(table, bad):
    """표가 서고 난 뒤에야 보이는 틀림 — was 의 대상이 copy 길인가 · 한 자리에 맞는 꼴들인가."""
    for w in table.wases:
        if table.route_of(w.target) is None:
            bad.append('was %s — %s 항목의 copy 길 대상이 아니다' % (w.target, EACH))
    for target, rs in table.groups.items():
        forms = [r.form for r in rs]
        blocks = forms.count(BLOCK)
        if blocks and forms == [BLOCK] * blocks + [LINES] * (len(forms) - blocks):
            continue        # block 길이 여럿이면 본문을 표의 차례로 잇는다 — lines 는 그 뒤에 선다
        if all(x == IMPORT for x in forms):
            continue        # 한 자리에 import 길이 여럿 설 수 있다 — 길마다 한 줄
        if all(x == INCLUDE for x in forms):
            continue        # include 도 — 길마다 가리킴 한 줄
        if len(forms) == 1 and forms[0] in (LIST, HOOK) + FOLDER_FORMS:
            continue
        bad.append('자리 %s — 한 자리에 맞지 않는 꼴들이다(%s)' % (target, ' · '.join(forms)))


def read_table(path):
    """(표, 틀린 까닭들). 표 파일이 없으면 (None, [])."""
    if not path.is_file():
        return None, []
    bad = []
    items, routes, olds, nots, keeps, wases, insides, units = parse_rows(path, bad)
    route_faults(items, routes, bad)
    rule_faults(items, routes, nots, insides, units, bad)
    table = Table(items, routes, olds, nots, keeps, wases, insides, units)
    ref_faults(table, bad)
    return table, bad


# ── 훅 머리말 ───────────────────────────────────────────────────────────────────────────────────────────
def hook_head(path):
    """껍데기의 등록 머리말 — ({열쇠: 값}, 겹친 열쇠들). 셔뱅 줄을 건너 `# <열쇠> = <값>` 줄이 잇달아 서는 데까지 읽는다."""
    head, twice = collections.OrderedDict(), []
    try:
        with open(str(path), encoding='utf-8-sig', errors='replace') as f:
            for n, line in enumerate(f):
                if n == 0 and line.startswith(SHEBANG):
                    continue
                m = HEAD_LINE.match(line)
                if not m:
                    break
                if m.group(1) in head:
                    twice.append(m.group(1))
                head[m.group(1)] = m.group(2)
    except OSError:
        pass
    return head, twice


def hook_spec(name, head, twice):
    """머리말 → ((변수, [(이벤트, matcher 또는 None, [거름 규칙 또는 None …])]), 틀린 까닭들). 등록을 안 든 파일은 (None, []).
    거름이 없는 이벤트의 규칙 목록은 `[None]` 이다 — 등록 하나 · `if` 없음."""
    if HEAD_EVENTS not in head:
        return None, []
    bad = ['%s 열쇠가 겹친다' % k for k in twice]
    events = [e.strip() for e in head[HEAD_EVENTS].split(EVENT_SPLIT)]
    var = head.get(HEAD_VAR, '')
    if not all(events) or len(set(events)) != len(events):
        bad.append('이벤트가 비었거나 겹친다(%s)' % head[HEAD_EVENTS])
    bad += ['%s 는 손이 안 건드리는 이벤트다' % e for e in events if e in NOT_OURS]
    if not VAR_NAME.match(var):
        bad.append('%s 가 셸 변수 이름이 아니다(%r)' % (HEAD_VAR, var))
    known = (set([HEAD_EVENTS, HEAD_VAR, HEAD_MATCHER]) | set('%s.%s' % (HEAD_MATCHER, e) for e in events if e not in NO_MATCHER)
             | set('%s.%s' % (HEAD_IF, e) for e in events if e in IF_EVENTS))
    bad += ['모르는 열쇠다(%s)' % k for k in head if k not in known]
    pairs = []
    for e in events:
        m = None if e in NO_MATCHER else head.get('%s.%s' % (HEAD_MATCHER, e), head.get(HEAD_MATCHER))
        if m is None and e not in NO_MATCHER:
            bad.append('%s 의 matcher 가 없다 — 빈 matcher 는 모든 도구에 걸린다' % e)
        ifs = [None]
        raw_if = head.get('%s.%s' % (HEAD_IF, e))
        if raw_if is not None:
            ifs = [r.strip() for r in raw_if.split(IF_SPLIT)]
            if not all(ifs) or len(set(ifs)) != len(ifs):
                bad.append('%s 의 거름 규칙이 비었거나 겹친다(%s)' % (e, raw_if))
        pairs.append((e, m, ifs))
    return ((var, pairs), ['%s — 등록 머리말이 틀렸다: %s' % (name, why) for why in bad])


def hook_command(var, folder, shell):
    """홈 설정에 적는 등록 명령 한 줄 — 변수 `var` 에 훅 폴더 `folder` 를 담고 `shell`(껍데기 이름)을 점으로 읽는다. 등록 명령의 꼴은
    `HOOK_COMMAND` 하나이고, 이 손가락이 그 열쇠(`v` · `d` · `s`)를 채워 밖에서는 열쇠를 모른 채 명령만 얻는다."""
    return HOOK_COMMAND % {'v': var, 'd': folder, 's': shell}


def hook_reach(path, var):
    """껍데기가 제 변수로 부르는 곁 파일 이름들 — 표 머리의 꼴(`"$<변수>/<이름>"`)만 읽고 주석 줄은 안 본다. 다른 꼴로 부른
    곁 파일은 싣지 않는다."""
    ref = re.compile(r'"\$%s/([^"/]+)"' % re.escape(var))
    try:
        text = pathlib.Path(path).read_text(encoding='utf-8-sig', errors='replace')
    except OSError:
        return set()
    return set(n for ln in text.splitlines() if not ln.lstrip().startswith('#') for n in ref.findall(ln))


def hook_specs(files):
    """항목 폴더 바로 밑의 등록 — ({껍데기: (변수, [(이벤트, matcher)])}, {곁 파일: 그것을 부르는 껍데기}, 틀린 까닭들)."""
    specs, bodies, bad = collections.OrderedDict(), {}, []
    for rel in sorted(k for k in files if '/' not in k):
        spec, why = hook_spec(rel, *hook_head(files[rel]))
        bad += why
        if spec is None:
            continue
        specs[rel] = spec
        if VAR_NAME.match(spec[0]):
            for name in sorted(hook_reach(files[rel], spec[0]) - set([rel])):
                bodies.setdefault(name, rel)
    return specs, bodies, bad


def hook_carried(found, shown, out):
    """hook 길의 항목이 싣는 파일 — 등록 머리말을 든 껍데기와 그 껍데기가 부르는 곁 파일. 껍데기가 없으면 None(그 층에 안
    선다). 머리말이 틀렸어도 싣는다 — 틀린 까닭은 놓을 때 ERROR 로 댄다."""
    specs, bodies, _ = hook_specs(found)
    if not specs:
        return None
    for name in sorted(n for n in bodies if n not in found):
        out.warn('%s%s — 껍데기 %s 가 부르는 곁 파일이 원본에 없다' % (shown, name, bodies[name]))
    return dict((k, found[k]) for k in found if k in specs or k in bodies)


def source_files(item, layer, root, out, hook=False):
    """채울 파일 — {층 안 상대 자리: 원본 파일}. 그 층에 이 항목이 안 서면 None.

    표준 층은 짐의 층 안의 자리, 개인 층은 표의 저장소 자리에서 읽는다 — 저장소 자리가 여럿이면 한 폴더로 합치고, 같은
    이름(항목 폴더 바로 밑)이 두 자리에 다 있으면 그 이름만 ERROR 를 내고 안 싣는다(다른 층이 이긴다). 링크는 따라간다
    (항목 자리 자체도). 그 자리가 없거나 실을 파일이 하나도 없으면 조용히 안 선다(표 머리 — 파일 없는 자리는 없는 자리다).
    개인 층의 저장소 자리가 있는데 꼴이 표와 다르면(끊긴 링크도) WARN 을 내고 그 자리를 이 층에서 뺀다 — 원본을 두었는데
    안 깔리는 까닭이 보이게. each 항목의 뿌리에 바로 든 파일은 단위가 아니라 WARN 을 내고 안 싣는다. hook 길의 항목(hook)은
    등록 머리말이 싣는 것을 정한다(hook_carried).
    """
    got = source_merged(item, layer, root, out)
    return hook_carried(got, item.path, out) if hook and got is not None else got


def source_parts(item, layer, rels, root, out):
    """폴더 항목의 저장소 자리마다 읽은 파일들 — `[(자리, 파일들)]`. 못 읽는 자리는 말하고 뺀다(each 항목은 뿌리에 바로 든 파일도 뺀다)."""
    parts = []
    for rel in rels:
        p = root / rel.rstrip('/')
        got = source_tree(p, rel, out) if p.is_dir() else None
        if got is None:
            if layer == PERSONAL and os.path.lexists(str(p)):
                out.warn('%s — 저장소 자리 %s 의 꼴이 표와 다르다 · 개인 층에서 %s' % (
                    item.name, rel, '이 항목을 뺀다' if len(rels) == 1 else '그 자리를 뺀다'))
            continue
        if item.each:
            for k in sorted(k for k in got if '/' not in k):
                out.warn('%s%s — %s 항목의 뿌리에 바로 든 파일은 단위가 아니다 · 층에 안 싣는다' % (rel, k, item.name))
                del got[k]
        parts.append((rel, got))
    return parts


def merge_parts(item, parts, out):
    """저장소 자리 여럿의 파일들을 하나로 — 같은 이름이 둘 이상에 있으면 말하고 그 이름은 다 뺀다."""
    owners = collections.OrderedDict()
    for rel, got in parts:
        for name in sorted(set(k.split('/', 1)[0] for k in got)):
            owners.setdefault(name, []).append(rel)
    clash = set()
    for name, where in owners.items():
        if len(where) > 1:
            clash.add(name)
            out.error('%s — 같은 이름 %s 가 저장소 자리 %s 에 다 있다 · 개인 층에 안 싣는다(다른 층이 이긴다)'
                      % (item.name, name, ' · '.join(where)))
    return dict((k, p) for rel, got in parts for k, p in got.items() if k.split('/', 1)[0] not in clash) or None


def source_merged(item, layer, root, out):
    """source_files 의 몸 — 걸러 싣기 전의 파일. 파일이 하나도 없으면 None 이다."""
    rels = (item.path,) if layer == STANDARD else item.repos
    if not item.path.endswith('/'):
        p = root / rels[0]
        got = {'': p} if p.is_file() else None
        if got is None and layer == PERSONAL and os.path.lexists(str(p)):
            out.warn('%s — 저장소 자리 %s 의 꼴이 표와 다르다 · 개인 층에서 이 항목을 뺀다' % (item.name, rels[0]))
        return got
    parts = source_parts(item, layer, rels, root, out)
    if len(parts) < 2:
        return (parts[0][1] or None) if parts else None
    return merge_parts(item, parts, out)


# ── 조건 — 제작자 칸 · 고른 제품 ─────────────────────────────────────────────────────────────────────────
def user_value(var):
    if os.name == 'nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, USER_ENV_KEY) as k:
                value = winreg.QueryValueEx(k, var)[0]
            if isinstance(value, str) and value.strip():
                return value
        except OSError:
            pass
    return os.environ.get(var, '')


def read_cond(cond, given, tools, out):
    """그 조건이 켠 도구의 집합 — given 이 None 이면 사용자 값을 읽는다."""
    raw = user_value(COND_VARS[cond]) if given is None else given
    names = [n for n in NAMES_SPLIT.split(raw.strip().lower()) if n]
    if not names:
        return set(NAMES_EMPTY)
    lit = set()
    for n in names:
        if n == NAMES_NONE or (cond == COND_PICK and n in PICK_ROUTELESS and n not in tools):
            continue
        if n in tools:
            lit.add(n)
        else:
            out.warn('%s에 모르는 이름이 있다 — %s (건너뛴다 · 표의 도구: %s)' % (COND_LABELS[cond], n, ' · '.join(tools)))
    return lit


def read_conds(a, table, out):
    """{조건: 켠 도구들} — 표의 길이 쓰는 조건만 읽는다(안 쓰는 값의 모르는 이름으로 WARN 을 안 낸다)."""
    given = {COND_BOX: a.box, COND_PICK: a.pick}
    return dict((c, read_cond(c, given[c], table.tools, out)) for c in COND_VARS if any(r.cond == c for r in table.routes))


def read_offsite(a, table):
    """사외인가 — 표에 inside 줄이 있을 때만 읽는다. --site 가 없으면 사용자 값 · 프로세스 값 차례(조건 값과 같다)."""
    if not table.insides:
        return False
    raw = user_value(SITE_VAR) if a.site is None else a.site
    return raw.strip().lower() == SITE_OUTSIDE


def read_units(a, table):
    """부서 값의 낱말들 — 표에 unit 줄이 없거나 값이 비었으면 None. --units 가 없으면 사용자 값 · 프로세스 값 차례."""
    if not table.units:
        return None
    raw = user_value(UNITS_VAR) if a.units is None else a.units
    return set(n for n in NAMES_SPLIT.split(raw.strip().lower()) if n) or None


def read_shut(a, table):
    """이 PC 가 안 놓는 이름들(Table.shut) — 자리 값과 부서 값이 가른다."""
    return table.shut(read_offsite(a, table), read_units(a, table))


# ── 잠금 ─────────────────────────────────────────────────────────────────────────────────────────────────
def lock_wait():
    """잠금을 기다리는 초 — LOCK_WAIT_VAR 가 0 이상의 유한한 수면 그 값, 아니면(없음 · 수가 아님 · 음수 · nan · inf) LOCK_WAIT."""
    try:
        wait = float(os.environ.get(LOCK_WAIT_VAR, ''))
    except ValueError:
        return LOCK_WAIT
    return wait if 0 <= wait < float('inf') else LOCK_WAIT


class Lock:
    def __init__(self, hub):
        self.path = hub / LOCK
        self.fd = None

    def _try(self):
        os.lseek(self.fd, 0, os.SEEK_SET)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT, 0o644)
        wait = lock_wait()
        deadline = time.monotonic() + wait
        while True:
            try:
                self._try()
                return self
            except OSError:
                if time.monotonic() >= deadline:
                    os.close(self.fd)
                    raise Busy('잠금을 못 잡았다 — 다른 손이 %g 초 넘게 돌고 있다(%s)' % (wait, self.path)) from None
                time.sleep(LOCK_POLL)

    def __exit__(self, *exc):
        try:
            os.lseek(self.fd, 0, os.SEEK_SET)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.fd, fcntl.LOCK_UN)
        finally:
            os.close(self.fd)


# ── 층 채우기 ────────────────────────────────────────────────────────────────────────────────────────────
def sweep_stage(root, table):
    """앞 판이 죽으며 남긴 짓는 자리를 걷는다 — 잠금 안에서만 부른다. 못 걷은 것은 다음 판이 다시 걷는다."""
    parents = set([root]) | set((root / i.path.rstrip('/')).parent for i in table.items.values())
    for d in parents:
        if not d.is_dir():
            continue
        for e in d.iterdir():
            if not e.name.startswith(STAGE):
                continue
            if e.is_dir() and not is_link(e):
                shutil.rmtree(str(e), ignore_errors=True)
            else:
                try:
                    e.unlink()
                except OSError:
                    pass


def rename(src, dst):
    """이름을 바꾼다 — 윈도에서 남이 잠깐 쥐어 PermissionError 로 지면 RENAME_WAITS 만큼 쉬며 다시 하고, 끝내 지면 그 오류를 낸다."""
    for wait in RENAME_WAITS + (None,):
        try:
            os.rename(str(src), str(dst))
            return
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def swap_in(dest, folder, files):
    """항목을 곁에 다 지은 뒤 바꿔 끼운다. 옛 것을 비키지 못하면 OSError — 옛 항목은 그대로다."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not folder:
        if dest.is_dir() and not is_link(dest):
            take_out(dest)
        write_atomic(dest, files[''].read_bytes())
        return
    tag = '%s%s.%d' % (STAGE, dest.name, os.getpid())
    new, old = dest.parent / (tag + '.new'), dest.parent / (tag + '.old')
    new.mkdir()
    try:
        for rel, src in files.items():
            t = new / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(str(src), str(t))
        moved = False
        if os.path.lexists(str(dest)):
            rename(dest, old)   # 윈도에서 안의 파일을 누가 열어 두었으면 여기서 막힌다
            moved = True
        try:
            rename(new, dest)
        except OSError:
            if moved:
                rename(old, dest)
            raise
    except BaseException:
        if new.exists():
            shutil.rmtree(str(new))
        raise
    if moved:
        shutil.rmtree(str(old), ignore_errors=True)   # 못 걷은 것은 다음 sync 의 sweep_stage 가 걷는다


def take_out(dest):
    """층의 항목을 걷는다 — 폴더는 먼저 이름을 비켜, 막히면 하나도 안 지운 채 OSError 를 낸다."""
    if dest.is_dir() and not is_link(dest):
        old = dest.parent / ('%s%s.%d.old' % (STAGE, dest.name, os.getpid()))
        rename(dest, old)
        shutil.rmtree(str(old), ignore_errors=True)
    else:
        dest.unlink()


def strays(root, table, own):
    """층 안에서 표의 항목도 뿌리의 제 것(own — 손 · 표 · 개인 층의 원본 기록)도 아닌 자리 — 층에는 그것들만 든다. 짓는 자리는
    sweep_stage 몫이라 뺀다."""
    items = set(i.path.rstrip('/') for i in table.items.values())
    above = set()
    for p in items:
        parts = p.split('/')
        above |= set('/'.join(parts[:n]) for n in range(1, len(parts)))
    found = []

    def visit(d, prefix):
        for e in sorted(d.iterdir(), key=lambda x: x.name):
            rel = prefix + e.name
            if e.name.startswith(STAGE) or rel in items or (not prefix and e.name in own):
                continue
            if rel in above and e.is_dir() and not is_link(e):
                visit(e, rel + '/')
            else:
                found.append(e)
    if root.is_dir() and not is_link(root):
        visit(root, '')
    return found


def in_layer(layer, rest):
    """층 안의 자리를 사람에게 보이는 글로 — `~/.paisetup/<층>/<자리>`."""
    return '%s%s/%s/%s' % (TILDE, HUB, layer, rest)


def whose(items):
    """항목들과 그 설정 저장소 자리를 사람에게 보이는 글로 — `항목 <이름> → 저장소 <자리>`. CHANGE 줄 까닭 끝에 붙어, 홈 · 층에서
    고친 줄을 어느 항목의 어느 저장소 자리로 옮길지를 표를 안 열고 읽게 한다."""
    return '항목 ' + ' · '.join('%s → 저장소 %s' % (i.name, ' + '.join(i.repos)) for i in items)


def drop_strays(root, layer, table, out, dry):
    """층 뿌리에서 표에 없는 자리를 걷는다."""
    own = (TABLE, HAND) + ((SOURCE,) if layer == PERSONAL else ())
    for e in strays(root, table, own):
        shown = in_layer(layer, pathlib.PurePath(os.path.relpath(str(e), str(root))).as_posix()
                         + ('/' if e.is_dir() and not is_link(e) else ''))
        try:
            if not dry:
                take_out(e)
            out.change('drop', shown, '표에 없는 자리다')
        except Exception as x:  # noqa: BLE001
            out.error('%s — 못 걷었다 (%s: %s)' % (shown, type(x).__name__, x))


def fill_items(root, layer, table, fills, out, dry):
    """표의 항목마다 층의 파일을 원본(`fills`)대로 맞춘다 — 한 항목이 막혀도 나머지는 간다."""
    for item in table.items.values():
        new = fills[item.name]
        dest = root / item.path.rstrip('/')
        shown = in_layer(layer, item.path)
        cur = item_files(root, item.path)
        try:
            if new is None:
                if cur is None and not os.path.lexists(str(dest)):
                    continue
                if not dry:
                    take_out(dest)
                out.change('drop', shown, '원본에 이 항목이 없다 · ' + whose([item]))
            elif cur is None or not same_files(cur, new):
                if not dry:
                    swap_in(dest, item.path.endswith('/'), new)
                out.change('fill', shown, ('층에 없다' if cur is None else '원본과 다르다') + ' · ' + whose([item]))
        except Exception as e:  # noqa: BLE001 — 한 항목이 막혀도 나머지는 간다
            out.error('%s — 바꿔 끼우지 못했다 · 옛 항목을 그대로 둔다 (%s: %s)' % (shown, type(e).__name__, e))


def fill_selves(root, layer, selves, out, dry):
    """손과 표 자신을 층 뿌리에 싣는다 — 손이 서야 이 층이 놓기를 맡으므로 마지막이다."""
    for name, src in selves:   # 손을 마지막에 — 손이 서야 이 층이 놓기를 맡는다
        dest = root / name
        data = src.read_bytes()
        if dest.is_file() and dest.read_bytes() == data:
            continue
        try:
            if not dry:
                write_atomic(dest, data)
            out.change('fill', in_layer(layer, name), '제 몸을 층 뿌리에 싣는다')
        except Exception as e:  # noqa: BLE001
            out.error('%s — 못 실었다 (%s: %s)' % (in_layer(layer, name), type(e).__name__, e))


def fill_layer(home, layer, table, fills, selves, out, dry, origin):
    """한 층을 채운다 — 표의 항목 · 개인 층이면 원본 기록(origin — 채우는 원본 뿌리) · 손과 표(selves) 차례다."""
    root = home / HUB / layer
    if not dry:
        sweep_stage(root, table)
    drop_strays(root, layer, table, out, dry)
    fill_items(root, layer, table, fills, out, dry)
    if layer == PERSONAL:
        note_source(root, origin, out, dry)
    fill_selves(root, layer, selves, out, dry)


def recorded_source(root):
    """개인 층 뿌리(root)의 원본 기록 — 적힌 자리(글 그대로) · 기록이 없거나 비었거나 못 읽으면 None."""
    try:
        return (root / SOURCE).read_text(encoding='utf-8-sig').strip() or None
    except (OSError, ValueError):
        return None


def main_checkout(origin):
    """원본 기록에 적을 자리 — origin 이 git 의 딸린 작업 트리면 그 저장소의 본 작업 폴더, 아니면 origin. 작업 트리는 앱이
    세션마다 짓고 걷어서, 그 자리를 적으면 걷는 날 살아 있는 저장소로 채운 층이 원본이 사라진 층이 된다.
    딸린 작업 트리는 뿌리의 `.git` 이 파일이다. 그때만 git 에게 공통 git 폴더를 묻고(상대 답은 origin 에서 푼다 — 2.31 앞의 git 은
    `--path-format` 을 몰라 그 글자를 답으로 되돌린다) 그 이름이 `.git` 이면 그 부모가 본 작업 폴더다. 하위 모듈 · 따로 둔 git
    폴더 · 본 작업 폴더에 표가 없음 · git 을 못 부름은 다 origin 이다. 물려받은 git 값(GIT_*)은 걷고 묻는다."""
    if not (origin / GIT_MARK).is_file():
        return origin
    env = dict((k, v) for k, v in os.environ.items() if not k.startswith(GIT_ENV_PREFIX))
    try:
        # 입력은 비워 준다 — 물려주면 입력 핸들이 없는 사슬에서 OSError 로 져 origin 으로 물러난다(launch 와 같은 까닭)
        p = subprocess.run(['git', '-C', str(origin), 'rev-parse', '--git-common-dir'], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, timeout=GIT_WAIT, check=False)
    except (OSError, subprocess.SubprocessError):
        return origin
    text = p.stdout.decode('utf-8', 'replace').strip()
    if p.returncode != 0 or not text:
        return origin
    common = pathlib.Path(text) if os.path.isabs(text) else origin / text
    main = pathlib.Path(os.path.abspath(str(common.parent)))
    return main if common.name == GIT_MARK and (main / TABLE).is_file() else origin


def note_source(root, origin, out, dry):
    """개인 층 뿌리에 원본 기록을 적는다 — 적을 글은 main_checkout 의 자리를 링크까지 푼 것(realpath)이라 정션 · 링크로 채운 판의
    글자가 남지 않는다. 지금 기록이 한 줄의 절대 자리이고 그 글이 적을 글과 같으면(대소문자 · 구분자는 안 가린다) 안 쓴다 —
    상대 자리 · 여러 줄 · 다른 글자 꼴의 기록은 견주지 않고 갈아 쓴다."""
    shown = in_layer(PERSONAL, SOURCE)
    want = os.path.realpath(str(main_checkout(origin)))
    cur = recorded_source(root)
    if cur is not None and '\n' not in cur and os.path.isabs(cur) and os.path.normcase(cur) == os.path.normcase(want):
        return
    try:
        if not dry:
            write_atomic(root / SOURCE, ('%s\n' % want).encode('utf-8'))
        out.change('fill', shown, '이 층을 채운 원본 뿌리의 자리를 적는다')
    except Exception as e:  # noqa: BLE001
        out.error('%s — 못 적었다 (%s: %s)' % (shown, type(e).__name__, e))


def reachable(top):
    """그 뿌리(드라이브 · UNC 공유의 뿌리)에 닿나 — REACH_WAIT 초 안에 폴더로 보이면 참. 꺼진 공유의 stat 은 몇십 초를 막아
    곁 실(데몬)에서 묻고 그 실을 기다리지 않는다. 한 판에 뿌리마다 한 번 묻는다(REACHED)."""
    if top not in REACHED:
        seen = []
        t = threading.Thread(target=lambda: seen.append(os.path.isdir(top)), daemon=True)
        t.start()
        t.join(REACH_WAIT)
        REACHED[top] = bool(seen and seen[0])
    return REACHED[top]


def judge_source(home):
    """개인 층 원본의 판정 — (판정, 기록의 자리, 그 자리의 드라이브 뿌리 또는 None). 판정은 GONE · UNREACHED · None(기록이
    없다 · 원본이 있다). 기록이 절대 자리가 아니면(손은 그렇게 안 쓴다) GONE 이다. 드라이브(UNC 면 공유) 뿌리에 못 닿으면
    UNREACHED — 빠진 USB · 꺼진 공유 · 안 붙은 망 드라이브는 원본을 지운 것과 가려지지 않아 기록이 없는 층처럼 둔다. 닿는데 그
    자리에 표가 없으면 GONE 이다(표가 있는 뿌리가 개인 층을 드는 원본이다 — sync)."""
    where = recorded_source(home / HUB / PERSONAL)
    if where is None:
        return None, None, None
    if not os.path.isabs(where):
        return GONE, where, None
    drive = os.path.splitdrive(where)[0]
    top = os.path.join(drive, os.sep) if drive else None
    if top is not None and not reachable(top):
        return UNREACHED, where, top
    return (None if (pathlib.Path(where) / TABLE).is_file() else GONE), where, top


def gone_source(home):
    """원본이 사라진 개인 층의 기록 자리 — 판정(judge_source)이 GONE 일 때만, 아니면 None."""
    state, where, _ = judge_source(home)
    return where if state == GONE else None


def retire_personal(run):
    """원본이 사라진 개인 층(run.retire)을 백업 자리로 옮긴다 — 그 층은 이번 판에 이기지 않았다(layer_views). 막히면 ERROR
    이고 층은 그대로이며, 그 옮기기가 백업 자리에 지은 빈 폴더는 걷는다 — 다음 판이 다시 옮긴다."""
    root, where = run.retire
    try:
        run.backup(root, True, '개인 층의 원본이 없다(%s) · 표준 층이 이긴다' % where)
    except Exception as e:  # noqa: BLE001
        run.drop_empty_backup(root)
        run.out.error('%s — 원본이 사라진 개인 층을 못 옮겼다 (%s: %s)' % (in_layer(PERSONAL, ''), type(e).__name__, e))


# ── 놓기 ─────────────────────────────────────────────────────────────────────────────────────────────────
class Run:
    """한 번의 놓기 — 홈 · 기록 · 이번 판의 백업 자리. dry 면 아무것도 안 쓰고 줄만 낸다."""

    def __init__(self, home, dry, out):
        self.home, self.dry, self.out = home, dry, out
        self.hub = home / HUB
        self.home_abs = str(home).replace('\\', '/').rstrip('/')
        self.ledger = read_ledger(self.hub / LEDGER)
        self.ledger_was = dict(self.ledger)
        self.given = {}                      # 대상 → 옛 기록(was)에 든 이름들 — place_table 이 놓기 전에 세운다
        self._backup_root = None
        self.gone = set()       # 이번 판에 지웠거나 옮긴 자리(홈 기준) — --dry-run 도 세어, 뒤 판정이 바뀐 뒤의 홈을 본다
        self.keeps = []         # keep 자리(홈 기준 · 끝 / 없이 · fold 로)
        self.retire = None      # 원본이 사라진 개인 층 — (층 뿌리, 기록의 자리). layer_views 가 세우고 place 가 끝에 옮긴다
        self.whose = ''         # 지금 놓는 대상 자리의 항목과 저장소 자리(whose) — place 가 대상마다 세우고, CHANGE 줄 까닭 끝에 붙는다

    def change(self, verb, where, why):
        self.out.change(verb, where, '%s · %s' % (why, self.whose) if self.whose else why)

    def gone_at(self, rel):
        parts = rel.rstrip('/').split('/')
        return any('/'.join(parts[:n]) in self.gone for n in range(1, len(parts) + 1))

    def present(self, p):
        """홈에 있고 이번 판에 지우거나 옮기지 않았다."""
        return os.path.lexists(str(p)) and not self.gone_at(self.rel(p))

    def kept(self, rel):
        """그 자리가 keep 자리이거나 그 아래다 — 남의 자리라 쓰지도 · 걷지도 · 비키지도 · 기록하지도 않는다."""
        r = fold(rel.rstrip('/'))
        return any(r == k or r.startswith(k + '/') for k in self.keeps)

    def holds_keep(self, rel):
        """그 자리 아래(그 자리 자체도)에 keep 자리가 있다."""
        r = fold(rel.rstrip('/'))
        return any(k == r or k.startswith(r + '/') for k in self.keeps)

    def left_in(self, p, cache_too=False):
        """폴더에 이번 판 뒤에도 남는 것이 있나 — 지웠거나 옮긴 것은 안 센다. cache_too 가 아니면 __pycache__ 도 안 센다."""
        with os.scandir(str(p)) as it:
            entries = list(it)
        for e in entries:
            q = pathlib.Path(e.path)
            if self.gone_at(self.rel(q)):
                continue
            if not cache_too and e.name in SKIP_DIRS and e.is_dir(follow_symlinks=False) and not is_link(q):
                continue
            return True
        return False

    def at(self, target):
        return self.home / target[len(TILDE):].rstrip('/')

    def rel(self, p):
        return pathlib.PurePath(os.path.relpath(str(p), str(self.home))).as_posix()

    def show(self, p):
        return TILDE + self.rel(p) + ('/' if p.is_dir() and not is_link(p) else '')

    def backup_root(self):
        if self._backup_root is None:
            base = self.hub / BACKUPS / datetime.datetime.now().strftime(BACKUP_STAMP)
            n = 1
            while True:
                cand = base if n == 1 else base.with_name('%s-%d' % (base.name, n))
                try:
                    cand.mkdir(parents=True)
                except FileExistsError:
                    n += 1
                    continue
                self._backup_root = cand
                break
        return self._backup_root

    def backup(self, p, move, why):
        shown = self.show(p)
        moved = move or is_link(p)
        if not self.dry:
            dest = self.backup_root() / self.rel(p)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if moved and dest.is_dir() and p.is_dir() and not is_link(p) and not os.listdir(str(p)):
                os.rmdir(str(p))    # 안의 것을 이번 판에 먼저 옮겨 백업 자리에 그 폴더가 이미 섰다 — 빈 폴더만 걷으면 옮긴 것이다
            elif moved:
                os.rename(str(p), str(dest))
            else:
                shutil.copy2(str(p), str(dest))
        if moved:
            self.gone.add(self.rel(p))
        self.change('backup', shown, why)

    def drop_empty_backup(self, p):
        """p 를 옮기려다 막힌 뒤 — 그 백업 자리에 지은 빈 폴더를 위로 걷는다. 이번 판의 백업 자리와 백업 폴더도 비면 걷는다."""
        if self.dry or self._backup_root is None:
            return
        top = self.hub / BACKUPS
        d = (self._backup_root / self.rel(p)).parent
        while at_or_under(str(d), str(top)):
            try:
                os.rmdir(str(d))
            except OSError:
                return
            if d == self._backup_root:
                self._backup_root = None
            d = d.parent

    def write(self, p, data, why):
        if not self.dry:
            write_atomic(p, data)
        self.change('write', TILDE + self.rel(p), why)

    def remove(self, p, why):
        if not self.dry:
            p.unlink()
        self.gone.add(self.rel(p))
        self.change('remove', TILDE + self.rel(p), why)

    def remove_dir(self, p, why):
        """빈 폴더(__pycache__ 만 남은 것도)를 걷는다 — 다른 것이 남았으면 os.rmdir 이 막는다."""
        if not self.dry:
            with os.scandir(str(p)) as it:
                caches = [pathlib.Path(e.path) for e in it if e.name in SKIP_DIRS and e.is_dir(follow_symlinks=False)]
            for q in caches:
                if not is_link(q):
                    shutil.rmtree(str(q))
            os.rmdir(str(p))
        self.gone.add(self.rel(p))
        self.change('remove', TILDE + self.rel(p) + '/', why)

    def record(self, key, digest, why):
        if digest is None:
            self.ledger.pop(key, None)
        else:
            self.ledger[key] = digest
        if why:
            self.change('record', TILDE + key, why)

    def save(self):
        if self.dry or self.ledger == self.ledger_was:
            return
        text = ''.join('%s\t%s\n' % (k, self.ledger[k]) for k in sorted(self.ledger))
        write_atomic(self.hub / LEDGER, text.encode('utf-8'))


def read_ledger(path):
    found = {}
    if path.is_file():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            parts = line.split('\t')
            if len(parts) == 2 and parts[0] and parts[1]:
                found[parts[0]] = parts[1]
    return found


def field(front, key):
    """머리말의 한 줄 값 — 감싼 따옴표를 걷는다. 없으면 빈 글."""
    m = re.search(r'^%s:\s*(.+?)\s*$' % re.escape(key), front, re.M)
    return m.group(1).strip('"\'') if m else ''


def rule_lines(files, rules_home):
    """폴더 항목 바로 밑의 `*.md` 마다 한 줄 — 차례는 이 플랫폼의 경로 차례(윈도는 대소문자를 안 가린다)다."""
    out = []
    names = [k for k in files if '/' not in k and fnmatch.fnmatch(k, RULE_GLOB)]
    for name in sorted(names, key=pathlib.PurePath):
        m = FRONT.match(files[name].read_text(encoding='utf-8-sig'))
        front = m.group(1) if m else ''
        globs, desc = field(front, 'globs'), field(front, 'description')
        if not globs:
            continue
        line = CODEX_RULE_LINE % (globs, rules_home, name)
        out.append(line + (CODEX_RULE_DESC + desc if desc else ''))
    return out


def codex_block(norms_files, rule_sets):
    """규범 본문들(표의 차례로 빈 줄 하나를 두고 잇는다) + 룰마다 「이 파일들을 만질 때 이 룰을 먼저 읽는다」 한 줄.
    rule_sets — [(가리킬 자리, 파일들)]."""
    body = '\n'.join(f.read_text(encoding='utf-8-sig').replace('\r\n', '\n').rstrip() + '\n' for f in norms_files)
    lines = []
    for rules_home, files in rule_sets:
        lines += rule_lines(files, rules_home)
    if lines:
        body += CODEX_RULES_HEAD + '\n'.join(lines) + '\n'
    return CODEX_HEAD + body + END + '\n'


def merge(current, new_block):
    """(결과, 까닭). 까닭이 있으면 못 고친다. `new_block` 이 빈 글이면 블록을 걷는다."""
    nb, ne = current.count(BEGIN), current.count(END)
    if nb == 0 and ne == 0:
        if not new_block:
            return current, ''
        if not current.strip():
            return new_block, ''
        return current.rstrip('\r\n') + '\n\n' + new_block, ''
    if nb != 1 or ne != 1 or current.index(BEGIN) > current.index(END):
        return None, '표지 짝이 안 맞는다(BEGIN %d · END %d) — 안 건드린다' % (nb, ne)
    i, j = current.index(BEGIN), current.index(END) + len(END)
    rest = current[j:]
    rest = rest[1:] if rest.startswith('\n') else rest[2:] if rest.startswith('\r\n') else rest
    head = current[:i]
    if not new_block:   # 걷기 — 붙일 때 앞에 둔 빈 줄 하나도 같이 걷는다
        head = head[:-1] if head.endswith('\n\n') else head
        return (head + rest) if (head + rest).strip() else '', ''
    return head + new_block + rest, ''


def open_spot(path):
    """파일을 놓을 자리를 연다 — 링크인가를 돌려주고, 파일 자리에 폴더가 있으면(링크가 아닌) ValueError."""
    link = is_link(path)
    if path.is_dir() and not link:
        raise ValueError('파일 자리에 폴더가 있다')
    return link


def keep_shape(text, raw, crlf):
    """새 글을 바이트로 — `crlf` 면 줄끝을 CRLF 로, 원본(`raw`)이 BOM 으로 열렸고 글이 비지 않았으면 BOM 을 앞에 단다."""
    if crlf:
        text = text.replace('\n', '\r\n')
    data = text.encode('utf-8')
    return BOM + data if raw is not None and raw.startswith(BOM) and text else data


def place_marked(run, path, text, whole_is_old):
    """표지 사이를 text 로 — 빈 글이면 블록을 걷는다. whole_is_old 면 표지 없는 파일을 옛 통째 사본으로 본다."""
    link = open_spot(path)
    raw = path.read_bytes() if path.is_file() else b''
    current = raw.decode('utf-8-sig')
    crlf = '\r\n' in current
    lf = current.replace('\r\n', '\n')
    old_copy = whole_is_old and BEGIN not in lf and END not in lf and lf.strip() != ''
    if old_copy:
        if not text:
            return          # 끈 칸 — 표지 없는 파일은 우리 것이라 할 수 없다
        merged = text
    else:
        merged, why = merge(lf, text)
        if why:
            run.out.error('%s — %s' % (TILDE + run.rel(path), why))
            return
    data = keep_shape(merged, raw, crlf)
    if data == raw and not (link and text):
        return
    there = os.path.lexists(str(path))
    if link:
        run.backup(path, True, '링크다 — 걷고 파일로 쓴다')
        there = False
    elif old_copy:
        run.backup(path, False, '표지가 없다 — 옛 통째 사본으로 보고 블록만 쓴다')
    if merged.strip():
        run.write(path, data, '표지 사이를 원본으로' if text else '블록을 걷는다 · 표지 밖 글은 둔다')
    elif there:
        run.remove(path, '블록을 걷고 남은 글이 없다')


def import_line(run, route, item, got):
    """import 길 하나의 가져오기 줄 — 조건이 안 서거나 이긴 층이 없으면(got 이 None) None. 폴더 항목은 이긴 층의 항목
    폴더 안 가져올 파일을 가리키고, 그 파일이 없으면 None 과 WARN 이다."""
    if not got:
        return None
    layer, files = got
    if route.tail is None:
        return IMPORT_LINE % (HUB, layer, item.path)
    if route.tail not in files:
        run.out.warn('%s — 이긴 층(%s)의 %s 에 가져올 파일 %s 가 없다 · 그 가져오기 줄을 뺀다'
                     % (route.target, layer, item.path, route.tail))
        return None
    return IMPORT_LINE % (HUB, layer, item.path + route.tail)


def layer_abs(run, layer, item):
    """층 안 항목의 이 PC 홈 절대 경로(/ 로 · 끝 / 없이) — agy 의 가리킴과 훅 등록이 가리키는 자리."""
    return '%s/%s/%s/%s' % (run.home_abs, HUB, layer, item.path.rstrip('/'))


def agy_text(run, form, layer, item):
    target = layer_abs(run, layer, item)
    if form == INCLUDE:
        return INCLUDE_TEXT % (item.name, target)
    return LIST_TEXT % json.dumps(target, ensure_ascii=False)


def is_ours(run, form, path, raw, items):
    """include · list 파일이 우리 것인가 — 기록의 해시 그대로이거나 우리가 쓴 꼴 그대로(덧붙은 열쇠가 없다). items — 그
    자리로 가는 길들의 항목."""
    if run.ledger.get(run.rel(path)) == sha(raw):
        return True
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return False
    if form == INCLUDE:
        shapes = set(s.format(home=run.home_abs) for s in OLD_INCLUDE)
        shapes |= set(agy_text(run, INCLUDE, layer, item).strip() for layer in LAYERS for item in items) | {HOME_NOTE}
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        return bool(lines) and all(x in shapes for x in lines)
    paths = set(s.format(home=run.home_abs) for s in OLD_LIST)
    paths |= set(layer_abs(run, layer, item) for layer in LAYERS for item in items)
    try:
        doc = json.loads(text)
    except ValueError:
        return False
    if not (isinstance(doc, dict) and list(doc) == [LIST_TOP] and isinstance(doc[LIST_TOP], list) and len(doc[LIST_TOP]) == 1):
        return False
    entry = doc[LIST_TOP][0]
    return isinstance(entry, dict) and list(entry) == [LIST_PATH] and entry[LIST_PATH] in paths


def place_whole(run, path, text, form, items):
    """파일 통째로 우리 것인 꼴(include · list). text 가 None 이면 우리 것만 걷는다. items — 그 자리로 가는 길들의 항목."""
    key = run.rel(path)
    link = open_spot(path)
    raw = path.read_bytes() if path.is_file() else None
    if text is not None:
        data = text.encode('utf-8')
        if raw == data and not link:
            if run.ledger.get(key) != sha(data):
                run.record(key, sha(data), '같은 바이트가 이미 있다 — 기록에 올린다')
            return
        if link:
            run.backup(path, True, '링크다 — 걷고 파일로 쓴다')
        elif raw is not None and not is_ours(run, form, path, raw, items):
            run.backup(path, False, '우리가 쓴 꼴이 아니다')
        run.write(path, data, '이 PC 홈의 절대 경로로 이긴 층을 가리킨다')
        run.record(key, sha(data), None)
        return
    if raw is not None and not link and is_ours(run, form, path, raw, items):
        run.remove(path, '칸을 껐거나 항목이 없다 · 우리 것이다')
        run.record(key, None, None)
    elif key in run.ledger:
        run.record(key, None, '놓은 파일이 없다' if raw is None else '우리 것이 아니게 됐다 — 둔다')


def ours_hook(h, shells, bodies, homes):
    """그 훅이 우리 것이면 그 껍데기 이름, 아니면 None — shells · bodies 는 두 층의 껍데기와 곁 파일(→ 부르는 껍데기), homes 는
    두 층의 항목 폴더(그 폴더를 가리키는 우리 꼴은 껍데기가 어느 층에도 없어도 우리 것이다)."""
    c = h.get('command') if isinstance(h, dict) else None
    if not isinstance(c, str):
        return None
    m = OUR_HOOK.match(c)
    if m and (m.group('s') in shells or m.group('d') in homes) and m.group('g') in (None, m.group('s')):
        return m.group('s')
    if c.lstrip().startswith(OLD_INLINE):
        for name in OLD_INLINE_REF.findall(c):
            if name in bodies:
                return bodies[name]
    return None


def hook_entry(matcher, hook):
    return {ENTRY_MATCHER: matcher, HOOKS_KEY: [hook]} if matcher is not None else {HOOKS_KEY: [hook]}


def rewire_event(ev, cur, wanted, shells, bodies, homes, notes):
    """이벤트 하나의 새 목록 — 우리 훅만 고치고 남의 훅 · 항목은 자리 · 꼴 그대로 둔다. 우리 것의 첫 자리가 바라는 등록을
    잇고(matcher 가 다르면 그 항목 바로 뒤의 새 항목으로), 나머지 우리 것은 걷는다. wanted — [(껍데기, matcher, 훅)] ·
    notes 에 (동사, 껍데기, 이벤트)를 더한다. 등록 하나는 (껍데기, 거름 규칙)으로 가린다 — 한 껍데기가 규칙마다 등록을 든다."""
    want = collections.OrderedDict(((s, h.get(HEAD_IF)), (m, h)) for s, m, h in wanted)
    # 이미 선 등록 — 거름이 다른 우리 것(옛 꼴 · 규칙이 바뀐 판)은 이것과 안 겹치는 같은 껍데기의 등록으로 그 자리에서 잇는다
    present = set((ours_hook(h, shells, bodies, homes), h.get(HEAD_IF)) for e in cur if isinstance(e, dict)
                  for h in (e.get(HOOKS_KEY) if isinstance(e.get(HOOKS_KEY), list) else []) if isinstance(h, dict))
    placed, out = set(), []
    for e in cur:
        hooks = e.get(HOOKS_KEY) if isinstance(e, dict) else None
        if not isinstance(hooks, list):
            out.append(e)
            continue
        keep, after, changed = [], [], False
        for h in hooks:
            s = ours_hook(h, shells, bodies, homes)
            if s is None:
                keep.append(h)
                continue
            k = (s, h.get(HEAD_IF))
            if k not in want:
                k = next((x for x in want if x[0] == s and x not in placed and x not in present), k)
            if k in want and k not in placed:
                placed.add(k)
                m, wh = want[k]
                fits = e.get(ENTRY_MATCHER) == m if m is not None else ENTRY_MATCHER not in e
                if fits and h == wh:
                    keep.append(h)
                    continue
                notes.append(('고친다', s, ev))
                if fits:
                    keep.append(wh)
                else:
                    after.append(hook_entry(m, wh))
            else:
                notes.append(('겹친 것을 걷는다' if k in want else '걷는다', s, ev))
            changed = True
        if not changed:
            out.append(e)
            continue
        if keep:
            out.append(dict((k, keep if k == HOOKS_KEY else v) for k, v in e.items()))
        out.extend(after)
    for k, (m, wh) in want.items():
        if k not in placed:
            notes.append(('심는다', k[0], ev))
            out.append(hook_entry(m, wh))
    return out


def rewire(cfg, want, shells, bodies, homes):
    """(새 설정, 바뀐 것들 [(동사, 껍데기, 이벤트)]) — 바뀐 것이 없으면 cfg 그대로. want — {이벤트: [(껍데기, matcher, 훅)]}.
    우리 것을 걷어 빈 항목 · 빈 이벤트 목록 · 빈 hooks 표는 걷고, 처음부터 비었던 것은 둔다. 고칠 수 없는 꼴이면 ValueError."""
    hooks = cfg.get(HOOKS_KEY, {})
    if not isinstance(hooks, dict):
        raise ValueError('%s 가 이벤트 → 목록의 표가 아니다' % HOOKS_KEY)
    notes, out = [], {}
    for ev in list(hooks) + [x for x in want if x not in hooks]:
        cur = hooks.get(ev, [])
        if ev in NOT_OURS or not isinstance(cur, list):
            if want.get(ev):
                raise ValueError('%s 가 목록이 아니다' % ev)
            out[ev] = cur
            continue
        before = len(notes)
        new = rewire_event(ev, cur, want.get(ev, []), shells, bodies, homes, notes)
        if new or (ev in hooks and len(notes) == before):
            out[ev] = new
    if not notes:
        return cfg, notes
    new_cfg = dict((k, out if k == HOOKS_KEY else v) for k, v in cfg.items())
    new_cfg[HOOKS_KEY] = out
    if not out:
        del new_cfg[HOOKS_KEY]
    return new_cfg, notes


def hook_shells(layers):
    """두 층의 껍데기에서 `(우리 껍데기 이름들, 곁 파일 이름 → 자리)` — 한 층에서 빠진 껍데기의 등록도 걷으려고 다 모은다."""
    shells, bodies = set(), {}
    for files in layers:
        if files:
            specs, reach, _ = hook_specs(files)
            shells |= set(specs)
            for k, v in reach.items():
                bodies.setdefault(k, v)
    return shells, bodies


def wanted_hooks(run, item, got, shown):
    """이긴 층(got)의 껍데기가 바라는 등록 — `{이벤트: [(껍데기, matcher, 훅)]}`. 머리말 · 자리가 틀려 못 지으면 말하고 None."""
    want = collections.OrderedDict()
    if not got:
        return want
    specs, _, bad = hook_specs(got[1])
    for why in bad:
        run.out.error('%s — 이긴 층(%s)의 %s' % (shown, got[0], why))
    if bad:
        return None
    folder = layer_abs(run, got[0], item)
    if any(c in folder for c in UNQUOTABLE):
        run.out.error('%s — 홈 자리(%s)에 큰따옴표 안에서 셸이 푸는 글자가 있어 명령을 못 짓는다' % (shown, folder))
        return None
    for shell, (var, pairs) in specs.items():
        hook = {'type': 'command', 'command': hook_command(var, folder, shell), 'timeout': HOOK_TIMEOUT}
        for ev, m, ifs in pairs:
            for rule in ifs:
                want.setdefault(ev, []).append((shell, m, dict(hook, **{HEAD_IF: rule}) if rule else hook))
    return want


def rewrite_settings(run, path, shown, want, shells, bodies, homes):
    """홈 설정 파일의 훅 등록을 `want` 대로 고쳐 쓴다 — 바뀐 것이 없으면 안 쓴다."""
    link = open_spot(path)
    raw = path.read_bytes() if path.is_file() else None
    if raw is None and not want:
        return
    try:
        cfg = json.loads(raw.decode('utf-8-sig')) if raw is not None else {}
        if not isinstance(cfg, dict):
            raise ValueError('맨 위가 표가 아니다')
        new, notes = rewire(cfg, want, shells, bodies, homes)
    except ValueError as e:
        run.out.error('%s — 설정을 못 읽거나 못 고치는 꼴이다(%s) · 안 건드린다' % (shown, e))
        return
    if not notes:
        return
    data = keep_shape(json.dumps(new, ensure_ascii=False, indent=2) + '\n', raw, raw is not None and b'\r\n' in raw)
    if link:
        run.backup(path, True, '링크다 — 걷고 파일로 쓴다')
    if not run.dry:
        write_atomic(path, data)
    for verb, shell, ev in collections.OrderedDict.fromkeys(notes):
        run.change('write', shown, '훅 등록을 %s — %s · %s' % (verb, shell, ev))


def place_hooks(run, path, item, got, layers):
    """hook 길 — 이긴 층(got · 조건이 안 서면 None)의 껍데기마다 등록을 놓고 그 밖의 우리 것은 걷는다. layers — 두 층의 그
    항목 파일들(없으면 None) · 우리 것을 알아볼 껍데기 · 곁 파일 이름을 거기서 모은다(한 층에서 빠진 껍데기의 등록도 걷힌다).
    두 층의 항목 폴더를 가리키는 우리 꼴도 우리 것이다(어느 층에도 없는 껍데기의 등록도 걷힌다). 장부에 안 든다. 바뀐 것이 없으면 안 쓴다 — 파일은 바이트 · 시각 그대로다."""
    shown = TILDE + run.rel(path)
    shells, bodies = hook_shells(layers)
    homes = set(layer_abs(run, layer, item) for layer in LAYERS)
    want = wanted_hooks(run, item, got, shown)
    if want is None:
        return
    rewrite_settings(run, path, shown, want, shells, bodies, homes)


def open_folder(run, folder, prefix, link_dirs, fresh_dirs):
    """copy 길의 대상 폴더가 링크면 백업으로 옮기고 폴더로 쓴다 — 그랬으면 True. keep 을 품은 링크는 안 옮기고 ERROR 와
    None 이다(그 길을 건너뛴다)."""
    if not link_dirs[prefix]:
        return False
    if run.holds_keep(prefix):
        run.out.error('%s — 링크인데 남의 자리(keep)를 품었다 · 안 옮기고 이 길을 건너뛴다' % (TILDE + prefix))
        return None
    run.backup(folder, True, '링크다 — 걷고 폴더로 쓴다')
    link_dirs[prefix] = False
    fresh_dirs.add(prefix)
    return True


def copy_files(run, folder, prefix, files, fresh, desired):
    """파일마다 — 없으면 쓰고, 같으면 두고(기록에 없으면 올리고), 기록 해시 그대로면 덮고, 사람이 고쳤으면 떠 두고 덮는다."""
    for rel in sorted(files):
        dest = folder / rel
        key = prefix + rel
        if run.kept(key):
            run.out.warn('%s — 남의 자리(keep)다 · 안 놓는다' % (TILDE + key))
            continue
        desired.add(key)
        try:
            data = files[rel].read_bytes()
            want = sha(data)
            if fresh or not os.path.lexists(str(dest)):
                run.write(dest, data, '새로 놓는다')
            elif is_link(dest):
                run.backup(dest, True, '링크다 — 걷고 파일로 쓴다')
                run.write(dest, data, '이긴 층에서 놓는다')
            elif dest.is_dir():
                run.out.error('%s — 파일 자리에 폴더가 있다 · 안 건드린다' % (TILDE + key))
                continue
            else:
                cur = sha(dest.read_bytes())
                if cur == want:
                    if run.ledger.get(key) != want:
                        run.record(key, want, '같은 바이트가 이미 있다 — 기록에 올린다')
                    continue
                if run.ledger.get(key) != cur:
                    run.backup(dest, False, '기록에 없거나 사람이 고쳤다')
                run.write(dest, data, '원본과 다르다')
            run.record(key, want, None)
        except Exception as e:  # noqa: BLE001 — 파일 하나가 막혀도 나머지는 간다
            run.out.error('%s — %s: %s' % (TILDE + key, type(e).__name__, e))


def place_copy(run, route, got, link_dirs, fresh_dirs, desired):
    folder = run.at(route.target)
    prefix = run.rel(folder) + '/'
    link_dirs[prefix] = is_link(folder)
    if got is None:
        return              # 걷기는 기록 훑기(sweep_ledger)가 한다
    fresh = open_folder(run, folder, prefix, link_dirs, fresh_dirs)
    if fresh is not None:
        copy_files(run, folder, prefix, got[1], fresh, desired)


def renamed(got, tail):
    """rename 길이 놓을 것 — (층, {놓을 이름: 원본}). 항목 폴더 바로 밑에서 이름이 RULE_END 로 끝나는 파일만 그 끝을 tail
    로 바꾼다 — 이름으로 파일을 고르는 도구는 다른 이름을 안 읽는다. got 이 None 이거나 놓을 파일이 없으면 None(걷기만 한다)."""
    if not got:
        return None
    layer, files = got
    out = dict((k[:-len(RULE_END)] + tail, p) for k, p in files.items() if '/' not in k and k.endswith(RULE_END))
    return (layer, out) if out else None


def owned(ledger, top):
    """기록에 그 폴더(top — 끝이 /) 아래 줄이 있다."""
    return any(k.startswith(top) for k in ledger)


def units(files):
    """each 항목의 파일을 이름마다 — {이름: {그 폴더 안 상대 자리: 파일}}. 항목 뿌리에 바로 든 파일은 단위가 아니라 뺀다."""
    found = {}
    for rel, p in files.items():
        if '/' in rel:
            name, rest = rel.split('/', 1)
            found.setdefault(name, {})[rest] = p
    return found


def place_each(run, table, route, got, link_dirs, fresh_dirs, desired, shut):
    """each 항목의 copy 길 — 이름마다 이긴 층의 폴더를 통째로 놓는다. got — {이름: (층, 파일들)} · 조건이 안 서면 None.
    돌려주는 것은 놓을 이름들이다(not 과 keep 에 떨어지는 이름, shut — 자리 · 부서가 이 PC 에 안 놓게 한 이름 — 을 뺀다. shut 이 선 것은
    두라고 한 이름은 우리가 놓은 것이 그 홈에 서 있으면 놓는다 — 사람이 둔 같은 이름은 안 건드린다). 두라고 한 이름이 어느 층에도 없으면(이름이
    바뀌었다) 놓을 원본이 없으니 기록에 든 파일을 바라는 것에 올려 걷기가 지나가게 한다."""
    folder = run.at(route.target)
    prefix = run.rel(folder) + '/'
    link_dirs[prefix] = is_link(folder)
    if got is None:
        return set()
    for item, name in (k for k, stays in shut.items() if stays):
        if item == route.item and name not in got and not table.barred(item, name, route.tool):
            desired.update(k for k in run.ledger if k.startswith(prefix + name + '/'))
    names = []
    for name in sorted(got):
        stays = shut.get((route.item, name))                # None 이면 안 막힌 이름
        ours = owned(run.ledger_was, prefix + name + '/') or name in run.given.get(route.target, ())
        if table.barred(route.item, name, route.tool) or not (stays is None or (stays and ours and run.present(folder / name))):
            continue
        if run.kept(prefix + name) or run.holds_keep(prefix + name):
            run.out.warn('%s%s%s/ — 남의 자리(keep)에 떨어진다 · 안 놓는다' % (TILDE, prefix, name))
            continue
        names.append(name)
    if not names:
        return set()
    fresh = open_folder(run, folder, prefix, link_dirs, fresh_dirs)
    if fresh is None:
        return set()
    for name in names:
        place_unit(run, folder, prefix, name, got[name][1], fresh, desired)
    return set(names)


def place_unit(run, folder, prefix, name, files, fresh, desired):
    """이름 하나 — 홈의 그 폴더가 없으면 쓰고, 링크면 백업으로 옮기고 쓰고, 기록에 그 폴더 아래 줄이 있으면 copy 그대로다.
    기록에 없으면(처음 만남) 파일 묶음과 바이트가 이긴 층과 같으면(__pycache__ 는 두 쪽 다 안 본다) 쓰지 않고 기록에만
    올리고, 다르면 폴더째 백업으로 옮기고 새로 쓴다 — 옮기기가 막히면 ERROR 를 내고 그 이름은 안 건드린다(섞어 쓰지 않는다)."""
    unit = folder / name
    top = prefix + name + '/'
    try:
        if not fresh and os.path.lexists(str(unit)):
            if is_link(unit):
                run.backup(unit, True, '링크다 — 걷고 폴더로 쓴다')
                fresh = True
            elif not owned(run.ledger, top):
                there = walk_files(unit) if unit.is_dir() else None
                if there is not None and same_files(there, files):
                    for rel in sorted(files):
                        desired.add(top + rel)
                        run.record(top + rel, sha(files[rel].read_bytes()), '같은 바이트가 이미 있다 — 기록에 올린다')
                    return
                try:
                    run.backup(unit, True, '기록에 없는 같은 이름이 원본과 다르다 — 폴더째 비킨다')
                except OSError as e:
                    run.out.error('%s — 폴더째 못 옮겼다 · 이 이름은 안 건드린다 (%s: %s)' % (TILDE + top, type(e).__name__, e))
                    return
                fresh = True
    except Exception as e:  # noqa: BLE001 — 이름 하나가 막혀도 나머지는 간다
        run.out.error('%s — %s: %s' % (TILDE + top, type(e).__name__, e))
        return
    copy_files(run, unit, top, files, fresh, desired)


def sweep_ledger(run, desired, whole, link_dirs, fresh_dirs, tops):
    """기록에 있는데 이번에 바라지 않는 파일 — 우리가 쓴 그대로면 지우고, 사람이 고쳤으면 백업으로 옮긴다. 그 뒤 빈 폴더를
    걷는다(clear_empty)."""
    swept = []
    # 대소문자를 안 가르는 홈(윈도)에서는 이름의 대소문자만 바뀐 옛 기록이 새로 놓은 그 파일을 가리킨다 — 지우면 방금 놓은 것이 사라진다
    wanted = {os.path.normcase(k) for k in desired} | {os.path.normcase(k) for k in whole}
    for key in sorted(run.ledger):
        if key in desired or key in whole or run.kept(key):
            continue
        if os.path.normcase(key) in wanted:
            run.record(key, None, '이름의 대소문자만 바뀌었다 — 파일은 새 이름의 것이다')
            continue
        under = [d for d in link_dirs if key.startswith(d)]
        if any(link_dirs[d] for d in under):
            continue        # 링크 폴더 너머는 안 건드린다
        p = run.home / key
        swept.append(key)
        try:
            if any(key.startswith(d) for d in fresh_dirs) or not os.path.lexists(str(p)):
                run.record(key, None, '놓은 파일이 없다')
            elif is_link(p) or p.is_dir():
                run.record(key, None, '그 자리가 우리가 놓은 파일이 아니다 — 둔다')
            else:
                if sha(p.read_bytes()) == run.ledger[key]:
                    run.remove(p, '원본에서 빠졌거나 칸을 껐다 · 우리가 쓴 그대로다')
                else:
                    run.backup(p, True, '원본에서 빠졌거나 칸을 껐다 · 사람이 고쳤다')
                run.record(key, None, None)
        except Exception as e:  # noqa: BLE001
            run.out.error('%s — %s: %s' % (TILDE + key, type(e).__name__, e))
    clear_empty(run, swept, tops)


def clear_empty(run, keys, tops):
    """걷은 자리의 폴더가 비었으면(__pycache__ 만 남아도) copy 대상 폴더 아래에서 위로 걷는다 — 대상 폴더 자체와 그 위는
    둔다(도구의 홈 폴더는 그 도구 것이다)."""
    folders = set()
    for key in keys:
        top = max((t for t in tops if key.startswith(t)), key=len, default=None)
        if top is None:
            continue
        parts = key[len(top):].split('/')[:-1]
        folders.update(top + '/'.join(parts[:n]) for n in range(1, len(parts) + 1))
    for rel in sorted(folders, key=lambda r: (-r.count('/'), r)):
        p = run.home / rel
        try:
            if run.kept(rel) or run.gone_at(rel) or is_link(p) or not p.is_dir() or run.left_in(p):
                continue
            run.remove_dir(p, '걷은 뒤 비었다')
        except Exception as e:  # noqa: BLE001
            run.out.error('%s%s/ — 빈 폴더를 못 걷었다 (%s: %s)' % (TILDE, rel, type(e).__name__, e))


def read_names(path):
    """옛 기록의 이름들 — 한 줄에 하나 · 빈 줄은 건너뛴다. 파일이 없으면 None. 폴더 하나를 가리키지 않는 줄은 안 센다."""
    if not path.is_file():
        return None
    names = []
    for line in path.read_text(encoding='utf-8-sig', errors='replace').splitlines():
        n = line.strip()
        if n and n not in ('.', '..') and not any(c in n for c in NAME_BARRED):
            names.append(n)
    return names


def settle_was(run, table, ledgers, placing, on, link_dirs, known, shut):
    """옛 기록(was)의 이름을 가른다 — 놓을 이름은 처음 만남 판정(place_unit)에 맡기고, 아닌 이름을 폴더째 백업으로 옮긴다.
    돌려주는 것은 기록 파일마다 옮겨도 되나다(옛 자리까지 끝난 뒤 옮긴다).

    shared  · 조건이 선다     — 아닌 이름은 폴더째 백업 · 기록 파일을 옮긴다. shut 이 선 것은 두라고 한 이름이 어느 층에도 없으면 그 폴더도
                                기록 파일도 둔다(소속이 가려진 판이 마저 가른다)
    shared  · 조건이 안 선다  — 기록 파일도 그 이름도 안 건드린다(설치기의 칸 없이 까는 걸음의 기록이다)
    그 밖                     — 아닌 이름이 어느 층의 그 항목에 있고 같은 대상의 shared 기록에 없으면 폴더째 백업. 어느 층에도
                                없는 이름은 둔다 — 그런 이름의 폴더가 홈에 남으면 기록 파일도 둔다(다음 판이 마저 가른다)
    기록에 그 폴더 아래 줄이 있는 이름(손이 이미 맡았다) · keep 에 떨어지는 이름 · 링크인 대상 폴더는 안 건드린다. 옮기기가
    막히면 ERROR 이고 기록 파일을 둔다.
    """
    shared = {}
    for w in table.wases:
        if w.shared:
            shared.setdefault(w.target, set()).update(ledgers.get(w.ledger) or ())
    verdict = collections.OrderedDict()
    for w in table.wases:
        names = ledgers.get(w.ledger)
        if names is None:
            continue
        folder = run.at(w.target)
        prefix = run.rel(folder) + '/'
        if (w.shared and w.target not in on) or link_dirs.get(prefix, is_link(folder)):
            verdict[w.ledger] = False
            continue
        item = table.route_of(w.target).item
        settled = True
        for name in sorted(set(names)):
            unit = folder / name
            if (name in placing.get(w.target, ()) or run.kept(prefix + name) or run.holds_keep(prefix + name)
                    or owned(run.ledger_was, prefix + name + '/') or not run.present(unit)):
                continue
            if not w.shared:
                if name not in known.get(item, ()):
                    settled = False     # 동료 저장소의 옛 배포가 민 그 사람 스킬일 수 있다
                    continue
                if name in shared.get(w.target, ()):
                    continue
            elif shut.get((item, name)) and name not in known.get(item, ()):
                settled = False
                continue
            try:
                run.backup(unit, True, '옛 기록에 든 이름인데 이번에 안 놓는다 — 폴더째 옮긴다')
            except Exception as e:  # noqa: BLE001
                settled = False
                run.out.error('%s — 폴더째 못 옮겼다 · 옛 기록을 둔다 (%s: %s)' % (TILDE + prefix + name + '/', type(e).__name__, e))
        verdict[w.ledger] = verdict.get(w.ledger, True) and settled
    return verdict


def settle_old_names(run, old, p, ledgers):
    """옛 기록 칸을 둔 옛 자리 — 그 기록들에 든 이름의 폴더만 옮기고, 다 옮긴 뒤 비면 폴더도 옮긴다. 기록에 없는 것은
    말없이 둔다. 다 갈랐으면 True."""
    names = set()
    for x in old.ledgers:
        names.update(ledgers.get(x) or ())
    if not run.present(p):
        return True
    if is_link(p) or not p.is_dir():
        return False
    rel = run.rel(p)
    settled = True
    for name in sorted(names):
        unit = p / name
        if not run.present(unit) or run.kept(rel + '/' + name) or run.holds_keep(rel + '/' + name):
            continue
        try:
            run.backup(unit, True, '옛 자리 — 옛 기록에 든 이름이다')
        except Exception as e:  # noqa: BLE001
            settled = False
            run.out.error('%s — 옛 자리를 못 옮겼다 (%s: %s)' % (TILDE + rel + '/' + name + '/', type(e).__name__, e))
    if settled and names and not run.left_in(p, cache_too=True):
        run.backup(p, True, '옛 자리 — 옛 기록의 이름을 다 옮겨 비었다')
    return settled


def list_state(run, table, old, raw):
    """옛 목록의 꼴 — LIST_OURS(맨 위 열쇠가 entries 하나 · 항목 하나 · 그 열쇠가 path 하나이고 그 path 가 표의 다른 old
    폴더를 우리가 써 온 꼴로 연다) · LIST_MIXED(그렇게 여는 항목이 있는데 무엇이 더 붙었다) · None(못 읽는다 · 안 연다).
    우리가 써 온 꼴은 목록 파일 폴더 기준 상대 · `~/…` · 이 PC 홈의 절대 경로다 — `/` 든 `\\` 든 · 끝 / 와 대소문자를 안
    가린다. BOM 은 읽을 때 걷는다."""
    try:
        doc = json.loads(raw.decode('utf-8-sig'))
    except ValueError:      # UnicodeDecodeError 도 ValueError 다
        return None
    if not isinstance(doc, dict):
        return None
    base = '/' + posixpath.dirname(old.place[len(TILDE):])
    shapes = set()
    for o in table.olds:
        if o is old or not o.place.endswith('/'):
            continue
        rel = o.place[len(TILDE):].rstrip('/')
        shapes |= set([posixpath.relpath('/' + rel, base), TILDE + rel, run.home_abs + '/' + rel])
    shapes = set(s.casefold() for s in shapes)
    entries = doc.get(LIST_TOP)

    def opens(e):
        return (isinstance(e, dict) and isinstance(e.get(LIST_PATH), str)
                and e[LIST_PATH].replace('\\', '/').rstrip('/').casefold() in shapes)
    if not any(opens(e) for e in (entries if isinstance(entries, list) else [entries])):
        return None
    if (list(doc) == [LIST_TOP] and isinstance(entries, list) and len(entries) == 1 and isinstance(entries[0], dict)
            and list(entries[0]) == [LIST_PATH]):
        return LIST_OURS
    return LIST_MIXED


def settle_list(run, table, old, p):
    if not run.present(p) or not p.is_file():
        return
    state = list_state(run, table, old, p.read_bytes())
    if state == LIST_OURS:
        run.backup(p, True, '옛 목록 — 옛 자리를 여는 우리가 쓴 꼴 그대로다')
    elif state == LIST_MIXED:
        run.out.warn('%s — 옛 자리를 여는 우리 항목이 다른 것과 섞였다 · 그 줄만 지운다 — 손은 둔다' % old.place)


def settle_olds(run, table, ledgers):
    """옛 자리 — 셋째 칸이 없으면 통째로, 옛 기록이면 그 이름만, list 면 우리가 쓴 꼴일 때만 옮긴다. was 에 안 든 옛 기록
    파일은 그 줄이 끝나면 옮긴다."""
    was_ledgers = set(w.ledger for w in table.wases)
    for old in table.olds:
        p = run.at(old.place)
        rel = run.rel(p)
        try:
            if run.kept(rel) or run.holds_keep(rel):
                if run.present(p):
                    run.out.warn('%s — 남의 자리(keep)다 · 옛 자리로 안 옮긴다' % old.place)
            elif old.listed:
                settle_list(run, table, old, p)
            elif old.ledgers:
                if settle_old_names(run, old, p, ledgers):
                    for x in old.ledgers:
                        if x not in was_ledgers:
                            retire_ledger(run, x, '그 옛 자리를 다 갈랐다')
            elif run.present(p):
                run.backup(p, True, '옛 자리 — 층이 섰다')
        except Exception as e:  # noqa: BLE001
            run.out.error('%s — 옛 자리를 못 옮겼다 (%s: %s)' % (old.place, type(e).__name__, e))


def warn_runners(run, table):
    """not 이름의 폴더가 그 도구의 홈에 기록 밖으로 있으면 WARN 한 줄 — 우리 것이 아니라 안 걷는다. 칸과 무관하게 잰다."""
    for x in table.nots:
        for r in table.routes:
            if r.item != x.item or r.form != COPY or x.tool not in (r.tool, ANY_TOOL):
                continue
            folder = run.at(r.target)
            top = run.rel(folder) + '/' + x.name
            if run.present(folder / x.name) and not owned(run.ledger, top + '/') and not run.kept(top):
                run.out.warn('%s%s/ — %s' % (TILDE, top, ANY_WARN if x.tool == ANY_TOOL else RUNNER_WARN))


def winners(table, views):
    """항목마다 이긴 층 — `(won, each_won)`. won 은 항목 → (층, 파일들), each_won 은 each 항목 → {이름: (층, 단위)}. 층 차례의 앞이 이긴다."""
    won, each_won = {}, {}
    for item in table.items.values():
        if item.each:
            got = {}
            for layer in LAYERS:
                files = views[layer](item)
                for name, unit in sorted(units(files or {}).items()):
                    got.setdefault(name, (layer, unit))
            each_won[item.name] = got
            continue
        for layer in LAYERS:
            files = views[layer](item)
            if files is not None:
                won[item.name] = (layer, files)
                break
    return won, each_won


def import_text(run, table, routes, chosen):
    """import 길들이 한 자리에 쓸 표지 사이 글 — 놓을 줄이 없으면 빈 글."""
    lines = [import_line(run, r, table.items[r.item], chosen(r)) for r in routes]
    lines = [x for x in lines if x]
    return ('%s\n%s\n%s\n%s\n' % (BEGIN, HOME_NOTE, '\n'.join(lines), END)) if lines else ''


def block_text(table, routes, chosen):
    """block 길들의 본문과 lines 길들의 규칙으로 지은 표지 사이 글 — 본문이 없으면 빈 글."""
    bodies = [g[1][''] for g in (chosen(r) for r in routes if r.form == BLOCK) if g]
    if not bodies:
        return ''
    rule_sets = []
    for r in routes:
        g = chosen(r) if r.form == LINES else None
        if g:
            home_of_rules = in_layer(g[0], table.items[r.item].path.rstrip('/'))
            rule_sets.append((home_of_rules, g[1]))
    return codex_block(bodies, rule_sets)


def whole_text(run, table, routes, chosen):
    """자리 전체를 우리가 쓰는 길들(list · include)의 글 — 가리킬 것이 없으면 None."""
    ptrs = [agy_text(run, r.form, g[0], table.items[r.item]) for r, g in ((r, chosen(r)) for r in routes) if g]
    head = HOME_NOTE + '\n' if routes[0].form == INCLUDE else ''   # list 는 JSON 이라 머리 줄을 못 든다
    return head + ''.join(ptrs) if ptrs else None


def place_target(run, table, views, routes, tools, state):
    """한 대상 자리에 그 자리의 길들을 꼴대로 놓는다. tools — (lit, chosen, each_won, shut) · state — 놓으며 모으는 것(desired · whole ·
    link_dirs · fresh_dirs · placing)."""
    lit, chosen, each_won, shut = tools
    desired, whole, link_dirs, fresh_dirs, placing = state
    first = routes[0]
    item = table.items[first.item]
    path = run.at(first.target)
    if run.kept(run.rel(path)):
        run.out.warn('%s — 남의 자리(keep)다 · 이 길을 건너뛴다' % first.target)
    elif first.form == COPY and item.each:
        placing[first.target] = place_each(run, table, first, each_won[item.name] if lit(first) else None,
                                           link_dirs, fresh_dirs, desired, shut)
    elif first.form == COPY:
        place_copy(run, first, chosen(first), link_dirs, fresh_dirs, desired)
    elif first.form == RENAME:
        place_copy(run, first, renamed(chosen(first), first.tail), link_dirs, fresh_dirs, desired)
    elif first.form == IMPORT:
        place_marked(run, path, import_text(run, table, routes, chosen), True)
    elif first.form == HOOK:
        seen = [views[layer](item) for layer in LAYERS]
        if run.retire is not None:   # 옮길 개인 층의 껍데기도 우리 것으로 알아본다 — 그 등록이 걷힌다
            seen.append(item_files(run.retire[0], item.path))
        place_hooks(run, path, item, chosen(first), seen)
    elif first.form == BLOCK:
        place_marked(run, path, block_text(table, routes, chosen), False)
    else:
        whole.add(run.rel(path))
        place_whole(run, path, whole_text(run, table, routes, chosen), first.form, [table.items[r.item] for r in routes])


def retire_ledger(run, x, why):
    """옛 기록 파일 `x` 를 옮긴다 — 파일이 있을 때만. `why` 는 옮김 줄에 적는 까닭."""
    q = run.at(x)
    if run.present(q) and q.is_file():
        run.backup(q, True, '옛 기록 — ' + why)


def retire_settled(run, verdict):
    """`verdict`(옛 기록 → 이름을 다 갈랐나)에서 다 가른 기록 파일을 옮긴다 — 한 파일이 막혀도 나머지는 간다."""
    for x, settled in verdict.items():
        if settled:
            try:
                retire_ledger(run, x, '그 이름을 다 갈랐다')
            except Exception as e:  # noqa: BLE001
                run.out.error('%s — 옛 기록을 못 옮겼다 (%s: %s)' % (x, type(e).__name__, e))


def place(run, table, views, conds, shut=types.MappingProxyType({})):
    """표대로 놓는다. views — 층 → (항목 → 파일들 또는 None) · conds — 조건 → 켠 도구들 · shut — 이 PC 가 안 놓는 이름들(read_shut).

    차례 — 길마다 놓기 · 기록 훑기(걷기 · 빈 폴더) · 옛 기록(was)의 이름 · 옛 자리(old) · 옛 기록 파일 · 받는 쪽 홈의 러너 ·
    원본이 사라진 개인 층 옮기기(run.retire).
    옛 기록은 첫머리에 한 번 읽는다 — old 줄도 같은 기록을 읽고, 기록 파일은 옛 자리까지 끝난 뒤 옮긴다."""
    run.keeps = [fold(k[len(TILDE):].rstrip('/')) for k in table.keeps]
    won, each_won = winners(table, views)

    def lit(route):
        return route.tool in conds.get(route.cond, ())

    def chosen(route):
        return won.get(route.item) if lit(route) else None

    ledgers = collections.OrderedDict()
    for x in [w.ledger for w in table.wases] + [y for o in table.olds for y in o.ledgers]:
        if x not in ledgers:
            ledgers[x] = read_names(run.at(x))
    for w in table.wases:
        run.given.setdefault(w.target, set()).update(ledgers.get(w.ledger) or ())
    desired, whole, link_dirs, fresh_dirs, placing = set(), set(), {}, set(), {}
    for target, routes in table.groups.items():
        run.whose = whose([table.items[n] for n in dict.fromkeys(r.item for r in routes)])
        try:
            place_target(run, table, views, routes, (lit, chosen, each_won, shut), (desired, whole, link_dirs, fresh_dirs, placing))
        except Exception as e:  # noqa: BLE001 — 한 자리가 막혀도 나머지는 간다
            run.out.error('%s — %s: %s' % (target, type(e).__name__, e))
        finally:
            run.whose = ''
    tops = sorted(set(run.rel(run.at(r.target)) + '/' for r in table.routes if r.form in FOLDER_FORMS))
    sweep_ledger(run, desired, whole, link_dirs, fresh_dirs, tops)
    on = set(r.target for r in table.routes if lit(r))
    known = dict((name, set(got)) for name, got in each_won.items())
    verdict = settle_was(run, table, ledgers, placing, on, link_dirs, known, shut)
    settle_olds(run, table, ledgers)
    retire_settled(run, verdict)
    warn_runners(run, table)
    if run.retire is not None:
        retire_personal(run)
    run.save()


def unreadable(root):
    """층 뿌리의 표를 이 손이 못 읽는 까닭 — 층이 없거나 읽히면 None."""
    if not root.is_dir():
        return None
    try:
        table, bad = read_table(root / TABLE)
    except (OSError, ValueError) as e:
        return '%s: %s' % (type(e).__name__, e)
    if table is None:
        return '표가 없다'
    return bad[0] if bad else None


def layer_views(run, filled=None):
    """층 → (항목 → 파일들 또는 None). filled=(층, 항목 → 파일들) — sync --dry-run 이 그 층을 원본으로 셈한다.
    개인 층의 원본이 사라졌으면(judge_source 가 GONE) 그 층을 빼고 run.retire 를 세운다 — place 가 끝에 그 층을 옮긴다. 원본
    자리의 드라이브에 못 닿으면(UNREACHED) 그 뿌리를 댄 WARN 한 줄을 내고 층을 둔다. 개인 층의 표를 못 읽으면 그 층을 빼고 WARN
    한 줄을 낸다. 개인 층을 원본으로 셈하는 판(filled 가 개인 층)은 둘 다 안 본다 — 부른 손이
    그 원본의 표를 이미 읽었고, 그 판이 기록을 새로 적는다."""
    home, out = run.home, run.out
    views = dict((layer, (lambda item, root=home / HUB / layer: item_files(root, item.path))) for layer in LAYERS)
    if filled is not None:
        views[filled[0]] = lambda item: filled[1][item.name]
    if filled is None or filled[0] != PERSONAL:
        state, where, top = judge_source(home)
        if state == GONE:
            run.retire = (home / HUB / PERSONAL, where)
            views[PERSONAL] = lambda item: None
        else:
            if state == UNREACHED:
                out.warn('%s — 원본 자리(%s)의 드라이브 %s 에 닿지 못해 원본이 사라졌는지 못 가린다 · 개인 층을 그대로 둔다'
                         % (in_layer(PERSONAL, SOURCE), where, top))
            why = unreadable(home / HUB / PERSONAL)
            if why:
                out.warn('%s — 개인 층의 표를 이 손이 못 읽는다(%s) · 그 층을 빼고 표준 층만 놓는다'
                         % (in_layer(PERSONAL, TABLE), why))
                views[PERSONAL] = lambda item: None
    return views


# ── 명령 ─────────────────────────────────────────────────────────────────────────────────────────────────
def shipped(table_path):
    """그 표가 배포본의 사본인가 — 도장 줄이 있나. 표 문법과 무관하게 줄 머리만 본다. 못 읽으면 None."""
    try:
        text = table_path.read_text(encoding='utf-8-sig')
    except (OSError, ValueError):
        return None
    return any(ln.split()[:1] == [KIND_STAMP] for ln in text.splitlines())


def placing_layer(home, own=None):
    """놓기를 맡을 층 — 개인 층에 손이 섰고 그 표가 도장 줄 없이 읽히고 그 원본이 안 사라졌으면 개인 층, 아니면 표준 층. 표준
    층에 손이 없으면 손이 선 층이고, 손이 선 층이 없으면 None.

    own=(층, 표 자리) — sync --dry-run 이 채운 뒤를 셈할 때 그 층에 손이 서고 그 표가 실린다고 본다. 그 층이 개인 층이면 원본이
    사라졌나를 안 본다 — 그 판이 기록을 새로 적는다.
    """
    def table_at(layer):
        return own[1] if own is not None and layer == own[0] else home / HUB / layer / TABLE

    has = dict((layer, (own is not None and layer == own[0]) or (home / HUB / layer / HAND).is_file()) for layer in LAYERS)
    refill = own is not None and own[0] == PERSONAL
    # 원본 판정은 도장 없는 표일 때만 묻는다 — 도장 표면 어차피 짐의 손이라, 꺼진 공유를 기다릴 까닭이 없다
    if has[PERSONAL] and (not has[STANDARD] or (shipped(table_at(PERSONAL)) is False
                                                 and (refill or gone_source(home) is None))):
        return PERSONAL
    return STANDARD if has[STANDARD] else None


def winning_hand(home):
    layer = placing_layer(home)
    return None if layer is None else home / HUB / layer / HAND


def same_file(a, b):
    try:
        return os.path.samefile(str(a), str(b))
    except OSError:
        return False


def same_hand(a, b):
    """같은 손인가 — 같은 파일이거나 바이트가 같다. 바이트가 같은 손을 띄우면 새 프로세스가 같은 글로 같은 일을 할 뿐이다."""
    if same_file(a, b):
        return True
    try:
        return pathlib.Path(a).read_bytes() == pathlib.Path(b).read_bytes()
    except OSError:
        return False


def passthrough(a):
    args = []
    if a.home:
        args += ['--home', os.path.abspath(a.home)]
    if a.box is not None:
        args += ['--box', a.box]
    if a.pick is not None:
        args += ['--pick', a.pick]
    if a.site is not None:
        args += ['--site', a.site]
    if a.units is not None:
        args += ['--units', a.units]
    return args


def launch(hand, args):
    """놓기를 맡을 층의 손을 띄운다 — (종료 값, 그 손의 줄들). 넘김의 표지 값은 이 손의 자리다."""
    sys.stdout.flush()
    env = dict(os.environ)
    env[RELAYED] = str(pathlib.Path(__file__).resolve())
    # 입력은 비워 준다 — 물려주면 윈도 CPython 이 부모의 입력 핸들을 집는데, 그 핸들이 없는 사슬(세션 훅 → 배포)에서는
    #   자식을 띄우기도 전에 WinError 6 으로 진다. 손은 입력을 안 읽는다
    p = subprocess.run([sys.executable or 'python', '-X', 'utf8', str(hand)] + args, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, env=env)
    return p.returncode, p.stdout.decode('utf-8', 'replace').splitlines()


def hand_over(hand, args, out):
    """놓기를 맡을 층의 손을 띄워 넘긴다 — 그 줄을 잇고 그 종료 값을 돌려준다."""
    rc, lines = launch(hand, args)
    for line in lines:
        out.relay(line)
    return rc


def cmd_place(a, home, out, dry, check):
    """place · check — 놓기를 맡을 층의 손이 이 손과 바이트가 다르면 넘기고, 같으면 그 손의 자리(그 층의 표)에서 제가 놓는다.
    넘겨받은 손은 다시 고르지 않는다. 돌려주는 값은 종료 값이다."""
    absent = 2 if check else 1
    if os.environ.get(RELAYED):
        hand = pathlib.Path(__file__).resolve()
    else:
        hand = winning_hand(home)
        if hand is None:
            out.error('층에 손이 없다 — sync 가 먼저 돈다(%s)' % (home / HUB))
            return absent
        if not same_hand(hand, __file__):
            args = ['check'] if check else ['place'] + (['--dry-run'] if dry else [])
            rc = hand_over(hand, args + passthrough(a), out)
            return rc if rc in (0, 1, absent) else absent
    table, bad = read_table(hand.parent / TABLE)
    if table is None:
        out.error('표가 없다 — %s' % (hand.parent / TABLE))
        return absent
    for why in bad:
        out.error(why)
    if bad:
        return absent
    conds, shut = read_conds(a, table, out), read_shut(a, table)
    if dry:
        run = Run(home, True, out)
        place(run, table, layer_views(run), conds, shut)
    else:
        try:
            with Lock(home / HUB):
                run = Run(home, False, out)
                place(run, table, layer_views(run), conds, shut)
        except Busy as e:
            out.error(e)
    if check:
        return 1 if (out.changed or out.failed) else 0
    return 1 if out.failed else 0


def cmd_sync(a, home, out):
    root = pathlib.Path(os.path.abspath(a.src))
    table, bad = read_table(root / TABLE)
    if table is None:
        if a.layer == PERSONAL:
            return 0    # 표 없는 뿌리는 개인 층을 안 든다 — 아무것도 안 쓰고 놓기도 안 넘긴다
        out.error('표가 없다 — %s' % (root / TABLE))
        return 1
    for why in bad:
        out.error(why)
    if bad:
        return 1
    fills = dict((item.name, source_files(item, a.layer, root, out, item.name in table.hook_items))
                 for item in table.items.values())
    selves = ((TABLE, root / TABLE), (HAND, pathlib.Path(__file__).resolve()))
    if a.dry_run:
        fill_layer(home, a.layer, table, fills, selves, out, True, root)
        return dry_place(a, home, table, fills, placing_layer(home, (a.layer, root / TABLE)), out)
    try:
        with Lock(home / HUB):
            fill_layer(home, a.layer, table, fills, selves, out, False, root)
    except Busy as e:
        out.error(e)
        return 1
    failed = out.failed
    rc = cmd_place(a, home, out, False, False)
    return 1 if (failed or rc) else 0


def dry_place(a, home, table, fills, winner, out):
    """채워질 층을 셈해 놓을 줄을 낸다 — 그 층은 원본으로 읽고, 표는 채운 뒤 놓기를 맡을 층(winner)의 것을 쓴다: 그 층이
    채워질 층이면 원본 표, 다른 층이면 그 층의 표."""
    if winner != a.layer:
        path = home / HUB / winner / TABLE
        table, bad = read_table(path)
        if table is None or bad:
            out.error('놓기를 맡을 층의 표가 없거나 틀렸다 — %s' % path)
            return 1
    run = Run(home, True, out)
    views = layer_views(run, (a.layer, fills))
    place(run, table, views, read_conds(a, table, out), read_shut(a, table))
    return 1 if out.failed else 0


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')
    ap = argparse.ArgumentParser(description='갈 곳 표를 읽어 도구 홈에 놓는 손')
    sub = ap.add_subparsers(dest='cmd')
    sub.required = True
    s = sub.add_parser('sync')
    s.add_argument('--layer', choices=(STANDARD, PERSONAL), required=True)
    s.add_argument('--from', dest='src', required=True)
    s.add_argument('--dry-run', action='store_true')
    p = sub.add_parser('place')
    p.add_argument('--dry-run', action='store_true')
    c = sub.add_parser('check')
    for x in (s, p, c):
        x.add_argument('--home')
        x.add_argument('--box')
        x.add_argument('--pick')
        x.add_argument('--site')
        x.add_argument('--units')
    a = ap.parse_args(argv)
    home = pathlib.Path(os.path.abspath(a.home)) if a.home else pathlib.Path.home()
    out = Out()
    try:
        if a.cmd == 'sync':
            rc = cmd_sync(a, home, out)
        else:
            rc = cmd_place(a, home, out, a.cmd == 'check' or a.dry_run, a.cmd == 'check')
    except Exception as e:  # noqa: BLE001 — 부르는 자는 이 한 줄로 까닭을 받는다
        out.error('%s: %s' % (type(e).__name__, e))
        rc = 2 if a.cmd == 'check' else 1
    out.end()
    return rc


if __name__ == '__main__':
    sys.exit(main())
