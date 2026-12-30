"""모은 사실(``collect.gather`` 의 사전)을 정한 규칙으로 판정한다 — 취약점 등급 · 공개된 때 · 서명 · 게시자 · 라이선스마다 몇 줄로 말하고 막음 · 확인 · 참고 가운데 무엇인지와 그 문장을 짓고, 그 신호만으로 바탕 판정을 낸다. 바깥에 안 닿는다.

부르는 꼴 — ``extract(gathered, today)`` · ``baseline(signals)``.
내는 것 — 신호 ``[{"level": block|check|info, "axis": company|security, "code", "text"}]`` 와 바탕 판정(``block`` · ``check`` · ``ok``).
바탕 판정은 규칙이 본 데까지다 — 웹의 사고 보도 · 약관 · 설치 스크립트 본문은 모델이 읽고 판정을 올리거나 내린다.

못 잰 것이 있으면 바탕 판정은 ``ok`` 가 아니다 — 그 답이 판정을 올릴 수 있던 원천(``UNMEASURED``) · 서명 · 실패한 Defender 검사 · 등급을 못 받은 취약점 · 목록의
못 잰 줄은 「확인」 신호를 낸다.

축이 둘이다 — ``company`` 는 회사 기준(유료 · 비상용 전용이면 깔 수 없다), ``security`` 는 보안 소견이다. 원천이 그런 칸을 안 주면
신호를 내지 않는다.
"""

from __future__ import annotations

from datetime import datetime, timezone

from consts import (
    HIGH_SEVERITIES,
    KIND_FILE,
    KIND_GITHUB,
    KIND_WINGET,
    LIC_COPYLEFT,
    LIC_NONCOMMERCIAL,
    LIC_PAID,
    LIC_UNKNOWN,
    LOW_SCORECARD,
    LOW_VSCODE_INSTALLS,
    LOW_WEEKLY_DOWNLOADS,
    NEW_PACKAGE_DAYS,
    SIG_BLOCK,
    SIG_CHECK,
    SIG_INFO,
    STALE_DAYS,
)
from targets import within

COMPANY, SECURITY = "company", "security"
PAID_PRICING = ("Trial", "Paid")
STATUS_RULES = {
    "security-holder": (
        SIG_BLOCK,
        "레지스트리가 악성으로 내려 빈 판으로 바꿔 둔 패키지다",
    ),
    "quarantined": (SIG_BLOCK, "PyPI 가 격리한 프로젝트다(악성 신고 뒤 조사 중)"),
    "missing": (
        SIG_CHECK,
        "원천에 그런 이름이 없다 — 이름이 맞나(오타 이름의 가짜 패키지를 노린 것일 수 있다), 악성으로 내려갔나",
    ),
    "no-such-version": (SIG_CHECK, "그 판이 없다 — 판 번호를 다시 본다"),
    "parent-id": (
        SIG_CHECK,
        "그 winget 아이디 아래는 판이 아니라 하위 아이디다 — 아이디를 끝까지 댄다(예: 뒤에 .8 을 붙인 꼴)",
    ),
    "unpublished": (SIG_CHECK, "그 판은 내려졌다 — 내린 까닭(악성 · 실수)을 찾아본다"),
    "yanked": (SIG_CHECK, "그 판은 철회됐다 — 다른 판을 쓴다"),
    "deprecated": (SIG_CHECK, "만든 쪽이 쓰지 말라고 표시했다"),
    "archived": (SIG_CHECK, "저장소가 보관(손 놓음) 상태다 — 고침이 더 안 나온다"),
    "sdist-only": (
        SIG_CHECK,
        "wheel 없이 소스만 있어 설치 때 setup.py 가 돈다 — 그 본문을 읽는다",
    ),
    "fork": (SIG_INFO, "다른 저장소의 포크다 — 원본이 따로 있나 본다"),
    "unreached": (SIG_CHECK, "원천에 못 닿아 기본 사실을 못 받았다"),
    "unread": (SIG_CHECK, "목록에 있는데 재지 못했다 — 무엇이 깔리는지 모른다"),
}
# 못 닿으면 판정을 올릴 답을 놓치는 원천(``coverage`` 의 이름) → 그래서 모르는 것. 참고만 내는 Scorecard, 비면 「못 가림」이 되는
# 라이선스 원천, 그것만으로 위험을 못 가르는 내려받기 수(요청이 많으면 자주 막힌다)는 안 든다 — 「못 잰 원천」 줄이 댄다
UNMEASURED = {
    "OSV": "알려진 취약점 · 악성 판정이 있는지 모른다",
    "deps.dev graph": "함께 깔리는 의존성의 취약점을 모른다",
    "artifact download": "설치 때 도는 글 · 서명 · Defender 를 안 쟀다",
    "PyPI simple": "PyPI 가 격리한 프로젝트인지 모른다",
}
NOT_FOUND = {
    "missing",
    "no-such-version",
    "unpublished",
    "parent-id",
    "unreached",
    "unread",
    "security-holder",
}
LICENSE_HEAD = 1200  # 신호에 싣는 라이선스 글의 글자 수 — MIT 전문이 다 드는 길이. 더 길면 글자 수를 대어 전문을 읽게 한다
SIGNATURE_BLOCK = ("HashMismatch",)
SIGNATURE_CHECK = ("NotSigned", "NotTrusted", "UnknownError", "Incompatible")


def _signal(level: str, axis: str, code: str, text: str) -> dict:
    return {"level": level, "axis": axis, "code": code, "text": text}


def _days(iso: str | None, today: datetime) -> int | None:
    if not iso:
        return None
    try:
        when = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (today - (when if when.tzinfo else when.replace(tzinfo=timezone.utc))).days


def _license_words(lic: dict) -> str:
    """갈래를 못 정한 라이선스의 말 — 원천이 단 이름들, 이름이 없고 글만 있으면 그 첫머리와 글자 수."""
    if lic.get("parts"):
        return ", ".join(p["text"] for p in lic["parts"])
    text = " ".join((lic.get("text") or "").split())
    if not text:
        return "(라이선스 표기 없음)"
    if len(text) <= LICENSE_HEAD:
        return f"라이선스 글 「{text}」"
    return f"라이선스 글 {len(text):,} 자의 첫머리 「{text[:LICENSE_HEAD]}…」 — 뒤에 다른 조건이 있을 수 있다. 전문은 사실 파일의 license.text"


def _license(lic: dict, facts: dict) -> list[dict]:
    klass = lic.get("class")
    named = _license_words(lic)
    found = []
    if facts.get("pricing") in PAID_PRICING:
        found.append(
            _signal(
                SIG_BLOCK,
                COMPANY,
                "paid",
                f"마켓플레이스 가격 표시가 「{facts['pricing']}」 다",
            )
        )
    if klass == LIC_PAID:
        found.append(
            _signal(SIG_BLOCK, COMPANY, "paid", f"유료 · 상용 라이선스다: {named}")
        )
    elif klass == LIC_NONCOMMERCIAL:
        found.append(
            _signal(
                SIG_BLOCK,
                COMPANY,
                "noncommercial",
                f"개인 · 비상용만 무료다 — 회사 사용은 유료다: {named}",
            )
        )
    elif klass == LIC_UNKNOWN:
        found.append(
            _signal(
                SIG_CHECK,
                COMPANY,
                "license-unknown",
                f"라이선스 갈래를 못 정했다 — 약관을 읽어 회사(상업적) 사용이 무료인지 가린다: {named}",
            )
        )
    elif klass == LIC_COPYLEFT:
        found.append(
            _signal(
                SIG_INFO,
                COMPANY,
                "copyleft",
                f"카피레프트다 — 그대로 쓰는 것은 괜찮고, 고쳐 배포할 때만 소스 공개가 걸린다: {named}",
            )
        )
    return found


def _unmeasured(gathered: dict) -> list[dict]:
    """못 잰 원천과, 목록이 댄 범위 밖의 판을 잰 것."""
    found = [
        _signal(
            SIG_CHECK,
            SECURITY,
            "unmeasured",
            f"{line['source']} 를 못 쟀다({line['reason']}) — {UNMEASURED[line['source']]}",
        )
        for line in gathered.get("coverage") or []
        if not line["ok"] and line["source"] in UNMEASURED
    ]
    wanted = gathered["target"].get("wanted")
    version = (gathered.get("facts") or {}).get("version")
    if wanted and version and not within(wanted, version):
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "other-version",
                f"목록이 대는 범위는 「{wanted}」 인데 잰 것은 최신 판 {version} 이다 — 깔릴 판을 못 쟀으니 그 판을 대어 다시 잰다",
            )
        )
    return found


def _unasked(gathered: dict) -> list[dict]:
    """이 종류라서 아예 안 물은 것 — 원천이 안 드는 종류라 「못 잰 원천」 줄에도 안 선다."""
    kind = gathered["target"]["kind"]
    found = []
    if kind in (KIND_FILE, KIND_GITHUB, KIND_WINGET):
        found.append(
            _signal(
                SIG_INFO,
                SECURITY,
                "vulns-not-asked",
                f"알려진 취약점은 안 물었다(취약점 목록 OSV 는 이 종류({kind})를 이름으로 안 든다) — 취약점이 없다는 뜻이 아니다. 웹에서 「이름 판 CVE」 로 찾아 판정에 넣는다",
            )
        )
    if kind == KIND_GITHUB:
        found.append(
            _signal(
                SIG_INFO,
                SECURITY,
                "files-not-checked",
                "저장소의 사실만 봤다 — 받을 파일의 서명 · 해시 · Defender 는 안 쟀다. 사람이 파일을 받았으면 그 경로를 대어 다시 잰다",
            )
        )
    return found


def _titled(v: dict) -> str:
    """취약점 번호와 그 제목 한 줄."""
    return " ".join(f"{v['id']} {v['summary'] or ''}".split())


def _vulns(gathered: dict) -> list[dict]:
    found = []
    target = (gathered["target"]["name"] or "").lower()
    for entry in gathered.get("vulns") or []:
        _, name, version = entry["package"]
        own = name.lower() == target
        where = (f"{name}@{version}" if version else f"{name}(모든 판)") + (
            "" if own else " (함께 깔리는 의존성)"
        )
        for v in entry["vulns"]:
            if v["malicious"]:
                fix = f" · 고친 판 {', '.join(v['fixed'])}" if v["fixed"] else ""
                found.append(
                    _signal(
                        SIG_BLOCK,
                        SECURITY,
                        "malicious",
                        f"악성 판정 {v['id']} — {where}: {v['summary'] or ''}{fix}",
                    )
                )
            elif v["severity"] in HIGH_SEVERITIES:
                fix = (
                    f" · 고친 판 {', '.join(v['fixed'])}"
                    if v["fixed"]
                    else " · 고친 판 없음"
                )
                found.append(
                    _signal(
                        SIG_CHECK,
                        SECURITY,
                        "vuln-high",
                        f"{v['severity']} 취약점 {v['id']} — {where}: {v['summary'] or ''}{fix}",
                    )
                )
        rest = [
            v
            for v in entry["vulns"]
            if not v["malicious"] and v["severity"] not in HIGH_SEVERITIES
        ]
        minor = [v["id"] for v in rest if v["severity"]]
        unrated = [_titled(v) for v in rest if not v["severity"]]
        if unrated:
            found.append(
                _signal(
                    SIG_CHECK,
                    SECURITY,
                    "vuln-unrated",
                    f"등급을 못 받은 취약점 {len(unrated)} 건 — {where}: {' / '.join(unrated)} — 제목으로 안 갈리면 osv.dev/<번호> 에서 심한지 · 악성인지 본다",
                )
            )
        if minor:
            found.append(
                _signal(
                    SIG_INFO,
                    SECURITY,
                    "vuln-other",
                    f"그 밖의 취약점 {len(minor)} 건 — {where}: {', '.join(minor)}",
                )
            )
    return found


def _reputation(facts: dict, card: dict | None, today: datetime) -> list[dict]:
    found = []
    age = _days(facts.get("first_published"), today)
    if age is not None and age < NEW_PACKAGE_DAYS:
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "new",
                f"처음 공개된 지 {age} 일이다 — 새 패키지는 악성 비율이 높다",
            )
        )
    stale = _days(facts.get("latest_published") or facts.get("published"), today)
    if stale is not None and stale > STALE_DAYS:
        found.append(
            _signal(
                SIG_INFO,
                SECURITY,
                "stale",
                f"마지막 판이 {stale} 일 전이다 — 손을 놓았을 수 있다",
            )
        )
    if (
        facts.get("version")
        and facts.get("latest_version")
        and facts["version"] != facts["latest_version"]
    ):
        found.append(
            _signal(
                SIG_INFO,
                SECURITY,
                "outdated",
                f"최신 판이 아니다 — 최신은 {facts['latest_version']}",
            )
        )
    weekly = facts.get("weekly_downloads")
    if weekly is not None and weekly < LOW_WEEKLY_DOWNLOADS:
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "unpopular",
                f"한 주 내려받기가 {weekly} 번이다 — 쓰는 사람이 드물다",
            )
        )
    installs = facts.get("installs")
    if installs is not None and installs < LOW_VSCODE_INSTALLS:
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "unpopular",
                f"설치 수가 {installs} 이다 — 쓰는 사람이 드물다",
            )
        )
    publisher = facts.get("publisher") or {}
    if "verified" in publisher and not publisher["verified"]:
        found.append(
            _signal(
                SIG_INFO,
                SECURITY,
                "unverified-publisher",
                f"게시자 「{publisher.get('name')}」 의 도메인이 인증되지 않았다",
            )
        )
    if card and card.get("score") is not None and card["score"] < LOW_SCORECARD:
        found.append(
            _signal(
                SIG_INFO,
                SECURITY,
                "scorecard",
                f"OpenSSF Scorecard {card['score']} — 낮은 항목: {', '.join(card['low_checks'])}",
            )
        )
    return found


def _install_time(facts: dict, art: dict | None) -> list[dict]:
    found = []
    hooks = facts.get("install_scripts") or {}
    if hooks:
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "install-script",
                "설치 때 도는 스크립트가 있다 — 본문을 읽는다: "
                + "; ".join(f"{k}: {v}" for k, v in hooks.items()),
            )
        )
    if facts.get("new_install_scripts"):
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "new-install-script",
                f"앞 판({facts.get('previous_version')})에 없던 설치 스크립트가 이번 판에 생겼다: {', '.join(facts['new_install_scripts'])}",
            )
        )
    if not art:
        return found
    if art.get("manifest_hooks") is not None and art["manifest_hooks"] != hooks:
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "manifest-mismatch",
                "레지스트리가 보이는 설치 스크립트와 압축본 안의 것이 다르다 — 압축본 쪽이 실제로 돈다",
            )
        )
    if art.get("unpack_error"):
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "unpack-failed",
                f"압축본을 못 풀었거나 푼 것을 못 읽어 안을 다 못 봤다: {art['unpack_error']}",
            )
        )
    if art.get("vanished"):
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "vanished",
                "점검하는 사이 못 읽게 된 파일이 있다 — 백신이 치웠을 수 있으니 백신 알림을 본다: "
                + ", ".join(art["vanished"]),
            )
        )
    for pth in art.get("pth_files") or []:
        found.append(
            _signal(
                SIG_CHECK,
                SECURITY,
                "pth",
                f"파이썬이 뜰 때마다 읽는 .pth 파일이 있다 — 본문을 읽는다: {pth['file']}",
            )
        )
    if art.get("binaries"):
        found.append(
            _signal(
                SIG_INFO,
                SECURITY,
                "binaries",
                f"실행 파일 · 네이티브 모듈 {len(art['binaries'])} 개가 들었다",
            )
        )
    return found


def _local(art: dict | None, local: dict | None, is_installer: bool) -> list[dict]:
    found = []
    if art and art.get("hash_ok") is False:
        found.append(
            _signal(
                SIG_BLOCK,
                SECURITY,
                "hash-mismatch",
                "받은 파일이 원천이 단 해시와 다르다 — 바꿔치기됐거나 깨졌다",
            )
        )
    elif art and art.get("hash_ok"):
        found.append(
            _signal(SIG_INFO, SECURITY, "hash-ok", "받은 파일이 원천이 단 해시와 같다")
        )
    if not local:
        return found
    sig = local.get("signature")
    if sig:
        status = sig.get("status")
        if status in SIGNATURE_BLOCK:
            found.append(
                _signal(
                    SIG_BLOCK,
                    SECURITY,
                    "signature-broken",
                    "디지털 서명이 파일 내용과 안 맞는다 — 서명 뒤에 고쳐졌다",
                )
            )
        # 서명이 없어도 큐레이션된 원천(winget 매니페스트)이 단 해시와 맞으면 받은 파일이 그 원천의 것이다
        elif (
            status in SIGNATURE_CHECK
            and is_installer
            and not (art or {}).get("hash_ok")
        ):
            found.append(
                _signal(
                    SIG_CHECK,
                    SECURITY,
                    "unsigned",
                    f"설치 파일의 디지털 서명이 「{status}」 다 — 게시자를 확인할 길이 없다",
                )
            )
        elif status == "Valid":
            found.append(
                _signal(SIG_INFO, SECURITY, "signed", f"서명자: {sig.get('signer')}")
            )
        elif status not in SIGNATURE_CHECK:
            found.append(
                _signal(
                    SIG_CHECK,
                    SECURITY,
                    "signature-unmeasured",
                    f"디지털 서명을 못 쟀다: {sig.get('message') or status}",
                )
            )
    defender = local.get("defender") or {}
    if defender.get("verdict") == "threat":
        found.append(
            _signal(
                SIG_BLOCK,
                SECURITY,
                "defender",
                f"Defender 가 위협을 찾았다: {defender.get('detail')}",
            )
        )
    elif defender.get("verdict") == "clean":
        found.append(
            _signal(SIG_INFO, SECURITY, "defender-clean", "Defender 검사: 위협 없음")
        )
    elif defender.get("verdict") in ("error", "unavailable"):
        # 다른 백신이 맡은 PC 에서는 늘 안 돈다 — 그것까지 확인으로 올리면 그 PC 의 답이 다 「확인 필요」가 된다
        failed = defender["verdict"] == "error"
        found.append(
            _signal(
                SIG_CHECK if failed else SIG_INFO,
                SECURITY,
                "defender-unmeasured",
                f"Defender 검사를 못 했다: {defender.get('detail')}",
            )
        )
    return found


def extract(gathered: dict, today: datetime | None = None) -> list[dict]:
    today = today or datetime.now(timezone.utc)
    facts = gathered.get("facts") or {}
    found = []
    for status in facts.get("status") or []:
        if status in STATUS_RULES:
            level, text = STATUS_RULES[status]
            found.append(_signal(level, SECURITY, status, text))
    if (
        not set(facts.get("status") or []) & NOT_FOUND
    ):  # 대상이 없으면 라이선스를 물을 것도 없다
        found += _license(gathered.get("license") or {}, facts)
        found += _unasked(gathered)
    found += _unmeasured(gathered)
    found += _vulns(gathered)
    found += _reputation(facts, gathered.get("scorecard"), today)
    found += _install_time(facts, gathered.get("artifact"))
    is_installer = gathered["target"]["kind"] in (KIND_FILE, KIND_WINGET)
    found += _local(gathered.get("artifact"), gathered.get("local"), is_installer)
    return found


def baseline(signals: list[dict]) -> str:
    levels = {s["level"] for s in signals}
    return (
        SIG_BLOCK if SIG_BLOCK in levels else SIG_CHECK if SIG_CHECK in levels else "ok"
    )
