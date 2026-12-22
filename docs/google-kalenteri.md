# Lasten Google-kalenterit

Kokeet ja koulun viestit voi viedä myös lasten puhelimien kalenteriin ilman, että lasten tiliin tai sähköpostiin
tarvitsee antaa pääsyä kenellekään. Kalenterit omistaa Google Cloudin **palvelutili**. Jokainen kalenteri `Wilma <etunimi>`
jaetaan vain katseluoikeudella lapsen omalle Gmail-osoitteelle (ja halutessasi sinulle muokkausoikeudella). Lapsen tilille
ei tarvita salasanaa eikä avainta, osoite on vain jaon vastaanottaja.

Vienti toimii iCloud-viennin rinnalla: oma iCloud-kalenterisi päivittyy kuten ennenkin, ja samat tapahtumat peilataan
lapsille. Vain `config.toml`:in `[google.children]`-listan lapset peilataan.

## Kertaluontoinen asennus

Tarvitset Google-tilin (oma tilisi käy) ja noin 10 minuuttia. Kaikki on ilmaista. Pidä sama projekti valittuna ylhäällä
koko ajan (nimi näkyy Google Cloud -logon vieressä).

1. **Projekti.** Jos sinulla ei ole Google Cloud -projektia, luo se: https://console.cloud.google.com/projectcreate
   (nimi vapaa, esim. `wilma`). Ensimmäisellä kerralla Google pyytää hyväksymään ehdot.
2. **Ota Calendar API käyttöön:** https://console.cloud.google.com/apis/library/calendar-json.googleapis.com ja paina **Enable**.
   Tämä on eri asia kuin IAM: hakutuloksen "Identity and Access Management (IAM) API" ei auta eikä sitä tarvita. Ilman tätä
   vienti päättyy virheeseen `403 ... Google Calendar API has not been used in project ... or it is disabled`. Jos otit sen
   juuri käyttöön, odota pari minuuttia.
3. **Luo palvelutili:** https://console.cloud.google.com/iam-admin/serviceaccounts/create. Anna nimeksi esim.
   `wilma-kalenteri`, paina **Create and continue**, älä valitse rooleja (**Continue**) ja paina **Done**.
   (Valikossa tämä on *IAM & Admin > Service Accounts*. Jos IAM & Admin ei näy valikossa, käytä yllä olevaa linkkiä
   tai valikon kohtaa *View all products*.)
4. **Luo avain:** avaa https://console.cloud.google.com/iam-admin/serviceaccounts, klikkaa luomaasi palvelutiliä,
   välilehti **Keys** > **Add key** > **Create new key** > **JSON** > **Create**. Tiedosto latautuu koneelle
   (`~/Downloads/<projekti>-<tunniste>.json`).
   Jos Google sanoo "Service account key creation is disabled", organisaatiosi käytäntö estää avaimet; tämä työkalu
   tarvitsee avaimen, eikä sitä voi ohittaa.
5. **Tallenna avain Keychainiin ja poista ladattu tiedosto:**

   ```
   security add-generic-password -U -s wilma -a google-service-account -w "$(cat ~/Downloads/<avain>.json)"
   rm ~/Downloads/<avain>.json
   ```

   (Vaihtoehto: `GOOGLE_SERVICE_ACCOUNT_FILE=/polku/avain.json`; älä laita avainta projektikansioon.)
6. **Aseta `config.toml`:iin** (ei Gitissä; mallipohja `config.example.toml`):

   ```
   [google]
   owner_email = "oma@osoite"        # valinnainen: sinä näet myös kalenterit
   [google.children]
   Etunimi = "lapsen@gmail.com"      # sama etunimi kuin iCloud-kalenterissa "Wilma Etunimi"
   ```
7. **Asenna paketit:** `.venv/bin/pip install -r requirements.txt`

## Kokeilu

```
.venv/bin/python -m oma_wilma google-test --dry-run     näyttää, mitä tehtäisiin
.venv/bin/python -m oma_wilma google-test               24.12. 🎅Joulupukki tulee tänään kunkin lapsen kalenteriin
.venv/bin/python -m oma_wilma remove-event <tunniste>   poistaa testimerkinnän (tunniste tulostuu ajossa)
```

## Kalenteri lapsen puhelimeen

Kalenteri on jaettu lapsen Google-tilille, mutta **lapsen tili tilaa sen vasta itse**. Sitä ei voi tehdä lapsen puolesta, eikä
alle 13-vuotiaan tilillä selaimen Kalenteri toimi (Google sanoo, ettei ikä riitä), joten tilaus tehdään lapsen puhelimella:

1. **Kalenterisovellus.** Puhelimessa pitää olla kalenterisovellus, joka näyttää lapsen Google-tilin kalenterit: Google Kalenteri
   tai esim. Samsung Calendar. Jos Google Kalenteria ei löydy Family Linkistä (Hallinta > Sovellukset) eikä asennettavaksi,
   Samsung Calendar riittää.
2. **Synkronointi päälle:** Asetukset > Tilit > lapsen Google-tili > Tilin synkronointi > **Kalenteri**, ja "Synkronoi nyt".
3. **Kalenteri näkyviin:** avaa kalenterisovelluksen valikosta kalenterilista (Samsung Calendar: *Hallitse kalentereita*) ja ota
   `Wilma <etunimi>` käyttöön lapsen tilin alta. Jos sitä ei ole listassa, avaa lapsen Gmailissa Googlen jakoilmoitus tai napauta
   lapsen puhelimessa tätä linkkiä (Google Kalenteri -sovellus tilaa sen): `https://calendar.google.com/calendar/r?cid=<kalenterin tunnus>`.
   Tunnus on tiedostossa `data/google_state.json`.
4. Tee tämä kerran per lapsi. Sen jälkeen uudet tapahtumat tulevat itsestään.

Älä kirjaudu lapsen tilille selaimessa omalla koneellasi tämän takia, ja jos avasit linkin omalla tililläsi, kalenteri tuli sinun
listaasi: poista tilaus Kalenterin asetuksista (*Poista tilaus*), sisältö säilyy lapsella. Jos et halua kalentereita lainkaan omalle tilillesi,
jätä `owner_email` tyhjäksi.

**Muistutukset:** tapahtumiin kirjoitetaan muistutukset (esim. edellisenä iltana klo 18), mutta Google voi käyttää
jaetussa kalenterissa katselijan omaa oletusilmoitusta. Jos testimerkinnän muistutus ei ilmesty lapsen puhelimeen, aseta
Kalenteri-sovelluksessa kalenterille `Wilma <etunimi>` oletusilmoitus (Asetukset > kalenteri > Ilmoitukset).

## Hyvä tietää

- Tila on tiedostossa `data/google_state.json` (ei Gitissä): mitkä kalenterit ja tapahtumat työkalu on luonut. Älä poista sitä,
  muuten seuraava ajo yrittää luoda kalenterit uudelleen.
- Tapahtuman tunniste Googlessa on sama kuin työkalun oma, joten toisto ei tuplaa.
- Kirjoitus kohdistuu vain kalentereihin, jotka työkalu on itse luonut ja joiden nimi alkaa `Wilma `.
