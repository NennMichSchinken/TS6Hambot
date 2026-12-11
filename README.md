# TS6Hambot

Admin bot with a web dashboard for your **TeamSpeak 6** server.

[![Version 1.3.1 beta](docs/badges/version.svg)](https://github.com/NennMichSchinken/TS6Hambot/releases)
[![License OSL-3.0](docs/badges/license.svg)](LICENSE)
[![Python 3.10+](docs/badges/python.svg)](https://www.python.org/downloads/)
[![No dependencies](docs/badges/dependencies.svg)](https://docs.python.org/3/library/)
[![Tested with TeamSpeak 6.0.0-beta15](docs/badges/teamspeak.svg)](https://github.com/teamspeak/teamspeak6-server)

**[▶ Live demo](https://nennmichschinken.github.io/TS6Hambot/)** · 🇩🇪 [Deutsche Anleitung](README.de.md)

<a href="docs/screenshots/overview.png"><img src="docs/screenshots/overview.png" alt="Overview: who is online, online today, game servers" width="100%"></a>

<details>
<summary>More pictures</summary>

<br>

<table>
  <tr>
    <td width="50%"><a href="docs/screenshots/groups.png"><img src="docs/screenshots/groups.png" alt="Groups: who may move, kick and ban whom"></a><br><sub>Groups: who may move, kick and ban whom</sub></td>
    <td width="50%"><a href="docs/screenshots/ranks.png"><img src="docs/screenshots/ranks.png" alt="Ranks"></a><br><sub>Ranks</sub></td>
  </tr>
  <tr>
    <td width="50%"><a href="docs/screenshots/game-servers.png"><img src="docs/screenshots/game-servers.png" alt="Game servers"></a><br><sub>Game servers</sub></td>
    <td width="50%"><a href="docs/screenshots/setup.png"><img src="docs/screenshots/setup.png" alt="Setup in the browser"></a><br><sub>Setup in the browser</sub></td>
  </tr>
</table>

</details>

> **Beta.** Feedback and bug reports are welcome in the issues.

## Features

- **Dashboard** for you and your friends: who is online, statistics, activity log
- **AFK mover**, **welcome message**, **own rooms** per person, template for new channels
- **Ranks** by online time, with badges, set up by a wizard
- **Permissions in plain words**: what each group may do, group order, and who may join, talk or upload in a channel.
  The bot works out the power numbers
- **Game servers**: status channel, start, restart and stop from TeamSpeak or the dashboard
  ([Pterodactyl](https://pterodactyl.io), [Pelican](https://pelican.dev), [Kinetic](https://kineticpanel.net) or your own script)
- **Music bot rules** and **Twitch live announcements**
- **English, German and Turkish**, per account ([add a language](#languages))

## Install

You need a Linux server (or WSL on Windows) for the Docker ways. Open the line that fits you and go through the steps
from top to bottom. Every box has a copy button. Where you have to change something, it says so.

<details>
<summary><b>I don't have a TeamSpeak 6 server yet</b> · Docker, TeamSpeak and bot together</summary>

<dl><dd>

<br>

You need: [Docker](https://docs.docker.com/engine/install/) and `git`. Nothing to fill in, just copy.

**Step 1: Download**

```sh
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot/install/docker
```

**Step 2: Create the secret key**

The bot uses it to talk to your TeamSpeak server. It stays in the file `.env`, don't share it.

```sh
[ -f .env ] || (umask 077; echo "TS_API_KEY=$(openssl rand -hex 32)" > .env)
```

**Step 3: Start**

```sh
docker compose up -d
```

**Step 4: Show the address and your one-time code**

```sh
docker compose logs hambot
```

Nothing there yet? Wait 10 seconds and run it again.

**Step 5: Become admin on your TeamSpeak**

This shows a `token=`. Connect with TeamSpeak and enter it there as the privilege key.

```sh
docker compose logs teamspeak | grep token=
```

Ports to open in your firewall: `9987/udp` (voice), `30033/tcp` (files), `8443/tcp` (dashboard).

➡️ Now [open the dashboard](#first-start).

</dd></dl>

</details>

<details>
<summary><b>My TeamSpeak 6 server already runs in Docker</b> · only the bot</summary>

<dl><dd>

<br>

Your channels, groups and users stay. The bot joins the Docker network of your TeamSpeak, so nothing new is open to the
outside except the dashboard (port `8443`). Make a backup of your TeamSpeak server first, it restarts once in step 4.

**Step 1: Look up two names**

```sh
docker ps --format 'table {{.Names}}\t{{.Networks}}\t{{.Image}}'
```

Find the line with `teamspeak6-server` and note what is under **NAMES** and **NETWORKS**.

<details>
<summary>It says <code>bridge</code> under NETWORKS</summary>

<dl><dd>

<br>

Then you started TeamSpeak with `docker run`. Create a network once and use `teamspeak` as the network in step 2:

```sh
docker network create teamspeak
```

</dd></dl>

</details>

**Step 2: Download and enter the two names**

```sh
git clone https://github.com/NennMichSchinken/TS6Hambot.git
cd TS6Hambot/install/docker
```

✏️ **Change the two values**, then run it:

```sh
TS_ADDRESS=name-from-step-1
TS_NETWORK=network-from-step-1
```

This saves them together with a new secret key in the file `.env`. Nothing to change here:

```sh
(umask 077; cat > .env <<EOF
TS_ADDRESS=$TS_ADDRESS
TS_NETWORK=$TS_NETWORK
TS_API_KEY=$(openssl rand -hex 32)
EOF
)
```

**Step 3: Start the bot**

```sh
docker compose -f docker-compose.bot.yml up -d
```

**Step 4: Connect your TeamSpeak with the bot**

Open the one that fits you. Your TeamSpeak restarts once, everyone is disconnected for a few seconds.

<details>
<summary><b>I use a compose file</b> (NETWORKS was <i>not</i> <code>bridge</code>)</summary>

<dl><dd>

<br>

Nothing to change. This puts a second file, `docker-compose.override.yml`, next to your compose file and restarts
TeamSpeak. Your own file stays as it is.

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

An error like `cannot overwrite existing file` or `No such file or directory`? Then nothing was changed. Add the lines
yourself:

<details>
<summary>Add the lines by hand (also for Portainer or if you start with <code>-f</code>)</summary>

<dl><dd>

<br>

Add this to your compose file and start it again. The key is in the `.env` of the bot (`cat .env`).

```yaml
services:
  teamspeak:                  # the name of your TS service
    environment:
      TSSERVER_QUERY_HTTPS_ENABLED: "1"
      TSSERVER_QUERY_HTTPS_PORT: "10443"
      TSSERVER_QUERY_HTTPS_CERT: /cert/query.pem
      TSSERVER_QUERY_HTTPS_PRIVATE_KEY: /cert/query-key.pem
      TSSERVER_QUERY_ALLOW_LIST: /cert/query_ip_allowlist.txt
      TSSERVER_QUERY_ADMIN_API_KEY: "TS_API_KEY from the .env of the bot"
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
<summary><b>I use <code>docker run</code></b> (NETWORKS was <code>bridge</code>)</summary>

<dl><dd>

<br>

This starts a new container with the data of the old one. The old one stays until you delete it.

✏️ Did your old command have other ports or more options? Then change them here too.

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

All channels and users there? Then delete the old container. The data stays, the new one uses it:

```sh
. ./.env
docker rm "$TS_ADDRESS-old"
```

Something wrong? This brings the old one back:

```sh
. ./.env
docker rm -f "$TS_ADDRESS" && docker rename "$TS_ADDRESS-old" "$TS_ADDRESS" && docker start "$TS_ADDRESS"
```

When you update TeamSpeak later, do it the same way: rename the old container, start the new one with `--volumes-from`
and all the options above, check, then delete the old one.

</dd></dl>

</details>

**Step 5: Show the address and your one-time code**

```sh
docker compose -f docker-compose.bot.yml logs hambot
```

Once `Connected to the TS server` is at the bottom, you're done. That can take a minute, just run it again.

➡️ Now [open the dashboard](#first-start).

<details>
<summary>I had my own addresses in the allowlist of TeamSpeak</summary>

<dl><dd>

<br>

TeamSpeak now reads the allowlist the bot looks after. The bot only changes its own line. Add yours like this:

✏️ **Change the address**, then run it in `install/docker`:

```sh
docker compose -f docker-compose.bot.yml exec hambot sh -c 'echo 203.0.113.7 >> /cert/query_ip_allowlist.txt'
```

</dd></dl>

</details>

<details>
<summary>Remove the bot again</summary>

<dl><dd>

<br>

First take the lines from step 4 out of your TeamSpeak and start it again (with a compose file: delete
`docker-compose.override.yml`, then `docker compose up -d`). Only then delete the bot, otherwise TeamSpeak doesn't start anymore. This also deletes the bot's settings and online times:

```sh
docker compose -f docker-compose.bot.yml down -v
```

</dd></dl>

</details>

</dd></dl>

</details>

<details>
<summary><b>I have a panel</b> · Pterodactyl or Pelican</summary>

<dl><dd>

<br>

**Step 1:** Open [`egg-ts6hambot.json`](install/pterodactyl/egg-ts6hambot.json) and click *Download raw file*.

**Step 2:** Import it in the admin area of your panel (Pterodactyl: *Nests → Import Egg*, Pelican: *Eggs → Import*).

**Step 3:** Create a server with the egg **TS6Hambot**. Nothing to change, the dashboard uses the port of this server.

**Step 4:** Start it. The address and your one-time code are in the console.

➡️ Now [open the dashboard](#first-start). The setup shows how to connect your TeamSpeak server.

</dd></dl>

</details>

<details>
<summary><b>Without Docker</b> · Python on Linux or Windows</summary>

<dl><dd>

<br>

You need: [Python 3.10 or newer](https://www.python.org/downloads/) and [`git`](https://git-scm.com/downloads). Nothing
else has to be installed.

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

The address and your one-time code are in the same window. The bot runs as long as the window is open.

➡️ Now [open the dashboard](#first-start). The setup shows how to connect your TeamSpeak server.

</dd></dl>

</details>

> [!NOTE]
> Tested with the TeamSpeak 6 server **6.0.0-beta15**, 6.0.0-beta14 works too. We recommend beta15, it fixes crashes
> someone could trigger from outside. Back up your TeamSpeak server before you update it: an older version can't start
> with the updated database.

## First start

1. Open the address from the console, e.g. `https://your-server-IP:8443`.
2. The browser warns you once, because the bot made its own certificate. Compare the fingerprint with the one in the
   console, then continue.
3. Sign in as `admin` with the one-time code. It is valid for 24 hours.
4. Follow the setup in the browser: language, your own password, TeamSpeak server, features. Done!

<details>
<summary>Forgot your password?</summary>

<dl><dd>

<br>

You get a new one-time code. With Docker, in `install/docker`:

```sh
docker compose exec hambot reset-password admin
```

Only the bot in Docker:

```sh
docker compose -f docker-compose.bot.yml exec hambot reset-password admin
```

With a panel or Python, type this into the console of the bot:

```
reset-password admin
```

Or let the bot send you a code via TeamSpeak, if you linked your account (*My account → Link with TeamSpeak*).

</dd></dl>

</details>

## Updates

The bot checks GitHub once a day and tells you in the dashboard when there is a new version (*Admin → Connection*, can be
switched off). Your settings and data stay. Before a new version starts, the bot copies them to `backups/`.

<details>
<summary>How to update</summary>

<dl><dd>

<br>

**Docker, TeamSpeak and bot together** (in `install/docker`)

```sh
git pull && docker compose up -d --build
```

**Docker, only the bot** (in `install/docker`)

```sh
git pull && docker compose -f docker-compose.bot.yml up -d --build
```

**Pterodactyl / Pelican:** set *Automatically update* to 1 under *Startup*, then restart the server.

**Python:** stop the bot, then in its folder `git pull` and start it again.

Coming from 1.0.0? The bot switches the old German names over by itself. Import the Pterodactyl egg once more.

</dd></dl>

</details>

## Your data and security

Passwords are only stored as PBKDF2 hashes. The dashboard only runs on https, and too many wrong sign-ins are blocked.

<details>
<summary>Where is my data?</summary>

<br>

| File | What |
|---|---|
| `manage.json` | settings, accounts, API keys |
| `data.json` | online times, ranks, open rooms |
| `web_cert.pem`, `web_key.pem` | certificate of the dashboard |
| `backups/` | copies from before updates (the 5 newest) |

- With Docker they are in the volume `hambot-data`, otherwise in the folder of the bot.
- Only the bot's user can read these files, and they are in `.gitignore`. Updates don't touch them.
- The dashboard needs TLS 1.2 or newer and has a strict Content Security Policy. Sign-ins are limited per address and
  per account.

</details>

## Languages

English is built into the code, German is in `languages/de.json` and Turkish (by
[Kaan Baha Sever](https://github.com/KaanBahaSever)) in `languages/tr.json`.
Missing yours? You can add it.

<details>
<summary>Add a language</summary>

<br>

```sh
python tools/languages.py fr
```

This creates `languages/fr.json` with a short guide at the top and all texts grouped by page (menu, channels,
groups, game servers, …), the translations lined up in one column:

```json
  "Menu, page frame and sign-in": {
    "Save":                                             "Enregistrer",
    "Turn on {name}":                                   "",
```

Write the translation between the empty quotes on the right, the English on the left stays. Keep `{placeholders}`
like `{name}` and HTML like `<b>…</b>`, you may move them within the sentence. In the text use typographic quotes
like ’ “ ” « », straight `'` and `"` only where the English has them; a translation that doesn't fit shows in English.
Empty quotes show the English text, so you can translate bit by bit. Running the command again counts what is still
missing per page and points to a missing comma or quote. Restart the bot, then pick the language under *My account*.
Pull requests welcome.

This works with the Python install. With Docker and with auto-update on Pterodactyl the `languages` folder is replaced
by updates, so a file you add there yourself is gone after the next update. Send it in as described below, then it
comes with the next update for everyone.

**Translate without Python**

1. Open [`languages/template.json`](https://github.com/NennMichSchinken/TS6Hambot/blob/main/languages/template.json) and click *Download raw file*.
2. Rename it to the code of your language, e.g. `fr.json`.
3. Open it in a plain text editor (Notepad, Notepad++, VS Code, not Word), write the name of your language in
   `_name` and the translations between the empty quotes.
4. Send the file as an [issue](https://github.com/NennMichSchinken/TS6Hambot/issues) or pull request. With the next
   update everyone gets the new language.

</details>

## Design for the TeamSpeak client

[Hambot Aurora](theme/) is a theme for the TeamSpeak 6 client in the style of the dashboard: dark surfaces, the dot
grid and a soft aurora in 13 accent colours. It works without the bot too. Download `hambot-aurora-theme.zip` from
the [latest release](https://github.com/NennMichSchinken/TS6Hambot/releases/latest), the steps and more pictures are
on the [theme's page](theme/README.md). It comes in three versions: Default, with the dots behind the chat,
Fullscreen, where the channel tree and the chat look like one surface, and Everywhere, the whole window.

[![TeamSpeak 6 with Hambot Aurora in Pink](theme/images/chat.png)](theme/README.md)

## License

[Open Software License 3.0](LICENSE) (OSL-3.0). Fonts: Inter and Inter Tight, SIL Open Font License
(`hambot/web/static/fonts`).
