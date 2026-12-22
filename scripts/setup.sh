#!/bin/bash
# Ohjattu asennus: scripts/setup.sh [--check]
#   (ilman valintaa)  tarkistaa vaatimukset, asentaa riippuvuudet, kysyy Wilma-tunnukset ja tarkistaa kirjautumisen
#   --check           vain tarkistaa tilanteen, ei muuta mitään
# Ajon voi toistaa turvallisesti: jo tehdyt vaiheet ohitetaan, eikä olemassa olevia tunnuksia ylikirjoiteta.
set -u
cd "$(dirname "$0")/.." || exit 1

CHECK=0
[ "${1:-}" = "--check" ] && CHECK=1
FAIL=0
ok()   { echo "  ✓ $*"; }
warn() { echo "  ! $*"; }
bad()  { echo "  ✗ $*"; FAIL=1; }
step() { echo; echo "== $* =="; }
ask()  { local a; read -r -p "$1 [k/E] " a; [[ "$a" =~ ^[kKyY] ]]; }
version_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }
keychain_has() { security find-generic-password -s wilma -a "$1" >/dev/null 2>&1; }

step "Vaatimukset"
if [ "$(uname)" = "Darwin" ]; then ok "macOS"; else bad "tämä työkalu on tehty macOS:lle"; fi

if command -v node >/dev/null && version_ge "$(node -v | sed 's/^v//')" "20.18.1"; then
  ok "Node.js $(node -v)"
else
  bad "Node.js 20.18.1 tai uudempi puuttuu: https://nodejs.org (tai: brew install node)"
fi

if command -v python3 >/dev/null && python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  ok "$(python3 -V)"
else
  bad "Python 3.11 tai uudempi puuttuu: https://www.python.org/downloads/ (tai: brew install python)"
fi

if command -v ollama >/dev/null || [ -d /Applications/Ollama.app ]; then
  ok "Ollama"
else
  bad "Ollama puuttuu: https://ollama.com (tarvitaan kalenterin viestien tulkintaan)"
fi

if [ -d "/Applications/Google Chrome.app" ]; then ok "Google Chrome"; else warn "Google Chromea ei löydy: sitä tarvitaan vain lukujärjestys-PDF:iin"; fi

if [ $FAIL -ne 0 ]; then
  echo; echo "Asenna puuttuvat ja aja tämä uudelleen."
  exit 1
fi

if [ $CHECK -eq 1 ]; then
  step "Tilanne"
  [ -d node_modules ] && ok "npm-paketit asennettu" || warn "npm-paketit puuttuvat"
  [ -x .venv/bin/python ] && ok "Python-ympäristö (.venv)" || warn "Python-ympäristö puuttuu"
  [ -f .env ] && ok ".env" || warn ".env puuttuu"
  [ -f config.toml ] && ok "config.toml" || warn "config.toml puuttuu"
  keychain_has password && ok "salasana Keychainissa" || warn "salasana puuttuu Keychainista"
  if [ -x .venv/bin/python ]; then
    MODEL=$(.venv/bin/python -c 'import tomllib,pathlib; p=pathlib.Path("config.toml"); print((tomllib.loads(p.read_text()) if p.is_file() else {}).get("ollama",{}).get("model","gemma4:12b"))')
    ollama list 2>/dev/null | grep -q "^$MODEL" && ok "Ollama-malli $MODEL" || warn "Ollama-malli $MODEL puuttuu tai Ollama ei ole käynnissä"
  fi
  echo; echo "Valmis (vain tarkistus, mitään ei muutettu)."
  exit 0
fi

step "Riippuvuudet"
npm install --no-audit --no-fund || { bad "npm install epäonnistui"; exit 1; }
[ -x .venv/bin/python ] || python3 -m venv .venv || { bad "Python-ympäristön luonti epäonnistui"; exit 1; }
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt || { bad "pip install epäonnistui"; exit 1; }
ok "paketit asennettu"

step "Wilma-tunnukset"
if [ ! -f .env ]; then
  cp .env.example .env
  read -r -p "Koulun Wilma-osoite (esim. https://koulu.inschool.fi): " TENANT
  case "$TENANT" in https://*) ;; *) bad "osoitteen pitää alkaa https://"; rm -f .env; exit 1;; esac
  read -r -p "Wilma-käyttäjätunnus: " USERNAME
  python3 - "$TENANT" "$USERNAME" <<'PY'
import pathlib, sys
tenant, user = sys.argv[1:3]
p = pathlib.Path(".env")
lines = []
for line in p.read_text(encoding="utf-8").splitlines():
    if line.startswith("WILMA_TENANT="):
        line = f"WILMA_TENANT={tenant}"
    elif line.startswith("WILMA_USERNAME="):
        line = f"WILMA_USERNAME={user}"
    lines.append(line)
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
  ok ".env luotu"
else
  ok ".env on jo olemassa, ei muuteta"
fi

if keychain_has password; then
  ok "salasana on jo Keychainissa"
else
  echo "Anna Wilma-salasana (ei näy ruudulla, tallentuu macOS:n Keychainiin):"
  security add-generic-password -U -s wilma -a password -w || { bad "salasanaa ei tallennettu"; exit 1; }
  ok "salasana tallennettu"
fi

if ! keychain_has totp-secret && ask "Onko Wilmassa kaksivaiheinen tunnistautuminen (TOTP)?"; then
  echo "Anna TOTP-avain (pitkä merkkijono, ei 6 numeron koodi):"
  security add-generic-password -U -s wilma -a totp-secret -w && ok "TOTP-avain tallennettu"
fi

[ -f config.toml ] || { cp config.example.toml config.toml; ok "config.toml luotu (omat asetukset, ei Gitissä)"; }

step "Tekoälymalli (Ollama)"
MODEL=$(.venv/bin/python -c 'import tomllib,pathlib; p=pathlib.Path("config.toml"); print((tomllib.loads(p.read_text()) if p.is_file() else {}).get("ollama",{}).get("model","gemma4:12b"))')
if ! ollama list >/dev/null 2>&1; then
  warn "Ollama ei vastaa. Käynnistä Ollama-sovellus (Ohjelmat > Ollama) ja aja tämä uudelleen."
elif ollama list | grep -q "^$MODEL"; then
  ok "malli $MODEL on ladattu"
elif ask "Ladataanko malli $MODEL nyt (n. 7,7 Gt, kestää hetken)?"; then
  ollama pull "$MODEL" && ok "malli ladattu" || warn "lataus epäonnistui, kokeile: ollama pull $MODEL"
else
  warn "Lataa malli myöhemmin: ollama pull $MODEL"
fi

step "Kirjautumisen tarkistus"
if STUDENTS=$(.venv/bin/python -m oma_wilma students --text 2>&1); then
  ok "kirjautuminen onnistui"
  echo
  echo "Luo seuraavaksi Kalenterit-sovelluksessa (iCloud) kullekin lapselle oma kalenteri:"
  echo "$STUDENTS" | awk 'NF>=2 {print "    Wilma " $2}'
else
  bad "kirjautuminen epäonnistui:"
  echo "$STUDENTS"
  exit 1
fi

step "Valmista"
cat <<'EOF'
Kun kalenterit on luotu:
  scripts/run.sh --dry-run      näyttää mitä tapahtuisi, ei kirjoita
  scripts/run.sh                vie kokeet ja viestien asiat kalenteriin
  scripts/schedule.sh on        ajo automaattisesti joka päivä klo 16
  scripts/timetable.sh          lukujärjestykset PDF:ksi
Lasten omat Google-kalenterit (valinnainen): docs/google-kalenteri.md
EOF
