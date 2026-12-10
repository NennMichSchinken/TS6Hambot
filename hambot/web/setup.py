"""
Setup in 5 or 6 steps (click dummy, approved): welcome (language, password), prepare the TS server (where does it run,
certificate), connect (address, port, API key, confirm fingerprint), allowlist (optional, only where the bot isn't in it
already), features, done.

The state is in manage.json under “setup”: "start" (freshly installed), "connect", "allowlist", "features", "done".
Empty = set up.
Old installations without the entry only see the setup when address or API key are missing. With docker-compose.bot.yml
and the key in .env it starts at the first sign-in too, because of the allowlist.
"""

import os
import time

from ..common import DATA_FOLDER, event, minutes, save_settings, translate_default_texts
from ..helpers import find_channel
from ..certificate import fingerprint_from_file
from ..query import allowlist_file, in_allowlist, update_allowlist, address_from_environment, bot_compose, DOCKER_SETS_ADDRESS, fingerprint_normal, server_fingerprint
from ..i18n import mark, tr
from .layout import e, icon, li, page, SCRIPT, hidden
from .settings import check_address
from .colors import logo
from .. import i18n

STEPS = [mark("Welcome"), mark("Prepare TS server"), mark("Connect"), mark("Allowlist"), mark("Features"),
            mark("Done")]
ALLOWLIST_STEP = 4   # only shown where the bot isn't in the allowlist by itself (see SetupPages.allowlist_step_needed)
PLACES = {
    "docker": ("docker", "Docker Compose", mark("TS server and bot run together from our docker-compose.yml."),
               "teamspeak"),
    "same": ("server", mark("On the same machine"), mark("TS server and bot run on the same PC or VPS."),
               "127.0.0.1"),
    "panel": ("cloud", mark("At a host with a panel"), mark("Pterodactyl, Pelican or a game server host."), ""),
    "extern": ("plug", mark("Another server on the internet"),
               mark("The TS server runs somewhere else. Encrypted only."), ""),
}
# docker-compose.bot.yml: only the bot, joined to the Docker network of a TS server that already runs
BOT_COMPOSE_TEXT = mark("Your TS server already runs in Docker, the bot joins it with docker-compose.bot.yml.")


def _where(ic, t):
    return f"<span class=where>{li(ic)}{t}</span>"


def _code(t):
    return f"<pre class=ew-code>{e(t)}</pre>"


def docker_fingerprint():
    """Docker: fingerprint of the certificate the bot made for the TS server (HAMBOT_TS_CERT), otherwise ""."""
    cert = str(os.environ.get("HAMBOT_TS_CERT") or "").strip()
    if not cert or not os.path.exists(cert):
        return ""
    try:
        return fingerprint_normal(fingerprint_from_file(cert))
    except (OSError, ValueError, IndexError):
        return ""


def cert_folder():
    return os.path.join(DATA_FOLDER, "ts-cert")


class SetupPages:
    """Part of the Website class (web/server.py)."""

    def setup_step(self):
        """Which step is due now, or None (set up)."""
        s = self.bot.s
        snapshot = str(s.get("setup") or "")
        missing = not str(s.get("api_key") or "").strip() or not str(s.get("ts_address") or "").strip()
        if not snapshot and not missing:
            # docker-compose.bot.yml with the key in .env: everything is there except the question about the allowlist.
            # It comes with the first sign-in, a bot that is already in use is not sent back into the setup.
            if not (allowlist_file() and s.get("allowlist_self") is None and self.account.get("new_password")):
                return None
        if self.account.get("new_password"):
            return 1
        return {"connect": 3, "allowlist": 4, "features": 5, "done": 6}.get(snapshot, 2)

    def allowlist_step_needed(self):
        """
        The allowlist step only where the bot isn't in the allowlist already: with our docker-compose.yml it is (fixed
        address), on the same machine 127.0.0.1 is in it from the start.
        """
        return self.setup_place() in ("panel", "extern") or bot_compose()

    def setup_place(self):
        s = self.bot.s
        if bot_compose():
            return "docker"   # nothing to choose, the bot is in the Docker network of the TS server
        place = str(s.get("setup_place") or "")
        if place not in PLACES:
            place = "docker" if os.environ.get("HAMBOT_DOCKER") else "same"
        return place

    # --- Page ---

    def setup_page(self, step, notice, session):
        # The allowlist step only shows where it is needed, the numbers count the steps you see.
        shown = [i for i in range(1, len(STEPS) + 1) if i != ALLOWLIST_STEP or self.allowlist_step_needed()]
        if step not in shown:
            shown.append(step)
            shown.sort()
        at, total = shown.index(step) + 1, len(shown)
        items = "".join(f"<li class='{'on' if i == step else 'done' if i < step else ''}'"
                        f"{' aria-current=step' if i == step else ''}><span class=n>{'✓' if i < step else n}</span>"
                        f"<span class=lbl>{tr(STEPS[i - 1])}</span></li>" for n, i in enumerate(shown, 1))
        title, text, content, footer = [self.ew_step1, self.ew_step2, self.ew_step3, self.ew_allowlist, self.ew_step4,
                                     self.ew_step5][step - 1](session)
        # Progress never starts at zero (step 1 already fills a part) and near the end it counts what is left.
        where_now = (tr("Last step") if at == total else tr("Almost done: {n} steps left", n=total - at + 1)
                     if at == total - 1 else tr("Step {n} of {total}", n=at, total=total))
        toast = f"<p class=ew-notice role=status>{e(notice)}</p>" if notice else ""
        card = (f"<section class='panel ew-card'><div class=ew-top><span class=dim>"
                 f"{where_now}</span><span class='prog ew-prog s{at}{' six' if total == 6 else ''}'><i></i></span><h1>{title}</h1><p class=muted>{text}</p></div>{toast}"
                 f"<div class=ew-content>{content}</div><div class=ew-footer>{footer}</div></section>")
        page_html = (f"<div class=ew><aside class=ew-page><div class=brand>{icon(logo(self.color()))}"
                      f"<b>{tr('TS Admin')}</b></div><ol class=ew-steps>{items}</ol></aside>{card}</div>")
        return page(f"{tr('Setup')} · {tr('TS Admin')}", page_html, SCRIPT, color=self.color(), theme=self.theme())

    def ew_step1(self, session):
        now = i18n.current()
        choice = "".join(f"<label class=ew-language><input type=radio name=language value={k}{' checked' if k == now else ''}>"
                       f"<span><span class=kz>{k.upper()}</span>{e(n)}</span></label>" for k, n in i18n.languages().items())
        content = (f"<form method=post action=/setup id=ew-form>{hidden(op='password')}"
                  f"<div class=field><span>{tr('Language')}</span><div class=ew-languages>{choice}</div>"
                  f"<small>{tr('Applies to the dashboard, console and the bot’s messages. More languages go as a file into the languages folder.')}</small></div>"
                  f"<div class=fields><label class=field><span>{tr('New password')}</span><input type=password name=new minlength=12 maxlength=256 "
                  f"required autocomplete=new-password><small>{tr('At least 12 characters. A sentence of several words works well.')}</small></label>"
                  f"<label class=field><span>{tr('Again')}</span><input type=password name=new2 minlength=12 maxlength=256 required "
                  f"autocomplete=new-password></label></div></form>")
        footer = f"<button class='btn primary' form=ew-form>{tr('Next')}{li('right')}</button>"
        return (tr("Welcome"), tr("First your language and a password of your own. The code from the console "
                                     "stops working afterwards."),
                content, footer)

    def ew_step2(self, session):
        place = self.setup_place()
        places = "".join(
            f"<button class='place{' on' if k == place else ''}' name=place value={k}><span class=sym>{li(ic)}</span>"
            f"<span><b>{tr(t)}</b><small>{tr(BOT_COMPOSE_TEXT if k == 'docker' and bot_compose() else s)}</small></span>"
            f"<span class=radio></span></button>"
            for k, (ic, t, s, _) in PLACES.items() if k == "docker" or not bot_compose())
        folder = cert_folder()
        present = os.path.exists(os.path.join(folder, "query.pem")) and os.path.exists(os.path.join(folder, "query-key.pem"))

        def where(ic, t):
            return f"<span class=where>{li(ic)}{t}</span>"

        def code(t):
            return f"<pre class=ew-code>{e(t)}</pre>"

        cert = (f"<li class='{'completed' if present else ''}'>{where('bot', tr('Here in the bot'))}"
                + tr("<b>Create a certificate.</b> It encrypts the way to the TS server. The key never passes "
                     "through the browser.")
                + (f"<div class=ew-paths><code>{e(folder)}/query.pem</code><code>{e(folder)}/query-key.pem</code></div>" if present else
                   f"<div><button class=btn name=op value=cert>{li('lock')}{tr('Create certificate')}</button></div>")
                + "</li>")
        key = (f"<li>{where('mic', tr('TS server console'))}"
               + tr("<b>Get the API key.</b> The TS server shows it on first start, you need it in the next step.") + "</li>")
        start = f"--query-https-enable --query-https-certificate {folder}/query.pem --query-https-private-key {folder}/query-key.pem"
        if place == "docker" and bot_compose():
            ready = os.path.exists(str(os.environ.get("HAMBOT_TS_CERT") or ""))
            # Without a key in .env the TS server makes its own one, it comes from its console into the next step.
            key_line = ([f'  TSSERVER_QUERY_ADMIN_API_KEY: "{tr("the same key as TS_API_KEY in the bot’s .env")}"']
                        if str(os.environ.get("HAMBOT_TS_API_KEY") or "").strip() else [])
            snippet = "\n".join(["environment:",
                                 '  TSSERVER_QUERY_HTTPS_ENABLED: "1"',
                                 f'  TSSERVER_QUERY_HTTPS_PORT: "{int(self.bot.s.get("webquery_port") or 10443)}"',
                                 "  TSSERVER_QUERY_HTTPS_CERT: /cert/query.pem",
                                 "  TSSERVER_QUERY_HTTPS_PRIVATE_KEY: /cert/query-key.pem",
                                 *key_line,
                                 "volumes:",
                                 "  - hambot-ts-cert:/cert:ro"])
            steps = (f"<li class='{'completed' if ready else ''}'>{where('code', 'docker-compose.bot.yml')}"
                     + tr("<b>Certificate for the Web Query:</b> docker-compose.bot.yml creates it in the volume "
                          "<code>hambot-ts-cert</code>.")
                     + f"</li><li>{where('code', tr('Compose file of your TS server'))}"
                     + tr("<b>Turn on the Web Query with https</b> and give the TS server the certificate, then "
                          "restart it. The volume also goes under <code>volumes:</code> at the end, with "
                          "<code>external: true</code>:")
                     + f"{code(snippet)}<small>"
                     + tr("Started your TS server with <code>docker run</code>? The same settings go in as "
                          "<code>-e</code> and <code>-v</code>, plus <code>--network</code>. The README shows the "
                          "command.")
                     + f"</small></li><li>{where('mic', tr('Compose file of your TS server'))}"
                     + tr("<b>The API key</b> is the one in <code>TSSERVER_QUERY_ADMIN_API_KEY</code>. If it is also in "
                          "the bot's <code>.env</code> as <code>TS_API_KEY</code>, the bot connects by itself.")
                     + "</li>")
        elif place == "docker":
            steps = (f"<li class=completed>{where('code', 'docker-compose.yml')}"
                        + tr("<b>Already done with our docker-compose.yml.</b> Web Query, certificate and allowlist "
                             "are set up there.")
                        + f"</li><li>{where('mic', tr('Terminal on the server'))}"
                        + tr("<b>Get the API key.</b> It is in the TS server's log:")
                        + f"{code('docker compose logs teamspeak | grep -i key')}</li>")
        elif place == "same":
            steps = cert + (f"<li>{where('mic', tr('TS server start command'))}"
                               + tr("<b>Turn on the Web Query with https.</b> Add this to the start command, then "
                                    "restart:")
                               + f"{code(start)}</li>") + key
        elif place == "panel":
            steps = cert + (f"<li>{where('folder', tr('Panel → TS server → Files'))}"
                               + tr("<b>Upload both files</b> into the TS server's top folder. You find them in the "
                                    "bot's file manager.")
                               + f"</li><li>{where('server', tr('Panel → TS server → Startup'))}"
                               + tr("<b>Turn on Query HTTPS</b> and enter <code>query.pem</code> and "
                                    "<code>query-key.pem</code>. Then restart.")
                               + f"</li><li>{where('mic', tr('TS server console'))}"
                               + tr("<b>Get the API key and internal address.</b> Use the internal address (usually "
                                    "172.x.x.x), not the public one.")
                               + "</li>")
        else:
            steps = cert + (f"<li>{where('server', tr('On the TS server'))}"
                               + tr("<b>Copy the files over and turn on https,</b> e.g. via SFTP, then extend the "
                                    "start command as in “On the same machine”.")
                               + f"</li><li>{where('plate', tr('TS server firewall'))}"
                               + tr("<b>Open the port for the bot only.</b>") + "</li>") + key
        content = (f"<form method=post action=/setup>{hidden(op='place')}<div class=places>{places}</div></form>"
                  f"<form method=post action=/setup class=guide>"
                  f"<div class=ak>{li('info')}{tr('How to prepare the TS server')}<small>"
                  f"{tr('Each step says where it belongs. None of it goes into the bot’s console.')}</small></div>"
                  f"<ol class=steps-ts>{steps}</ol></form>")
        footer = (f"<span class=dim>{tr('The bot checks in the next step whether everything fits.')}</span>"
                f"<form method=post action=/setup>{hidden(op='proceed', step=2)}"
                f"<button class='btn primary'>{tr('Next')}{li('right')}</button></form>")
        return (tr("Where does your TS server run?"),
                tr("The bot talks to it through the Web Query. Pick where it runs and you only see your steps."),
                content, footer)

    def ew_step3(self, session):
        s, v = self.bot.s, self.bot.connection
        place = self.setup_place()
        entered = bool(str(s.get("api_key") or "").strip()) and bool(str(s.get("ts_address") or "").strip())
        is_open = session.get("setup_fp")
        title = tr("Connect to the TS server")
        back = (f"<form method=post action=/setup>{hidden(op='back', step=3)}"
                   f"<button class='btn quiet'>{tr('Back')}</button></form>")
        if entered and v["connected"]:
            content = (f"<p class=ok-box>{li('tick')}<span>"
                      + tr("<b>Connected to {address}</b>, encrypted, fingerprint saved.", address=e(v["address"]))
                      + "</span></p>")
            footer = (back + f"<form method=post action=/setup>{hidden(op='proceed', step=3)}"
                    f"<button class='btn primary'>{tr('Next')}{li('right')}</button></form>")
            return title, tr("The bot is connected."), content, footer
        if is_open:
            content = (f"<form method=post action=/setup class=ew-check>{hidden(op='fp_ok')}"
                      f"<b>{li('plate')}{tr('The TS server shows this fingerprint')}</b><code class=ew-fp>{e(is_open['fp'])}</code>"
                      f"<p class=muted>{tr('Compare it with the “fingerprint” line in the TS server’s console or with <code>ts-cert</code> in the bot. Only after you confirm does the bot send the API key.')}</p>"
                      f"<div class=ew-buttons><button class='btn primary'>{li('tick')}{tr('Matches, connect')}</button>"
                      f"<button class=btn name=op value=fp_no formnovalidate>{tr('Doesn’t match')}</button></div></form>")
            return (title, tr("{target}: compare first, then connect.", target=f"{e(is_open['address'])}:{e(is_open['port'])}"),
                    content, back)
        wait = ""
        if entered and not is_open:
            reason = " " + tr("Last: {reason}", reason=e(v["reason"])) if v.get("reason") else ""
            wait = (f"<p class=info-box data-reload=3>"
                      f"{tr('The bot is connecting to {address} …', address=e(s.get('ts_address')))}{reason}</p>")
        suggestion = PLACES[place][3]
        address = str(s.get("ts_address") or "") or suggestion
        note = {"docker": tr("Name of the TS service in the compose file."), "panel": tr("The internal address, not the public "
                                                                                         "one."),
                 "same": tr("127.0.0.1 means: this machine."), "extern": tr("IP or name of the TS server.")}[place]
        if place == "docker" and bot_compose():
            note = tr("Name of your TS container or service, “docker ps” shows it under NAMES.")
        fixed = address_from_environment()
        if fixed:
            note = tr(DOCKER_SETS_ADDRESS)
        lock, lock_port = " readonly" if fixed else "", " readonly" if fixed and fixed[1] else ""
        has_key = bool(str(s.get("api_key") or "").strip())
        key_attr = f" placeholder='{tr('already set')}'" if has_key else " required"
        content = (f"<form method=post action=/setup id=ew-form>{hidden(op='check')}<div class=fields>"
                  f"<label class=field><span>{tr('Address')}</span><input type=text name=address maxlength=253 required{lock} value='{e(address)}' "
                  f"placeholder='{'172.18.0.5' if place == 'panel' else 'teamspeak' if place == 'docker' else 'ts.example.org'}'><small>{note}</small></label>"
                  f"<label class=field><span>{tr('Web Query port')}</span><input type=number name=port min=1 max=65535 required{lock_port} "
                  f"value='{e(s.get('webquery_port') or 10443)}'><small>{tr('Usually 10443 for https.')}</small></label></div>"
                  f"<label class=field><span>API-Key</span><input type=password name=api_key maxlength=300 autocomplete=off{key_attr}>"
                  f"<small>{tr('Secret like a password. Don’t show it in chats or screenshots.')}</small></label></form>")
        content = wait + content
        footer = back + f"<button class='btn primary' form=ew-form>{tr('Check connection')}</button>"
        text = (tr("Address and port are filled in, only the API key is missing.") if place == "docker" else
                tr("The bot checks everything before it saves."))
        return title, text, content, footer

    def ew_allowlist(self, session):
        """Optional: takes the bot off the TS server's brake for many commands (allowlist)."""
        own = str(self.bot.own_ip or "")
        add = self.bot.s.get("allowlist_self") is not False
        if bot_compose():
            choices = [("add", "lock", mark("Let the bot add itself"),
                        mark("The bot writes its address into the volume <code>hambot-ts-cert</code> and keeps it current "
                             "after updates. Recommended.")),
                       ("skip", "clock", mark("Skip"),
                        mark("The bot waits a bit between commands, e.g. the trap reacts slower. You can turn it on later "
                             "under Admin → Connection."))]
            written = in_allowlist(own)
            steps = (f"<li class='{'completed' if written else ''}'>{_where('code', 'hambot-ts-cert')}"
                     + (tr("<b>Allowlist file:</b> the bot keeps <code>query_ip_allowlist.txt</code> current, right now "
                           "with <code>{ip}</code>.", ip=e(own)) if written else
                        tr("<b>Allowlist file:</b> with “Next” the bot writes its address <code>{ip}</code> into "
                           "<code>query_ip_allowlist.txt</code> and keeps it current.", ip=e(own)) if own else
                        tr("<b>Allowlist file:</b> the bot writes its address into <code>query_ip_allowlist.txt</code> "
                           "as soon as it is connected, and keeps it current."))
                     + f"</li><li>{_where('code', tr('Compose file of your TS server'))}"
                     + tr("<b>Add this line once</b> under <code>environment:</code>, then restart the TS server. It "
                          "reads the file again by itself every few seconds.")
                     + _code("TSSERVER_QUERY_ALLOW_LIST: /cert/query_ip_allowlist.txt") + "<small>"
                     + tr("Started with <code>docker run</code>? Then "
                          "<code>-e TSSERVER_QUERY_ALLOW_LIST=/cert/query_ip_allowlist.txt</code>.") + " "
                     + tr("Your old allowlist had other addresses in it? Add them to this file too, the README shows how.")
                     + "</small></li>")
        else:
            choices = [("add", "tick", mark("I add it myself"),
                        mark("Put the bot's address into the TS server's allowlist, see below.")),
                       ("skip", "clock", mark("Skip"),
                        mark("The bot waits a bit between commands. You can do it later, Admin → Connection shows the "
                             "address."))]
            steps = (f"<li>{_where('server', tr('TS server'))}"
                     + (tr("<b>Put the public address of the bot's network</b> into <code>query_ip_allowlist.txt</code> "
                           "next to the TS server, as its own line, then restart it. The bot only knows its internal "
                           "address, the TS server doesn't see that one.") if self.bot.behind_router else
                        tr("<b>Put this line</b> into <code>query_ip_allowlist.txt</code> next to the TS server, then "
                           "restart it:") + _code(own) if own else
                        tr("<b>The bot's address</b> goes into <code>query_ip_allowlist.txt</code> next to the TS "
                           "server. Admin → Connection shows it as soon as the bot is connected."))
                     + "</li>")
        cards = "".join(
            f"<button class='place{' on' if (k == 'add') == add else ''}' name=allow value={k}><span class=sym>{li(ic)}</span>"
            f"<span><b>{tr(t)}</b><small>{tr(note)}</small></span><span class=radio></span></button>"
            for k, ic, t, note in choices)
        content = (f"<form method=post action=/setup>{hidden(op='allow')}<div class=places>{cards}</div></form>"
                   + (f"<div class=guide><ol class=steps-ts>{steps}</ol></div>" if add else
                      f"<p class=muted>{tr('Nothing to do. The bot works without it, only a bit slower.')}</p>"))
        footer = (f"<form method=post action=/setup>{hidden(op='back', step=4)}<button class='btn quiet'>{tr('Back')}</button></form>"
                  f"<form method=post action=/setup>{hidden(op='proceed', step=4)}"
                  f"<button class='btn primary'>{tr('Next')}{li('right')}</button></form>")
        return (tr("Add the bot to the allowlist?"),
                tr("The TS server slows down addresses that send many commands. With the allowlist the bot reacts "
                   "faster. Optional."), content, footer)

    def ew_step4(self, session):
        s = self.bot.s
        d = self.server_data()
        channels = (d or {}).get("channels") or []
        paths = self.paths(channels) if channels else {}
        a, b, rm = s["afk"], s["welcome"], s["rooms"]
        afk_cid = find_channel(channels, a.get("channel")) if channels else None
        channel_opt = "".join(f"<option value='{e(p)}'{' selected' if c == afk_cid else ''}>{e(p)}</option>" for c, p in paths.items())
        if not afk_cid:
            channel_opt = f"<option value=''>{tr('Please choose')}</option>" + channel_opt
        now_min = minutes(a.get("minutes")) or 30
        min_opt = "".join(f"<option value={m}{' selected' if m == now_min else ''}>{tr('{n} minutes', n=m)}</option>"
                          for m in (15, 30, 60, 120))
        greeting = str(b.get("text") or "") or tr("Hi {name}, great to have you here!")

        def toggle(name, on, label):
            return (f"<label class=toggle_switch><input type=checkbox name={name}{' checked' if on else ''} aria-label='{label}'>"
                    f"<span class=track></span></label>")

        def line(title, note, right="", bottom=""):
            more = " more" if bottom else ""
            return (f"<div class='entry{more}'><div class=txt><b>{title}</b><small>{note}</small></div>"
                    + (f"<div class=ctrl>{right}</div>" if right else "") + (f"<div class=nested>{bottom}</div>" if bottom else "")
                    + "</div>")

        content = (f"<form method=post action=/setup id=ew-form class='panel flat'>{hidden(op='features')}<div class=entries>"
                  + line(tr("Name in chat"), tr("The bot's name when it writes."),
                          bottom=f"<input type=text name=bot_name maxlength=30 value='{e(s.get('bot_name') or 'Hambot')}'>")
                  + line(tr("AFK mover"), tr("Whoever stays silent for long goes to the AFK channel and comes back on "
                                          "talking."),
                          toggle("afk", a.get("active", True), tr("AFK mover")),
                          f"<div class=fields><label class=field><span>{tr('AFK channel')}</span><select class='dd full' "
                          f"name=afk_channel>{channel_opt}</select></label><label class=field><span>{tr('After')}</span>"
                          f"<select class='dd full' name=afk_minutes>{min_opt}</select></label></div>")
                  + line(tr("Welcome message"), tr("Everyone who joins gets a private message."),
                          toggle("greeting", b.get("active"), tr("Welcome message")),
                          f"<input type=text name=greeting_text maxlength=1000 value='{e(greeting)}'>"
                          f"<small class=dim>{tr('{name} becomes the person’s name.')}</small>")
                  + line(tr("Own rooms"), tr("Own room via a button channel, deleted when empty."),
                          toggle("rooms", rm.get("active"), tr("Own rooms")))
                  + line(tr("Ranks by online time"), tr("Has its own assistant."), f"<span class=pill>{tr('later')}</span>")
                  + "</div></form>")
        footer = (f"<form method=post action=/setup>{hidden(op='back', step=5)}<button class='btn quiet'>{tr('Back')}</button></form>"
                f"<button class='btn primary' form=ew-form>{tr('Save and continue')}{li('right')}</button>")
        return (tr("What should the bot do?"), tr("The main features. You can change everything later under Bot → "
                                                   "Features."),
                content, footer)

    def ew_step5(self, session):
        s, v = self.bot.s, self.bot.connection
        on = [tr(t) for k, t in (("afk", mark("AFK mover")), ("welcome", mark("Welcome message")), ("rooms", mark("Own rooms")))
              if s[k].get("active")]
        address = f"{'https' if self.https else 'http'}://{self.headers.get('Host', '')}"
        content = (f"<ul class=check><li>{li('tick')}{tr('Password set')}</li>"
                  f"<li>{li('tick')}{tr('Connected to {address}, fingerprint saved', address=e(v.get('address') or s.get('ts_address') or ''))}</li>"
                  f"<li>{li('tick')}{tr('On: {list}', list=', '.join(on)) if on else tr('No feature on yet')}</li>"
                  f"<li class=opened>{li('info')}{tr('Tip: bookmark <b>{address}</b>', address=e(address))}</li></ul>"
                  f"<div class=next-k><a href=/ranks>{li('rank')}<b>{tr('Set up ranks')}</b><small>{tr('Badges by online time')}</small></a>"
                  f"<a href='/channels?view=permissions'>{li('mic')}<b>{tr('Channel rights')}</b><small>{tr('Who may join and talk where')}</small></a>"
                  f"<a href=/accounts>{li('crowd')}<b>{tr('Invite friends')}</b><small>{tr('Dashboard accounts')}</small></a></div>")
        footer = (f"<form method=post action=/setup>{hidden(op='end')}"
                f"<button class='btn primary'>{tr('Go to dashboard')}{li('right')}</button></form>")
        return tr("Done, the bot is running"), tr("Everything important is set up. Here is what you can do next."), content, footer

    # --- Forms ---

    def change_setup(self, form, raw, data):
        """POST /setup. Returns the message, then it goes back to /."""
        s = self.bot.s
        step = self.setup_step()
        if step is None:
            return ""
        op = form.get("op", "")
        if form.get("step") not in (None, "", str(step)):
            return ""   # sent twice or from an older tab: the setup is already at another step

        def to_set(snapshot):
            s["setup"] = snapshot
            save_settings(s)

        if step == 1 and op == "password":
            if i18n.is_valid(form.get("language", "")):
                s["language"] = form["language"]
                i18n.set_global(s["language"])
                translate_default_texts(s, s["language"])
                i18n.put("")
            text = self.change_password(form, data)
            if not self.account.get("new_password") and not s.get("setup"):
                # Already connected with the key from .env: only the allowlist is left to decide.
                ready = allowlist_file() and self.bot.connection["connected"] and self.allowlist_step_needed()
                to_set("allowlist" if ready else "start")
            return text
        if step == 2:
            if op == "place" and form.get("place") in PLACES:
                s["setup_place"] = form["place"]
                save_settings(s)
                return ""
            if op == "cert":
                from ..startup import ts_cert
                ts_cert(cert_folder())
                event(tr("Website ({name}): certificate for the Web Query created.", name=self.account["name"]))
                return tr("Certificate created.")
            if op == "proceed":
                to_set("connect")
                return ""
        if step == 3:
            if op == "back":
                data.pop("setup_fp", None)
                to_set("start")
                return ""
            if op == "proceed" and self.bot.connection["connected"]:
                if self.allowlist_step_needed():
                    to_set("allowlist")
                    return ""
                to_set("features")
                return tr("Connected. Now the features.")
            if op == "check":
                address = form.get("address", "").strip()[:253]
                if address.count(":") == 1:
                    address = address.split(":")[0]
                port = form.get("port", "").strip()
                fixed = address_from_environment()
                if fixed:   # Docker sets them and applies them again at every start
                    address, port = fixed[0], str(fixed[1] or port)
                if not port.isdigit() or not 0 < int(port) < 65536:
                    return tr("The port is a number from 1 to 65535, usually 10443 for https.")
                key = form.get("api_key", "").strip()[:300]
                if not key and not str(s.get("api_key") or "").strip():
                    return tr("Please enter the API key.")
                ip, reason = check_address(address, True)
                if reason:
                    return reason
                try:
                    fp = server_fingerprint(ip, int(port))
                except (OSError, ValueError) as err:
                    if "WRONG_VERSION_NUMBER" in str(err).upper():
                        return tr("At {target} the TS server does not speak https. Is the Web Query on with https "
                                  "(step 2)?",
                                  target=f"{ip}:{port}")
                    return tr("Port {port} does not answer. Is the TS server running and the Web Query on (step 2)?", port=port)
                expected = docker_fingerprint()
                if expected and fingerprint_normal(fp) != expected:
                    # Docker: the bot made the certificate itself, so another one means another server. No key for it.
                    return tr("The TS server at {target} shows another certificate than the one the bot made for it. "
                              "The bot did not send the API key. Does the TS server use /cert/query.pem, and is the "
                              "address right?", target=f"{ip}:{port}")
                # The key stays only in the memory of this session until the fingerprint is confirmed.
                data["setup_fp"] = {"address": address, "port": port, "key": key, "fp": fp, "until": time.time() + 600}
                return ""
            if op == "fp_no":
                data.pop("setup_fp", None)
                return tr("Good that you compared. The bot did not send the API key. Check the address, maybe "
                          "another server answered.")
            if op == "fp_ok":
                is_open = data.pop("setup_fp", None)
                if not is_open or is_open["until"] < time.time():
                    return tr("That took too long. Please check again.")
                raw_ts = {"part": ["ts_server"], "address": [is_open["address"]], "port": [is_open["port"]], "kind": ["https"],
                          "fingerprint": [fingerprint_normal(is_open["fp"])], "api_key": [is_open["key"]]}
                self.setup_free = True   # during setup the page does not ask for the password again
                try:
                    text = self.store_settings(raw_ts)
                finally:
                    self.setup_free = False
                return text
        if step == 4:
            if op == "back":
                to_set("connect")
                return ""
            if op == "allow" and form.get("allow") in ("add", "skip"):
                s["allowlist_self"] = form["allow"] == "add"
                save_settings(s)
                return ""
            if op == "proceed":
                before, s["allowlist_self"] = s.get("allowlist_self"), s.get("allowlist_self") is not False
                if allowlist_file() and not update_allowlist(s, self.bot.own_ip):
                    s["allowlist_self"] = before
                    return tr("The allowlist could not be written. The bot's console says why.")
                event(tr("Website ({name}): allowlist {choice}.", name=self.account["name"],
                         choice=tr("on") if s["allowlist_self"] else tr("skipped")))
                to_set("features")
                return ""
        if step == 5:
            if op == "back":
                to_set("allowlist" if self.allowlist_step_needed() else "connect")
                return ""
            if op == "features":
                name = form.get("bot_name", "").strip()[:30]
                if name and len(name) >= 3:
                    s["bot_name"] = name
                if form.get("afk_channel"):
                    s["afk"]["channel"] = form["afk_channel"][:200]
                if form.get("afk_minutes", "").isdigit():
                    s["afk"]["minutes"] = int(form["afk_minutes"])
                s["afk"]["active"] = "afk" in raw
                s["welcome"].update(active="greeting" in raw, text=form.get("greeting_text", "")[:1000])
                rooms = "rooms" in raw
                save_settings(s)
                if rooms != bool(s["rooms"].get("active")):
                    self.toggle({"op": ["rooms"], "active": ["1" if rooms else "0"]})
                to_set("done")
                event(tr("Website ({name}): setup, features saved.", name=self.account["name"]))
                return tr("Saved.")
        if step == 6 and op == "end":
            to_set("")
            return tr("All set. Have fun!")
        return ""
