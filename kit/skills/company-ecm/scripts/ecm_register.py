"""PC 의 파일을 문서함의 새 문서로 올린다 — 미리 보기가 낸 확인 열쇠가 맞을 때만 올리고, 같은 이름이 있으면 안 올린다.

부르는 명령 — ``preview-register`` · ``register``. 올린 문서는 목록에서 다시 읽어 폴더 · 보안등급이 맞나 본다."""

from __future__ import annotations

import hashlib
import pathlib
from dataclasses import dataclass

from ecm_base import (AUDIENCE, ArgsError, EXIT_OK, EcmError, FOLDER_SEP, Registered, SECURITY_PAIRS, Stale, cabinet_key, check_title, folder_key,
    path_word, token)
from ecm_server import Ecm
from ecm_agent import Agent
from ecm_list import _no_all
from ecm_doc import LINK_RIGHTS
from ecm_save import read_back


REGISTER_KEY_STALE = ("확인 열쇠가 지금과 다르다 — 미리 본 뒤 파일 · 폴더 · 보안등급 · 이름 가운데 무엇이 바뀌었다. 아무것도 안 올렸다. "
                      "preview-register 로 다시 보이고 그 열쇠로 올린다")


@dataclass(frozen=True)
class RegisterPlan:
    """새 문서 등록의 미리 보기 — 서버를 안 바꾼다(같은 이름 찾기만 묻는다). ``token`` 이 확인 열쇠다."""
    path: pathlib.Path
    title: str
    ext: str
    size: int
    cabinet: str
    cabinet_name: str
    folder: str
    folder_path: tuple[str, ...]
    security: str
    open_flag: str
    digest: str            # 올릴 파일 바이트의 지문 — 미리 본 뒤 파일이 바뀌면 열쇠가 달라진다

    @property
    def token(self) -> str:
        """확인 열쇠 — 올릴 파일 바이트 · 문서함 · 폴더 · 보안 짝 · 이름의 지문."""
        return token("register", self.digest, self.cabinet, self.folder, self.security, self.open_flag, self.title)


def register_inputs(path, *, folder: str, folder_path: str, security: str, open_flag: str, title: str) -> tuple[pathlib.Path, str, str]:
    """등록할 값 가운데 서버 없이 가릴 수 있는 것 — 파일 · 보안 짝 · 폴더를 하나로 줬나 · 폴더 열쇠의 꼴 · 확장자 · 이름. (풀어 둔 파일
    경로, 확장자, 다듬은 이름)을 낸다. 명령줄은 세션보다 먼저 부른다(``precheck``). 못 할 까닭이 있으면 ``ArgsError``."""
    path = pathlib.Path(path).resolve()       # 에이전트는 다른 프로세스라 상대 경로를 제 자리에서 푼다
    if not path.is_file() or path.stat().st_size == 0:
        raise ArgsError(f"올릴 파일이 없거나 비었다: {path}")
    if (security, open_flag) not in SECURITY_PAIRS:
        raise ArgsError("보안등급 · 공개 짝이 화면의 여섯 가운데 하나가 아니다 — " +
                       " · ".join(f"{s}/{o}={n}" for (s, o), n in SECURITY_PAIRS.items()))
    if bool(folder) == bool(folder_path):
        raise ArgsError("폴더는 --folder(열쇠) 와 --folder-path(경로) 가운데 하나로 준다")
    if folder:
        folder_key(folder)
    ext = path.suffix.lstrip(".").lower()
    if not ext or not ext.isalnum():
        raise ArgsError(f"확장자가 없는 파일은 화면도 안 받는다: {path.name}")
    return path, ext, check_title(title or path.stem)


def plan_register(ecm: Ecm, path: pathlib.Path, *, cabinet: str, folder: str = "", folder_path: str = "", security: str,
                  open_flag: str, title: str = "") -> RegisterPlan:
    """새 문서로 올리기 전에 못 할 까닭을 다 가리고 ``RegisterPlan`` 을 낸다 — 파일 · 문서함 · 보안 짝 · 폴더가 그 문서함의 것인가
    (폴더 열쇠면 나무에서 찾고, 경로면 꼭 맞는 이름으로 따라간다) · 이름 · 그 폴더의 같은 이름. 서버를 안 바꾼다."""
    plan, clash = register_plan_and_clash(ecm, path, cabinet=cabinet, folder=folder, folder_path=folder_path, security=security,
                                          open_flag=open_flag, title=title)
    if clash:
        raise EcmError(f"그 폴더에 같은 이름의 문서가 있다({', '.join(clash)}) — 고쳐 올리려면 edit · checkin 으로 다음 판을 올리고, "
                       "새 문서면 --title 로 이름을 바꾼다", stepped=True)
    return plan


def register_plan_and_clash(ecm: Ecm, path: pathlib.Path, *, cabinet: str, folder: str, folder_path: str, security: str,
                            open_flag: str, title: str) -> tuple[RegisterPlan, list[str]]:
    """새 문서 등록의 셈 — (미리 보기, 그 폴더에 같은 이름 · 확장자로 이미 선 문서들). 같은 이름을 어떻게 말하나는 부르는 쪽이 가른다
    (미리 보기 · 등록의 다시 부름). 못 할 다른 까닭은 ``ArgsError``."""
    path, ext, name = register_inputs(path, folder=folder, folder_path=folder_path, security=security, open_flag=open_flag,
                                      title=title)
    cabinet_key(cabinet)                      # 올린 뒤에 지면 올라간 문서를 「실패」로 알리게 된다 — 서버에 닿기 전에 본다
    folder, where = register_folder(ecm, cabinet, folder, folder_path)
    clash = ecm.duplicates(folder, name, ext)
    return (RegisterPlan(path, name, ext, path.stat().st_size, cabinet, ecm.cabinet_name(cabinet), folder, where, security, open_flag,
                         file_digest(path)), clash)


def register_folder(ecm: Ecm, cabinet: str, folder: str, folder_path: str) -> tuple[str, tuple[str, ...]]:
    """올릴 폴더가 그 문서함의 것인가를 폴더 나무로 보고 (폴더 열쇠, 이름 경로)를 낸다 — 경로면 꼭 맞는 이름으로 따라가고, 열쇠면
    나무에서 찾는다. 없으면 ``ArgsError``."""
    # 등록 뒤의 목록 견줌만으로는 남의 문서함에 이미 올라간 문서를 「실패」로 알리게 된다 — 폴더가 그 문서함의 것인가를 먼저 본다
    if folder_path:
        where, found = ecm.resolve_folder(cabinet, folder_path)
        return found.id, where
    where = ecm.folder_path(cabinet, folder)
    if where is None:
        raise ArgsError(f"그 폴더({folder})가 문서함 {cabinet} 에 없다 — 아무것도 안 올렸다. folders {cabinet} 가 낸 폴더를 준다")
    return folder, where


def file_digest(path: pathlib.Path) -> str:
    """올릴 파일 바이트의 지문 — 미리 본 뒤 파일이 바뀌면 확인 열쇠가 달라진다."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def register_document(ecm: Ecm, agent: Agent, path: pathlib.Path, *, cabinet: str, folder: str = "", folder_path: str = "",
                      security: str, open_flag: str, title: str = "", confirm: str) -> Registered:
    """미리 본 그대로 새 문서로 올리고 ``Registered`` 를 낸다 — 화면의 「컨텐츠 등록」과 같은 차례다.

    올리기 전에 미리 보기의 가림을 다시 다 돌린다(파일이 바뀌었으면 열쇠가 달라진다). 열쇠가 다르면 에이전트에도 서버 등록에도 안 가고
    ``Stale``. 열쇠가 맞는데 그 폴더에 같은 이름이 섰으면 이 열쇠로 앞서 부른 등록이 올렸을 수 있어(답만 잃은 판) 다시 올리지도 이름을
    바꾸라고도 하지 않고 ``EcmError`` 로 그 문서를 보게 한다. 보안등급 · 공개는 사람이 미리 보기에서 확인한 짝이다 — 잘못 고르면 동료
    전체에 보인다."""
    plan, clash = register_plan_and_clash(ecm, path, cabinet=cabinet, folder=folder, folder_path=folder_path, security=security,
                                          open_flag=open_flag, title=title)
    if confirm != plan.token:
        raise Stale(REGISTER_KEY_STALE)
    if clash:
        raise EcmError(f"그 폴더에 같은 이름의 문서가 이미 있다({', '.join(clash)}) — 이 확인 열쇠로 앞서 부른 등록이 이미 올렸을 수 있다"
                       "(답만 잃은 판). 다시 올리지 말고 이름을 바꿔 또 올리지도 않는다 — list 로 그 폴더를 보고 그 문서가 이 파일인가를 "
                       "사람에게 확인한다", stepped=True)
    server_path, server_file = agent.upload_new(plan.path)
    object_id = ecm.register(folder=plan.folder, title=plan.title, ext=plan.ext, size=plan.size, server_path=server_path,
                             server_file=server_file, security=security, open_flag=open_flag)
    return check_registered(ecm, plan, object_id)


def check_registered(ecm: Ecm, plan: RegisterPlan, object_id: str) -> Registered:
    """올린 문서를 그 문서함 목록에서 다시 읽어 폴더 · 보안등급이 미리 본 값인가 보고 ``Registered`` 를 낸다 — 못 찾거나 다르면
    다시 올리지 말라는 ``EcmError``."""
    rows = read_back(lambda: ecm.list(search=plan.title, cabinet=plan.cabinet), f"새 문서로 올렸다(문서 {object_id})",
                     f"doc {object_id} 로 그 문서를, list 로 그 문서함을")
    listed = [d for d in rows if d.object_id == object_id]
    if not listed:
        raise EcmError(f"등록은 됐는데(문서 {object_id}) 그 문서함 목록에서 못 찾았다 — 폴더가 그 문서함 것이 아닐 수 있다. "
                       "다시 올리지 말고 ECM 화면에서 그 폴더를 본다", stepped=True)
    if listed[0].folder_id != plan.folder or listed[0].security != plan.security:
        raise EcmError(f"올린 문서({object_id})의 폴더 · 보안등급이 고른 값과 다르다(폴더 {listed[0].folder_id} · 보안 "
                       f"{listed[0].security}) — ECM 화면에서 그 문서의 속성을 본다", stepped=True)
    return Registered(object_id, plan.title, listed[0].version)


def _pre_register(args) -> None:
    """등록 · 등록 미리 보기의 값을 서버 없이 가린다 — all · 파일 · 보안 짝 · 폴더 · 이름(``register_inputs``)."""
    _no_all(args)
    register_inputs(args.path, folder=args.folder, folder_path=args.folder_path, security=args.security, open_flag=args.open_flag,
                    title=args.title)


def _register_args(args, ecm: Ecm) -> dict:
    """명령줄 → 등록 손의 칸 — 문서함 이름 · 열쇠는 여기서 한 번 열쇠로 푼다(``Ecm.cabinet_of``). 등록 손은 열쇠만 받는다."""
    return dict(cabinet=ecm.cabinet_of(args.cabinet).key, folder=args.folder, folder_path=args.folder_path, security=args.security, open_flag=args.open_flag,
                title=args.title)


def cmd_preview_register(args, ecm: Ecm) -> int:
    """새 문서 등록을 미리 보고 확인 열쇠를 말한다 — 서버에도 에이전트에도 안 보낸다."""
    _print_register_plan(plan_register(ecm, pathlib.Path(args.path), **_register_args(args, ecm)))
    return EXIT_OK


def _print_register_plan(plan: RegisterPlan) -> None:
    """등록 미리 보기의 말 — 파일 · 이름 · 자리 · 보안 · 확인 열쇠와 다음 걸음."""
    pair = (plan.security, plan.open_flag)
    print(f"등록 미리 보기 — {plan.path.name} ({plan.size:,} 바이트)")
    print(f"이름: {plan.title}.{plan.ext}")
    print(f"자리: {plan.cabinet_name or plan.cabinet} {FOLDER_SEP} {path_word(plan.folder_path)} (폴더 {plan.folder})")
    print(f"보안: {SECURITY_PAIRS[pair]} ({plan.security}/{plan.open_flag})" + (f" — {AUDIENCE[pair]}" if pair in AUDIENCE else ""))
    print(f"확인 열쇠 {plan.token}")
    print("다음: 사람이 이 자리 · 보안등급 그대로 올리자고 하면 같은 인자에 register · --confirm <열쇠>. 파일을 다시 지었으면 열쇠가 바뀐다")


def cmd_register(args, ecm: Ecm) -> int:
    """미리 본 그대로 새 문서로 올리고 새 문서의 열쇠 · 링크를 말한다."""
    done = register_document(ecm, Agent.from_env(), pathlib.Path(args.path), **_register_args(args, ecm), confirm=args.confirm)
    # 첫 판의 doc 열쇠는 「doc」 + 문서 열쇠다(SOURCES 「문서 열쇠와 doc 열쇠」) — 묻지 않고 링크를 짓는다
    registered_words(done, SECURITY_PAIRS[(args.security, args.open_flag)], ecm.view_link(done.object_id, "doc" + done.object_id))
    return EXIT_OK


def registered_words(done: Registered, security: str, link: str) -> None:
    """새 문서를 올린 뒤의 말 — 이름 · 판 · 보안 · 열쇠와 링크."""
    print(f"올렸다 — {done.title} · 판 {done.version} · 보안 {security} · id {done.object_id}")
    print(f"새 문서의 열쇠: {done.object_id} — 읽기 · 고치기 · 권한은 이 열쇠로 부른다")
    print(f"링크: {link} — {LINK_RIGHTS}")
