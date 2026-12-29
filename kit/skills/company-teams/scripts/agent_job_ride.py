"""함께 하는 일에 드는 부탁을 그 일의 줄에 실어 나른다 — 리더가 아닌 두 분 사이의 것은 리더의 PC 가 속을 안 보고 넘긴다. 부탁이 무엇인지, 누가 하는지는 모른다.

부르는 꼴::

    rides = Rides(links, line_to)            # ``links`` 는 ``agent_link_book.Book``, ``line_to(job, account)`` 는 그분께 가는 줄 — 지금 없으면 None
    rides.load(job)                          # 아직 안 실은 것을 싣는다
    rides.came(job, link, data, paths)       # 그 줄로 실려 온 것 하나 — 내게 온 것이면 그 부탁의 우편함에 넣고, 남의 것이면 넘긴다. 곧 모실 분의 것이라 아직 못 넘기면 거짓
    rides.again(job)                         # 줄이 바뀌었다 — 상대가 받았다고 안 한 것을 새 줄에 다시 싣는다
    rides.cut(job, gone)                     # 더는 안 오갈 부탁을 두 쪽에서 맺는다 — ``gone(account)`` 는 그분과 끊겼나

부탁마다 몇째까지 받았는지를 끝과 끝이 서로 알린다 — 사이의 PC 가 바뀌거나 꺼져도 안 빠지고, 두 번 온 것은 버린다.
"""

from __future__ import annotations

import json
import pathlib
import re
import shutil
from collections.abc import Callable
from typing import Any

import agent_job_words as W
import agent_link_book as K
from agent_job_book import Job
from agent_link_book import Book, Link

ID = re.compile(r"[0-9a-f]{32}")


class Rides:
    def __init__(self, links: Book, line_to: Callable[[Job, str], Link | None]) -> None:
        self._links, self._line_to = links, line_to

    def _of(self, job: Job) -> list[Link]:
        return [x for x in self._links.favors() if x.rides and x.job == job.id]

    def load(self, job: Job) -> None:
        for link in self._of(job):
            got, items = link.got, [x for x in self._links.unsent(link.id) if x["n"] > link.rode]
            line = self._line_to(job, link.to) if items or got != link.acked else None
            if line:
                self._links.put(line, K.CARRY, json.dumps({"id": link.id, "to": link.to, "by": job.me[0], "got": got, "items": items}, ensure_ascii=False),
                                [self._links.path(link.id, x["n"], i, out=True) for x in items for i in range(len(x["files"]))])
                self._links.write(link, rode=items[-1]["n"] if items else link.rode, acked=got)

    def came(self, job: Job, link: Link, data: dict[str, Any], paths: list[pathlib.Path]) -> bool:
        by = link.to if job.leads else str(data["by"])      # 누가 보냈나는 리더가 온 줄을 보고 적은 것이 참이다
        if data["to"] == job.me[0]:
            self._lands(job, by, data, paths)
        elif job.leads and (line := self._line_to(job, str(data["to"]))):
            self._links.put(line, K.CARRY, json.dumps({**data, "by": by}, ensure_ascii=False), paths)
        elif job.leads:
            return all(account != data["to"] for account, *_ in job.wants)
        return True

    def _lands(self, job: Job, by: str, data: dict[str, Any], paths: list[pathlib.Path]) -> None:
        id, items = str(data["id"]), data["items"]
        link = self._links.get(id)
        if not link and ID.fullmatch(id) and items and (items[0]["n"], items[0]["what"]) == (1, K.MESSAGE):
            who = next((who for account, who, _ in job.people if account == by), "이름 모를 분")
            link = self._links.add(Link(id, False, job.conv, "", who, by, job=job.id, rides=True))
        if not link or not link.rides or (link.job, link.to) != (job.id, by):
            return
        self._links.passed(id, int(data["got"]))
        left = iter(paths)
        for x in items:
            for i, path in zip(range(len(x["files"])), left):
                if x["n"] > link.got:
                    shutil.copyfile(path, self._links.path(id, int(x["n"]), i, out=False))
        self._links.takes(id, items)

    def again(self, job: Job) -> None:
        for link in self._of(job):
            self._links.write(link, rode=0, acked=-1)      # 받았다고 알린 것도 앞의 줄에서 사라졌을 수 있다

    def cut(self, job: Job, gone: Callable[[str], bool]) -> None:
        for link in self._of(job):
            if not link.over and gone(link.to):
                self._links.tells(link, *((K.REJECTED, W.FAVOR_GONE.format(name=job.name)) if link.asks else (K.CANCELED, W.FAVOR_OVER.format(name=job.name, who=link.who))))
