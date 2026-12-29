"""웹메일을 거치지 않고 사내 중계로 메일을 바로 보낸다 — 중계의 이름 · 포트와 기다리는 시간, 암호화가 안 서면 평문으로 보내나, 한 사람이라도 거절되면 실패로 치기, 못 보낸 까닭의 갈래와 이미 갔을 수 있나가 여기서 정해지며, 본인에게 보낼 때만 쓴다.
로그인이 없어 세션이 끊긴 때에도 나간다. 남에게 가는 메일은 웹메일 화면의 [보내기]로만 나간다(`draft_send.js`). 표준 라이브러리만 쓴다.

무엇을 하나
    HTML · 평문 메일을 사내 중계(SMTP)로 보낸다. 기본값과 난간은 기본 중계에서 잰 동작이라 환경변수를 하나도 안 줘도
    사내망 안에서는 첫 판에 나간다 — 그 동작은 SOURCES.md 「mailer.py」 가 들고, 회사 PC 에서 다시 재기 전에는 바꾸지 않는다.

어떻게 부르나
    부르는 코드가 깔린 자리(이 폴더)를 ``sys.path`` 에 넣고 싣는다 — 곁에 복사해 쓰지 않는다(``README.md`` 「앱에서 쓰기」)::

        import mailer

        mailer.send("제목", to=["a@company.com"], sender="me@company.com",
                    html="<p>본문</p>")

무엇을 내나
    ``send`` 는 None 을 낸다. 못 보내면 예외다 — 설정이 틀리면 ``MailConfigError``,
    중계가 수신자를 하나라도 거절하면 ``MailRefused``, STARTTLS 를 요구했는데 안
    서면 ``MailError``. 연결 · 시한 오류는 ``smtplib`` · ``socket`` 의 예외가 그대로 온다.
    ``failure(그 예외)`` 가 그것을 갈래 하나(``Failure``)로 가른다 — 부르는 쪽은 예외의 종류를 뒤지지 않고 갈래로 제 말을 고른다.
    무엇을 했는지는 ``logging``(로거 이름은 이 모듈 이름)으로 셈 · 크기 · 사유만 남기고 주소 · 제목 · 본문은 안 싣는다.
    ⚠ 예외의 메시지는 거절된 주소를 든다 — 부르는 쪽이 기록에 옮길 때 가린다.

환경변수 — 회사 SMTP 규약의 이름. 비워 둔 값은 안 준 것으로 본다
    ``MAIL_HOST``             중계 호스트                    기본 ``DEFAULT_HOST``
    ``MAIL_PORT``             포트                           기본 ``DEFAULT_PORT``
    ``MAIL_DEFAULT_SENDER``   발신자를 따로 안 줬을 때의 발신자
    ``MAIL_USE_TLS``          비움 → STARTTLS 를 시도하고, 안 서면 경고를 남기고 평문으로 보낸다
                              참(1 · true · yes · on) → STARTTLS 가 안 서면 보내지 않고 실패한다
                              거짓(0 · false · no · off) → 시도하지 않고 평문으로 보낸다
    ``MAIL_TIMEOUT_SECONDS``  연결 · 응답 시한(초)            기본 ``DEFAULT_TIMEOUT``

    ``MAIL_USERNAME`` · ``MAIL_PASSWORD`` · ``MAIL_USE_SSL`` 은 읽지 않는다 — 기본 중계는
    인증도 SSL 직접 연결(465)도 안 쓴다. 그것이 필요한 서버면 이 파일로는 안 나간다.
"""

from __future__ import annotations

import logging
import os
import re
import mimetypes
import smtplib
import socket
import ssl
import traceback
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr
from typing import NamedTuple

DEFAULT_HOST = "antispam.posco.net"
DEFAULT_PORT = 25  # 중계의 포트
DEFAULT_TIMEOUT = 60.0  # 중계에 잇고 답을 기다리는 시한(초)
# HTML 메일의 평문 짝 — HTML 을 못 그리는 클라이언트가 이 줄을 보여 준다
HTML_ONLY_NOTE = "본 메일은 HTML 형식입니다."

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}
# 봉투에 실을 수 있는 맨주소 — 쉼표 · 공백이 섞이면 주소 둘이 하나로 붙은 것이다
_BARE_ADDRESS = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+$")
# 본문 그림의 이름 — 그대로 Content-ID 가 되어 본문의 ``cid:`` 가 부른다. 한글 · 빈칸이 들면 메일 프로그램이 짝을 못 찾는다
_PICTURE_NAME = re.compile(r"[A-Za-z0-9._-]+")

log = logging.getLogger(__name__)


class MailError(Exception):
    """메일을 못 보냈다. 메시지가 사유다."""


class MailConfigError(MailError):
    """설정이 틀렸다 — 환경변수나 수신자 파일. 보내기 전에 잡힌다."""


class MailRefused(MailError):
    """중계가 수신자를 거절했다. `refused` 가 {주소: (코드, 응답)} 이다. ``partly`` 면 나머지 수신자에게는 이미 갔다."""

    def __init__(self, message: str, refused: dict, *, partly: bool = False):
        super().__init__(message)
        self.refused = refused
        self.partly = partly


class Failure(NamedTuple):
    """못 보낸 한 통의 갈래."""
    kind: str       # 아래 갈래 낱말 하나
    unsure: bool    # 중계가 이미 받았을 수 있나 — 참이면 다시 보내지 않는다(두 통이 될 수 있다)
    fact: str       # 무슨 일이었나 한 구절 — 주소 · 제목 · 본문을 안 들어 기록에 남겨도 된다


# 실패의 갈래 — 무엇을 해야 풀리나로 가른다. 낱말은 앱이 그대로 읽는다(`README.md` 「앱에서 쓰기」)
ADDRESS = "address"            # 중계가 그 주소를 안 받는다
BUSY = "busy"                  # 중계가 지금은 안 받는다
BIG = "big"                    # 중계가 받기에 크다
CONTENT = "content"            # 중계가 그 내용을 안 받는다
UNREACHABLE = "unreachable"    # 중계에 못 닿았거나 도중에 끊겼다
CONFIG = "config"              # 보내기 설정 · 인자가 틀렸다
OTHER = "other"                # 그 밖


@dataclass(frozen=True)
class Settings:
    """발송 설정 한 벌 — 중계 호스트 · 포트 · TLS 정책 · 시한 · 기본 발신자."""
    host: str
    port: int
    tls: str            # "try" · "require" · "off"
    timeout: float
    default_sender: str | None


def settings() -> Settings:
    """환경변수를 읽어 발송 설정을 세운다 — 부를 때마다 다시 읽는다. 틀린 값이면 MailConfigError."""
    env = {name: os.environ.get(name, "").strip() for name in (
        "MAIL_HOST", "MAIL_PORT", "MAIL_USE_TLS", "MAIL_TIMEOUT_SECONDS",
        "MAIL_DEFAULT_SENDER")}

    port_raw = env["MAIL_PORT"] or str(DEFAULT_PORT)
    if not port_raw.isdigit() or not 0 < int(port_raw) < 65536:
        raise MailConfigError(f"MAIL_PORT 가 포트 번호가 아니다: {port_raw!r}")

    tls_raw = env["MAIL_USE_TLS"].lower()
    if not tls_raw:
        tls = "try"
    elif tls_raw in _TRUE:
        tls = "require"
    elif tls_raw in _FALSE:
        tls = "off"
    else:
        raise MailConfigError(
            f"MAIL_USE_TLS 를 읽을 수 없다: {env['MAIL_USE_TLS']!r} — "
            "비우거나 true · false 중 하나로 둔다")

    timeout_raw = env["MAIL_TIMEOUT_SECONDS"] or str(DEFAULT_TIMEOUT)
    try:
        timeout = float(timeout_raw)
    except ValueError:
        timeout = 0.0
    if timeout <= 0:
        raise MailConfigError(f"MAIL_TIMEOUT_SECONDS 가 양수가 아니다: {timeout_raw!r}")

    sender = env["MAIL_DEFAULT_SENDER"] or None
    if sender:
        _check_address(sender, "MAIL_DEFAULT_SENDER")
    return Settings(env["MAIL_HOST"] or DEFAULT_HOST, int(port_raw), tls, timeout, sender)


# ── 주소 ──────────────────────────────────────────────────────────────────

def _check_address(value, where: str) -> str:
    """주소 하나인가. ``이름 <a@b>`` 꼴도 받는다.

    ⚠ 「@」 가 둘이면 주소 둘이 한 칸에 붙은 것이다 — 파이썬 판에 따라 ``parseaddr`` 가
    첫 주소만 꺼내 주므로, 그대로 두면 둘째 주소가 조용히 빠진다.
    """
    if (not isinstance(value, str) or value.count("@") != 1
            or not _BARE_ADDRESS.match(parseaddr(value)[1])):
        raise MailConfigError(f"{where} 에 주소가 아닌 값이 있다: {value!r}")
    return value


def _address_list(value, where: str) -> list[str]:
    """주소 목록으로 고른다. 문자열 하나는 주소 하나로 받는다.

    ⚠ 문자열을 목록인 줄 알고 돌면 글자 하나하나가 수신자가 된다 — 그래서 여기서 막는다.
    """
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        raise MailConfigError(f"{where} 는 주소 목록이어야 한다: {value!r}")
    return [_check_address(item, where) for item in value]


def _resolve_sender(sender: str | None, config: Settings, where: str) -> str:
    """발신자를 정한다 — 안 주면 설정의 기본 발신자, 둘 다 없거나 주소가 아니면 MailConfigError."""
    sender = sender or config.default_sender
    if not sender:
        raise MailConfigError(f"{where}에 from 이 없다")
    return _check_address(sender, where)


# ── 발송 ──────────────────────────────────────────────────────────────────

def _connect(config: Settings) -> smtplib.SMTP:
    """설정의 중계에 평문으로 이어 EHLO 까지 한 연결을 낸다."""
    server = smtplib.SMTP(config.host, config.port, timeout=config.timeout,
                          local_hostname=_ehlo_name())
    server.ehlo()
    return server


def _ehlo_name() -> str:
    """EHLO 에 실을 이 PC 의 이름 — ASCII 여야 한다.

    ⚠ ``smtplib`` 은 명령을 ASCII 로만 보내, PC 이름에 한글이 들면 EHLO 에서 ``UnicodeEncodeError`` 로 모든 발송이
    진다. 그런 이름은 IDNA 꼴(``xn--…``)로 바꾸고, 그것도 안 되면 ``localhost`` 를 싣는다.
    """
    name = socket.getfqdn()
    if name.isascii():
        return name
    try:
        return name.encode("idna").decode("ascii")
    except UnicodeError:
        return "localhost"


def _close(server: smtplib.SMTP) -> None:
    """연결을 QUIT 으로 닫고, 그게 안 되면 그냥 끊는다."""
    try:
        server.quit()
    except Exception:
        server.close()


def _secure(server: smtplib.SMTP, config: Settings) -> smtplib.SMTP:
    """정책대로 STARTTLS 를 세운다. 내는 것 — 이어서 쓸 연결(물러나면 새 평문 연결)."""
    if not server.has_extn("starttls"):
        if config.tls == "require":
            _close(server)
            raise MailError("중계가 STARTTLS 를 광고하지 않는다 — "
                            "MAIL_USE_TLS 가 켜져 있어 평문으로 보내지 않는다")
        log.warning("발송: 중계가 STARTTLS 를 광고하지 않는다 — 평문으로 보낸다")
        return server
    try:
        server.starttls(context=ssl.create_default_context())
        server.ehlo()
    except Exception as exc:
        # 기본 중계가 여기로 온다 — 광고는 하지만 핸드셰이크에서 끊는다. 끊긴 연결은 다시 못 쓰므로 새로 잇는다
        _close(server)
        if config.tls == "require":
            raise MailError(f"STARTTLS 가 서지 않는다({type(exc).__name__}) — "
                            "MAIL_USE_TLS 가 켜져 있어 평문으로 물러나지 않는다") from exc
        log.warning("발송: STARTTLS 가 서지 않는다(%s) — 평문으로 보낸다",
                    type(exc).__name__)
        return _connect(config)
    log.info("발송: STARTTLS 로 보낸다")
    return server


def _deliver(message: EmailMessage, sender: str, envelope: list[str],
             config: Settings) -> None:
    """중계에 이어 정책대로 STARTTLS 를 세우고 봉투의 수신자에게 한 통을 넘긴다 — 한 사람이라도 거절되면 MailRefused."""
    server = _connect(config)
    try:
        if config.tls != "off":
            server = _secure(server, config)
        partly = True
        try:
            refused = server.sendmail(sender, envelope, message.as_bytes())
        except smtplib.SMTPRecipientsRefused as exc:
            refused, partly = exc.recipients, False
        if refused:     # 일부만 거절되면 smtplib 은 예외 없이 목록만 낸다 — 성공으로 세면 누군가 조용히 못 받는다
            raise MailRefused(f"받기를 거절한 수신자가 있다: {refused}", refused, partly=partly)
    finally:
        _close(server)


def send(subject: str, *, to, cc=None, bcc=None, sender: str | None = None,
         html: str | None = None, text: str | None = None,
         attachments=None, pictures=None) -> None:
    """메일 한 통을 보낸다. 실패하면 예외다(머리말 「무엇을 내나」).

    ``html`` 을 주면 HTML 메일이고 ``text`` 는 그 평문 짝이다(안 주면 안내 한 줄). ``text`` 만 주면 평문 메일이다. ``to`` · ``cc`` ·
    ``bcc`` 는 주소 목록이고 문자열 하나는 주소 하나다. ``bcc`` 는 봉투에만 싣고 머리에 안 쓴다. ``attachments`` 는
    ``(파일 이름, 바이트)`` 목록이고, 형식은 확장자로 짚는다(모르면 ``application/octet-stream``). ``pictures`` 는 HTML 본문 안에
    보일 그림의 같은 꼴 목록이다 — 본문이 ``<img src="cid:파일 이름">`` 로 부르고, 이름은 영문 · 숫자 · ``._-`` 만 받는다.
    """
    config = settings()
    sender = _resolve_sender(sender, config, "발송 인자")
    to = _address_list(to, "to")
    cc = _address_list(cc, "cc")
    bcc = _address_list(bcc, "bcc")
    if not to:
        raise MailConfigError("to 가 비어 있다")
    if html is None and text is None:
        raise MailConfigError("본문이 없다 — html 이나 text 를 준다")
    pictures = list(pictures or ())
    if pictures and html is None:
        raise MailConfigError("본문 그림은 html 본문에만 싣는다")
    for name, _ in pictures:
        if not _PICTURE_NAME.fullmatch(name):
            raise MailConfigError(f"본문 그림의 이름은 영문 · 숫자 · ._- 만 받는다: {name!r}")

    message = EmailMessage()
    message["From"] = sender
    message["To"] = ", ".join(to)
    if cc:
        message["Cc"] = ", ".join(cc)
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=True)
    # Message-ID 의 도메인은 발신자의 것 — 남의 도메인을 달면 스팸 판정이 의심한다
    message["Message-ID"] = make_msgid(domain=_domain(sender))
    if html is None:
        message.set_content(text)
    else:
        message.set_content(HTML_ONLY_NOTE if text is None else text)
        message.add_alternative(html, subtype="html")
        page = message.get_payload()[-1]     # 그림은 HTML 짝에만 물린다 — 메일 전체에 물리면 평문 짝에도 딸린다
        for name, data in pictures:
            major, minor = _kind(name)
            page.add_related(data, maintype=major, subtype=minor, cid=f"<{name}>", filename=name, disposition="inline")
    for name, data in attachments or ():
        major, minor = _kind(name)
        message.add_attachment(data, maintype=major, subtype=minor, filename=name)

    envelope = to + cc + bcc
    _deliver(message, sender, envelope, config)
    body = html if html is not None else text
    log.info("발송: 수신자 %d명 · %d bytes", len(envelope), len(body.encode("utf-8")))


def _kind(name: str) -> list[str]:
    """파일 이름의 형식 — ``[큰 갈래, 작은 갈래]``. 확장자로 모르면 ``application/octet-stream`` 이다."""
    return (mimetypes.guess_type(name)[0] or "application/octet-stream").split("/", 1)


def _domain(address: str) -> str | None:
    """주소의 도메인 — 없으면 None."""
    return parseaddr(address)[1].rpartition("@")[2] or None


# ── 실패 ──────────────────────────────────────────────────────────────────

def failure(exc: BaseException) -> Failure:
    """``send`` 가 던진 예외 → 그 갈래. 예외의 글은 거절된 주소를 들 수 있어 옮기지 않는다."""
    kind, fact = _what(exc)
    return Failure(kind, _perhaps_taken(exc), fact)


def _what(exc: BaseException) -> tuple[str, str]:
    """예외 → (갈래, 무슨 일이었나). 답 번호가 400 번대면 잠깐 안 받는 것이다."""
    if isinstance(exc, MailRefused):
        code = max((c for c, _ in exc.refused.values()), default=0)
        return ADDRESS if code >= 500 else BUSY, ("사내 메일 중계가 받는 사람 가운데 일부를 거절했다 — 나머지 분께는 갔다" if exc.partly
                                                  else "사내 메일 중계가 받는 사람을 거절했다")
    if isinstance(exc, MailConfigError):
        return CONFIG, "메일 보내기 설정(MAIL_*)이 틀렸다"
    if isinstance(exc, smtplib.SMTPResponseException):
        return _answered(exc), f"사내 메일 중계가 {exc.smtp_code} 로 거절했다"
    if isinstance(exc, ConnectionRefusedError):
        return UNREACHABLE, "사내 메일 중계가 연결을 받지 않았다"
    if isinstance(exc, socket.gaierror):
        return UNREACHABLE, "사내 메일 중계의 이름을 못 찾았다 — 사내망 밖일 수 있다"
    if isinstance(exc, TimeoutError):
        return UNREACHABLE, "사내 메일 중계가 시한 안에 답하지 않았다"
    if isinstance(exc, smtplib.SMTPServerDisconnected):
        return UNREACHABLE, "사내 메일 중계가 도중에 끊었다"
    return UNREACHABLE if isinstance(exc, OSError) else OTHER, f"보내다 멈췄다({type(exc).__name__})"


def _answered(exc: smtplib.SMTPResponseException) -> str:
    """중계가 답 번호로 돌려보낸 것의 갈래. 인사(연결 · EHLO)에서 돌려보낸 것은 이 PC 를 안 받는 것이라 편지 탓이 아니다."""
    if isinstance(exc, (smtplib.SMTPConnectError, smtplib.SMTPHeloError)):
        return UNREACHABLE
    if exc.smtp_code < 500:
        return BUSY
    if exc.smtp_code == 552:
        return BIG
    return ADDRESS if isinstance(exc, smtplib.SMTPSenderRefused) else CONTENT


def _perhaps_taken(exc: BaseException) -> bool:
    """중계가 이미 받았을 수 있는 실패인가 — 글을 넘기는 걸음(``smtplib.SMTP.data``) 안에서 거절 답 없이 진 것과, 받는 사람 일부만
    거절한 것이다. 모두에게 거절 답이 왔으면 안 받은 것이고, 그 걸음 앞에서 진 것은 안 간 것이다."""
    if isinstance(exc, MailRefused):
        return exc.partly
    if isinstance(exc, smtplib.SMTPResponseException):
        return False
    return any(frame.f_code is smtplib.SMTP.data.__code__ for frame, _ in traceback.walk_tb(exc.__traceback__))
