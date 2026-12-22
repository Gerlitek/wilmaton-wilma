# Lasten Google-kalenterit

Kokeet ja koulun viestit voi viedä myös lasten puhelimien kalenteriin ilman, että lasten tiliin tai sähköpostiin
tarvitsee antaa pääsyä kenellekään. Kalenterit omistaa Google Cloudin **palvelutili**. Jokainen kalenteri `Wilma <etunimi>`
jaetaan vain katseluoikeudella lapsen omalle Gmail-osoitteelle (ja halutessasi sinulle muokkausoikeudella). Lapsen tilille
ei tarvita salasanaa eikä avainta, osoite on vain jaon vastaanottaja.

Vienti toimii iCloud-viennin rinnalla: oma iCloud-kalenterisi päivittyy kuten ennenkin, ja samat tapahtumat peilataan
lapsille. Vain `config.toml`:in `[google.children]`-listan lapset peilataan.

## Kertaluontoinen asennus

1. Luo projekti osoitteessa console.cloud.google.com ja ota käyttöön **Google Calendar API** (APIs & Services > Library).
2. IAM & Admin > Service Accounts > **Create service account** (esim. `wilma-kalenteri`, ei rooleja).
3. Avaa palvelutili > Keys > Add key > **JSON**. Tiedosto ladataan koneelle.
4. Tallenna avain Keychainiin ja poista ladattu tiedosto:

   ```
   security add-generic-password -s wilma -a google-service-account -w "$(cat ~/Downloads/<avain>.json)"
   rm ~/Downloads/<avain>.json
   ```

   (Vaihtoehto: `GOOGLE_SERVICE_ACCOUNT_FILE=/polku/avain.json`; älä laita avainta projektikansioon.)
5. `config.toml`:iin (ei Gitissä):

   ```
   [google]
   owner_email = "oma@osoite"        # valinnainen
   [google.children]
   Etunimi = "lapsen@gmail.com"      # sama etunimi kuin iCloud-kalenterissa "Wilma Etunimi"
   ```
6. `.venv/bin/pip install -r requirements.txt`

## Kokeilu

```
.venv/bin/python -m oma_wilma google-test --dry-run     näyttää, mitä tehtäisiin
.venv/bin/python -m oma_wilma google-test               24.12. 🎅Joulupukki tulee tänään kunkin lapsen kalenteriin
.venv/bin/python -m oma_wilma remove-event <tunniste>   poistaa testimerkinnän (tunniste tulostuu ajossa)
```

Kalenterin luonti jakaa kalenterin, ja Google lähettää lapsen Gmailiin ilmoituksen. Kuluttajatilillä kalenteri tulee
puhelimen Kalenteri-sovellukseen, kun jaon hyväksyy (ilmoituksen linkistä tai Kalenteri-sovelluksen asetuksista), mikä onnistuu
Family Linkin rajoituksilla. Tee se kerran kummankin lapsen puhelimella.

**Muistutukset:** tapahtumiin kirjoitetaan muistutukset (esim. edellisenä iltana klo 18), mutta Google voi käyttää
jaetussa kalenterissa katselijan omaa oletusilmoitusta. Jos testimerkinnän muistutus ei ilmesty lapsen puhelimeen, aseta
Kalenteri-sovelluksessa kalenterille `Wilma <etunimi>` oletusilmoitus (Asetukset > kalenteri > Ilmoitukset).

## Hyvä tietää

- Tila on tiedostossa `data/google_state.json` (ei Gitissä): mitkä kalenterit ja tapahtumat työkalu on luonut. Älä poista sitä,
  muuten seuraava ajo yrittää luoda kalenterit uudelleen.
- Tapahtuman tunniste Googlessa on sama kuin työkalun oma, joten toisto ei tuplaa.
- Kirjoitus kohdistuu vain kalentereihin, jotka työkalu on itse luonut ja joiden nimi alkaa `Wilma `.
