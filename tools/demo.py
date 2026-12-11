"""
Builds the demo for GitHub Pages: the real dashboard pages, rendered once with example data, as static HTML in docs/.

    python tools/demo.py

No TS server needed: the bot gets a fake Web Query with made-up people, channels and game servers (no real names,
addresses or keys). The pages keep the real style.css and script.js. tools/demo_assets/demo.js stops forms and buttons, so
nothing is sent anywhere, and demo.css adds the “Demo” band. Run it again after changes to the dashboard.
"""

import hashlib
import html
import math
import os
import random
import re
import shutil
import socket
import sys
import tempfile
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # names with emojis must not crash the console
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
ASSETS = os.path.join(DOCS, "assets")
REPO_URL = "https://github.com/NennMichSchinken/TS6Hambot"
MAX_PAGES = 120

# The demo always shows “today, 21:40”, so the chart of the day looks like a busy evening.
_real_time, _real_localtime, _real_strftime = time.time, time.localtime, time.strftime
_today = _real_localtime()
_OFFSET = time.mktime(_today[:3] + (21, 40, 0, 0, 0, -1)) - _real_time()
time.time = lambda: _real_time() + _OFFSET
time.localtime = lambda t=None: _real_localtime(time.time() if t is None else t)
time.strftime = lambda fmt, t=None: _real_strftime(fmt, time.localtime() if t is None else t)

DATA_FOLDER = tempfile.mkdtemp(prefix="hambot-demo-")
with socket.socket() as _s:
    _s.bind(("127.0.0.1", 0))
    PORT = _s.getsockname()[1]
os.environ["HAMBOT_DATA"] = DATA_FOLDER
os.environ["HAMBOT_PORT"] = str(PORT)
os.environ.pop("HAMBOT_DOCKER", None)
sys.path.insert(0, ROOT)
random.seed(7)

import json  # noqa: E402
from hambot.web.accounts import password_hash, SESSIONS  # noqa: E402

NOW = time.time()
RANKS = [("Newcomer", 5), ("Regular", 20), ("Veteran", 50), ("Elite", 100), ("Master", 250), ("Grandmaster", 500),
         ("Legend", 1000), ("Myth", 2500), ("Eternal", 5000)]

SETTINGS = {
    "language": "en",
    "ts_address": "ts.example.org",
    "webquery_port": 10443,
    "api_key": "example-key",
    "bot_group": "Bot",
    "bot_name": "Hambot",
    "afk": {"active": True, "channel": "AFK", "minutes": 30},
    "music_bot": {"active": True, "name": "Music Bot", "home_channel": "Music"},
    "welcome": {"active": True},
    "ranks": {"active": True, "levels": [{"name": n, "hours": h, "sgid": str(20 + i)} for i, (n, h) in enumerate(RANKS)]},
    "rooms": {"active": True, "parent": "Own rooms", "button": "➕ Own channel", "button_cid": "9", "parent_cid": "8"},
    "new_channels": {"active": True},
    "panels": [{"id": "p1", "name": "Pterodactyl", "api_url": "https://panel.example.org", "api_key": "example"}],
    "game_servers": [
        {"name": "Minecraft", "game": "minecraft", "address": "mc.example.org:25565", "control": "panel", "panel": "p1",
         "panel_server_id": "a1b2", "start_all": True, "status_channel_id": "12"},
        {"name": "Valheim", "game": "steam", "address": "games.example.org:2457", "control": "panel", "panel": "p1",
         "panel_server_id": "c3d4", "start_all": True},
        {"name": "Counter-Strike 2", "game": "steam", "address": "games.example.org:27015", "control": "script",
         "script_url": "https://games.example.org/hook", "script_key": "example", "start_all": True},
        {"name": "Satisfactory", "game": "other", "address": "", "control": "status", "start_all": True},
    ],
    "update": {"check": False},
    "website": {"active": True, "https": False, "port": PORT, "admin_name": "admin", "accounts": [
        {"name": "admin", "hash": password_hash("demo-admin"), "admin": True, "snapshot": 0, "language": "en"},
        {"name": "Sam", "hash": password_hash("demo-sam"), "admin": False, "snapshot": 0,
         "permissions": ["games_start", "music_bot"]},
        {"name": "Kim", "hash": password_hash("demo-kim"), "admin": False, "snapshot": 0,
         "permissions": ["games_start", "games_stop", "crowd"]},
    ]},
}
PEOPLE = ["Alex", "Sam", "Kim", "Robin", "Jo", "Max", "Lena", "Tom", "Mia", "Chris", "Nora", "Ben", "Finn", "Ella"]
HOURS = [1450, 820, 610, 380, 240, 130, 95, 60, 33, 21, 12, 7, 3, 1]
TIMES = {str(100 + i): {"name": n, "seconds": HOURS[i] * 3600 + i * 517, "last_seen": NOW - i * 3600 * 5}
         for i, n in enumerate(PEOPLE)}
with open(os.path.join(DATA_FOLDER, "manage.json"), "w", encoding="utf-8") as f:
    json.dump(SETTINGS, f, ensure_ascii=False)
with open(os.path.join(DATA_FOLDER, "data.json"), "w", encoding="utf-8") as f:
    json.dump({"times": TIMES, "rooms": {"10": {"owner": "103", "name": "Robin", "title": "Robin's room",
                                                 "since": NOW - 5400}}}, f)

from hambot import common, i18n  # noqa: E402
from hambot.bot import Bot  # noqa: E402
from hambot.permissions import ASSIGN_PERMISSIONS, ASSIGN_POWER, on_value, SERVER_SWITCH, TARGET_PERMISSIONS  # noqa: E402
from hambot.web import channels as channels_module, groups as groups_module  # noqa: E402
from hambot.web.layout import PAGES  # noqa: E402
from hambot.web.server import Website, start_website  # noqa: E402




# --- Fake TS server ----------------------------------------------------------------------------------------------

def channel(cid, name, pid=0, order=0):
    return {"cid": str(cid), "pid": str(pid), "channel_order": str(order), "channel_name": name, "total_clients": "0",
            "channel_flag_permanent": "1", "channel_flag_default": "1" if cid == 1 else "0", "channel_icon_id": "0",
            "channel_maxclients": "-1", "channel_flag_password": "0", "channel_needed_subscribe_power": "0"}


CHANNELS = [channel(1, "Lobby"), channel(2, "[cspacer]━━ Talk ━━", order=1), channel(3, "Chill", order=2),
            channel(4, "Gaming", order=3), channel(5, "Squad 1", 4), channel(6, "Squad 2", 4, 5),
            channel(7, "Music", order=4), channel(8, "Own rooms", order=7), channel(9, "➕ Own channel", 8),
            channel(10, "Robin's room", 8, 9), channel(11, "[cspacer]━━ Game servers ━━", order=8),
            channel(12, "✅ Minecraft: 6/20", order=11), channel(13, "✅ Valheim: 3/10", order=12),
            channel(14, "🔴 Counter-Strike 2: offline", order=13), channel(15, "AFK", order=14)]
GROUPS = [("2", "Admin", 75), ("11", "Moderator", 50), ("6", "Member", 30), ("7", "Friends", 25), ("8", "Guest", 0),
          ("9", "Bot", 70), ("10", "DJ", 26)] + [(str(20 + i), f"{n} · {h} h", 10) for i, (n, h) in enumerate(RANKS)]
CLIENTS = []

# Permissions like the bot sets them with the hierarchy: level of the group (joining, uploading, being hit), whom it hits
# (move, kick from channel, kick from server, ban) and its switches.
LEVEL = {"2": 75, "11": 40, "6": 30, "9": 30, "10": 20, "7": 10}
HITS = {"2": (75, 75, 75, 75), "11": (30, 30, 20, 0), "6": (0, 0, 0, 0), "9": (30, 0, 0, 0), "10": (1, 0, 0, 0)}
SWITCHES = {"2": ["poke", "prio", "see_ip", "see_all", "everywhere_join", "channel_short", "channel_fixed", "edit", "delete"],
            "11": ["poke", "prio", "channel_short", "edit", "see_all"], "6": ["poke", "channel_short"], "7": ["poke"],
            "9": ["see_all", "everywhere_join"], "10": ["poke", "prio"]}


def group_permissions(sgid):
    level = LEVEL.get(sgid, 0)
    perms = {"b_client_info_view": 1, "i_group_needed_modify_power": 75, "i_group_needed_member_add_power": 75,
             "i_group_needed_member_remove_power": 75, "i_channel_subscribe_power": 75, "i_channel_description_view_power": 75}
    for key, _, _, _, permissions in SERVER_SWITCH:
        if key in SWITCHES.get(sgid, []):
            perms.update({p: on_value(v) for p, v in permissions.items()})
    for (_, _, _, power, needed, extra), hits in zip(TARGET_PERMISSIONS, HITS.get(sgid, (0, 0, 0, 0))):
        if hits:
            perms.update({power: hits, **extra})
        perms[needed] = level
    perms["i_channel_join_power"] = 100 if sgid == "2" else level
    perms["i_ft_file_upload_power"] = 100 if sgid == "2" else level
    if sgid in ("2", "11"):   # who may give groups: Admin all, Moderator only DJ and Friends
        perms.update({p: 75 if sgid == "2" else 10 for p in ASSIGN_POWER})
    if sgid in ("7", "10"):
        perms.update({p: 10 for p in ASSIGN_PERMISSIONS})
    return [{"permsid": k, "permvalue": str(v)} for k, v in perms.items() if v]


# Channels: join from this level on, upload from this level on (41: only admins), 100 talk power: nobody may talk
CHANNEL_NEEDS = {"1": (0, 41), "4": (10, 30), "5": (10, 41), "6": (10, 41), "7": (0, 20), "15": (0, 41)}


def channel_permissions(cid):
    join, upload = CHANNEL_NEEDS.get(cid, (0, 41))
    perms = {"i_channel_needed_join_power": join, "i_ft_needed_file_upload_power": upload,
             "i_client_needed_talk_power": 100 if cid == "15" else 0}
    return [{"permsid": k, "permvalue": str(v)} for k, v in perms.items() if v]


def client(clid, name, cid, groups, dbid, **more):
    c = {"clid": str(clid), "cid": str(cid), "client_database_id": str(dbid), "client_nickname": name,
         "client_type": "0", "client_servergroups": groups, "client_away": "0", "client_output_muted": "0",
         "client_input_muted": "0", "client_idle_time": "4000", "client_flag_talking": "0",
         "client_lastconnected": str(int(NOW - 3600)), "client_created": str(int(NOW - 86400 * 200)),
         "client_unique_identifier": f"demo{dbid}="}
    c.update(more)
    CLIENTS.append(c)


for _args, _more in [((1, "Alex", 5, "2,26", 100), {}), ((2, "Sam", 5, "6,25", 101), {}), ((3, "Kim", 5, "6,24", 102), {}),
                     ((4, "Robin", 10, "7,24", 103), {}), ((5, "Jo", 3, "6,23", 104), {"client_output_muted": "1"}),
                     ((6, "Max", 3, "7,22", 105), {}), ((7, "Lena", 6, "6,22", 106), {}), ((8, "Tom", 6, "8,21", 107), {}),
                     ((9, "Mia", 15, "8,21", 108), {"client_away": "1", "client_idle_time": "2400000"}),
                     ((10, "Music Bot", 7, "9", 200), {})]:
    client(*_args, **_more)


class FakeQuery:
    """Answers the Web Query commands the dashboard reads. Everything that would change something does nothing."""
    GAP = 0
    host, port = "ts.example.org", 10443

    def __str__(self):
        return "ts.example.org:10443"

    def cmd(self, command, params=None, flags=(), server=True):
        p = params or {}
        if command == "clientlist":
            return [dict(c) for c in CLIENTS]
        if command == "channellist":
            return [dict(c, total_clients=str(sum(1 for x in CLIENTS if x["cid"] == c["cid"]))) for c in CHANNELS]
        if command == "servergrouplist":
            return ([{"sgid": s, "name": n, "type": "1", "iconid": "0", "savedb": "1", "sortid": str(100 - pw)}
                     for s, n, pw in GROUPS] + [{"sgid": "1", "name": "Guest Server Query", "type": "2"}])
        if command == "channelgrouplist":
            return [{"cgid": "5", "name": "Channel Admin", "type": "1"}, {"cgid": "6", "name": "Operator", "type": "1"},
                    {"cgid": "8", "name": "Guest", "type": "1"}, {"cgid": "9", "name": "Room owner", "type": "1"}]
        if command == "servergroupclientlist":
            sgid = str(p.get("sgid"))
            return [{"cldbid": c["client_database_id"], "client_nickname": c["client_nickname"],
                     "client_unique_identifier": c["client_unique_identifier"]}
                    for c in CLIENTS if sgid in c["client_servergroups"].split(",")]
        if command == "serverinfo":
            return [{"virtualserver_name": "Example Community", "virtualserver_maxclients": "32",
                     "virtualserver_default_server_group": "8", "virtualserver_default_channel_group": "8",
                     "virtualserver_default_channel_admin_group": "5", "virtualserver_uptime": "864000"}]
        if command == "servergrouppermlist":
            return group_permissions(str(p.get("sgid")))
        if command == "channelgrouppermlist":
            return ([{"permsid": "i_client_kick_from_channel_power", "permvalue": "25"}] if str(p.get("cgid")) in ("5", "6", "9") else [])
        if command == "channelpermlist":
            return channel_permissions(str(p.get("cid")))
        if command == "clientdblist":
            if int(p.get("start", 0)) > 0:
                return []
            return [{"cldbid": k, "client_nickname": v["name"], "client_lastconnected": str(int(v["last_seen"]))}
                    for k, v in TIMES.items()]
        if command == "whoami":
            return [{"client_id": "99", "client_nickname": "Hambot", "client_database_id": "1"}]
        return []


def direct(q, command, values=None, flags=()):
    return q.cmd(command, values, flags)


channels_module.patient = groups_module.patient = direct   # no pause between the commands, it is all made up


# --- Bot with example data ---------------------------------------------------------------------------------------

def make_bot():
    s = common.load_settings()
    bot = Bot(s)
    bot.q = FakeQuery()
    bot.connection = {"connected": True, "since": NOW - 86400, "reason": "", "address": "ts.example.org:10443"}
    bot.update_groups(force=True)
    bot.groups_fresh = True
    bot.cycle()
    bot.name_state = {"ok": True, "name": "Hambot", "reason": ""}
    midnight = time.mktime(time.localtime(NOW)[:3] + (0, 0, 0, 0, 0, -1))
    bot.history, t = [], midnight
    while t <= NOW:   # one value per minute: a calm morning, a busier evening
        h = (t - midnight) / 3600
        base = 1.5 + 2.5 * math.exp(-((h - 13) / 2.5) ** 2) + 8 * math.exp(-((h - 21) / 2.8) ** 2)
        bot.history.append((t, max(0, round(base + random.uniform(-0.8, 0.8)))))
        t += 60
    bot.history[-1] = (bot.history[-1][0], 9)
    bot.today = {}
    for i, name in enumerate(PEOPLE[:11]):
        came = NOW - (11 - i) * 1800 - 600
        bot.today[str(100 + i)] = {"name": name, "came": came, "last_seen": NOW if i < 9 else came + 1800,
                                   "seconds": (NOW - came) * (0.9 if i < 9 else 0.3)}
    # Day values of the 7 days before, for the comparison in the tiles: a little calmer than today.
    bot.data["days"] = {}
    for back in range(7, 0, -1):
        online, here = [], []
        for part in range(144):
            h = part / 6
            online.append(max(0, round(1 + 2 * math.exp(-((h - 13) / 2.5) ** 2) + 7 * math.exp(-((h - 21) / 2.8) ** 2)
                                       + random.uniform(-0.6, 0.6))))
            here.append(round(9 * min(1.0, h / 21.7)))
        bot.data["days"][time.strftime("%Y-%m-%d", time.localtime(NOW - back * 86400))] = {"online": online, "here": here}
    bot.music = {"name": "Music Bot", "cid": "7", "title": "Lo-fi beats to relax to"}
    bot.games = {
        "Minecraft": {"condition": "online", "online": 6, "max": 20, "host": "mc.example.org", "panel": "running"},
        "Valheim": {"condition": "online", "online": 3, "max": 10, "host": "games.example.org", "panel": "running"},
        "Counter-Strike 2": {"condition": "offline", "online": None, "max": None, "panel": "offline"},
        "Satisfactory": {"condition": "online", "online": None, "max": None, "panel": None},
    }
    common.EVENTS.clear()
    for minutes_ago, text in [(240, "Website: admin signed in."), (190, "Lena joined."), (175, "Tom joined."),
                              (150, "Rank: Max is now Master."), (120, "Minecraft: started by Sam via TeamSpeak."),
                              (95, "Robin got an own room: Robin's room"), (80, "Mia joined."),
                              (61, "AFK: Mia moved to AFK (idle 30 min)."), (40, "Chris left."),
                              (25, "Music bot: Music Bot (alone) back to Music."),
                              (12, "Website (Kim): Valheim started."), (3, "Welcomed: Tom")]:
        common.EVENTS.appendleft((time.strftime("%d.%m. %H:%M", time.localtime(NOW - minutes_ago * 60)), text))
    return bot


# --- Render and save ---------------------------------------------------------------------------------------------

TOKEN = "demo"


def signed_in(self):
    """Demo only: every request is the admin, without signing in."""
    self.account = self.find_account("admin")
    i18n.put("en")
    return TOKEN, SESSIONS.setdefault(TOKEN, {"until": time.time() + 86400, "notice": "", "name": "admin", "snapshot": 0})


def get(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=20) as r:
        return r.read()


def file_name(url):
    """/groups?view=permissions -> groups--view-permissions.html, / -> index.html"""
    parts = urllib.parse.urlsplit(url)
    base = "index" if parts.path in ("", "/") else parts.path.strip("/").replace("/", "-")
    query = "-".join(f"{k}-{v}" for k, v in urllib.parse.parse_qsl(parts.query))
    query = re.sub(r"[^\w-]+", "", query)[:60]
    return f"{base}--{query}.html" if query else f"{base}.html"


ATTR = re.compile(r"""\b(href|src|action)=(?:'([^']*)'|"([^"]*)"|([^\s>'"]+))""")


def links(page_html):
    for m in ATTR.finditer(page_html):
        if m.group(1) != "href":
            continue
        url = html.unescape(m.group(2) or m.group(3) or m.group(4) or "")
        parts = urllib.parse.urlsplit(url)
        if url.startswith("/") and not url.startswith("//") and parts.path in PAGES:
            yield urllib.parse.urlunsplit(("", "", parts.path, parts.query, ""))


# Version of demo.css and demo.js for their addresses (?v=…), like the bot does it for style.css and script.js.
def demo_version():
    digest = hashlib.sha256()
    for name in ("demo.css", "demo.js"):
        with open(os.path.join(ROOT, "tools", "demo_assets", name), "rb") as f:
            digest.update(f.read())
    return digest.hexdigest()[:10]


DEMO_VERSION = demo_version()


def rewrite(page_html, known, icons):
    def attr(m):
        name, raw = m.group(1), m.group(2) or m.group(3) or m.group(4) or ""
        url = html.unescape(raw)
        parts = urllib.parse.urlsplit(url)
        if name == "action":
            new = "#"
        elif not url.startswith("/") or url.startswith("//"):
            return m.group(0)
        elif parts.path in ("/style.css", "/script.js"):
            # Keeps ?v=… of the bot: after a rebuild the browser loads the new file instead of an old one from its cache.
            new = "assets" + parts.path + (f"?{parts.query}" if parts.query else "")
        elif parts.path.startswith("/icon/"):
            icons.add(parts.path)
            new = "assets" + parts.path
        else:
            target = urllib.parse.urlunsplit(("", "", parts.path, parts.query, ""))
            name_ = known.get(target) or known.get(parts.path) or "index.html"
            new = name_ + (f"#{parts.fragment}" if parts.fragment else "")
        return f"{name}=\"{html.escape(new, quote=True)}\""
    page_html = ATTR.sub(attr, page_html)
    band = (f"<div class=\"demo-band\" role=note><b>Demo</b><span>Example data. Buttons and forms do nothing here.</span>"
            f"<a href=setup.html>Setup</a><a href=\"{REPO_URL}\">Get TS6Hambot →</a></div>")
    page_html = re.sub(r"(<main[^>]*>)", lambda m: m.group(1) + band, page_html, count=1)
    setup_band = band.replace("demo-band", "demo-band ew-band").replace("<a href=setup.html>Setup</a>", "<a href=index.html>Dashboard</a>")
    page_html = page_html.replace("<div class=ew>", "<div class=ew>" + setup_band, 1)
    csp = ("<meta http-equiv=Content-Security-Policy content=\"default-src 'none'; script-src 'self'; style-src 'self'; "
           "font-src 'self'; img-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'\">")
    page_html = page_html.replace("<meta charset=utf-8>", "<meta charset=utf-8>" + csp, 1)
    # demo.js in the head: it sets the stored light/dark choice before the page is drawn (no flash) and stops forms
    # before script.js runs.
    page_html = re.sub(r'(<link rel=stylesheet href="assets/style\.css[^"]*">)',
                       lambda m: m.group(1) + f'<link rel=stylesheet href="assets/demo.css?v={DEMO_VERSION}">'
                       f'<script src="assets/demo.js?v={DEMO_VERSION}"></script>', page_html, count=1)
    return page_html


def badge_text(version=None):
    """“1.1.0 (Beta)” -> “1.1.0 beta”, as on the version badge in the README."""
    version = common.VERSION if version is None else version
    return re.sub(r"\s+", " ", re.sub(r"[()]", "", version)).strip().lower()


def version_badge():
    """docs/badges/version.svg from VERSION, so the badge in the README can't stay on an old version."""
    text = badge_text()
    left, right = 55, round(len(text) * 6.3 + 6)
    width = left + right
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="20" role="img" aria-label="version: {text}">'
           f'<title>version: {text}</title><clipPath id="r"><rect width="{width}" height="20" rx="3"/></clipPath>'
           f'<g clip-path="url(#r)"><rect width="{left}" height="20" fill="#3b3f42"/><rect x="{left}" width="{right}" '
           f'height="20" fill="#14866a"/></g><g fill="#fff" text-anchor="middle" '
           f'font-family="Verdana,DejaVu Sans,Geneva,sans-serif" font-size="11"><text x="{left / 2:g}" y="14">version</text>'
           f'<text x="{left + right / 2:g}" y="14">{html.escape(text)}</text></g></svg>')
    os.makedirs(os.path.join(DOCS, "badges"), exist_ok=True)
    with open(os.path.join(DOCS, "badges", "version.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)


def main():
    bot = make_bot()
    web = start_website(bot, bot.s)
    if web["error"]:
        sys.exit(web["error"])
    Website.https = True   # no “without https” notice: the demo is only read locally here
    Website.session = signed_in
    helper = Website.__new__(Website)   # loads the permissions once, like the button on the Channels page does
    helper.account = bot.s["website"]["accounts"][0]
    helper.fetch_channel_permissions_without_job()
    bot.read_job = None
    helper.fetch_known()   # everyone who was ever here, for the “+” of a group

    # Crawl from the menu pages: every page and view the pages link to (tabs, side drawers), at most MAX_PAGES.
    pages, queue = {}, ["/"] + sorted(p for p in PAGES if p != "/components")
    while queue and len(pages) < MAX_PAGES:
        url = queue.pop(0)
        if url in pages:
            continue
        try:
            pages[url] = get(url).decode("utf-8")
        except OSError as err:
            print("skipped", url, err)
            continue
        queue += [u for u in links(pages[url]) if u not in pages and "/components" not in u]
    bot.s["setup"] = "features"   # one page of the setup in the browser, as a preview
    setup_html = get("/").decode("utf-8")
    bot.s["setup"] = ""

    known = {url: file_name(url) for url in pages}
    known["/setup"] = "setup.html"
    for folder in (ASSETS,):
        shutil.rmtree(folder, ignore_errors=True)
    for old in os.listdir(DOCS) if os.path.isdir(DOCS) else []:
        if old.endswith(".html"):
            os.remove(os.path.join(DOCS, old))
    os.makedirs(os.path.join(ASSETS, "icon"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "fonts"), exist_ok=True)
    icons = set()
    for url, page_html in list(pages.items()) + [("/setup", setup_html)]:
        with open(os.path.join(DOCS, known[url]), "w", encoding="utf-8", newline="\n") as f:
            f.write(rewrite(page_html, known, icons))
    for path in sorted(icons):
        with open(os.path.join(ASSETS, path.lstrip("/")), "wb") as f:
            f.write(get(path))
    css = get("/style.css").decode("utf-8")
    for font in sorted(set(re.findall(r"url\(/fonts/([\w.-]+)\)", css))):
        with open(os.path.join(ASSETS, "fonts", font), "wb") as f:
            f.write(get("/fonts/" + font))
    with open(os.path.join(ASSETS, "style.css"), "w", encoding="utf-8", newline="\n") as f:
        f.write(css.replace("url(/fonts/", "url(fonts/"))
    with open(os.path.join(ASSETS, "script.js"), "wb") as f:
        f.write(get("/script.js"))
    for name in ("demo.css", "demo.js"):
        shutil.copy(os.path.join(ROOT, "tools", "demo_assets", name), os.path.join(ASSETS, name))
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    version_badge()
    shutil.rmtree(DATA_FOLDER, ignore_errors=True)
    print(f"Demo built: {len(pages) + 1} pages, {len(icons)} icons in {os.path.relpath(DOCS, ROOT)}")


if __name__ == "__main__":
    main()
