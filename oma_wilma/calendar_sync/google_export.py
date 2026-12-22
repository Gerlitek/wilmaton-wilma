"""Peilaa tapahtumat lasten Google-kalentereihin "Wilma <etunimi>" (Google Calendar API, palvelutili).

Miksi: lasten puhelimissa on Family Link -tili, eikä heidän postiinsa tai tiliinsä haluta pääsyä. Kalenterit omistaa
Google Cloudin **palvelutili**, ja kukin kalenteri jaetaan vain katseluoikeudella lapsen omalle Gmail-osoitteelle
(sekä vanhemmalle muokkausoikeudella). Lapsen tiliä ei kosketa mikään tunnus: osoite on vain jaon vastaanottaja.

Asetukset (config.toml, ei Gitissä):

    [google]
    owner_email = "vanhemman@osoite"        # saa kalenterit muokkausoikeudella (valinnainen)
    [google.children]
    Kiia = "lapsen@gmail.com"             # etunimi (= kalenterin "Wilma <etunimi>" loppu) -> jaon vastaanottaja

Palvelutilin avain (JSON) on Keychainissa (palvelu "wilma", tili "google-service-account") tai tiedostossa, jonka polku on
ympäristömuuttujassa GOOGLE_SERVICE_ACCOUNT_FILE. Lapset, joita ei ole listassa, eivät koske Googleen lainkaan.

Tapahtuman tunniste Googlessa on sama kuin työkalun oma tunniste (uid), joten toisto ei tuplaa edes tilatiedoston
puuttuessa. Tila (data/google_state.json) kertoo vain, mikä kalenteri ja mitkä tapahtumat työkalu on luonut.

TURVARAJA: kirjoitus kohdistuu vain kalentereihin, jotka tämä työkalu on luonut (tunniste tilassa) ja joiden nimi alkaa
"Wilma ", ja tapahtuma menee vain oman lapsensa kalenteriin.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import date, datetime, time, timedelta

from .calendars import CALENDAR_PREFIX
from ..config import KEYCHAIN_SERVICE, ROOT, read_keychain, settings

STATE = ROOT / "data" / "google_state.json"
API = "https://www.googleapis.com/calendar/v3"
SCOPE = "https://www.googleapis.com/auth/calendar"
KEYCHAIN_ACCOUNT = "google-service-account"
TIMEZONE = "Europe/Helsinki"
MAX_REMINDERS = 5                    # Googlen raja tapahtumakohtaisille muistutuksille
MAX_REMINDER_MINUTES = 40320         # Googlen raja: 4 viikkoa


# ---------------------------------------------------------------- asetukset ja tila

def children(cfg: dict | None = None) -> dict[str, str]:
    """etunimi (pienillä) -> lapsen Gmail-osoite, config.toml:n [google.children]."""
    g = (settings() if cfg is None else cfg).get("google", {})
    out = {}
    for name, email in g.get("children", {}).items():
        if "@" not in str(email):
            raise SystemExit(f'config.toml [google.children]: "{name}" tarvitsee sähköpostiosoitteen.')
        out[str(name).casefold()] = str(email)
    return out


def owner_email(cfg: dict | None = None) -> str:
    return str((settings() if cfg is None else cfg).get("google", {}).get("owner_email", "")).strip()


def calendar_owner(calendar: str) -> str:
    """"Wilma Kiia" -> "kiia"."""
    return calendar[len(CALENDAR_PREFIX) + 1:].casefold()


def load_state() -> dict:
    if not STATE.exists():
        return {"calendars": {}, "events": {}}
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise SystemExit(f"{STATE} on rikki. Tarkista se käsin, älä poista sitä (syntyisi tuplakalentereita).")
    state.setdefault("calendars", {})
    state.setdefault("events", {})
    return state


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, STATE)


# ---------------------------------------------------------------- API-asiakas

def _service_account_info() -> dict:
    path = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE")
    raw = open(path, encoding="utf-8").read() if path else read_keychain(KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT)
    if not raw:
        raise SystemExit("Googlen palvelutilin avainta ei löydy. Katso docs/google-kalenteri.md "
                         "(Keychain: palvelu wilma, tili google-service-account).")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        raise SystemExit("Googlen palvelutilin avain ei ole kelvollista JSONia.")


def _default_session():
    try:
        from google.auth.transport.requests import AuthorizedSession
        from google.oauth2 import service_account
    except ImportError:
        raise SystemExit("Google-vienti tarvitsee paketit google-auth ja requests: .venv/bin/pip install -r requirements.txt")
    creds = service_account.Credentials.from_service_account_info(_service_account_info(), scopes=[SCOPE])
    return AuthorizedSession(creds)


class Client:
    """Ohut kuori Calendar API:n REST-kutsuille. `session` on testeissä korvattava (request-metodi kuten requestsissa)."""

    def __init__(self, session=None):
        self._session = session

    @property
    def session(self):
        if self._session is None:
            self._session = _default_session()
        return self._session

    def call(self, method: str, path: str, body: dict | None = None, params: dict | None = None,
             allow: tuple[int, ...] = ()) -> dict | None:
        """Palauttaa vastauksen JSONin, tai None kun tila on allow-listalla (esim. 404 poistossa)."""
        r = self.session.request(method, API + path, params=params, json=body, timeout=30)
        if r.status_code in allow:
            return None
        if r.status_code >= 300:
            try:
                msg = r.json().get("error", {}).get("message", "")
            except Exception:
                msg = ""
            raise SystemExit(f"Google Calendar {method} {path.split('?')[0]} epäonnistui ({r.status_code}): {msg or 'ei selitystä'}")
        return r.json() if getattr(r, "content", b"x") else {}


# ---------------------------------------------------------------- kalenterit ja tapahtumat

def ensure_calendar(client: Client, state: dict, name: str, email: str) -> str:
    """Luo kalenterin tarvittaessa ja jakaa sen: lapselle katselu, vanhemmalle muokkaus. Palauttaa kalenterin tunnuksen."""
    if not name.startswith(CALENDAR_PREFIX + " "):
        raise SystemExit(f'Kalenterin nimi "{name}" ei ala "{CALENDAR_PREFIX} ", kirjoitusta ei sallita.')
    cal = state["calendars"].get(name)
    if not cal:
        made = client.call("POST", "/calendars", {"summary": name, "timeZone": TIMEZONE,
                                                  "description": "Wilmaton Wilma: kokeet ja koulun viestit"})
        cal = state["calendars"][name] = {"id": made["id"], "shared": []}
        save_state(state)
    wanted = [("reader", email)] + ([("writer", owner_email())] if owner_email() else [])
    for role, who in wanted:
        tag = f"{role}:{who}"
        if tag not in cal["shared"]:
            client.call("POST", f"/calendars/{cal['id']}/acl", {"role": role, "scope": {"type": "user", "value": who}},
                        params={"sendNotifications": "true"})
            cal["shared"].append(tag)
            save_state(state)
    return cal["id"]


def reminder_overrides(day: date, alarms: list[datetime]) -> list[dict]:
    """Koko päivän tapahtumalla muistutus on minuutteja ennen päivän alkua (00:00)."""
    start = datetime.combine(day, time(0))
    minutes = sorted({int((start - a).total_seconds() // 60) for a in alarms if a is not None}, reverse=True)
    return [{"method": "popup", "minutes": m} for m in minutes if 0 <= m <= MAX_REMINDER_MINUTES][:MAX_REMINDERS]


def event_body(e: dict) -> dict:
    alarms = ([e["alarm"]] if e.get("alarm") else []) + list(e.get("extra_alarms") or [])
    return {
        "id": e["uid"], "status": "confirmed", "summary": e["title"],
        "description": f"{e['notes']}\n\n[wilma:{e['uid']}]",
        "start": {"date": e["date"].isoformat()}, "end": {"date": (e["date"] + timedelta(days=1)).isoformat()},
        "reminders": {"useDefault": False, "overrides": reminder_overrides(e["date"], alarms)},
    }


def _upsert(client: Client, cal_id: str, e: dict) -> None:
    body = event_body(e)
    path = f"/calendars/{cal_id}/events"
    # Luonti omalla tunnisteella; jos se on jo olemassa (tai poistettuna), päivitetään.
    if client.call("POST", path, body, allow=(409,)) is None:
        client.call("PUT", f"{path}/{e['uid']}", body)


def mirror(events: list[dict], remove_uids=(), client: Client | None = None, cfg: dict | None = None) -> dict[str, int]:
    """Vie tapahtumat lasten Google-kalentereihin ja poistaa pyydetyt. Ei tee mitään (eikä tarvitse avainta), ellei
    jokin tapahtuma kuulu asetuksissa listatulle lapselle tai poistettava ole Googlen tilassa."""
    kids = children(cfg)
    targets = [e for e in events if calendar_owner(e["calendar"]) in kids]
    state = load_state()
    removals = [u for u in remove_uids if u in state["events"]]
    if not targets and not removals:
        return {"google_saved": 0, "google_removed": 0}
    client = client or Client()
    for e in targets:
        old = state["events"].get(e["uid"])
        if old and old["calendar"] != e["calendar"]:
            raise SystemExit(f'KESKEYTETTY: tapahtuma {e["uid"]} on aiemmin kirjattu Googlessa kalenteriin "{old["calendar"]}", '
                             f'ei kirjoiteta kalenteriin "{e["calendar"]}". Mitään ei muutettu.')
        cal_id = ensure_calendar(client, state, e["calendar"], kids[calendar_owner(e["calendar"])])
        _upsert(client, cal_id, e)
        state["events"][e["uid"]] = {"calendar": e["calendar"], "kind": e["kind"], "date": e["date"].isoformat()}
        save_state(state)
    for uid in removals:
        entry = state["events"][uid]
        cal = state["calendars"].get(entry["calendar"])
        if cal:
            client.call("DELETE", f"/calendars/{cal['id']}/events/{uid}", allow=(404, 410))
        del state["events"][uid]
        save_state(state)
    return {"google_saved": len(targets), "google_removed": len(removals)}


# ---------------------------------------------------------------- testimerkintä

def test_events(day: date, title: str, only: str | None = None, cfg: dict | None = None,
                reminder_hour: int = 18) -> list[dict]:
    """Yksi testitapahtuma jokaiselle asetuksissa listatulle lapselle (tai vain yhdelle). Muistutus edellisenä iltana."""
    out = []
    for name in children(cfg):
        if only and only.casefold() != name:
            continue
        calendar = f"{CALENDAR_PREFIX} {name.capitalize()}"
        uid = hashlib.sha1(f"testi|{calendar}|{day.isoformat()}|{title.casefold()}".encode()).hexdigest()[:16]
        out.append({"uid": uid, "kind": "event", "origin": "testi", "calendar": calendar, "student": "", "title": title,
                    "date": day, "notes": "Testimerkintä: Wilmaton Wilma kirjoittaa tähän kalenteriin kokeet ja koulun viestit.",
                    "alarm": datetime.combine(day - timedelta(days=1), time(reminder_hour))})
    return out
