"""배관을 무는 자 — 검사가 앱의 배관 모듈을 **선언에서** 문다.

이 파일은 혼자 안 돈다(`--self-check` 빼고). 검사가 불러 쓰는 재료다.

왜 이 파일이 있나 — 게이트웨이 검사는 사본으로 형제 저장소에 산다. 사본은 진본과
글자가 같아야 `borrowed_check.py` 가 초록인데, 검사가 `from app import gateway` 를 박고
있으면 배관을 다른 이름으로 두는 저장소는 받는 순간 그 줄을 손으로 고쳐야 하고, 고치는
순간 어긋남으로 뜬다. 그래서 **갈리는 것을 검사 밖으로 뺀다** — 좌표는 `gateway.conf` 가
들고 검사는 이 자를 통해 문다 — 앱은 저장소마다 갈려도 되고, 사본인 검사는 갈리면 안 된다.

검사가 코드로 무는 배관 이름 가운데 형제 사이에서 이름이 갈리는 것은 다섯뿐이고, 나머지는 세
저장소가 같은 이름으로 든다. 그래서 이 자의 몸통은 매핑표가 아니라 모듈 이름 둘이고,
`[where]`·`[values]` 는 예외를 적는 자리로 남는다. 예외가 열을 넘어가기 시작하면 그때는 이
길이 아니라 배관을 맞추는 길이다.

    ENV_PREFIX · LOGS_DIR · env_token · SYSTEM_MARKS_BUDGET · why_unreachable    ← 형제 사이에서 갈린 다섯

수와 무는 자를 손으로 안 든다. 무는 이름을 다시 세려면 `app` 을 아직 직접 무는 형제에
`_plumb_names.py` 를 건다 — 선언으로 바꾼 트리는 0 이 정상이다. 누가 무는지는 한 줄로 나온다:

    grep -l "^from _plumb import" _check/*.py

⚠ **앵커(`^`)를 뺀 꼴로 세지 않는다** — 이 머리말이 그 낱말을 들어 이 파일이 저를 세고, 수가
  하나 많아진다. 무는 자는 들여쓰기 없이 임포트하므로 앵커가 산문과 코드를 가른다.

어떻게 주나:

    [plumb]     module = app.gateway        # 배관이 사는 모듈 — 대부분이 여기서 나온다
                providers = app.providers   # 갈래별 말하기 — 여기 사는 이름도 선언 없이 닿는다
    [where]     LOGS_DIR = app.config:LOGS_DIR   # `module` 이 안 드는 자리만 · `모듈:이름`
    [values]    ENV_PREFIX = ATELIER             # 속성이 아예 없는 자리 · 좌표가 아니라 값
    [no_handle] PROVIDER = 기본 갈래를 상수로 둔다   # 손잡이가 아예 없는 자리 · 값이 까닭이다

선언이 없으면 씨앗 기본값(`app.gateway` · `app.providers`)으로 돈다 — 씨앗 저장소 자신과
배관 이름이 같은 형제는 선언을 안 채워도 그대로 돈다.

선언이 깨졌으면 「못 쟀다」(2)로 나간다 — 절 이름이 두 번 섰거나 꼴이 어긋난 자리다. 이 자는
검사가 무는 순간 돌므로, 안 막으면 모든 게이트웨이 검사가 역추적 한 장과 1 로 나간다. 1 은
「쟀고 어긋났다」라 훅·CI 가 배관이 깨진 것으로 읽는데, 정작 배관은 한 자도 안 재졌다. 깨진
절 이름을 대고 나간다 — 역추적을 지운 자리에 남는 것이 그 한 줄뿐이다.

    from _plumb import gateway, providers      # 안 갈리는 이름은 모듈에서 그대로
    from _plumb import get, put, slot          # 갈릴 수 있는 다섯은 이 손으로
    from _plumb import NO_HANDLE               # 그 앱이 안 여는 환경변수 손잡이

  · `slot(이름)` — `(모듈, 속성이름)`. 값을 읽고 쓰는 자리가 아니라 좌표가 필요할 때
  · `get(이름)` · `put(이름, 값)` — 검사가 배관 값을 읽거나 갈아 끼울 때
  · `Missing` — 그 자리가 이 저장소에 없다는 뜻이다. `slot`·`put` 은 `[values]` 가 든 이름
    (속성이 없다)에서, `get` 은 찾은 자리에 속성이 없을 때 던진다 — `[values]` 가 든 이름이면
    `get` 은 그 값을 돌려준다. 부르는 검사가 그것을 「못 쟀다」(2)로 옮긴다. **빨강이
    아니다**: 안 잰 것이지 어긋난 것이 아니다
  · `NO_HANDLE` — `{손잡이 이름: 까닭}`. 접두어를 뗀 이름이 칸 이름이고 값이 까닭이다
    (`PROVIDER` → `{접두어}_PROVIDER`). 비었으면 「손잡이가 있다」가 기본이다

이 자는 검사들이 함께 쓰는 손도 든다 — 새 부품 파일은 받은 저장소가 못 받아 있는 부품에 얹었다:

  · `first_lane(계약)` · `read_key(행, 키)` · `key_hint(행)` · `live_creds(갈래, 키)` — 살아 있는 부름의 갈래와 키.
    못 쓰면 「못 쟀다」(2)로 나간다
  · `why(갈래)` — 안 닿는 까닭 글. 배관의 `why_unreachable` 을 선언으로 찾고, 못 찾거나 넘어져도 안 던지고 그 사정을
    글로 낸다 — 부르는 프로브는 이미 「못 쟀다」(2)로 가는 길이라, 까닭을 짓다 죽으면 2 가 역추적과 1 로 샌다
  · `run_child(코드, 환경)` — 배관 모듈 둘을 이름으로 올린 새 프로세스에서 코드를 돌린다(검사마다 부모 환경에서 걷는
    손잡이가 달라 환경은 부르는 쪽이 짓는다)
  · `blank_reasons(이름들)` · `cut_off(...)` — `[no_handle]` 의 빈 까닭을 가리고, 근거를 대고 뺀 자리를 판정 곁에 찍는다

`[where]` 밖 이름은 배관 → 말하기 차례로 찾는다 — `module` 을 먼저 보고, 그 모듈에 그 이름이
없으면 `providers` 를 본다. 그래서 말하기 모듈에 사는 이름(봉투 예산 따위)은 어느 저장소에서나
선언 없이 닿는다 — 배관만 보면 저장소마다 같은 `[where]` 줄을 손으로 적는 손사본이 선다.

⚠ **차례가 서면 겹침이 곧 위험이다** — 두 모듈이 같은 이름을 다른 값으로 들면 앞엣것이 말없이
  이긴다. 이기는 것은 규칙이고 아무도 안 재는 것이 결함이라, `--self-check` 이 그 겹침을 세고
  하나라도 있으면 이름을 대고 빨강으로 세운다 — 무는 검사가 어느 쪽을 뜻했는지는 사람이 정해
  `[where]` 로 못 박을 일이다. `import json` 류로 같은 객체를 든 겹침은 차례가 답을 안 바꿔
  위험에 안 센다.

`[no_handle]` 은 `[values]` 와 층이 다르다 — 저쪽은 「배관에 그 속성이 없다」이고 이쪽은 「그
속성을 밖에서 바꾸는 환경변수가 없다」다. 기본 갈래를 상수로 두는 앱은 `DEFAULT_PROVIDER` 속성을
멀쩡히 들고 있으므로 `[values]` 에 적으면 거짓말이 된다. 그래서 이 절은 좌표도 값도 아니라
**까닭**을 들고, 그 까닭이 검사의 「뺀 자리」 줄에 그대로 찍힌다.

⚠ **`[no_handle]` 은 어느 검사도 실측으로 되뽑지 않는다** — 손잡이가 있는데 없다고 적으면 검사가
  그 손잡이를 말없이 뺀다. 되뽑으려면 그 손잡이가 서나를 재야 하는데 그것이 곧 뺀 판정 자체라,
  뺀 자리를 뺐는지 재는 자가 되어 제자리를 돈다. 적는 사람이 드는 책임이다.

⚠ **이 자가 배관을 고르지 검사가 고르지 않는다** — 검사 안에 `app.gateway` 를 다시 적으면
  그 검사만 조용히 씨앗 이름에 묶여, 받은 저장소에서 초록인 채로 남의 모듈을 잰다.

`--self-check` 는 임시 트리에 배관을 지어 옮김·이름갈림·없음·찾는 차례·겹침을 실제로 밟는다 —
선언이 빈 저장소에서는 `[where]`·`[values]` 가 한 줄도 안 돌아, 실물로만 재면 「옮긴 자리가
정말 따라가나」가 안 재진 채 초록이 된다. 겹침이 실제로 있나는 이 저장소의 실물 두 모듈에서
따로 잰다(⑫ — 임시 트리로만 끝내면 「셀 수 있다」가 「없다」로 읽힌다).

    python -X utf8 _check/_plumb.py --self-check
    python -X utf8 _check/_plumb.py --show [<트리>]   # 그 트리의 선언이 무엇으로 풀리나

내는 것 — `--self-check` 는 종료코드 0 선언이 좌표를 옮긴다 · 1 어긋남(이 저장소 실물의 겹침
포함). `--show` 와 인자 없는 판(도움말)은 0 이다. 선언이 깨졌거나 선언한 모듈(`[plumb]` · `[where]`)을
못 찾으면(`ImportError`) 어느 판이든 2 다.

안 재는 것 — 배관 모듈 안이 성한가(그것은 배관을 무는 검사들의 몫이다). 선언에 적힌 모듈이
임포트되나는 판정하지 않는다 — 안 되면 그 이름을 대고 「못 쟀다」(2)로 나가고, 어디로 풀렸나는
`--show` 가 보인다.
"""
import argparse
import configparser
import importlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONF = "gateway.conf"

# 씨앗 기본값 — 선언이 없거나 그 칸이 비면 이것으로 돈다.
SEED_MODULE = "app.gateway"
SEED_PROVIDERS = "app.providers"


class Missing(LookupError):
    """선언이 「이 저장소엔 그 자리가 없다」고 한 것. 어긋남이 아니라 **안 잰 것**이다."""


# ── 선언을 읽는다 ─────────────────────────────────────────────────────────────

def _unreadable(path, exc):
    """깨진 선언 — **어디가 깨졌는지 대고 「못 쟀다」(2)로 나간다.** `Unmeasured` 를 던져 안 돌아온다.

    이 자는 검사가 무는 순간(`_P = Plumbing()`) 돈다. 그래서 여기서 터진 것을 그대로
    올려 보내면 모든 게이트웨이 검사가 파이썬 역추적 한 장과 종료 1 로 나가는데, 1 은
    「쟀고 어긋났다」라 훅도 CI 도 배관이 깨진 것으로 읽는다. 실제로 깨진 것은 선언
    한 장이고 배관은 한 자도 안 재졌다 — 그 갈림이 곧 2 다(이 파일 머리말의
    「없다」와 같은 층에 선다).

    글에 절 이름과 줄 번호를 세운다 — 역추적을 지우면 사람이 볼 것은 이 한 줄뿐이라, 안
    세우면 2 로 나가도 「어딘가 깨졌다」로 끝난다.
    """
    from _verdict import Unmeasured       # 깨진 자리에서만 문다 — 성한 판의 비용은 0
    if isinstance(exc, configparser.DuplicateSectionError):
        what = f"같은 절 이름 `[{exc.section}]` 이 두 번 섰다 — 한 벌로 합쳐라"
    elif isinstance(exc, configparser.DuplicateOptionError):
        what = f"`[{exc.section}]` 안에 `{exc.option}` 이 두 번 섰다 — 한 줄로 합쳐라"
    elif isinstance(exc, UnicodeDecodeError):
        what = "UTF-8 로 못 읽는다 — UTF-8(BOM 은 있어도 된다)로 다시 저장한다"
    else:
        what = "선언 꼴을 다시 봐라 — 절은 `[이름]`, 줄은 `이름 = 값` 이다"
    raise Unmeasured(f"[안 잼] 선언을 못 읽었다 — {path}\n"
                     f"  {what}\n"
                     f"  {type(exc).__name__}: {exc}")


def _unimportable(name, exc):
    """선언이 가리킨 모듈을 못 찾았다(`ImportError`) — 그 이름을 대고 「못 쟀다」(2)로 나간다. `Unmeasured` 를 던져 안 돌아온다."""
    from _verdict import Unmeasured
    raise Unmeasured(f"[안 잼] 선언한 모듈을 못 찾았다 — `{name}` (곁 `{CONF}`)\n"
                     f"  {type(exc).__name__}: {exc}") from exc


def read(conf_dir=None):
    """선언 한 장을 읽어 `(plumb, where, values, no_handle)` 네 칸을 돌려준다.

    없으면 빈 칸 넷 — 선언이 없는 저장소는 「씨앗 기본값 · 옮긴 자리 없음 · 없는 속성 없음 ·
    **손잡이는 다 있다**」로 돈다. 마지막이 빈 것이 곧 「셋을 다 재라」는 뜻이다.

    선언이 깨졌으면 돌아오지 않고 「못 쟀다」(2)로 나간다(`_unreadable`) — 「없다」와 층이
    다르지만 종착은 같다. 선언을 못 여는 자는 배관이 성한지 한 자도 안 잰 것이라 1 로 나갈
    자격이 없다.
    """
    cp = configparser.ConfigParser(interpolation=None, delimiters=("=",))
    cp.optionxform = str            # 속성 이름은 대소문자가 뜻이다 — `LOGS_DIR` ≠ `logs_dir`
    path = Path(conf_dir or HERE) / CONF
    if path.exists():
        try:
            cp.read(path, encoding="utf-8-sig")             # 윈도 파워셸 5.1 이 붙이는 BOM 도 읽는다
        except (UnicodeDecodeError, configparser.Error) as exc:
            _unreadable(path, exc)
    return (dict(cp["plumb"]) if cp.has_section("plumb") else {},
            dict(cp["where"]) if cp.has_section("where") else {},
            dict(cp["values"]) if cp.has_section("values") else {},
            dict(cp["no_handle"]) if cp.has_section("no_handle") else {})


class Plumbing:
    """선언 한 장이 풀린 꼴 — 모듈 둘과 예외 몇."""

    def __init__(self, conf_dir=None, root=None):
        plumb, where, values, no_handle = read(conf_dir)
        self.root = Path(root or Path(conf_dir or HERE).parent).resolve()
        if str(self.root) not in sys.path:
            sys.path.insert(0, str(self.root))
        self.module_name = plumb.get("module") or SEED_MODULE
        self.providers_name = plumb.get("providers") or SEED_PROVIDERS
        self.where = where
        self.values = values
        # 좌표가 아니라 까닭이 든 칸이라 값을 풀지 않고 그대로 든다 — 부르는 검사가 그 글자를
        #   「뺀 자리」 줄에 찍으므로, 여기서 손대면 앱이 적은 까닭이 갈린다.
        self.no_handle = no_handle
        for attr, name in (("gateway", self.module_name), ("providers", self.providers_name)):
            try:
                setattr(self, attr, importlib.import_module(name))
            except ImportError as exc:
                _unimportable(name, exc)

    def _find(self, name):
        """`[where]` 가 안 든 이름이 사는 모듈 — **배관 → 말하기** 차례다.

        둘 다 안 들면 배관을 돌려준다 — 그 자리에서 `get` 은 `Missing` 을 던지고 `put` 은 배관에
        새로 앉힌다. 그래서 두 모듈에 다 없는 이름은 차례가 있어도 「없다」로 남는다(`--self-check` ⑪).
        """
        if hasattr(self.gateway, name):
            return self.gateway
        if hasattr(self.providers, name):
            return self.providers
        return self.gateway

    def overlap(self):
        """두 모듈이 **같은 이름**을 든 자리 — `(갈리는 것, 같은 것)` 둘.

        앞엣것만 위험이다: 차례 때문에 배관 쪽이 이기는데 값이 다르다. 뒤엣것은 `import json`
        류로 **같은 객체**라 어느 쪽이 이겨도 같은 것이 나온다 — 위험에 안 센다.
        """
        if self.gateway is self.providers:
            return [], []

        def pub(mod):
            return {n for n in dir(mod) if not n.startswith("__")}

        split, same = [], []
        for name in sorted(pub(self.gateway) & pub(self.providers)):
            try:
                one = getattr(self.gateway, name) is getattr(self.providers, name)
            except Exception:                                  # noqa: BLE001
                # 못 견줬으면 **갈린 것으로 둔다** — 조용히 위험 밖으로 새지 않게.
                one = False
            (same if one else split).append(name)
        return split, same

    def slot(self, name):
        """`(모듈, 속성이름)` — 선언이 옮겼으면 그리로, 아니면 찾는 차례로. 속성이 실제로 있나는 안 본다.

        `[values]` 가 든 이름(속성이 없다)이거나 `[where]` 좌표가 `모듈:이름` 꼴이 아니면 `Missing`.
        """
        if name in self.values:
            raise Missing(f"`{name}` 은 이 저장소 배관에 속성으로 없다 — 선언 `[values]` 가 "
                          f"값을 든다: {self.values[name]!r}")
        coord = self.where.get(name)
        if not coord:
            return self._find(name), name
        mod_name, _, attr = coord.partition(":")
        if not mod_name.strip() or not attr.strip():
            raise Missing(f"선언 `[where] {name}` 의 꼴이 `모듈:이름` 이 아니다: {coord!r}")
        try:
            return importlib.import_module(mod_name.strip()), attr.strip()
        except ImportError as exc:
            _unimportable(mod_name.strip(), exc)

    def get(self, name):
        """배관이 든 값. 속성이 없는 저장소면 선언 `[values]` 의 값이 대신 선다.

        찾은 자리에 속성이 없으면 `Missing` — 선언이 든 자리면 그 줄을, 안 든 자리면 훑은 모듈을 댄다.
        """
        if name in self.values:
            return self.values[name]
        mod, attr = self.slot(name)
        try:
            return getattr(mod, attr)
        except AttributeError as exc:
            # **어디를 보고 없다고 하는지 말한다** — 선언이 든 자리면 그 줄을, 안 든 자리면
            #   차례로 훑은 모듈 둘을 댄다. 안 대면 받는 사람이 선언을 어디에 적을지 모른다.
            looked = " · ".join(dict.fromkeys([self.module_name, self.providers_name]))
            where = (f"선언 `[where] {name}` 이 가리킨 자리다" if name in self.where
                     else f"차례로 훑은 자리는 {looked} 다")
            raise Missing(f"`{mod.__name__}:{attr}` 가 없다 — {where}. 이 저장소 자리를 "
                          f"`[where] {name} = 모듈:이름` 으로 적거나, 속성이 아예 없으면 "
                          f"`[values] {name} = 값` 으로 옮겨라") from exc

    def put(self, name, value):
        """배관 값을 갈아 끼운다 — 검사가 제 임시 자리로 돌릴 때.

        좌표와 `Missing` 은 `slot` 이 정하고, 두 모듈에 다 없는 이름은 배관에 새로 앉는다.
        """
        mod, attr = self.slot(name)
        setattr(mod, attr, value)

    def why(self, provider):
        """안 닿는 까닭 — 배관의 `why_unreachable` 을 **선언으로** 찾아 부른다. 늘 글자를 돌려주고 안 던진다.

        ⚠ **배관에서 곧장 물지 않는다** — 형제 하나는 이 손을 밑줄 이름(`_why_unreachable`)으로 둬, 곧장 물면 그 저장소는
          안 닿는 갈래에서 까닭을 짓다 `AttributeError` 로 죽는다. 받는 쪽은 `[where] why_unreachable = 모듈:이름` 을 적는다.
        못 찾았거나(`Missing`) 그 손이 넘어졌으면 그 사정이 곧 까닭 글이다 — 부르는 자리는 이미 「못 쟀다」(2)로 가는 길이라
        여기서 던지면 2 가 역추적으로 샌다. 빈 글자가 오면 비었다고 말한다 — 빈 까닭 줄은 고장처럼 안 보인다.
        """
        try:
            say = self.get("why_unreachable")(provider)
        except Missing as lost:
            return f"까닭을 못 읽었다 — {lost}"
        except Exception as exc:                               # noqa: BLE001
            return f"까닭을 못 읽었다 — 배관의 `why_unreachable` 이 넘어졌다: {type(exc).__name__}: {exc}"
        return str(say) if say else "까닭을 못 읽었다 — 배관이 빈 까닭을 냈다"

    @property
    def label(self):
        return (self.module_name if self.module_name == self.providers_name
                else f"{self.module_name} · {self.providers_name}")


# ── 검사가 무는 자리 ──────────────────────────────────────────────────────────

_P = Plumbing()

gateway = _P.gateway
providers = _P.providers
slot = _P.slot
get = _P.get
put = _P.put
why = _P.why
# 모듈 **이름** — 자식 프로세스로 배관을 넘길 때 쓴다. 자식은 이 폴더가 경로에 없어
# `_plumb` 을 못 무므로, 이름을 인자로 받아 제 손으로 `import_module` 한다.
MODULE = _P.module_name
PROVIDERS_MODULE = _P.providers_name
# 이 앱이 **안 여는** 환경변수 손잡이 — `{접두어를 뗀 이름: 까닭}`. 비었으면 다 여는 것으로
# 본다(그래서 선언을 안 채운 형제는 손잡이를 다 잰다).
NO_HANDLE = _P.no_handle

# ── 검사들이 함께 쓰는 손 — 살아 있는 부름 · 자식 프로세스 · 뺀 자리 ────────────
# 이 자를 이미 모든 검사가 문다 — 같은 일을 검사마다 다시 치지 않게 여기 둔다. 새 부품 파일은 받은 저장소가
# 못 받으므로 있는 부품에 얹는다.

ROOT = _P.root


def first_lane(contract):
    """그 계약을 쓰는 첫 갈래(로컬 빼고)의 이름 — 표에 없으면 None."""
    for pid, row in gateway._GATEWAY.items():
        if row["contract"] == contract and not row.get("local"):
            return pid
    return None


def key_hint(row):
    """키를 어떻게 주나 — `--key` 와 그 갈래의 키 묶음이 읽는 환경변수 이름. 안 읽는 묶음이면 그렇다고 말한다."""
    names = gateway._KEY_ENV.get(row["key_group"]) or ()
    if names:
        return f"`--key` 로 주거나 환경변수 {' · '.join(names)} 를 둔다"
    return f"`--key` 로 준다. `{row['key_group']}` 묶음은 환경변수를 안 읽는다"


def read_key(row, key):
    """`(토큰, 못 읽은 까닭)` — `--key` 가 먼저, 없으면 그 갈래의 키 묶음 환경변수(`env_token` 손).

    키를 읽는 손은 저장소마다 이름이 갈려 선언이 좌표를 든다 — 그 손이 없으면 토큰은 빈 글자이고 까닭이 선다.
    `--key` 를 준 판은 그 손을 안 부르므로 손이 없는 저장소도 키를 손으로 주면 돈다. 토큰이 빈 것은 까닭이 아니다 —
    부르는 쪽이 그 빈 글자에 `key_hint` 로 말한다.
    """
    try:
        return key or get("env_token")(row["key_group"]), None
    except Missing as why:
        return "", f"키를 읽는 손을 못 찾았다 — {why}"


def live_creds(provider, key, **kw):
    """살아 있는 부름의 자격 — 모르는 갈래 · 로컬 갈래 · 키를 못 읽음 · 키 없음은 「못 쟀다」(2)로 그 자리에서 나간다."""
    from _verdict import Unmeasured
    row = gateway._GATEWAY.get(provider)
    if row is None:
        raise Unmeasured(f"[안 잼] 모르는 갈래다 — {provider} (있는 것: {', '.join(gateway._GATEWAY)})")
    if row.get("local"):
        raise Unmeasured(f"[안 잼] {provider} 는 로컬 CLI 갈래라 이 프로브 밖이다")
    token, lost = read_key(row, key)
    if lost:
        raise Unmeasured(f"[안 잼] {lost}")
    if not token:
        raise Unmeasured(f"[안 잼] 키가 없다 — {key_hint(row)}")
    return gateway.creds(provider=provider, token=token, **kw)


# 자식이 배관 모듈 둘을 이름으로 올리는 머리 — 자식은 이 폴더가 경로에 없어 `_plumb` 을 못 무므로, 이름을 인자로 받아
# 제 손으로 `import_module` 한다. 자식이 제 손으로 `app.gateway` 를 적으면 배관을 다르게 두는 저장소에서 남의 모듈을 잰다.
_CHILD_HEAD = ("import importlib, json, sys\n"
               "gateway = importlib.import_module(sys.argv[1])\n"
               "providers = importlib.import_module(sys.argv[2])\n")


def run_child(code, env):
    """새 프로세스에서 배관 모듈 둘(`gateway` · `providers`)을 올린 뒤 `code` 를 돌린다 — `(종료 값, stdout, stderr)`.

    받는 것 — 자식이 돌 코드와 **자식의 환경 전부**(부모 환경에서 무엇을 걷고 얹을지는 부르는 검사가 든다 — 검사마다 걷는
    손잡이가 다르다). stdout 은 앞뒤 공백을 걷는다. 자식이 120초를 넘기면 `TimeoutExpired` 가 그대로 오른다.
    """
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", _CHILD_HEAD + code, MODULE, PROVIDERS_MODULE],
                       cwd=ROOT, env={**env, "PYTHONUTF8": "1"}, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return r.returncode, r.stdout.strip(), r.stderr


def blank_reasons(names):
    """`[no_handle]` 에 줄은 있는데 까닭이 빈 이름들 — 뺄 근거가 곧 그 까닭이라 빈 줄로는 못 뺀다.

    빈 줄을 받으면 그 손잡이에 걸린 판정이 근거 없이 사라지고, 말없이 안 받으면 적은 사람은 왜 그대로 빨강인지 모른다 —
    둘 다 조용하므로 부르는 검사가 이 이름들을 대고 「못 쟀다」(2)로 나간다.
    """
    return [n for n in names if n in NO_HANDLE and not NO_HANDLE[n].strip()]


def cut_off(what, handle, prefix, cut):
    """근거를 대고 뺀 자리 — 판정이 아니다. 이름과 까닭을 `edge` 줄로 찍고 `cut`(부르는 검사의 목록)에 이름만 얹는다.

    받는 것 — 판정 이름 · `[no_handle]` 의 손잡이 이름 · 환경변수 접두어 · 뺀 이름을 모을 목록. 내는 것 — 없다 · 종료 값을
    안 바꾼다.

    ⚠ **`unmeasured()` 로 찍지 않는다** — 저것은 「재려다 못 쟀다」(종료 2)이고 이쪽은 「잴 것이 없다」(종료 0)다. 한
      표찰에 둘을 담으면 손잡이가 없는 앱은 영원히 2 로 나가, 그 앱에서 초록이 도달 불가능한 상태가 된다 — 그러면 아무도 이
      검사를 안 돌린다.
    빈 목록이 통과의 조건이 아니다 — 뺀 자리는 숨기는 것이 아니라 이름과 까닭을 달고 서 있다가 줄어들기를 기다리는
    목록이다(검사 씨앗 `README.md`).
    """
    from _verdict import edge
    cut.append(what)
    edge(f"뺀 자리 — {what}\n         까닭: 선언 `[no_handle] {handle}` 가 「{NO_HANDLE[handle]}」 — "
         f"이 앱은 {prefix}_{handle} 를 안 읽는다")


# ── `--self-check` · `--show` ────────────────────────────────────────────────

_FAKE_APP = '''
CLI_EXE = "claude"
ENV_PREFIX = "SEED"
LOGS_DIR = "안 옮긴 자리"
SHARED = "배관이 든 것"
def env_token(group):
    return "씨앗 이름"
'''
_FAKE_SIDE = '''
LOGS_DIR = "옮긴 자리"
def _env_token(group):
    return "밑줄 붙은 이름"
def _why_unreachable(provider, owner=False):
    return provider + " 에 안 닿는다"
'''
# `BUDGET` — 배관에는 없고 **말하기 모듈에만** 사는 이름. 찾는 차례를 재는 검체다(⑨).
# `SHARED` — 두 모듈이 같은 이름을 다른 값으로 든 자리. 겹침 판정의 검체다(⑩).
_FAKE_PROVIDERS = ('BUDGET = 4\nSHARED = "말하기가 든 것"\n'
                   'def stream_once(*a, **k):\n    return "말했다", None\n')


def _self_check():
    import shutil
    import tempfile

    from _verdict import EXIT_MISMATCH, EXIT_OK, edge, fails, passes, report, show

    tmp = Path(tempfile.mkdtemp(prefix="plumb-self-")).resolve()

    def fresh(conf_dir):
        """임시 트리의 배관으로 새로 푼다.

        ⚠ **먼저 `sys.modules` 에서 `app*` 을 걷어낸다.** 이 파일은 무는 순간 이 저장소의
          진짜 배관을 이미 올려 뒀다 — 안 걷으면 임시 트리를 가리켜 놓고 진짜 모듈을
          되읽어 자리 옮김이 안 재진 채 초록이 된다.
        """
        for name in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
            sys.modules.pop(name, None)
        return Plumbing(conf_dir, tmp)

    try:
        app = tmp / "app"
        app.mkdir()
        (app / "__init__.py").write_text("", encoding="utf-8")
        (app / "gateway.py").write_text(_FAKE_APP, encoding="utf-8")
        (app / "config.py").write_text(_FAKE_SIDE, encoding="utf-8")
        (app / "providers.py").write_text(_FAKE_PROVIDERS, encoding="utf-8")
        conf_dir = tmp / "_check"
        conf_dir.mkdir()

        print("[_plumb --self-check] 임시 트리에 배관을 지어 선언이 정말 따라가나 — "
              f"{tmp}")

        # ① 선언이 없으면 씨앗 기본값으로 돈다
        (conf_dir / CONF).write_text("", encoding="utf-8")
        p = fresh(conf_dir)
        show("① 선언이 비면 씨앗 기본값이 선다", p.module_name, SEED_MODULE)
        show("① 그 배관에서 안 갈린 이름이 나온다", p.get("CLI_EXE"), "claude")

        # ② 모듈 이름을 갈면 그리로 간다 — 갈래 1 의 이빨
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.config\nproviders = app.providers\n", encoding="utf-8")
        p = fresh(conf_dir)
        show("② 모듈을 갈면 그 모듈이 선다", p.module_name, "app.config")
        show("② 값도 그 모듈에서 나온다", p.get("LOGS_DIR"), "옮긴 자리")
        show("② 갈래별 말하기는 따로 선다", p.providers.stream_once()[0], "말했다")

        # ②-b BOM 이 붙은 선언도 읽는다 — 윈도 파워셸 5.1 의 `Set-Content -Encoding utf8` 이 붙인다.
        #     못 읽으면 첫 절 머리가 BOM 글자를 달고 서서 선언이 통째로 안 읽힌다
        (conf_dir / CONF).write_bytes(b"\xef\xbb\xbf[plumb]\nmodule = app.config\n")
        show("②-b BOM 이 붙은 선언의 절 머리가 읽힌다", read(conf_dir)[0], {"module": "app.config"})

        # ③ 한 자리만 옮긴다 — 나머지는 `module` 이 계속 든다
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\n[where]\nLOGS_DIR = app.config:LOGS_DIR\n",
            encoding="utf-8")
        p = fresh(conf_dir)
        show("③ 옮긴 자리는 옮긴 모듈에서 나온다", p.get("LOGS_DIR"), "옮긴 자리")
        show("③ 안 옮긴 자리는 그대로다 (음성 대조)", p.get("CLI_EXE"), "claude")

        # ④ 이름까지 갈린 자리
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\n[where]\nenv_token = app.config:_env_token\n",
            encoding="utf-8")
        p = fresh(conf_dir)
        show("④ 이름이 갈린 자리는 그 이름으로 나온다", p.get("env_token")(None),
             "밑줄 붙은 이름")

        # ⑤ 갈아 끼우기가 옮긴 자리를 따라간다 — `put` 이 씨앗 모듈에 떨어지면 검사가
        #    제 임시 폴더 대신 **그 PC 의 진짜 자리**를 더럽힌다
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\n[where]\nLOGS_DIR = app.config:LOGS_DIR\n",
            encoding="utf-8")
        p = fresh(conf_dir)
        p.put("LOGS_DIR", "검사가 앉힌 자리")
        show("⑤ 갈아 끼운 값이 옮긴 모듈에 앉는다", p.get("LOGS_DIR"), "검사가 앉힌 자리")
        show("⑤ 씨앗 모듈은 안 건드려졌다 (음성 대조)",
             importlib.import_module(SEED_MODULE).LOGS_DIR, "안 옮긴 자리")

        # ⑥ 속성이 아예 없는 자리 — 값이 대신 서고, 좌표를 물으면 `Missing`
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\n[values]\nENV_PREFIX = 아뜰리에\n",
            encoding="utf-8")
        p = fresh(conf_dir)
        show("⑥ 속성이 없는 자리는 선언의 값이 선다", p.get("ENV_PREFIX"), "아뜰리에")
        try:
            p.slot("ENV_PREFIX")
            got = "안 던졌다"
        except Missing:
            got = "Missing"
        show("⑥ 그 자리의 **좌표**를 물으면 못 쟀다로 간다", got, "Missing")

        # ⑦ 선언이 엉뚱한 자리를 가리키면 조용히 안 넘어간다
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\n[where]\nLOGS_DIR = app.config:없는이름\n",
            encoding="utf-8")
        p = fresh(conf_dir)
        try:
            p.get("LOGS_DIR")
            got = "안 던졌다"
        except Missing:
            got = "Missing"
        show("⑦ 없는 자리를 가리킨 선언은 못 쟀다로 간다", got, "Missing")

        # ⑧ 손잡이가 아예 없는 자리 — 좌표도 값도 아니라 **까닭**이 선다. 이 칸이 안 읽히면
        #    선언을 적은 앱에서 검사가 그대로 빨강이라, 「없다」가 조용히 어긋남으로 읽힌다.
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\n"
            "[no_handle]\nPROVIDER = 기본 갈래를 상수로 둔다\n", encoding="utf-8")
        p = fresh(conf_dir)
        show("⑧ 손잡이가 없다는 선언은 까닭을 들고 선다",
             p.no_handle.get("PROVIDER"), "기본 갈래를 상수로 둔다")
        show("⑧ 안 적은 손잡이는 없다고 안 한다 (음성 대조)", p.no_handle.get("SITES"), None)
        show("⑧ 손잡이 선언이 좌표를 흔들지 않는다 (음성 대조)", p.get("CLI_EXE"), "claude")

        # ⑨ `[where]` 밖 이름을 **배관 → 말하기** 차례로 찾는다 — 말하기 모듈에 사는 이름이
        #    선언 없이 닿는 자리다. 배관만 보면 그 이름마다 `Missing` 이 난다.
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\nproviders = app.providers\n", encoding="utf-8")
        p = fresh(conf_dir)
        show("⑨ 배관에 없는 이름은 말하기 모듈에서 나온다", p.get("BUDGET"), 4)
        show("⑨ 좌표도 그 모듈을 든다", p.slot("BUDGET")[0].__name__, "app.providers")
        show("⑨ 배관이 든 이름은 그대로 배관에서 나온다 (음성 대조)", p.get("CLI_EXE"), "claude")
        # `put` 이 차례를 안 따르면 검사가 **말하기 모듈의 진짜 값을 그대로 둔 채** 배관에
        # 그림자 속성을 앉히고, 갈아 끼운 줄 알고 남의 값을 잰다.
        p.put("BUDGET", 9)
        show("⑨ 갈아 끼우기도 그 모듈에 앉는다", p.get("BUDGET"), 9)
        show("⑨ 배관 모듈에 그 이름이 새로 안 생겼다 (음성 대조)", hasattr(p.gateway, "BUDGET"), False)

        # ⑩ 차례가 서면 겹침이 곧 위험이다 — 같은 이름을 다른 값으로 들면 앞엣것이 이긴다.
        #    이기는 것은 규칙이고 **안 재지는 것이 결함**이라, 여기서 이름으로 센다.
        show("⑩ 겹치면 배관이 이긴다", p.get("SHARED"), "배관이 든 것")
        split, same = p.overlap()
        show("⑩ 그 겹침을 이름으로 센다", split, ["SHARED"])
        show("⑩ 같은 객체를 든 겹침은 위험에 안 센다 (음성 대조)", same, [])

        # ⑪ 두 모듈 어디에도 없는 이름은 못 쟀다다 — 찾는 차례가 「없다」를 조용히 다른 것으로
        #    바꾸지 않게. 「없다」를 재기 전에 그것이 정말 그 꼴인지 묻는 자리다.
        try:
            p.get("두_모듈에_다_없는_이름")
            got = "안 던졌다"
        except Missing:
            got = "Missing"
        show("⑪ 두 모듈에 다 없는 이름은 못 쟀다로 간다 (음성 대조)", got, "Missing")

        # ⑪-b 안 닿는 까닭은 `why` 가 선언으로 찾고 **안 던진다** — 프로브가 이미 2 로 가는 자리에서 까닭을 짓다
        #      죽으면 2 가 역추적과 1 로 샌다. 배관이 그 손을 밑줄 이름으로 둔 형제가 그 자리다.
        try:
            got = p.why("갈래")
        except Exception as exc:                               # noqa: BLE001
            got = f"던졌다 — {type(exc).__name__}"
        show("⑪-b 배관에 까닭 손이 없으면 던지지 않고 까닭 글을 낸다",
             got.startswith("까닭을 못 읽었다 — ") and "[where] why_unreachable" in got, True)
        (conf_dir / CONF).write_text(
            "[plumb]\nmodule = app.gateway\n[where]\nwhy_unreachable = app.config:_why_unreachable\n",
            encoding="utf-8")
        p = fresh(conf_dir)
        # 양성 대조 — 늘 「못 읽었다」만 내는 `why` 도 위 판정은 넘는다. 선언이 가리킨 손이 정말 답해야 갈린다.
        show("⑪-b 선언이 가리킨 까닭 손이 답한다 (양성 대조)", p.why("갈래"), "갈래 에 안 닿는다")
    finally:
        for name in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
            sys.modules.pop(name, None)
        if str(tmp) in sys.path:
            sys.path.remove(str(tmp))
        shutil.rmtree(tmp, ignore_errors=True)

    # ⑫ **이 저장소의 실물 두 모듈**에 차례가 답을 바꾸는 겹침이 있나. 위 ⑩ 은 기전이
    #    서나를 임시 트리로 쟀고, 위험이 실제로 있나는 여기서만 재진다 — 임시 트리로만
    #    끝내면 「셀 수 있다」가 「없다」로 읽힌다.
    print()
    split, same = _P.overlap()
    report(f"⑫ 이 저장소는 차례가 답을 바꾸는 겹침이 없다 — {_P.label}", not split,
           [f"겹친 이름 {split} — 배관 쪽이 이기는데 값이 다르다. 무는 검사가 어느 쪽을 "
            "뜻했는지는 사람이 정해 `[where]` 로 못 박을 일이라, 그때까지 이 빨강을 안 지운다"])
    edge(f"겹치는 공개 이름 {len(split) + len(same)} — 그중 {len(same)} 은 **같은 객체**다"
         f"({', '.join(same) or '없다'}). 어느 쪽이 이겨도 같은 것이 나와 위험에 안 든다")

    edge("잰 범위 — **선언이 좌표를 옮기나**와 **찾는 차례**뿐이다. 배관 모듈 **안**이 성한가는 "
         "이 자가 한 자도 안 잰다 — 그것은 이 배관을 무는 검사들의 몫이다")
    edge("안 잰 것 — 이 저장소의 실물 선언(`gateway.conf`)이 무엇으로 풀리나. "
         "그것은 `--show` 가 든다")
    edge("안 잰 것 — `[no_handle]` 의 선언이 **참인가**. 손잡이가 있는데 없다고 적은 판은 "
         "여기도 부르는 검사도 안 잡는다 — 적는 사람이 드는 책임이다")
    if fails():
        print(f"\n❌ 어긋났다 ({len(fails())}건) — {' · '.join(fails())}")
        return EXIT_MISMATCH
    print(f"\n✅ 선언이 좌표를 옮긴다 — 판정 {len(passes())}건 (기본값 · 모듈 갈이 · "
          f"한 자리 옮김 · 이름 갈림 · 갈아 끼우기 · 없는 자리 · 엉뚱한 자리 · 없는 손잡이 · "
          f"찾는 차례 · 겹침 · 안 닿는 까닭 · 실물 겹침)")
    return EXIT_OK


def _show(root):
    root = Path(root).resolve()
    p = Plumbing(root / "_check", root)
    print(f"나무 {root}")
    print(f"  배관      {p.module_name}  ←  {p.gateway.__file__}")
    print(f"  말하기    {p.providers_name}  ←  {p.providers.__file__}")
    print(f"  옮긴 자리 {p.where or '없다 — 배관이 다 든다'}")
    print(f"  값으로 든 자리 {p.values or '없다'}")
    print(f"  손잡이 없는 자리 {p.no_handle or '없다 — 손잡이가 다 있다고 본다'}")
    split, same = p.overlap()
    print(f"  겹치는 이름 {len(split) + len(same)}  ←  차례가 답을 바꾸는 것 "
          f"{split or '없다'} · 같은 객체 {len(same)}")
    return 0


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--self-check", action="store_true")
    ap.add_argument("--show", nargs="?", const=str(HERE.parent), default=None)
    args = ap.parse_args()
    if args.self_check:
        sys.exit(_self_check())
    if args.show is not None:
        sys.exit(_show(args.show))
    ap.print_help()
    sys.exit(0)


if __name__ == "__main__":
    main()
