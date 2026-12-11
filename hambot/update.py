"""
Notice about new versions. Once a day the bot asks GitHub for the latest release (read only, without signing in). If
there is a newer version, the console says so and the admin sees it at the top of the dashboard. Updating is done by the
operator (Docker, Pterodactyl, Python): the bot never downloads and runs code by itself.

An important release (a security hole, a bad bug) has a line “Important: what it is about” in its notes. The notice is then
yellow, shows this line and comes back after a day even if someone pressed “Later”.

Turn off: dashboard → Admin → Connection → “Check for new versions” (manage.json: update → check).
"""

import http.client
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

from .common import log, VERSION
from .i18n import short_detail, tr_bot

# The public repo (“owner/name”). Empty: the bot does not check.
REPO = "NennMichSchinken/TS6Hambot"
GAP = 24 * 3600        # once a day
FIRST_GLANCE = 60          # one minute after the start
MANUAL_GAP = 60            # “Check now” at most once a minute (GitHub allows 60 requests an hour without signing in)
STATE = {"time": 0, "new": "", "url": "", "dots": [], "important": "", "error": ""}
_reported = set()
_CHECK_LOCK = threading.Lock()


def version_numbers(text):
    """“v1.4.0” or “1.0.0 (Beta)” -> (1, 4, 0). Without numbers: ()."""
    m = re.search(r"(\d+(?:\.\d+)*)", str(text or ""))
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def is_new(new, old=VERSION):
    a, b = version_numbers(new), version_numbers(old)
    length_val = max(len(a), len(b))
    return bool(a) and a + (0,) * (length_val - len(a)) > b + (0,) * (length_val - len(b))


def installed_with():
    """docker, egg or python. The bot tells by the environment variables of Docker and Pterodactyl."""
    if os.environ.get("HAMBOT_DOCKER"):
        return "docker"
    if os.environ.get("HAMBOT_EGG") or os.environ.get("P_SERVER_UUID"):
        return "egg"
    return "python"


def plain(text):
    """A line from the release notes without Markdown, at most 140 characters."""
    return re.sub(r"[*_`#>\[\]]|\(https?://[^)]*\)", "", text).strip()[:140]


def dots_off(text, at_most=4):
    """The first bullet points from the release notes. Not those that say thanks, they stand at the top there."""
    dots, thanks = [], False
    for line in str(text or "").splitlines():
        title = re.match(r"\s*(?:#{1,6}\s+(.+)|\*\*([^*]+)\*\*:?\s*$)", line)
        if title:
            thanks = plain(title[1] or title[2]).lower().startswith(("thank", "danke", "credits"))
        m = re.match(r"\s*[-*•]\s+(.+)", line)
        if m and not thanks and plain(m[1]):
            dots.append(plain(m[1]))
        if len(dots) >= at_most:
            break
    return dots


def important(text):
    """What makes a release important: the line “Important: …” in its notes, otherwise empty."""
    m = re.search(r"^[\s>*_-]*important\**\s*:\s*\**\s*(.+)$", str(text or ""), re.I | re.M)
    return plain(m[1]) if m else ""


def look_up(repo=None):
    """
    Asks GitHub for the last releases and fills STATE with the newest one. Important is also what was skipped: if an
    important release came out between the installed version and the newest. Returns STATE.
    """
    repo = repo if repo is not None else REPO
    if not re.fullmatch(r"[\w.-]{1,39}/[\w.-]{1,100}", repo or ""):
        return STATE
    send_request = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases?per_page=15",
                                     headers={"User-Agent": "TS6Hambot", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(send_request, timeout=10) as answer:
            data = json.loads(answer.read(2000000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as err:
        if err.code == 404:   # repo without a published version: nothing new, no error
            STATE.update(time=time.time(), new="", url="", dots=[], important="", error="")
        else:
            STATE.update(time=time.time(), error=f"HTTP {err.code}")
        return STATE
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as err:
        STATE.update(time=time.time(), error=short_detail(getattr(err, "reason", err)))
        return STATE
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        STATE.update(time=time.time(), error=tr_bot("unknown answer from GitHub"))
        return STATE
    found = sorted((r for r in data if not r.get("draft") and not r.get("prerelease")
                    and is_new(str(r.get("tag_name") or "")[:30])), key=lambda r: version_numbers(str(r["tag_name"])[:30]), reverse=True)
    newest = found[0] if found else {}
    tag = str(newest.get("tag_name") or "")[:30]
    url = str(newest.get("html_url") or "")
    if not url.startswith(f"https://github.com/{repo}/"):
        url = f"https://github.com/{repo}/releases"
    new = ".".join(map(str, version_numbers(tag))) if is_new(tag) else ""
    STATE.update(time=time.time(), new=new, url=url, dots=dots_off(newest.get("body")),
                 important=next((i for i in (important(r.get("body")) for r in found) if i), ""), error="")
    if new and new not in _reported:
        _reported.add(new)
        log(tr_bot("Update: version {new} is available (you have {current}). How to: dashboard → Admin → Connection.",
                   new=new, current=VERSION))
    return STATE


def band_hidden(settings):
    """Whether someone pressed “Later” for this version. For an important one that only counts for a day."""
    if settings.get("later") != STATE["new"]:
        return False
    try:
        ago = time.time() - float(settings.get("later_time") or 0)
    except (TypeError, ValueError):
        ago = GAP
    return not STATE["important"] or 0 <= ago < GAP


def check_now():
    """“Check now” in the dashboard. False if the last check was less than a minute ago (then nothing is asked). Under
    a lock, so several clicks at once ask GitHub only once."""
    with _CHECK_LOCK:
        if STATE["time"] and 0 <= time.time() - STATE["time"] < MANUAL_GAP:
            return False
        look_up()
        return True


def loop(settings):
    """Runs in the background: shortly after the start, then once a day. If the check is off, it only waits."""
    time.sleep(FIRST_GLANCE)
    while True:
        try:
            if settings.get("update", {}).get("check", True) and REPO:
                look_up()
        except Exception as err:   # an unexpected answer must not end the daily check for good
            STATE.update(time=time.time(), error=short_detail(err))
            log(tr_bot("Update: check failed ({error}).", error=err))
        time.sleep(3600)
        while time.time() - STATE["time"] < GAP and STATE["time"]:
            time.sleep(3600)


def start(settings):
    threading.Thread(target=loop, args=(settings,), daemon=True).start()
