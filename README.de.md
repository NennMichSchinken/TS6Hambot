# TS6Hambot

Verwaltungs-Bot mit Dashboard im Browser für deinen **TeamSpeak-6-Server**.

[![Version 1.3.0 beta](docs/badges/version.svg)](https://github.com/NennMichSchinken/TS6Hambot/releases)
[![Lizenz OSL-3.0](docs/badges/license.svg)](LICENSE)
[![Python 3.10+](docs/badges/python.svg)](https://www.python.org/downloads/)
[![Keine Abhängigkeiten](docs/badges/dependencies.svg)](https://docs.python.org/3/library/)
[![Getestet mit TeamSpeak 6.0.0-beta15](docs/badges/teamspeak.svg)](https://github.com/teamspeak/teamspeak6-server)

**[▶ Live-Demo](https://nennmichschinken.github.io/TS6Hambot/)** (Englisch) · 🇬🇧 [English](README.md)

<a href="docs/screenshots/overview.png"><img src="docs/screenshots/overview.png" alt="Übersicht: wer online ist, Verlauf von heute, Spieleserver" width="100%"></a>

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

Du brauchst einen [TeamSpeak-6-Server](https://github.com/teamspeak/teamspeak6-server) mit eingeschalteter Web Query. Ein Weg reicht.

**TeamSpeak-Version:** TS6Hambot 1.3.0 ist mit dem TeamSpeak-6-Server **6.0.0-beta15** getestet, 6.0.0-beta14 geht auch.
Wir empfehlen beta15: Es behebt Abstürze, die jemand von außen auslösen konnte, und Antworten der Web Query, die manchmal
ohne Daten ankamen. Mach vor dem Update eine Sicherung von deinem TS-Server: Eine ältere Version startet mit der neuen
Datenbank nicht mehr.

### Docker Compose (TeamSpeak und Bot zusammen)

```sh
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot/install/docker
cp .env.example .env          # dort einen zufälligen TS_API_KEY eintragen, steht in der Datei
docker compose up -d
docker compose logs hambot    # oben stehen Adresse und Einmal-Code
```

### Docker, nur der Bot (dein TeamSpeak läuft schon in Docker)

Dein TS-Server bleibt, wie er ist. Der Bot kommt in sein Docker-Netz, die Web Query muss also nicht nach außen offen sein.

1. Dateien holen und Einstellungen anlegen:
   ```sh
   git clone https://github.com/NennMichSchinken/TS6Hambot.git
   cd TS6Hambot/install/docker
   cp bot.env.example .env && chmod 600 .env   # TS_NETWORK, TS_ADDRESS und TS_API_KEY eintragen, steht in der Datei
   ```
   `TS_NETWORK` hängt davon ab, wie du deinen TS-Server startest:
   - **mit `docker compose`:** das Netz dieses Projekts, meist `<ordner>_default` (`docker network ls` zeigt sie)
   - **mit `docker run`:** einmal eins anlegen mit `docker network create teamspeak`, dann `TS_NETWORK=teamspeak`

   `TS_ADDRESS` ist der Name deines TS-Containers oder -Dienstes, `docker ps` zeigt ihn unter NAMES.
2. Den Bot starten. Er legt das Zertifikat für die Web Query im Volume `hambot-ts-cert` an:
   ```sh
   docker compose -f docker-compose.bot.yml up -d
   docker compose -f docker-compose.bot.yml logs hambot   # oben stehen Adresse und Einmal-Code
   ```
3. Die Web Query deines TS-Servers mit diesem Zertifikat einschalten, dann den TS-Server neu starten.

   **TS mit `docker compose` gestartet:** diese Zeilen in seine Compose-Datei eintragen, dann dort `docker compose up -d`:
   ```yaml
   services:
     teamspeak:                  # dein TS-Dienst, der Rest bleibt, wie er ist
       environment:
         TSSERVER_QUERY_HTTPS_ENABLED: "1"
         TSSERVER_QUERY_HTTPS_PORT: "10443"
         TSSERVER_QUERY_HTTPS_CERT: /cert/query.pem
         TSSERVER_QUERY_HTTPS_PRIVATE_KEY: /cert/query-key.pem
         TSSERVER_QUERY_ADMIN_API_KEY: "derselbe Key wie TS_API_KEY in der .env des Bots"
       volumes:
         - hambot-ts-cert:/cert:ro
   volumes:
     hambot-ts-cert:
       external: true
   ```
   **TS mit `docker run` gestartet:** Den alten Container behalten, bis der neue läuft. Ihn umbenennen, dann einen neuen
   mit deinem alten Befehl plus diesen Optionen starten. Hatte dein alter Befehl ein `-v` für `/var/tsserver`? Dann lass
   es drin und lass `--volumes-from teamspeak-old` weg. Ohne übernimmt `--volumes-from` die TS-Daten:
   ```sh
   docker stop teamspeak && docker rename teamspeak teamspeak-old
   docker run -d --name teamspeak --network teamspeak --volumes-from teamspeak-old \
     -e TSSERVER_QUERY_HTTPS_ENABLED=1 -e TSSERVER_QUERY_HTTPS_PORT=10443 \
     -e TSSERVER_QUERY_HTTPS_CERT=/cert/query.pem -e TSSERVER_QUERY_HTTPS_PRIVATE_KEY=/cert/query-key.pem \
     -e TSSERVER_QUERY_ADMIN_API_KEY=derselbe-Key-wie-TS_API_KEY \
     -v hambot-ts-cert:/cert:ro \
     deine-anderen-Optionen-von-vorher \
     teamspeaksystems/teamspeak6-server:latest
   ```
   Sind Channels und Nutzer alle da? Dann den alten Container mit `docker rm teamspeak-old` löschen, ohne `-v`: Die
   Daten bleiben, der neue Container nutzt sie. Hast du `--volumes-from` gebraucht, mach die Schritte auch bei jedem
   späteren Update deines TS-Servers so: umbenennen, neuen starten, nachsehen, alten löschen.

Sobald dein TS-Server wieder läuft, verbindet sich der Bot von selbst. `TS_API_KEY` kannst du leer lassen, dann
trägst du den Key in der Einrichtung im Browser ein.

Wenn du willst: Die Einrichtung fragt, ob sich der Bot in die Allowlist deines TS-Servers eintragen darf, dann wird er
nicht gebremst. Dafür braucht der TS-Server noch eine Zeile, `TSSERVER_QUERY_ALLOW_LIST: /cert/query_ip_allowlist.txt`
(bei `docker run` als `-e TSSERVER_QUERY_ALLOW_LIST=/cert/query_ip_allowlist.txt`). Willst du den Bot irgendwann wieder
entfernen, nimm diese Zeile heraus, bevor du das Volume `hambot-ts-cert` löschst: Ohne die Datei schaltet sich der
TS-Server selbst ab.

Der TS-Server liest dann diese Datei statt seiner alten Allowlist. Der Bot ändert darin nur seine eigene Zeile. Eigene
Adressen trägst du so ein, in `install/docker`:

```sh
docker compose -f docker-compose.bot.yml exec hambot sh -c 'echo 203.0.113.7 >> /cert/query_ip_allowlist.txt'
```

### Pterodactyl / Pelican

1. `install/pterodactyl/egg-ts6hambot.json` als Egg importieren.
2. Damit einen Server anlegen. **HAMBOT_REPO** zeigt schon auf dieses Repo.
3. Starten. In der Konsole stehen Adresse und Einmal-Code.

### Python

```sh
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot
python start.py
```

## Erster Start

1. Die Adresse aus der Konsole öffnen. Der Browser warnt einmal, weil der Bot sein Zertifikat selbst ausstellt:
   den Fingerabdruck aus der Konsole vergleichen.
2. Als `admin` mit dem Einmal-Code anmelden (24 Stunden gültig) und ein eigenes Passwort festlegen.
3. Die Einrichtung führt durch den Rest: Sprache, TS-Server vorbereiten, verbinden, Funktionen wählen.

Passwort vergessen? In der Bot-Konsole `reset-password admin` eingeben oder den Code per TeamSpeak schicken lassen
(*Mein Konto → Mit TeamSpeak verknüpfen*).

## Updates

Einmal am Tag sieht der Bot auf GitHub nach einer neuen Version und meldet sie im Dashboard und in der Konsole
(*Verwaltung → Verbindung*, abschaltbar).

| Installation | Update |
|---|---|
| Docker | `git pull`, dann in `install/docker`: `docker compose up -d --build` (nur der Bot: `docker compose -f docker-compose.bot.yml up -d --build`) |
| Pterodactyl | *Automatically update* auf 1 stellen (standardmäßig aus), dann Server neu starten |
| Python | `git pull`, dann neu starten |

Bevor eine neue Version startet, kopiert der Bot `manage.json` und `data.json` nach `backups/` (die 5 neuesten
bleiben). Wer von 1.0.0 kommt: Der Bot stellt die alten deutschen Namen selbst um, Online-Zeiten, Ränge und Konten
bleiben. Das Pterodactyl-Egg einmal neu importieren.

## Deine Daten und Sicherheit

| Datei | Inhalt |
|---|---|
| `manage.json` | Einstellungen, Konten, API-Keys |
| `data.json` | Online-Zeiten, Ränge, offene Räume |
| `web_cert.pem`, `web_key.pem` | Zertifikat des Dashboards |
| `backups/` | Kopien vor Updates |

- Nur der Benutzer des Bots kann diese Dateien lesen, sie stehen in `.gitignore`. Updates fassen sie nicht an.
  Bei Docker liegen sie im Volume `hambot-data`.
- Passwörter werden nur als PBKDF2-Hash gespeichert.
- Das Dashboard läuft nur mit https (TLS 1.2 oder neuer), mit strenger Content Security Policy und einer Bremse bei
  der Anmeldung pro Adresse und pro Konto.

## Sprachen

Im Code stehen die englischen Texte, Deutsch liegt in `languages/de.json` und Türkisch (von
[Kaan Baha Sever](https://github.com/KaanBahaSever)) in `languages/tr.json`. Neue Sprache hinzufügen:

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

### Übersetzen ohne Python

1. [`languages/template.json`](https://github.com/NennMichSchinken/TS6Hambot/blob/main/languages/template.json) öffnen und auf *Download raw file* klicken.
2. Die Datei nach dem Code der Sprache umbenennen, z. B. `fr.json`.
3. Mit einem einfachen Texteditor öffnen (Editor, Notepad++, VS Code, nicht Word), bei `_name` den Namen der Sprache
   eintragen und die Übersetzungen zwischen die leeren Anführungszeichen schreiben.
4. Die Datei als [Issue](https://github.com/NennMichSchinken/TS6Hambot/issues) oder Pull Request schicken. Mit dem
   nächsten Update bekommen alle die neue Sprache.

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
