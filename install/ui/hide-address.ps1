# `Hide-Address <글>` → 글 속의 주소를 「주소」로 가린 글. 몸통이 낸 글을 창에 띄울 때 지난다 — 주소는 접힌 기록 칸과 기록 파일에만 선다.
#   주소로 보는 꼴 — URL · 포트가 붙은 IP 나 이름 · 인터넷 이름으로 끝나는 세 마디 이상의 이름(`gw.example.co.kr`).
#   이름으로 두는 꼴 — `Node.js` · `settings.json` · winget 이름 · 버전 · `파일.ps1:12`(줄 번호) · 두 마디 서비스 이름(`github.com`).
$AddressShape = '(?<![\w.-])(?:https?://[!-~-[)",'']]+|\d{1,3}(?:\.\d{1,3}){3}:\d+' +
                '|[A-Za-z][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)+(?<!\.(?:ps1|js|cjs|mjs|py|json|toml|env)):\d+' +
                '|[a-z][a-z0-9-]*(?:\.[a-z0-9-]+)+\.(?:com|net|org|io|kr|app|ai|ms)(?![A-Za-z0-9-]|\.[A-Za-z0-9]))'
function Hide-Address([string]$Text) { [regex]::Replace($Text, $AddressShape, '주소') }
