# 메일 손

**회사 PC 의 스크립트 · 스킬이 사내 메일을 보내고 받는 파일들이다.**

조각마다 무엇을 하나는 각 파일의 머리말과 `../references/DESIGN.md` 「조각의 지도」(코드에서 뽑은 표)가 든다.

대화에서 쓰는 절차는 스킬 `company-mail` 이 든다. 이 폴더는 그 스킬의 명령과, 깔린 자리에서 이 손을 불러 쓰는 앱이 함께
쓰는 손이다 — 복사해 쓰는 밑판이 아니라 불러 쓰는 손이라, 공개 이름과 꼴(부르는 꼴 · 내는 것)을 바꾸면 부르는 쪽이 깨진다.
부르는 꼴 · 내는 것 · 환경변수는 `inbox.py` · `mailer.py` · `draft_send.js` · `mail.py` 머리말이, 회사에서 잰 꼴과 그 출처는
`../references/SOURCES.md` 「회사에서 잰 꼴」이, 주석이 한두 줄로 못 다는 설계의 까닭은 `../references/DESIGN.md` 가 든다 — 여기 옮겨 적지 않는다.

## 앱에서 쓰기

1. 이 폴더가 깔린 자리를 `sys.path` 에 넣고 `import inbox` 로 싣는다 — 앱 제 폴더가 아니라 이 폴더다. 곁에 복사하면 `inbox` 가 형제
   스킬 ep-login 을 제 자리에서 찾지 못해 안 실린다. 깔린 자리는 도구 칸마다 스킬 홈 아래다(Claude 칸이면 `~/.claude/skills/company-mail/scripts`):

   ```python
   import pathlib, sys
   sys.path.insert(0, str(pathlib.Path.home() / ".claude" / "skills" / "company-mail" / "scripts"))   # 이 폴더의 깔린 자리
   import inbox
   ```

   사람 없이 도는 코드가 사람에게 알릴 때(기준을 넘었다 · 세션이 끊겨 멈췄다)는 같은 자리에서 `import mailer` 로 싣고 `mailer.send` 로
   본인 주소에 보낸다 — 중계는 로그인이 없어 세션이 끊긴 때에도 나간다. 본인 주소는 세션이 선 때 스킬 company-directory 의 `find --me`
   로 받아 둔다. 사람이 대화에 있으면 이 손이 아니라 웹메일 길(스킬 `company-mail` 의 임시저장 → 확인 → 보내기)로 보낸다.
   이 스킬이 안 깔린 자리(회사 방식으로 배포한 서버)의 앱은 `~/.claude/posco/ENV-posco.md` 「네트워크 접근」 의 잰 값으로 짓는다
2. 세션 쿠키 파일은 스킬 ep-login 의 받는 손이 남기고 그 자리를 끝 줄로 알린다 — 그 경로를 `inbox.Mailbox(url, <자리>)` 로 넘긴다.
   메일함 주소는 `inbox.discover_mailbox("http://<메일 서버>", <세션 파일>)` 가 그 세션에 로그인한 사람의 것을 낸다. 세션이 끊기면
   `SessionExpired` 가 나니 받는 손을 다시 부른다
3. 메일함을 바꾸거나 받는 분께 닿는 손(`inbox.Mailbox` 에서 머리말이 「⚠」 로 시작하는 메서드)은 사람이 그 대상을 고른 자리(확인 단추 같은
   것)에서만 부른다

## 돌려 보기

```bash
python -X utf8 -I _check/skills/company-mail/check_mailer.py            # 이 스킬의 mailer.py 를 잰다 — 127.0.0.1 밖으로 안 나간다
python -X utf8 -I _check/skills/company-mail/check_inbox.py             # 이 스킬의 inbox.py 를 잰다 — 127.0.0.1 밖으로 안 나간다
python -X utf8 -I _check/skills/company-mail/check_mailer.py <폴더>     # 다른 폴더의 사본을 잰다(check_inbox.py 도 같다)
python -X utf8 -I _check/skills/company-mail/check_mail.py              # 스킬의 명령 mail.py 를 잰다 — 세션 손은 대역 · node 가 든다
```

검사는 설정 저장소에 있다 — 깔린 스킬 폴더에는 없다. 설정 저장소 루트에서 돌린다. 끝 줄이 「통과 N/N」이면 선 것이다. 가짜 중계 · 가짜 메일함이라 못 재는 길이 있다 — 보내기는 STARTTLS 가 실제로
서는 길, 받기는 사내 SSO 를 넘는 길(스킬 ep-login)과 회사에서 안 잰 꼴(`check_inbox.py` 머리말 「여기서 못 재는
것」). 첫 실발송 · 첫 실수신은 회사 PC 에서 제 주소로 한 통 보내 그 메일로 잰다.
