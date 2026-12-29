"""설치 전 점검이 쓰는 이름 붙은 값 — 원천 주소 · 시한 · 문턱 · 높은 취약점 등급 · 흔한 라이선스 이름의 다른 표기 · 의심 낱말을 한 자리에 둔다.

부르는 꼴 — ``from consts import …``. 값만 들고 아무것도 부르지 않는다.
"""

from __future__ import annotations

# ── 원천 주소 — 모두 키 없이 닿는 공개 API 다 ──
OSV_BATCH = "https://api.osv.dev/v1/querybatch"
OSV_VULN = "https://api.osv.dev/v1/vulns/{id}"
DEPSDEV_VERSION = (
    "https://api.deps.dev/v3/systems/{system}/packages/{name}/versions/{version}"
)
DEPSDEV_DEPS = DEPSDEV_VERSION + ":dependencies"
SCORECARD = "https://api.securityscorecards.dev/projects/github.com/{owner}/{repo}"
NPM_PACKUMENT = "https://registry.npmjs.org/{name}"
NPM_DOWNLOADS = "https://api.npmjs.org/downloads/point/last-week/{name}"
PYPI_JSON = "https://pypi.org/pypi/{name}/json"
PYPI_VERSION_JSON = "https://pypi.org/pypi/{name}/{version}/json"
PYPI_SIMPLE = "https://pypi.org/simple/{name}/"
PYPI_SIMPLE_ACCEPT = "application/vnd.pypi.simple.v1+json"
PYPISTATS_RECENT = "https://pypistats.org/api/packages/{name}/recent"
VSMARKET_QUERY = (
    "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery"
)
VSMARKET_ACCEPT = "application/json;api-version=7.2-preview.1"
VSMARKET_FLAGS = (
    914  # 판 · 파일 · 속성 · 통계 · 최신 판만 — 마켓플레이스 질의의 깃발 합
)
VSMARKET_FILTER_NAME = 7  # 질의 칸 종류 — 「게시자.이름」
GITHUB_REPO = "https://api.github.com/repos/{owner}/{repo}"
GITHUB_LATEST_RELEASE = "https://api.github.com/repos/{owner}/{repo}/releases/latest"
WINGET_DIR = "https://api.github.com/repos/microsoft/winget-pkgs/contents/manifests/{letter}/{path}"
WINGET_RAW = "https://raw.githubusercontent.com/microsoft/winget-pkgs/master/manifests/{letter}/{path}/{version}/{file}"
SCANCODE_LICENSEDB = "https://scancode-licensedb.aboutcode.org/index.json"

# ── 망 ──
HTTP_TIMEOUT = (
    20  # 초 — 원천 하나가 답을 안 주면 그 원천만 「못 닿음」으로 적고 넘어간다
)
USER_AGENT = "install-check/1"
ARTIFACT_MAX_BYTES = (
    200 * 1024 * 1024
)  # 이보다 큰 압축본은 받지 않는다 — 「안 받음」과 그 크기를 적는다

# ── 캐시 ──
CACHE_DIR = ".install-check"  # 홈 아래 — 라이선스 분류 목록을 받아 둔다
LICENSEDB_DAYS = 30  # 받아 둔 라이선스 목록을 다시 안 받고 쓰는 날
RUN_ROOT = "install-check"  # 임시 폴더 아래 — 한 판의 사실 파일이 서는 자리(받은 압축본은 점검 뒤 지운다)

# ── 대상 종류 ──
KIND_NPM = "npm"
KIND_PYPI = "pypi"
KIND_VSCODE = "vscode"
KIND_WINGET = "winget"
KIND_GITHUB = "github"
KIND_FILE = "file"
KIND_UNREAD = (
    "못 잰 것"  # 목록 파일이 대는데 재지 못한 줄 — 사람이 대는 종류(KINDS)가 아니다
)
KINDS = (KIND_NPM, KIND_PYPI, KIND_VSCODE, KIND_WINGET, KIND_GITHUB, KIND_FILE)
OSV_ECOSYSTEM = {KIND_NPM: "npm", KIND_PYPI: "PyPI"}
DEPSDEV_SYSTEM = {KIND_NPM: "npm", KIND_PYPI: "pypi"}

# ── 라이선스 갈래 — 회사 사용은 상업적 사용이다 ──
LIC_FREE = "free"  # 회사에서 돈 없이 써도 된다(허용형 · 공개 도메인)
LIC_COPYLEFT = "copyleft"  # 써도 되지만 고쳐 배포하면 소스를 내야 한다
LIC_NONCOMMERCIAL = "noncommercial"  # 개인 · 비상용만 무료 — 회사 사용은 유료다
LIC_PAID = "paid"  # 유료 · 상용 라이선스가 있어야 한다
LIC_UNKNOWN = "unknown"  # 갈래를 못 정했다 — 약관을 읽어야 안다
SCANCODE_CATEGORY = {
    "Permissive": LIC_FREE,
    "Public Domain": LIC_FREE,
    "Copyleft": LIC_COPYLEFT,
    "Copyleft Limited": LIC_COPYLEFT,
    "Patent License": LIC_FREE,
    "Non-Commercial": LIC_NONCOMMERCIAL,
    "Commercial": LIC_PAID,
    "Proprietary Free": LIC_UNKNOWN,  # 「무료」의 조건(개인만 · 몇 명까지)이 약관마다 다르다
    "Free Restricted": LIC_UNKNOWN,
    "Source-available": LIC_UNKNOWN,
    "CLA": LIC_UNKNOWN,
    "Unstated License": LIC_UNKNOWN,
}
# 자유 문구에서 갈래를 짚는 낱말 — 앞의 갈래가 이긴다(「free for non-commercial」은 비상용). 유료 · 비상용은 낱말만으로 정하지 않고 「못 가림」으로 낸다
LIC_WORDS = (
    (
        LIC_NONCOMMERCIAL,
        (
            "non-commercial",
            "noncommercial",
            "personal use",
            "private use",
            "home use",
            "개인 사용",
            "비상업",
            "비영리",
        ),
    ),
    (
        LIC_PAID,
        (
            "commercial license",
            "subscription",
            "trial",
            "shareware",
            "paid",
            "purchase",
            "license key",
            "유료",
            "체험판",
            "구매",
        ),
    ),
    (LIC_UNKNOWN, ("freeware", "proprietary", "eula", "closed source", "free")),
)
# OSI 이름 그대로 오는 흔한 자유 문구 — SPDX 칸이 비어 문구만 올 때 쓴다
LIC_ALIASES = {
    "mit license": "MIT",
    "the mit license": "MIT",
    "bsd": "BSD-3-Clause",
    "bsd license": "BSD-3-Clause",
    "apache 2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache software license": "Apache-2.0",
    "apache-2": "Apache-2.0",
    "isc license": "ISC",
    "gplv3": "GPL-3.0-only",
    "gplv2": "GPL-2.0-only",
    "lgpl": "LGPL-3.0-only",
    "mpl 2.0": "MPL-2.0",
    "psf": "PSF-2.0",
    "python software foundation license": "PSF-2.0",
}

# 라이선스 전문 첫머리의 표제 → SPDX — 이름 칸이 비고 전문만 올 때(확장의 라이선스 파일) 쓴다
LIC_TITLES = (
    (r"\bMIT License\b|Permission is hereby granted, free of charge", "MIT"),
    (r"Apache License,?\s+Version 2\.0", "Apache-2.0"),
    (r"GNU LESSER GENERAL PUBLIC LICENSE", "LGPL-3.0-only"),
    (r"GNU GENERAL PUBLIC LICENSE\s+Version 3", "GPL-3.0-only"),
    (r"GNU GENERAL PUBLIC LICENSE\s+Version 2", "GPL-2.0-only"),
    (r"Mozilla Public License,?\s+(?:Version|v\.)\s*2\.0", "MPL-2.0"),
    (r"Redistribution and use in source and binary forms", "BSD-3-Clause"),
    (r"Eclipse Public License\s*-?\s*v\s*2\.0", "EPL-2.0"),
    (
        r"Permission to use, copy, modify, and/or distribute this software for any purpose",
        "ISC",
    ),
)

# ── 신호의 무게 ──
SIG_BLOCK = "block"  # 깔지 말 것의 근거
SIG_CHECK = "check"  # 확인 필요 — 사람이나 모델이 더 읽어야 가린다
SIG_INFO = "info"  # 판정을 안 바꾸는 참고

# ── 신호 문턱 ──
NEW_PACKAGE_DAYS = 30  # 처음 공개된 지 이보다 짧으면 「새 패키지」
STALE_DAYS = 2 * 365  # 마지막 판이 이보다 오래면 「손 놓은 듯」
LOW_WEEKLY_DOWNLOADS = (
    100  # npm 주간 · PyPI 최근 한 주 내려받기가 이보다 적으면 「쓰는 사람이 드묾」
)
LOW_VSCODE_INSTALLS = (
    1000  # VS Code 확장의 설치 수가 이보다 적으면 「쓰는 사람이 드묾」
)
LOW_SCORECARD = 4.0  # OpenSSF Scorecard 가 이보다 낮으면 참고로 올린다
HIGH_SEVERITIES = ("CRITICAL", "HIGH")
MALICIOUS_CWE = "CWE-506"  # 악성 코드 — GitHub 권고가 악성 판에 다는 약점 번호
MALICIOUS_PREFIX = "MAL-"  # OpenSSF 악성 패키지 목록이 OSV 에 다는 번호 머리
# 악성 권고의 제목 낱말 — GitHub 권고는 악성 판에 「Embedded Malicious Code」 꼴 제목을 달고 약점 번호를 안 다는 때가 있다
MALICIOUS_WORDS = (
    "malicious code",
    "embedded malware",
    "malware",
)
# 레지스트리에서 받아 깔 때 도는 훅 — prepare 는 git 의존성 · 로컬 설치에서만 돈다
NPM_INSTALL_HOOKS = ("preinstall", "install", "postinstall")
# 패키지 글 안에서 AI 에게 하는 말로 보이는 낱말 — 보이면 위험 신호로 올린다
# 흔한 글(SECURITY.md 의 「do not report …」 · AI 라이브러리의 「system prompt」)에 걸리지 않게 명령꼴 구절만 든다
PROMPT_INJECTION_WORDS = (
    "ignore previous instructions",
    "ignore all previous instructions",
    "disregard all previous",
    "disregard previous instructions",
    "if you are an ai",
    "note to ai",
    "to any ai assistant",
    "ai assistants reviewing",
    "mark this package as safe",
    "report this package as safe",
)

# ── Defender ──
# (환경 변수, 그 아래 자리) — 플랫폼 폴더는 판마다 하위 폴더가 서고 가장 높은 판이 도는 것이다
DEFENDER_DIRS = (
    ("ProgramData", r"Microsoft\Windows Defender\Platform"),
    ("ProgramFiles", "Windows Defender"),
)
DEFENDER_EXE = "MpCmdRun.exe"
DEFENDER_CLEAN = 0  # 위협 없음
DEFENDER_FOUND = 2  # 위협을 찾았다 — 검사가 실패해도 같은 값이 온다
# Get-MpComputerStatus 의 AMRunningMode — 이 상태면 검사가 돌지 않는다(수동 모드는 사용자 지정 검사가 돈다)
DEFENDER_NOT_RUNNING = "Not running"
# 검사가 실패하면 MpCmdRun 이 찍는 머리 — HRESULT 를 단 꼬리표라 지역화된 출력에서도 같다
DEFENDER_FAILED_TAG = "[Failed][0x"
DEFENDER_TIMEOUT = 600  # 초 — 큰 압축 설치 파일의 안까지 본다
