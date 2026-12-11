# TS6Hambot

Verwaltungs-Bot mit Dashboard im Browser für deinen **TeamSpeak-6-Server**.

[![Version 1.3.0 beta](docs/badges/version.svg)](https://github.com/NennMichSchinken/TS6Hambot/releases)
[![Lizenz OSL-3.0](docs/badges/license.svg)](LICENSE)
[![Python 3.10+](docs/badges/python.svg)](https://www.python.org/downloads/)
[![Keine Abhängigkeiten](docs/badges/dependencies.svg)](https://docs.python.org/3/library/)
[![Getestet mit TeamSpeak 6.0.0-beta15](docs/badges/teamspeak.svg)](https://github.com/teamspeak/teamspeak6-server)

**[▶ Live-Demo](https://nennmichschinken.github.io/TS6Hambot/)** (Englisch) · 🇬🇧 [English](README.md)

<a href="docs/screenshots/overview.png"><img src="docs/screenshots/overview.png" alt="Übersicht: wer online ist, Verlauf von heute, Spieleserver" width="100%"></a>

<details>
<summary>Mehr Bilder</summary>

<br>

<table>
  <tr>
    <td width="50%"><a href="docs/screenshots/groups.png"><img src="docs/screenshots/groups.png" alt="Gruppen: wer wen verschieben, kicken und bannen darf"></a><br><sub>Gruppen: wer wen verschieben, kicken und bannen darf</sub></td>
    <td width="50%"><a href="docs/screenshots/ranks.png"><img src="docs/screenshots/ranks.png" alt="Ränge"></a><br><sub>Ränge</sub></td>
  </tr>
  <tr>
    <td width="50%"><a href="docs/screenshots/game-servers.png"><img src="docs/screenshots/game-servers.png" alt="Spieleserver"></a><br><sub>Spieleserver</sub></td>
    <td width="50%"><a href="docs/screenshots/setup.png"><img src="docs/screenshots/setup.png" alt="Einrichtung im Browser"></a><br><sub>Einrichtung im Browser</sub></td>
  </tr>
</table>

</details>

> **Beta.** Rückmeldungen und Fehler gern in den Issues.

## Was er kann

- **Dashboard** für dich und deine Freunde: wer online ist, Statistik, Aktivität
- **AFK-Mover**, **Begrüßung**, **eigene Räume** pro Person, Vorlage für neue Channels
- **Ränge** nach Online-Zeit, mit Abzeichen, eingerichtet über einen Assistenten
- **Rechte in Klartext**: was jede Gruppe darf, Rangfolge der Gruppen und wer einen Channel betreten, darin sprechen
  oder Dateien hochladen darf. Die Power-Zahlen rechnet der Bot aus
- **Spieleserver**: Status-Channel, Starten, Neustarten und Stoppen per TeamSpeak oder Dashboard
  ([Pterodactyl](https://pterodactyl.io), [Pelican](https://pelican.dev), [Kinetic](https://kineticpanel.net) oder eigenes Skript)
- **Musikbot-Regeln** und **Twitch-Meldungen**
- **Deutsch, Englisch und Türkisch**, pro Konto wählbar ([Sprache hinzufügen](#sprachen))

## Installieren

Für die Docker-Wege brauchst du einen Linux-Server (oder WSL unter Windows). Klapp die Zeile auf, die zu dir passt, und
geh die Schritte von oben nach unten durch. Jeder Kasten hat einen Knopf zum Kopieren. Wo du etwas ändern musst, steht es
dabei.

<details>
<summary><b>Ich habe noch keinen TeamSpeak-6-Server</b> · Docker, TeamSpeak und Bot zusammen</summary>

<dl><dd>

<br>

Du brauchst: [Docker](https://docs.docker.com/engine/install/) und `git`. Auszufüllen gibt es nichts, nur kopieren.

**Schritt 1: Herunterladen**

```sh
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot/install/docker
```

**Schritt 2: Geheimen Schlüssel anlegen**

Damit spricht der Bot mit deinem TeamSpeak-Server. Er bleibt in der Datei `.env`, gib ihn nicht weiter.

```sh
[ -f .env ] || (umask 077; echo "TS_API_KEY=$(openssl rand -hex 32)" > .env)
```

**Schritt 3: Starten**

```sh
docker compose up -d
```

**Schritt 4: Adresse und Einmal-Code anzeigen**

```sh
docker compose logs hambot
```

Noch nichts zu sehen? 10 Sekunden warten und noch einmal ausführen.

**Schritt 5: Admin auf deinem TeamSpeak werden**

Das zeigt ein `token=`. Verbinde dich mit TeamSpeak und gib es dort als Berechtigungsschlüssel ein.

```sh
docker compose logs teamspeak | grep token=
```

Diese Ports in der Firewall öffnen: `9987/udp` (Sprache), `30033/tcp` (Dateien), `8443/tcp` (Dashboard).

➡️ Jetzt [das Dashboard öffnen](#erster-start).

</dd></dl>

</details>

<details>
<summary><b>Mein TeamSpeak-6-Server läuft schon in Docker</b> · nur der Bot</summary>

<dl><dd>

<br>

Deine Channels, Gruppen und Nutzer bleiben. Der Bot kommt in das Docker-Netz von deinem TeamSpeak, nach außen ist also
nur das Dashboard neu offen (Port `8443`). Mach vorher eine Sicherung von deinem TeamSpeak-Server, er startet in Schritt 4
einmal neu.

**Schritt 1: Zwei Namen nachsehen**

```sh
docker ps --format 'table {{.Names}}\t{{.Networks}}\t{{.Image}}'
```

Such die Zeile mit `teamspeak6-server` und merk dir, was unter **NAMES** und **NETWORKS** steht.

<details>
<summary>Unter NETWORKS steht <code>bridge</code></summary>

<dl><dd>

<br>

Dann hast du TeamSpeak mit `docker run` gestartet. Leg einmal ein Netz an und nimm in Schritt 2 `teamspeak` als Netz:

```sh
docker network create teamspeak
```

</dd></dl>

</details>

**Schritt 2: Herunterladen und die zwei Namen eintragen**

```sh
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot/install/docker
```

✏️ **Ändere die zwei Werte**, dann ausführen:

```sh
TS_ADDRESS=name-aus-schritt-1
TS_NETWORK=netz-aus-schritt-1
```

Das speichert sie mit einem neuen geheimen Schlüssel in der Datei `.env`. Hier musst du nichts ändern:

```sh
(umask 077; cat > .env <<EOF
TS_ADDRESS=$TS_ADDRESS
TS_NETWORK=$TS_NETWORK
TS_API_KEY=$(openssl rand -hex 32)
EOF
)
```

**Schritt 3: Den Bot starten**

```sh
docker compose -f docker-compose.bot.yml up -d
```

**Schritt 4: TeamSpeak mit dem Bot verbinden**

Klapp auf, was zu dir passt. Dein TeamSpeak startet einmal neu, alle fliegen kurz raus.

<details>
<summary><b>Ich habe eine Compose-Datei</b> (unter NETWORKS stand <i>nicht</i> <code>bridge</code>)</summary>

<dl><dd>

<br>

Hier musst du nichts ändern. Das legt eine zweite Datei, `docker-compose.override.yml`, neben deine Compose-Datei und
startet TeamSpeak neu. Deine eigene Datei bleibt, wie sie ist.

```sh
. ./.env
TS_SERVICE=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.service"}}' "$TS_ADDRESS")
TS_FOLDER=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$TS_ADDRESS")
(umask 077; set -C; cat > "$TS_FOLDER/docker-compose.override.yml" <<EOF
services:
  $TS_SERVICE:
    environment:
      TSSERVER_QUERY_HTTPS_ENABLED: "1"
      TSSERVER_QUERY_HTTPS_PORT: "10443"
      TSSERVER_QUERY_HTTPS_CERT: /cert/query.pem
      TSSERVER_QUERY_HTTPS_PRIVATE_KEY: /cert/query-key.pem
      TSSERVER_QUERY_ALLOW_LIST: /cert/query_ip_allowlist.txt
      TSSERVER_QUERY_ADMIN_API_KEY: "$TS_API_KEY"
    volumes:
      - hambot-ts-cert:/cert:ro
volumes:
  hambot-ts-cert:
    external: true
EOF
) && (cd "$TS_FOLDER" && docker compose up -d)
```

Ein Fehler wie `cannot overwrite existing file` oder `No such file or directory`? Dann wurde nichts geändert. Trag die
Zeilen selbst ein:

<details>
<summary>Zeilen von Hand eintragen (auch für Portainer oder wenn du mit <code>-f</code> startest)</summary>

<dl><dd>

<br>

Trag das in deine Compose-Datei ein und starte sie neu. Der Schlüssel steht in der `.env` vom Bot (`cat .env`).

```yaml
services:
  teamspeak:                  # der Name deines TS-Dienstes
    environment:
      TSSERVER_QUERY_HTTPS_ENABLED: "1"
      TSSERVER_QUERY_HTTPS_PORT: "10443"
      TSSERVER_QUERY_HTTPS_CERT: /cert/query.pem
      TSSERVER_QUERY_HTTPS_PRIVATE_KEY: /cert/query-key.pem
      TSSERVER_QUERY_ALLOW_LIST: /cert/query_ip_allowlist.txt
      TSSERVER_QUERY_ADMIN_API_KEY: "TS_API_KEY aus der .env vom Bot"
    volumes:
      - hambot-ts-cert:/cert:ro
volumes:
  hambot-ts-cert:
    external: true
```

</dd></dl>

</details>

</dd></dl>

</details>

<details>
<summary><b>Ich nutze <code>docker run</code></b> (unter NETWORKS stand <code>bridge</code>)</summary>

<dl><dd>

<br>

Das startet einen neuen Container mit den Daten vom alten. Der alte bleibt, bis du ihn löschst.

✏️ Hatte dein alter Befehl andere Ports oder mehr Optionen? Dann ändere sie hier auch.

```sh
. ./.env
docker stop "$TS_ADDRESS" && docker rename "$TS_ADDRESS" "$TS_ADDRESS-old"
docker run -d --name "$TS_ADDRESS" --network "$TS_NETWORK" --volumes-from "$TS_ADDRESS-old" \
  --restart unless-stopped -p 9987:9987/udp -p 30033:30033 \
  -e TSSERVER_LICENSE_ACCEPTED=accept \
  -e TSSERVER_QUERY_HTTPS_ENABLED=1 -e TSSERVER_QUERY_HTTPS_PORT=10443 \
  -e TSSERVER_QUERY_HTTPS_CERT=/cert/query.pem -e TSSERVER_QUERY_HTTPS_PRIVATE_KEY=/cert/query-key.pem \
  -e TSSERVER_QUERY_ALLOW_LIST=/cert/query_ip_allowlist.txt \
  -e TSSERVER_QUERY_ADMIN_API_KEY="$TS_API_KEY" \
  -v hambot-ts-cert:/cert:ro \
  "$(docker inspect -f '{{.Config.Image}}' "$TS_ADDRESS-old")"
```

Sind alle Channels und Nutzer da? Dann lösch den alten Container. Die Daten bleiben, der neue nutzt sie:

```sh
. ./.env
docker rm "$TS_ADDRESS-old"
```

Stimmt etwas nicht? So kommt der alte zurück:

```sh
. ./.env
docker rm -f "$TS_ADDRESS" && docker rename "$TS_ADDRESS-old" "$TS_ADDRESS" && docker start "$TS_ADDRESS"
```

Wenn du TeamSpeak später updatest, mach es genauso: den alten Container umbenennen, den neuen mit `--volumes-from` und
allen Optionen von oben starten, nachsehen, dann den alten löschen.

</dd></dl>

</details>

**Schritt 5: Adresse und Einmal-Code anzeigen**

```sh
docker compose -f docker-compose.bot.yml logs hambot
```

Steht unten `Connected to the TS server`, bist du fertig. Das kann eine Minute dauern, führ es einfach noch einmal aus.

➡️ Jetzt [das Dashboard öffnen](#erster-start).

<details>
<summary>Ich hatte eigene Adressen in der Allowlist von TeamSpeak</summary>

<dl><dd>

<br>

TeamSpeak liest jetzt die Allowlist, um die sich der Bot kümmert. Der Bot ändert darin nur seine eigene Zeile. Deine
trägst du so ein:

✏️ **Ändere die Adresse**, dann in `install/docker` ausführen:

```sh
docker compose -f docker-compose.bot.yml exec hambot sh -c 'echo 203.0.113.7 >> /cert/query_ip_allowlist.txt'
```

</dd></dl>

</details>

<details>
<summary>Den Bot wieder entfernen</summary>

<dl><dd>

<br>

Nimm zuerst die Zeilen aus Schritt 4 aus deinem TeamSpeak heraus und starte es neu (mit Compose-Datei:
`docker-compose.override.yml` löschen, dann `docker compose up -d`). Lösch erst danach den Bot, sonst startet TeamSpeak nicht mehr. Das löscht auch die Einstellungen und Online-Zeiten
vom Bot:

```sh
docker compose -f docker-compose.bot.yml down -v
```

</dd></dl>

</details>

</dd></dl>

</details>

<details>
<summary><b>Ich habe ein Panel</b> · Pterodactyl oder Pelican</summary>

<dl><dd>

<br>

**Schritt 1:** [`egg-ts6hambot.json`](install/pterodactyl/egg-ts6hambot.json) öffnen und auf *Download raw file* klicken.

**Schritt 2:** Im Admin-Bereich deines Panels importieren (Pterodactyl: *Nests → Import Egg*, Pelican: *Eggs → Import*).

**Schritt 3:** Mit dem Egg **TS6Hambot** einen Server anlegen. Ändern musst du nichts, das Dashboard nimmt den Port von
diesem Server.

**Schritt 4:** Starten. Adresse und Einmal-Code stehen in der Konsole.

➡️ Jetzt [das Dashboard öffnen](#erster-start). Die Einrichtung zeigt, wie du deinen TeamSpeak-Server verbindest.

</dd></dl>

</details>

<details>
<summary><b>Ohne Docker</b> · Python unter Linux oder Windows</summary>

<dl><dd>

<br>

Du brauchst: [Python 3.10 oder neuer](https://www.python.org/downloads/) und [`git`](https://git-scm.com/downloads). Mehr
musst du nicht installieren.

**Linux**

```sh
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot
python3 start.py
```

**Windows** (PowerShell)

```powershell
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot
python start.py
```

Adresse und Einmal-Code stehen im selben Fenster. Der Bot läuft, solange das Fenster offen ist.

➡️ Jetzt [das Dashboard öffnen](#erster-start). Die Einrichtung zeigt, wie du deinen TeamSpeak-Server verbindest.

</dd></dl>

</details>

> [!NOTE]
> Getestet mit dem TeamSpeak-6-Server **6.0.0-beta15**, 6.0.0-beta14 geht auch. Wir empfehlen beta15, es behebt Abstürze,
> die jemand von außen auslösen konnte. Mach vor dem Update eine Sicherung von deinem TeamSpeak-Server: Eine ältere
> Version startet mit der neuen Datenbank nicht mehr.

## Erster Start

1. Öffne die Adresse aus der Konsole, z. B. `https://deine-Server-IP:8443`.
2. Der Browser warnt einmal, weil der Bot sein Zertifikat selbst ausstellt. Vergleich den Fingerabdruck mit dem in der
   Konsole, dann weiter.
3. Melde dich als `admin` mit dem Einmal-Code an. Er gilt 24 Stunden.
4. Folge der Einrichtung im Browser: Sprache, eigenes Passwort, TeamSpeak-Server, Funktionen. Fertig!

<details>
<summary>Passwort vergessen?</summary>

<dl><dd>

<br>

Du bekommst einen neuen Einmal-Code. Mit Docker, in `install/docker`:

```sh
docker compose exec hambot reset-password admin
```

Nur der Bot in Docker:

```sh
docker compose -f docker-compose.bot.yml exec hambot reset-password admin
```

Mit Panel oder Python in die Konsole vom Bot eintippen:

```
reset-password admin
```

Oder lass dir den Code per TeamSpeak schicken, wenn dein Konto verknüpft ist (*Mein Konto → Mit TeamSpeak verknüpfen*).

</dd></dl>

</details>

## Updates

Der Bot sieht einmal am Tag auf GitHub nach und sagt im Dashboard Bescheid, wenn es eine neue Version gibt
(*Verwaltung → Verbindung*, abschaltbar). Deine Einstellungen und Daten bleiben. Bevor eine neue Version startet, kopiert
der Bot sie nach `backups/`.

<details>
<summary>So geht das Update</summary>

<dl><dd>

<br>

**Docker, TeamSpeak und Bot zusammen** (in `install/docker`)

```sh
git pull && docker compose up -d --build
```

**Docker, nur der Bot** (in `install/docker`)

```sh
git pull && docker compose -f docker-compose.bot.yml up -d --build
```

**Pterodactyl / Pelican:** *Automatically update* unter *Startup* auf 1 stellen, dann den Server neu starten.

**Python:** Bot stoppen, dann in seinem Ordner `git pull` und wieder starten.

Du kommst von 1.0.0? Der Bot stellt die alten deutschen Namen selbst um. Das Pterodactyl-Egg einmal neu importieren.

</dd></dl>

</details>

## Deine Daten und Sicherheit

Passwörter werden nur als PBKDF2-Hash gespeichert. Das Dashboard läuft nur mit https, und zu viele falsche Anmeldungen
werden gesperrt.

<details>
<summary>Wo liegen meine Daten?</summary>

<br>

| Datei | Inhalt |
|---|---|
| `manage.json` | Einstellungen, Konten, API-Keys |
| `data.json` | Online-Zeiten, Ränge, offene Räume |
| `web_cert.pem`, `web_key.pem` | Zertifikat des Dashboards |
| `backups/` | Kopien vor Updates (die 5 neuesten) |

- Bei Docker liegen sie im Volume `hambot-data`, sonst im Ordner vom Bot.
- Nur der Benutzer des Bots kann diese Dateien lesen, sie stehen in `.gitignore`. Updates fassen sie nicht an.
- Das Dashboard braucht TLS 1.2 oder neuer und hat eine strenge Content Security Policy. Die Anmeldung ist pro Adresse
  und pro Konto gebremst.

</details>

## Sprachen

Im Code stehen die englischen Texte, Deutsch liegt in `languages/de.json` und Türkisch (von
[Kaan Baha Sever](https://github.com/KaanBahaSever)) in `languages/tr.json`.
Deine fehlt? Du kannst sie hinzufügen.

<details>
<summary>Sprache hinzufügen</summary>

<br>

```sh
python tools/languages.py fr
```

Das legt `languages/fr.json` an: oben eine kurze Anleitung, darunter alle Texte nach Seiten gruppiert (Menü, Channel,
Gruppen, Gameserver, …), die Übersetzungen untereinander in einer Spalte:

```json
  "Menu, page frame and sign-in": {
    "Save":                                             "Enregistrer",
    "Turn on {name}":                                   "",
```

Die Übersetzung kommt rechts zwischen die leeren Anführungszeichen, das Englische links bleibt. `{Platzhalter}` wie
`{name}` und HTML wie `<b>…</b>` stehen lassen, sie dürfen im Satz woanders stehen. Im Text typografische
Anführungszeichen wie ’ „ “ « » nehmen, gerade `'` und `"` nur dort, wo das Englische sie hat; eine Übersetzung, die
nicht passt, erscheint auf Englisch. Leere Anführungszeichen zeigen den englischen Text, man kann also Stück für Stück
übersetzen. Ein erneuter Aufruf zählt pro Seite, was noch fehlt, und zeigt, wo ein Komma oder Anführungszeichen
fehlt. Bot neu starten, dann unter *Mein Konto* die Sprache wählen. Pull Requests willkommen.

Das gilt für die Python-Installation. Bei Docker und beim Auto-Update auf Pterodactyl ersetzen Updates den Ordner
`languages`, eine selbst hineingelegte Datei ist nach dem nächsten Update weg. Schick sie wie unten beschrieben ein,
dann kommt sie mit dem nächsten Update für alle.

**Übersetzen ohne Python**

1. [`languages/template.json`](https://github.com/NennMichSchinken/TS6Hambot/blob/main/languages/template.json) öffnen und auf *Download raw file* klicken.
2. Die Datei nach dem Code der Sprache umbenennen, z. B. `fr.json`.
3. Mit einem einfachen Texteditor öffnen (Editor, Notepad++, VS Code, nicht Word), bei `_name` den Namen der Sprache
   eintragen und die Übersetzungen zwischen die leeren Anführungszeichen schreiben.
4. Die Datei als [Issue](https://github.com/NennMichSchinken/TS6Hambot/issues) oder Pull Request schicken. Mit dem
   nächsten Update bekommen alle die neue Sprache.

</details>

## Design für den TeamSpeak-Client

[Hambot Aurora](theme/) ist ein Theme für den TeamSpeak-6-Client im Stil des Dashboards: dunkle Flächen, das
Punkteraster und eine sanfte Aurora in 13 Akzentfarben. Es funktioniert auch ohne den Bot. Lade
`hambot-aurora-theme.zip` aus der [neuesten Release](https://github.com/NennMichSchinken/TS6Hambot/releases/latest)
herunter, die Schritte und mehr Bilder stehen auf der [Seite des Themes](theme/README.md) (englisch). Es gibt drei
Versionen: Default mit den Punkten hinter dem Chat, Fullscreen, bei dem Channelbaum und Chat wie eine Fläche wirken,
und Everywhere für das ganze Fenster.

[![TeamSpeak 6 mit Hambot Aurora in Pink](theme/images/chat.png)](theme/README.md)

## Lizenz

[Open Software License 3.0](LICENSE) (OSL-3.0). Schriften: Inter und Inter Tight, SIL Open Font License
(`hambot/web/static/fonts`).
