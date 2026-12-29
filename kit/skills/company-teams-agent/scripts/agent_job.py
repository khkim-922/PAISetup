"""여럿이 함께 하는 일 — 시작할 때 저마다의 허락을 한 번 받고, 끝날 때까지 폴더 하나와 그 일에 드는 부탁을 리더의 PC 로 모은다. 다른 분의 에이전트나 방이 무엇을 알려 왔나를 듣고 장부를 옮기며, 나머지는
폴더를 맞추는 ``agent_job_files`` · 부탁을 싣는 ``agent_job_ride`` · 두 PC 를 잇는 ``agent_link_reach`` 가 한다.

부르는 꼴::

    jobs = Jobs(links, floor, me, met)       # ``links`` 는 ``agent_link_book.Book``, ``me()`` 는 켠 사람의 (계정 id, 이름), ``met(link)`` 는 그 줄로 마지막으로 닿은 때
    jobs.share(conv, share)                  # 대화가 적은 표지(``agent_job_sheet.Share``)대로 시작하거나 바꾸거나 끝낸다 — 방에 할 말
    jobs.took(link)                          # 그 일의 줄로 온 것을 다 본다
    jobs.tick()                              # 지켜보는 판마다
    jobs.open()                              # 켠 사람이 두고 말씀하실 수 있는 일들(``agent_owner_ear.Open``)
    jobs.within(name, who) · jobs.scope(link) · jobs.known()      # 그분과 함께 하는 일인가 · 이 부탁에 미리 받은 허락의 글 · 정식 대화가 알 지금의 일들
    jobs.close()

줄은 리더와 한 분 사이에 하나씩이다. 리더가 바뀌면 새 리더가 같은 ``id`` 로 모두를 다시 부르고, 그 ``id`` 로 이미 함께 하던 분은 다시 안 여쭙고 새 줄로 옮긴다.
"""

from __future__ import annotations

import datetime
import functools
import json
import math
import pathlib
import time
import uuid
from collections.abc import Callable
from typing import Any

import agent_job_book as J
import agent_job_words as W
import agent_link_book as K
import agent_link_words as LW
import agent_marks as M
import agent_owner_ear as H
import agent_settings as S
import teams_rooms as R
from agent_charge_sheet import MOST_DAYS, Lacking, passed
from agent_job_book import Job
from agent_job_files import Files
from agent_job_ride import ID, Rides
from agent_job_sheet import Share, Sheet, named, read, same_name
from agent_lines import Lines
from agent_link_ask import SILENT_S, Unknown, has_bot, whom
from agent_link_book import KEPT_S, Link
from agent_link_files import fit, free, shared
from agent_owner_ear import Open, Order
from agent_voice import last_at
from agent_work_floor import Floor

ROUND_S = 3                   # 폴더를 다시 보는 틈
AGAIN_S = 10 * 60             # 여쭙는 글이 방에 못 섰을 때 다시 여쭙는 틈
NO_ANSWER = "no-answer"       # 거절이 아니라 답이 없어 부름을 맺는다
NAME_MOST = 60                # 폴더 이름의 끝(글자)
WRONG = (ValueError, KeyError, TypeError, IndexError, AttributeError)      # 다른 PC 가 보낸 것이 우리 꼴이 아니다


class Jobs:
    def __init__(self, links: K.Book, floor: Floor, me: Callable[[], tuple[str, str]], met: Callable[[Link], float]) -> None:
        self._links, self._floor, self._me, self._met = links, floor, me, met
        self._book, self._lines = J.Book(), Lines(S.note)
        self._files, self._rides = Files(self._book), Rides(links, self._line_to)
        self._posing: dict[str, float] = {}        # 여쭙는 글이 방으로 가는 중인 일 → 이때까지는 다시 안 여쭙는다. 이대로 다시 뜨면 다시 여쭙는다
        self._next: dict[str, float] = {}
        self._handed: dict[str, bool] = {}         # 맨 끝 판에 놓을 것도 보낼 것도 안 남았나

    # ── 대화가 적은 것 ─────────────────────────────────────────────────────

    def share(self, conv: str, share: Share) -> str:
        return W.joined(self._shared(conv, share))

    def _shared(self, conv: str, share: Share) -> str:
        job = self._named(share.name)
        if share.ends:
            return self._quit(job) if job else W.NO_JOB.format(name=share.name)
        if job and (job.live or not job.leads):
            return self._changed(job, conv, share)
        try:
            sheet, (who, lead) = read(share.words), named(share.words)
        except Lacking as e:
            return W.LACKING.format(name=share.name, why=e)
        people, told = self._found(conv, [*who, lead])
        if not people:
            return W.NO_NAMES.format(name=share.name, why="".join(f" {x}" for x in told))
        if job:                                        # 여쭙던 것을 고쳐 다시 여쭙는다
            self._book.drop(job)
        me = list(self._me())
        self._book.add(Job(uuid.uuid4().hex, share.name, conv, True, sheet._asdict(), me, me, wants=people, heir=_account(people, lead)))
        S.note("job drafted")
        return "\n".join(told)

    def _changed(self, job: Job, conv: str, share: Share) -> str:
        """이미 함께 하는 일 — 사람을 더 모시거나 리더를 바꾼다. 허락받은 한 장은 안 바꾼다."""
        if not job.leads:
            return W.ONLY_LEADER.format(name=job.name, lead=job.lead[1])
        who, lead = named(share.words)
        people, told = self._found(conv, [*who, lead])
        there = {x[0] for x in [*job.people, *job.wants]}
        if new := [x for x in people if x[0] not in there]:
            told.append(W.WILL_CALL.format(who=W.names(new), name=job.name))
        if heir := _account(people, lead):
            told.append(W.WILL_LEAD.format(who=lead, name=job.name))
        self._book.wanted(job, new)
        self._book.write(job, heir=heir or job.heir)
        return "\n".join(told) or W.AS_AGREED.format(name=job.name)

    def _found(self, conv: str, names: list[str]) -> tuple[list[list], list[str]]:
        """(모실 분들, 못 모시는 까닭들)."""
        people, told = [], []
        for who in dict.fromkeys(filter(None, names)):
            try:
                _, account = whom(conv, who)
                if not has_bot(conv, who):
                    raise Unknown(LW.NO_BOT)
                people.append([account, who, False])
            except Unknown as e:
                told.append(W.CANNOT_CALL.format(who=who, why=e))
        return people, told

    def _named(self, name: str) -> Job | None:
        return next((x for x in sorted(self._book.all(), key=lambda x: not x.live) if not x.done and same_name(x.name, name)), None)

    # ── 켠 사람이 하시는 말 ────────────────────────────────────────────────────

    def open(self) -> list[Open]:
        return [Open(x.id, W.NAME.format(name=x.name, people=W.names([*x.people, *x.wants])), W.STATE_ASKED[x.question] if x.question else W.STATE_ON, functools.partial(self._heard, x), "" if x.live else x.conv,
                     x.asked, x.conv, tuple(x.told), does=frozenset((H.STOP, H.HOW, H.ASK, *((H.ALLOW, H.DENY) if x.question else ()), *((H.DO,) if x.question == J.JOIN and not x.leads else ()))), since=H.since(x.at, x.told), by_talk=x.leads or x.question == J.END)
                for x in self._book.all() if not x.done]

    def _heard(self, job: Job, said: Order) -> None:
        if job.done:
            return
        if said.what in (H.HOW, H.ASK):                # 이 글에 답장하셔도 이 일의 말로 듣는다
            text = W.progress(job, self._files.held(job)) if said.what == H.HOW else W.explain(job)
            return self._floor.voice.say(said.m.conv, W.joined(text), of_work=False, went=lambda ids, wrong: self._book.write(job, told=[*job.told, *ids]))
        if said.what == H.ALLOW:
            if job.asked and (said.m.quoted == job.asked or said.m.id > job.asked):
                self._yes(job)
        elif said.what == H.DO:                        # 고칠 것이 붙은 허락이다 — 들은 대로 할지 한 번 더 여쭌다
            self._book.write(job, extra=[*job.extra, said.words], asked=0)
        elif not job.live or said.what == H.STOP and (job.question == J.END or said.named and job.question != J.LEAD or "".join(job.name.split()) in "".join(said.words.split())):
            self._say(job, self._quit(job))
        elif job.question:
            self._declined(job)
        elif said.m.quoted not in job.told:            # 이 일을 짚지 않은 「그만」은 다른 것을 두고 하신 말일 수 있다
            self._book.write(job, question=J.END, asked=0)
        else:
            self._say(job, self._quit(job))

    def _declined(self, job: Job) -> None:
        if job.question == J.LEAD:
            return self._not_leading(job, W.NOT_LEADING)
        self._book.write(job, question="", asked=0)
        self._say(job, W.KEEPS_ON.format(name=job.name))

    def _not_leading(self, job: Job, told: str, names: str = "") -> None:
        self._book.write(job, question="", asked=0)
        self._links.put(self._links.get(job.line), K.NO_LEAD, json.dumps({"names": names}, ensure_ascii=False))
        self._say(job, told.format(name=job.name, names=names, lead=job.lead[1]))

    def _ask(self, job: Job) -> None:
        """한 방에 물음은 하나씩이다."""
        if not job.question or self._floor.busy(job.conv) or any(x.conv == job.conv and (x.asked or time.time() < self._posing.get(x.id, 0)) for x in self._book.all()) \
                or any(x.state == K.SUBMITTED and x.conv == job.conv and not x.asks for x in self._links.favors()):
            return
        self._posing[job.id] = math.inf
        question, in_room = job.question, job.conv in self._floor.rooms

        def went(ids: list[int], wrong: list[str]) -> None:
            at = last_at(ids, wrong)
            self._book.write(job, told=[*job.told, *ids], asked=at if job.question == question else 0)
            self._posing[job.id] = 0 if at else time.time() + AGAIN_S
        self._floor.voice.say(job.conv, W.joined(W.ask(job, "" if job.conv == R.SELF_CHAT else f"{M.CALL}{S.alias_of(job.conv)}")), of_work=in_room, went=went)

    def _yes(self, job: Job) -> None:
        S.note(f"job yes {job.question} {job.id[:8]}")
        if job.question == J.END:
            self._say(job, self._quit(job))
        elif job.question == J.LEAD:
            self._take_lead(job)
        else:
            try:
                self._make_folder(job)
            except OSError as e:
                S.note(f"job folder {type(e).__name__}")
                return self._say(job, W.NO_FOLDER.format(name=job.name))
            self._book.write(job, state=J.ON, question="", asked=0)
            self._say(job, W.STARTED.format(name=job.name, who=W.names(job.wants)) if job.leads else W.JOINED.format(name=job.name, folder=W.folder(job)))

    def _make_folder(self, job: Job) -> None:
        """이미 있는 폴더는 안 연다 — 전에 다른 분들과 쓰던 것이 새 분들께 건너간다. 빠졌다 돌아온 일이면 쓰던 폴더다."""
        if not job.folder:
            name = fit(fit(job.name)[:NAME_MOST])
            folder = free(shared(), name)
            self._book.write(job, folder=str(folder), name=job.name if folder.name == name else folder.name)
        pathlib.Path(job.folder).mkdir(parents=True, exist_ok=True)

    # ── 판마다 ────────────────────────────────────────────────────────────

    def tick(self) -> None:
        for job in self._book.all():
            if not job.over:
                try:
                    self._turn(job)
                except OSError as e:                   # 실어 보낼 파일을 아직 못 뜬다 — 다음 판에 다시 한다
                    S.note(f"job tick {type(e).__name__}")
            elif time.time() - job.ended > MOST_DAYS * 24 * 60 * 60:      # 그 사이 다시 부르시면 쓰던 폴더로 잇는다
                self._book.drop(job)

    def _turn(self, job: Job) -> None:
        if job.done:
            return self._wind_up(job)
        if job.live and passed(job.sheet["until"]):
            self._say(job, W.PASSED.format(name=job.name))
            return self._close(job, K.COMPLETED if job.leads else "")
        if not job.live and (passed(job.sheet["until"]) or time.time() - job.at > KEPT_S):
            return self._end(job, NO_ANSWER)
        if not S.room_of(S.config(), job.conv):        # 그 방에서 에이전트를 끄셨다
            self._quit(job)
            return
        if job.live and job.asked and time.time() - job.asked / 1000 > KEPT_S:      # 답이 없으셨다 — 이 방의 다음 물음을 막지 않는다
            self._declined(job)
        self._ask(job)
        if not job.live:
            return
        if job.leads:
            self._gather(job)
        elif not self._stand(job):
            return
        self._rides.load(job)
        self._sync(job)

    def _sync(self, job: Job) -> None:
        if time.time() >= self._next.get(job.id, 0) and not self._lines.busy(job.id):
            self._next[job.id] = time.time() + ROUND_S
            self._lines.put(job.id, functools.partial(self._round, job))

    def _stand(self, job: Job) -> bool:
        """리더와 줄이 서 있나 — 막 함께 하기로 했거나 새 리더의 줄로 옮겼으면 그렇다고 알리고, 이 PC 의 폴더에 무엇이 있는지 댄다."""
        line = self._links.get(job.line)
        if not line or line.over:
            return False
        if line.state != K.WORKING:
            self._links.put(line, K.WORKING, json.dumps({"have": self._files.has(job), "again": job.again, "people": job.wants}, ensure_ascii=False))
        elif job.wants:
            self._book.write(job, wants=[])
        return True

    def _round(self, job: Job) -> None:
        lines = {x.id: {J.key(json.loads(i["text"])["rel"]) for i in self._links.unsent(x.id) if i["what"] == K.FILE} for x in self._hubs(job) if x.state == K.WORKING and (job.live or job.parting)}

        def send(line: str, rel: str, sha: str, bases: list[str], path: pathlib.Path) -> None:
            self._links.put(self._links.get(line), K.FILE, json.dumps({"rel": rel, "sha": sha, "bases": bases}, ensure_ascii=False), [path])
        try:
            self._handed[job.id] = self._files.round(job, lines, send) and job.done
            if both := self._files.both(job):
                self._say(job, W.both(both))
        except Exception as e:  # noqa: BLE001 — 까닭의 글에는 파일 이름이 든다: 갈래만 적고 다음 판에 다시 한다
            S.note(f"job round {type(e).__name__}")

    # ── 리더의 일 ─────────────────────────────────────────────────────────

    def _gather(self, job: Job) -> None:
        if wants := list(job.wants):
            for account, who, joined in wants:
                self._call(job, account, who, joined)
            self._book.called(job, wants)              # 부르는 사이 더하신 분은 다음 판에 모신다
        for link in self._hubs(job):
            if not link.sent:
                self._links.put(link, K.INVITE, json.dumps({"id": job.id, "name": job.name, "sheet": job.sheet, "you": link.who, "people": self._roster(job)}, ensure_ascii=False))
            elif link.state == K.WORKING:
                if link.to == job.heir:
                    self._links.put(link, K.LEAD, "{}")
                    self._book.write(job, heir="")
            elif time.time() - link.since > KEPT_S and link.again:      # 이미 함께 하시던 분이다 — 오래 꺼져 있던 PC 가 볼 수 있게 주소를 다시 알린다
                self._links.write(link, posted=None, moved=time.time())
            elif time.time() - link.since > KEPT_S:
                self._links.put(link, K.CANCELED)
                self._say(job, W.NO_WORD.format(who=link.who, name=job.name))
            elif link.posted and not link.silent and link.state == K.NEW and not self._met(link) and time.time() - link.posted_at > SILENT_S:
                self._links.write(link, silent=True)
                self._say(job, LW.SILENT.format(who=link.who))
        self._tell_people(job)

    def _call(self, job: Job, account: str, who: str, joined: bool) -> None:
        if any(x.to == account for x in self._hubs(job)):
            return
        try:
            via, _ = whom(job.conv, who)
        except Unknown as e:
            return self._say(job, W.CANNOT_CALL.format(who=who, why=e))
        self._links.add(Link(uuid.uuid4().hex, True, job.conv, via, who, account, W.joined((W.LINE_LEAD if joined else W.LINE).format(who=who, name=job.name)), job=job.id, again=joined))

    def _roster(self, job: Job) -> list[list]:
        return [[*job.me, True], *([x.to, x.who, x.state == K.WORKING] for x in self._hubs(job))]

    def _tell_people(self, job: Job) -> None:
        """누가 함께 하나가 바뀌었으면 모두에게 알린다 — 빠진 분과 하던 부탁은 맺는다."""
        now = self._roster(job)
        if now[1:] == job.people:
            return
        self._book.write(job, people=now[1:])
        for link in self._hubs(job):
            if link.state == K.WORKING:
                self._links.put(link, K.PEOPLE, json.dumps(now, ensure_ascii=False))
        self._cut_gone(job)

    def _cut_gone(self, job: Job) -> None:
        there = {x[0] for x in [*job.people, *job.wants]}
        self._rides.cut(job, lambda account: account not in there)

    def _take_lead(self, job: Job) -> None:
        if strangers := [who for _, who, _ in job.people if not _reached(job.conv, who)]:      # 맡은 뒤에는 그분을 이을 이가 없다
            return self._not_leading(job, W.NO_ROOM, " · ".join(strangers))
        self._close_lines(job)
        self._book.relined(job, leads=True, line="", lead=job.me, wants=job.people, people=[], again=False, question="", asked=0)
        self._rides.again(job)
        self._say(job, W.LEADS_NOW.format(name=job.name))

    # ── 줄로 온 것 ─────────────────────────────────────────────────────────

    def took(self, link: Link) -> None:
        while item := self._links.next(link):
            paths = [self._links.path(link.id, item["n"], i, out=False) for i in range(len(item["files"]))]
            try:
                kept = self._came(link, item["what"], item["text"], paths)
            except WRONG as e:
                S.note(f"job unread {type(e).__name__}")
                kept = False
            if kept is None:
                return
            self._links.done(link)
            for path in () if kept else paths:
                path.unlink(missing_ok=True)

    def _came(self, link: Link, what: str, text: str, paths: list[pathlib.Path]) -> bool | None:
        """온 것 하나 — 함께 온 파일을 그 자리에 두고 쓸 것이면 참, 아직 못 보면 None."""
        if what == K.INVITE:
            self._invited(link, json.loads(text))
            return False
        job = self._book.get(link.job)
        if not job or job.over or link.over or not (link.asks if job.leads else link.id == job.line):
            return False
        if what in K.STATES:
            if not job.leads:
                self._closed(job, link, what)
            elif job.live:
                self._answered(job, link, what, text)
            return False
        data = json.loads(text)
        if job.leads and link.state != K.WORKING or not job.live and (job.leads or job.parting or what != K.FILE):      # 기한이 지났으면 리더가 그 전에 보낸 파일만 받는다
            return False
        if what == K.FILE and self._files.fits(data["rel"]):
            self._book.owes(job, link.id, link.who, data["rel"], str(data["sha"]), list(map(str, data["bases"])), paths[0])
            return True
        if what == K.CARRY:
            return False if self._rides.came(job, link, data, paths) else None
        if what == K.NO_LEAD:
            self._say(job, (W.CANNOT_LEAD if data["names"] else W.NO_LEAD).format(who=link.who, name=job.name, names=data["names"]))
        elif what == K.LEAD:
            self._book.write(job, question=J.LEAD, asked=0)
        elif what == K.SAME:
            self._book.knows(job, link.id, data)
        elif what == K.PEOPLE:
            self._book.write(job, people=[[str(account), str(who), bool(joined)] for account, who, joined in data if account != job.me[0]])
            self._cut_gone(job)
        return False

    def _answered(self, job: Job, link: Link, what: str, text: str) -> None:
        """(리더) 모신 분의 에이전트가 알려 온 것."""
        self._links.write(link, state=what, moved=time.time())
        if what == K.SUBMITTED and link.silent:
            self._say(job, LW.MET.format(who=link.who))
        elif what == K.WORKING:
            data, mine = json.loads(text), self._files.has(job)
            same = {k: sha for k, sha in data["have"].items() if mine.get(k) == sha}
            self._links.put(link, K.SAME, json.dumps(same, ensure_ascii=False))
            self._book.knows(job, link.id, same)
            there = {*(x[0] for x in [*self._roster(job), *job.wants]), *(x.to for x in self._links.all() if x.hub and x.job == job.id and x.state in (K.CANCELED, K.REJECTED))}      # 빠지신 분은 다시 안 부른다
            self._book.wanted(job, [[str(account), str(who), bool(joined)] for account, who, joined in data["people"] if account not in there])
            self._tell_people(job)                     # 뒤이어 온 부탁을 넘기기 전에 — 받는 쪽이 이분을 알아야 다시 안 여쭙는다
            if not data["again"]:
                self._say(job, W.CAME_IN.format(who=link.who, name=job.name))
        elif what in K.OVER:
            self._say(job, (W.WENT_OUT if what == K.CANCELED else W.NO_WORD if text == NO_ANSWER else W.SAID_NO).format(who=link.who, name=job.name))

    def _closed(self, job: Job, link: Link, what: str) -> None:
        """(리더가 아닌 쪽) 리더가 이 일을 끝냈거나 부름을 거뒀다."""
        if what not in K.OVER:
            return
        self._links.write(link, state=what)
        if job.live or job.asked:
            self._say(job, W.ENDED_BY.format(lead=job.lead[1], name=job.name))
        if job.live:
            self._close(job)
        elif not job.done:
            self._end(job)

    def _invited(self, link: Link, data: dict[str, Any]) -> None:
        id = data["id"]
        if link.job or not ID.fullmatch(id):
            return
        job = self._book.get(id)
        if job and not job.done:
            return self._move(job, link)
        if job:
            self._close_lines(job)
        until = min(datetime.date.fromisoformat(data["sheet"]["until"]), datetime.date.today() + datetime.timedelta(days=MOST_DAYS))
        sheet = Sheet(str(data["sheet"]["what"]), str(data["sheet"]["gives"]), until.isoformat())
        me = [self._me()[0], str(data["you"])]
        people = [[str(account), str(who), bool(joined)] for account, who, joined in data["people"] if account != me[0]]
        self._links.write(link, job=id)
        self._book.add(Job(id, str(data["name"]), link.conv, False, sheet._asdict(), [link.to, link.who], me, line=link.id, people=people, **({"folder": job.folder, "past": job.past} if job else {})))
        self._links.put(link, K.SUBMITTED)
        S.note(f"job invited {id[:8]}")

    def _move(self, job: Job, link: Link) -> None:
        """리더가 바뀌었다 — 허락하신 한 장과 폴더는 그대로 두고 새 줄로 옮긴다. 내가 리더였으면 내가 모시던 분들을 새 리더에게 댄다."""
        self._close_lines(job)
        self._links.write(link, job=job.id)
        self._book.relined(job, leads=False, line=link.id, lead=[link.to, link.who], wants=[*job.people, *job.wants] if job.leads else [], heir="", again=job.live,
                           **({} if job.question == J.JOIN else {"question": "", "asked": 0}))
        self._rides.again(job)
        if not job.live:
            self._links.put(link, K.SUBMITTED)

    # ── 끝 ───────────────────────────────────────────────────────────────

    def _quit(self, job: Job) -> str:
        """켠 사람이 끝내거나 빠지신다 — 방에 할 말."""
        text = (W.ENDED if job.leads else W.LEFT) if job.live else W.NOT_STARTED if job.leads else W.NOT_JOINED
        if job.live:
            self._close(job, K.COMPLETED if job.leads else K.CANCELED)
        else:
            self._end(job)
        return text.format(name=job.name, lead=job.lead[1])

    def _close(self, job: Job, parting: str = "") -> None:
        """허락은 지금 거둔다. 끝내기 전에 폴더에 두신 것까지 건넌 뒤에 줄을 맺는다 — 마지막 결과물을 두자마자 끝내시기도 한다."""
        self._handed.pop(job.id, None)
        self._book.write(job, state=J.CLOSING, closed=time.time(), parting=parting, question="", asked=0, wants=[])
        self._rides.cut(job, lambda account: True)

    def _wind_up(self, job: Job) -> None:
        comes = not (job.leads or job.parting) and any(self._hubs(job))      # 기한이 지났다 — 리더가 그 전에 보낸 것이 아직 올 수 있다
        if self._handed.get(job.id) and not job.owed and not comes or time.time() - job.closed > KEPT_S:
            self._end(job)
        else:
            self._sync(job)

    def _end(self, job: Job, why: str = "") -> None:
        for link in self._hubs(job):
            self._links.put(link, K.COMPLETED if job.leads else K.CANCELED if job.done else K.REJECTED, why)
        self._book.relined(job, state=J.OVER, question="", asked=0, wants=[], have={})
        S.note(f"job over {job.id[:8]}")

    # ── 함께 쓰는 것 ─────────────────────────────────────────────────────────

    def _hubs(self, job: Job) -> list[Link]:
        return [x for x in self._links.all() if x.hub and x.job == job.id and not x.over]

    def _close_lines(self, job: Job) -> None:
        for link in self._hubs(job):
            self._links.write(link, state=K.COMPLETED, out=[])

    def _line_to(self, job: Job, account: str) -> Link | None:
        return next((x for x in self._hubs(job) if x.to == account or not job.leads), None)

    def within(self, name: str, who: str) -> tuple[str, str] | None:
        job = self._named(name)
        account = job and job.live and next((account for account, called, joined in job.people if called == who and joined), "")
        return (job.id, account) if account else None

    def scope(self, link: Link) -> str:
        job = self._book.get(link.job) if link.rides else None
        return W.scope(job, link.who) if job and job.live and any(account == link.to and joined for account, _, joined in job.people) else ""

    def known(self) -> str:
        return W.known([x for x in self._book.all() if x.live])

    def _say(self, job: Job, text: str) -> None:
        self._floor.voice.say(job.conv, W.joined(text), of_work=False)

    def close(self) -> None:
        self._lines.close()


def _reached(conv: str, who: str) -> bool:
    try:
        return bool(whom(conv, who))
    except Unknown:
        return False


def _account(people: list[list], who: str) -> str:
    return next((account for account, called, _ in people if called == who), "")
