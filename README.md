# Wilmaton Wilma

**Wilma ilman Wilmaa.** Kokeet ja opettajien viesteissä kerrotut päivät menevät kalenteriin omia aikojaan, ja lasten
lukujärjestykset tulostuvat jääkaapin oveen. Wilmaa tarvitsee avata vähemmän, eikä "ensi viikolla luistelu, ota luistimet"
huku enää viestien sekaan.

> *In English:* a small macOS tool for parents of Finnish schoolchildren. It reads Wilma (the school messaging system), puts exams and
> dates from teachers' messages into calendars (yours, and optionally your children's own, without access to their accounts or mail)
> and prints each child's weekly timetable as a colouring page, filled in automatically from the timetable in Wilma. Messages are interpreted by a local model and never leave your
> machine. Unofficial, not affiliated with Visma. The docs are in Finnish.

```mermaid
flowchart LR
    W["Wilma&emsp;&emsp;<br/>kokeet, viestit&emsp;&emsp;<br/>ja lukujärjestys&emsp;&emsp;"]
    T["Wilmaton Wilma&emsp;&emsp;<br/>ajaa itsestään&emsp;&emsp;<br/>joka päivä&emsp;&emsp;"]
    O["Ollama&emsp;&emsp;<br/>tulkitsee viestit&emsp;&emsp;<br/>ilman internetiä&emsp;&emsp;"]
    P["Lukujärjestys&emsp;&emsp;<br/>täyttyy automaattisesti&emsp;&emsp;<br/>Wilman tunneista&emsp;&emsp;"]
    C["Lasten kalenteri&emsp;&emsp;<br/>kokeet ja poikkeavat menot,&emsp;&emsp;<br/>esim. ulkoliikuntaa, ota maila&emsp;&emsp;"]
    V["Vanhempien kalenteri&emsp;&emsp;<br/>kokeet ja viesteistä&emsp;&emsp;<br/>tehdyt tapahtumat&emsp;&emsp;"]
    W --> T
    T <--> O
    T --> P
    T --> C
    T --> V
```

## Mitä saat

**📅 Kokeet ja viestit kalenteriin.** Yksi kalenteri lasta kohden, ja jokaiselle asialle oma emoji ja muistutus:

| Kalenterissa näkyy | Muistutus |
|---|---|
| `📝Koe: Matematiikka – Murtoluvut` | 2 pv ennen |
| `🎽Luistelu: luistimet` | edellisenä iltana |
| `📸Kuvaus`, `🚌 Retki`, `📌 Tapahtuma` | edellisenä iltana |
| `👪Vanhempainilta` | 3 pv ja 1 pv ennen |
| `ℹ️Tiedoksi: ulkopuolisen järjestäjän tilaisuus` | ei |

- Pelkkä "ensi viikolla" liikunnasta sijoitetaan lapsen lukujärjestyksen liikuntapäiville.
- Usealle sisarukselle tullut sama viesti käsitellään vain kerran.
- Tekoäly erehtyy joskus (`⚠️` = epäselvä), joten tarkista tärkeät asiat alkuperäisestä viestistä.

**📱 Lasten omiin puhelimiin.** Jos lapsilla on oma puhelin ja Google-tili (esim. Family Link), samat merkinnät peilataan heidän
omaan kalenteriinsa **ilman pääsyä heidän tiliinsä tai postiinsa**. Kalenterit omistaa Google Cloudin palvelutili, ja kukin
`Wilma <etunimi>` jaetaan vain katseluoikeudella lapsen osoitteelle. Googlelle menevät vain tapahtumien otsikot ja kuvaukset
(esim. "Koe: Matematiikka"), ei viestien alkuperäistä tekstiä. Asennus ja lasten puhelinten vaiheet:
**[docs/google-kalenteri.md](docs/google-kalenteri.md)**.

**🖨️ Tulostettava lukujärjestys, täytettynä automaattisesti.** Tunnit haetaan suoraan Wilmasta, joten ensi viikon
lukujärjestystä ei kirjoiteta käsin: yksi komento tekee jokaiselle lapselle valmiin A4:n, jossa on lapsen oikeat tunnit ja
poikkeukset. Sivulla on nimi isolla ja mustavalkoinen kuva väritettäväksi (teemat `green`: palikkamaailma, `heart`: sydämet ja
yksisarviset). Halutessasi mukaan 👕🩳 liikuntatunnit, 🍎 välipalapäivät, ☀️/🌙 aikainen vai myöhäinen aamu ja ruokailu.

Kalenteri ja lukujärjestys toimivat erikseen, joten voit ottaa käyttöön vain toisen. Lasten Google-kalenterit ovat valinnainen lisä.

## Periaatteet

- **Paikallinen ensin.** Viestit tulkitsee omalla koneellasi pyörivä [Ollama](https://ollama.com), eikä viestin teksti lähde koneelta.
  Wilmaa vain luetaan.
- **Pienin mahdollinen oikeus.** Kalenteriin kirjoitetaan vain `Wilma `-alkuisiin kalentereihin. Google-palvelutilillä ei ole yhtään
  IAM-roolia: se saa oikeuden vain niihin kalentereihin, jotka se itse luo. Salasanat ja avain ovat macOS:n Keychainissa.
- **Ei väärän lapsen kalenteriin.** Jokainen tapahtuma tarkistetaan oikean lapsen kalenteriin ennen kirjoitusta, ja epäselvässä
  tapauksessa ajo keskeytyy ennen kuin mitään kirjoitetaan.
- **Toisto ei tuplaa.** Tapahtuman tunniste on oppilas, laji ja päivä, joten ajo voi pyöriä päivittäin turvallisesti.
- **Testattu ilman ulkoisia palveluita.** Testit eivät koske Wilmaan, kalentereihin, Ollamaan, Googleen eikä Chromeen.

## Kenelle tämä on

Tämä on tehty vanhemmalle, joka on kotonaan komentorivillä eikä pelkää ajaa muutamaa komentoa. Se ei ole asenna-ja-klikkaa-sovellus.

- **Tarvitset:** Macin (macOS), terminaalin käytön perusteet, Wilma-tunnukset, [Node.js](https://nodejs.org):n (20.18.1+), Pythonin (3.11+) ja
  [Ollaman](https://ollama.com). Viestien tulkintamalli vie 7,7 Gt levyä, ja muistia kannattaa olla vähintään 16 Gt.
- **Aikaa:** perusasennus noin 15 minuuttia (mallin lataus on pisin vaihe). Kalenteri ja lukujärjestys toimivat sen jälkeen itsestään.
- **Vaativampi lisä:** lasten omat Google-kalenterit vaativat kertaluontoisen asennuksen Google Cloud Consolessa, noin tunnin työn.
  Ne ovat valinnaiset, eikä muu työkalu tarvitse niitä.

## Asennus

Ohjattu asennus tarkistaa vaatimukset, asentaa riippuvuudet, kysyy Wilma-tunnukset (salasana menee Keychainiin) ja tarkistaa
kirjautumisen. Sen voi ajaa uudelleen turvallisesti: jo tehdyt vaiheet ohitetaan.

```
git clone https://github.com/Gerlitek/wilmaton-wilma.git && cd wilmaton-wilma
scripts/setup.sh              ohjattu asennus
scripts/setup.sh --check      vain tarkistaa tilanteen, ei muuta mitään
```

<details>
<summary>Asennus käsin</summary>

```
npm install
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                # täytä WILMA_TENANT ja WILMA_USERNAME
cp config.example.toml config.toml  # omat asetukset
security add-generic-password -s wilma -a password -w          # salasana Keychainiin (kysyy arvon)
security add-generic-password -s wilma -a totp-secret -w       # vain kaksivaiheisella; avain, ei 6 numeron koodi
.venv/bin/python -m oma_wilma check                            # toimiiko kirjautuminen
```

</details>

### Kalenteri

1. Asenna [Ollama](https://ollama.com) ja lataa malli (`scripts/setup.sh` tarjoaa latausta; käsin: `ollama pull gemma4:12b`, 7,7 Gt, testattu 16 Gt:n muistilla).
2. Luo Kalenterit-sovelluksessa (iCloud) jokaiselle lapselle kalenteri `Wilma <etunimi>`.
3. Kokeile ja ota käyttöön:

```
scripts/run.sh --dry-run      näyttää mitä tapahtuisi, ei kirjoita
scripts/run.sh                vie kokeet ja viestien asiat kalenteriin
scripts/schedule.sh on        ajo automaattisesti joka päivä klo 16 (off: pois)
```

Ajastuksen toiminta, loki ja kellonajan vaihto: [docs/tekninen.md](docs/tekninen.md#ajastus). Wilmaa vain luetaan, mutta
**viestin avaaminen voi merkitä sen luetuksi**.

**Lasten Google-kalenterit (valinnainen):** lisää `config.toml`:iin lasten osoitteet (ei Gitissä) ja tee kertaluontoinen asennus
Google Cloud Consolessa (projekti, Calendar API ja palvelutili avaimineen, suorat linkit ohjeessa):

```
[google.children]                  # etunimi = lapsen osoite
Kiia = "kiia@example.com"
```

Sen jälkeen `scripts/run.sh` peilaa samat tapahtumat myös lasten kalentereihin. Kokeile ensin testimerkinnällä:
`.venv/bin/python -m oma_wilma google-test --dry-run`. Koko ohje: **[docs/google-kalenteri.md](docs/google-kalenteri.md)**.

### Lukujärjestys

Asenna Google Chrome (PDF tehdään sillä). Aseta `config.toml`:iin koulun ruokatauko, esim. `[timetable] lunch = "11:00-11:30"`.

```
scripts/timetable.sh                                                              pelkät tunnit
scripts/timetable.sh --theme heart --meals --pe-emoji --start-emoji --snack wed   merkkien kanssa
```

PDF:t tulevat kansioon `data/lukujarjestykset/`. Kaikki valinnat: **[docs/lukujarjestys.md](docs/lukujarjestys.md)**.

## Hyvä tietää

**Epävirallinen työkalu**, ei liity Vismaan. Wilman käyttöehtoja ei ole varmistettu tälle käytölle: käytä omalla
vastuullasi, omilla tunnuksillasi ja vain omien lasten tietoihin.

Komennot, asetukset, toimintaperiaate ja kehitys: **[docs/tekninen.md](docs/tekninen.md)**.

## Lisenssi

[MIT](LICENSE). Wilma-haun tekee [wilmai](https://github.com/aikarjal/wilmai) (`@wilm-ai/wilma-cli`, MIT, © Wilm.ai), joka asennetaan
npm-riippuvuutena eikä sisälly tähän repoon.
