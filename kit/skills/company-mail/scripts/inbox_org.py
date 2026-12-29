"""주소록 · 조직도 · 배포그룹에 묻는다 — 우리 회사에 없으면 그룹사까지 한 번 더 찾고, 부서 나무를 끝까지 펼쳐 부서마다의 사람을 받아 오며, 누구를 고르고 어떻게 보이나는 스킬 company-directory 가 정한다."""

from __future__ import annotations

import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_person, Dept, DIRECTORY_PATH, DIRECTORY_PEOPLE_SLOTS, directory_query, DIRECTORY_YES, DirectoryGap, DirectoryPerson,
                   DISTRIBUTE_PATH, GROUP_KINDS, json_answer, MailboxConfigError, MailboxError, ORG_DEPT_PATH, ORG_PERSON_ROWS,
                   ORG_TREE_TYPE, ORG_USER_PATH, ORG_WORKERS, OrgChart)


class Org:
    """주소록 · 조직도의 손(``inbox.Mailbox`` 가 섞는다)."""

    def directory_answer(self, search_key: str, company: str, *, category: str = "", tree: str = ORG_TREE_TYPE) -> dict:
        """사내 주소록의 답을 그대로 낸다(``{dept, user, total}``) — 주소록에 묻는 한 길이고, 안 잰 꼴을 회사에서 재는 자리다.

        ``company`` 는 조직도 고름 상자의 값(``<회사>(<코드>)``)이고 메일함마다 다르다 — 부르는 쪽이 설정에서 넘긴다. ``category`` 는
        웹메일이 빈 값으로 보내는 칸이다. ``tree`` 는 고름 상자의 type(``org`` · ``org_family`` · ``partner`` · ``etc``) — 그 사람의 갈래로
        물어야 걸린다. 답이 dict 가 아니면 ``MailboxError``.
        """
        if not search_key.strip() or not company.strip():
            raise MailboxConfigError("주소록 찾기에는 찾을 말과 회사 값이 다 있어야 한다")
        query = urllib.parse.urlencode({
            "type": tree, "dbpath": self.db_path.lstrip("/"), "company": company, "category": category,
            "search_key": search_key, "date": str(int(time.time() * 1000))}, safe="()")
        data, kind = self._fetch_read_only(f"{DIRECTORY_PATH}&{query}")
        text = ep_session.body_text(data, kind)
        answer = json_answer(text, "주소록", "주소록 JSON 을 못 읽었다")
        if not isinstance(answer, dict):
            raise MailboxError(f"주소록 답이 {{dept, user, total}} 꼴이 아니다: {type(answer).__name__}")
        return answer

    def find_people(self, search_key: str, company: str, *, category: str = "", tree: str = ORG_TREE_TYPE) -> list[DirectoryPerson]:
        """사내 주소록에서 이름 · 메일 · 사번으로 찾는다. 밖의 주소는 빈 목록이다 — 「사내 사람인가」로도 쓴다. 답의 사람 칸
        (``DIRECTORY_PEOPLE_SLOTS``)을 다 읽는다 — 협력사 · 기타공급사의 답은 ``addr`` 에 온다."""
        answer = self.directory_answer(search_key, company, category=category, tree=tree)
        return [_person(u) for slot in DIRECTORY_PEOPLE_SLOTS for u in answer.get(slot) or [] if isinstance(u, dict)]

    def find_exact(self, handle: str, company: str) -> list[DirectoryPerson]:
        """받는 사람 목록 · 보낸 사람의 한 꼴로 그 사람만 찾는다 — 주소면 메일이, Notes 이름이면 ``key`` 의 견줄 꼴이, ID
        (``<영문ID>(<약칭>)``)면 ``user_id`` 가 같은 사람만 낸다. 하나면 그 사람이고, 둘 넘게면 잇지 않는다(부르는 쪽이 가른다).
        이름 · 사번은 그 글자가 같은 사람이다 — 같은 이름이 여럿이면 다 낸다. 찾을 말을 못 짓는 꼴이면 빈 목록이다.

        ``org`` 로 한 사람도 못 찾으면 같은 말로 그룹사 주소록(``org_family``)에 한 번 더 묻는다.

        이름 찾기의 답에는 이름이 같은 다른 사람과 이름에 그 글자가 든 사람이 섞여 온다 — 이 걸러내기 없이 첫 줄을 쓰면 다른
        사람에게 간다.
        """
        query = directory_query(handle)
        if query is None:
            return []
        word, same = query
        found = [p for p in self.find_people(word, company) if same(p)]
        if found:
            return found
        # 그룹사 사람은 고름 type ``org_family`` 로 물어야만 나온다 — ``org`` 는 0 건이다(SOURCES.md 실측)
        return [p for p in self.find_people(word, company, tree="org_family") if same(p)]

    def _org_json(self, path: str, **query: str):
        """조직도 손 하나에 묻고 JSON 을 낸다. 로그인 화면이면 ``SessionExpired``, JSON 이 아니면 ``MailboxError``."""
        query["date"] = str(int(time.time() * 1000))
        data, kind = self._fetch_read_only(f"{path}&{urllib.parse.urlencode(query, safe='()')}")
        text = ep_session.body_text(data, kind)
        return json_answer(text, "조직도", f"조직도 JSON 을 못 읽었다({path})")

    def org_children(self, dept: str, company: str, tree: str = ORG_TREE_TYPE) -> list[Dept]:
        """그 부서 바로 아래 부서들 — ``dept`` 에 회사 값을 주면 맨 위 부서들이다. 부서의 코드는 아래를 여는 열쇠(``dept_code``)다 —
        그룹사 · 협력사 · 기타공급사 나무의 ``key`` 는 이름 꼴이라 그것으로 열면 0 개다. 답의 꼴이 다르면 ``MailboxError``."""
        answer = self._org_json(ORG_DEPT_PATH, company=company, root=company, dept=dept, type=tree)
        rows = answer.get("result") if isinstance(answer, dict) else None
        if not isinstance(rows, list):
            raise MailboxError(f"조직도 나무 답이 {{result: [...]}} 꼴이 아니다: {str(answer)[:200]}")
        return [Dept(code=r.get("dept_code") or r.get("key") or "", name=r.get("dept_name") or "", depth=int(r.get("depth") or 0),
                     parent=dept, has_child=str(r.get("has_child") or "").upper() in DIRECTORY_YES,
                     email=r.get("email") or "")
                for r in rows if isinstance(r, dict) and r.get("type") == "dept"]

    def org_members(self, dept: str, tree: str = ORG_TREE_TYPE) -> list[DirectoryPerson]:
        """그 부서에 바로 든 사람(하위 부서 사람은 안 든다) — 조직도에서 부서를 누를 때의 명단이다. 사람의 ``dept_code`` 는
        이 부서 코드다. 구성원이 없는 부서는 빈 목록이다(답은 ``type`` 이 「nothing」 인 한 줄)."""
        answer = self._org_json(ORG_USER_PATH, dept=dept, type=tree)
        rows = answer.get("result") if isinstance(answer, dict) else None
        if not isinstance(rows, list):
            raise MailboxError(f"조직도 구성원 답이 {{result: [...]}} 꼴이 아니다: {str(answer)[:200]}")
        return [_person({**r, "dept_code": dept}) for r in rows if isinstance(r, dict) and r.get("type") in ORG_PERSON_ROWS]

    def org_snapshot(self, company: str, tree: str = ORG_TREE_TYPE, *, people: bool = True) -> OrgChart:
        """회사 조직 전체 — 나무를 층마다 펼치고 부서마다 구성원을 받는다(``ORG_WORKERS`` 만큼 함께). ``tree`` 는 고름 상자의 type,
        ``company`` 는 그 나무의 회사 값(그룹사면 맨 위 부서의 코드 — ``poscoinc(77)`` 꼴)이다. ``people`` 이 거짓이면 부서 나무만 받는다
        (구성원은 빈 판). 부서가 하나도 안 오면 ``DirectoryGap`` — 회사 값이 틀린 쪽이다."""
        with ThreadPoolExecutor(ORG_WORKERS) as pool:
            depts = self._org_tree(pool, company, tree)
            if not depts:
                raise DirectoryGap(f"조직도가 회사 「{company}」 의 부서를 하나도 안 줬다 — 회사 값을 확인한다")
            members = dict(zip(depts, pool.map(lambda c: self.org_members(c, tree), depts))) if people else {}
        return OrgChart(company=company, depts=depts, members=members)

    def _org_tree(self, pool, company: str, tree: str) -> dict[str, Dept]:
        """그 회사의 부서 나무 전체(부서 코드 → 부서) — 맨 위부터 층마다 아래 부서를 ``pool`` 로 함께 받는다. 받은 코드는 다시 안 연다."""
        depts: dict[str, Dept] = {}
        frontier = [company]
        while frontier:
            found = [d for kids in pool.map(lambda c: self.org_children(c, company, tree), frontier) for d in kids
                     if d.code and d.code not in depts]
            depts.update((d.code, d) for d in found)
            frontier = [d.code for d in found if d.has_child]
        return depts

    def org_groups(self, company: str, kind: str) -> list[tuple[str, str]]:
        """배포그룹 목록 — ``kind`` 는 ``GROUP_KINDS`` 가운데 하나. (그룹 열쇠, 이름) 을 낸다."""
        if kind not in GROUP_KINDS:
            raise MailboxConfigError(f"배포그룹 갈래는 {GROUP_KINDS} 가운데 하나다: {kind!r}")
        answer = self._org_json(DIRECTORY_PATH, type="group", company=company, group_type=kind, group_text=kind)
        rows = answer.get("group") if isinstance(answer, dict) else None
        if not isinstance(rows, list):
            raise MailboxError(f"배포그룹 답이 {{group: [...]}} 꼴이 아니다: {str(answer)[:200]}")
        return [(r.get("key") or "", r.get("group_name") or "") for r in rows if isinstance(r, dict)]

    def group_members(self, group_key: str) -> list[tuple[str, str, str, str]]:
        """배포그룹 하나의 구성원 — (이름, 직급, 부서, 메일). 답이 ``ok`` 가 아니면 ``MailboxError``."""
        answer = self._org_json(DISTRIBUTE_PATH, groupname=group_key)
        if not isinstance(answer, dict) or answer.get("result") != "ok":
            raise MailboxError(f"배포그룹 「{group_key}」 구성원을 못 받았다: {str(answer)[:200]}")
        return [(m.get("name") or "", m.get("grade") or "", m.get("deptname") or "", m.get("email") or "")
                for m in answer.get("memberlist") or [] if isinstance(m, dict)]
