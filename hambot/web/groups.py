"""Groups page: members and permissions of the server groups."""

import collections
import hashlib
import json
import re
import threading
import time
import urllib.parse

from ..common import event, log, save_settings
from ..permissions import (
    on_value, OWNER_GROUP, CHANNEL_SWITCH, FILE_LIMITS, guest_missing, is_separator, permission_value, switch_on, PROTECTION_ONLY_BOT,
    SERVER_SWITCH, Unsuitable, ADMIN_ADD_POWER, CHANNEL_LADDERS, ASSIGN_PERMISSIONS, ASSIGN_POWER, TARGET_PERMISSIONS, TOP_FIXED,
    check_ranking, compute_assign, compute_hierarchy, compute_moves, compute_ranking, compute_targets, grants_admin, insert_level,
    keep_values, level_numbers, like_neighbour, MOVE_NEEDED, MOVE_POWER, MUSIC_NEEDED
)
from ..helpers import icon_value
from ..query import patient, new_groups_id, QueryError
from ..ts_icons import save_icons
from .accounts import LOCK
from .widgets import drawer_link, open_param, picker_entry, sect, switch_entry, tray, page_tabs
from .layout import avatar, e, GROUPS_ICONS, icon, icon_for, loading_card, li, Notice, pill, ts_icon, time_of_day, hidden
from ..i18n import all_translations, tr, tr_bot


class Clash(ValueError):
    """
    The numbers of two groups don't fit together. other: the group whose numbers are in the way, if it does not follow
    the hierarchy, verb and column: what it is about.
    """
    other = verb = column = None


ONLINE_TEXT = "<span class='dot good'></span>online"

class GroupsPages:
    """Groups page: members and permissions of the server groups. Part of the Website class (web/server.py)."""

    def groups_page(self, d):
        if not d:
            return self.not_connected()
        view = (urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("view") or [""])[0]
        if not self.is_admin() or view not in ("permissions", "hierarchy"):
            view = ""
        tab = page_tabs("/groups", view, [("", tr("Members")), ("permissions", tr("Permissions")), ("hierarchy", tr("Hierarchy"))]
                              if self.is_admin() else [])
        if view:
            return tab + self.permissions_page()
        return tab + self.members_page(d)

    def members_page(self, d):
        ranks = self.rank_icons()
        default = str((self.bot.groups_state or {}).get("default") or "")
        may = self.may("manage")
        normal, rank_cards, drawers = [], [], []
        online = {c.get("client_database_id") for c in d["clients"]}
        is_open = open_param(self.path)
        for g in d["groups"]:
            sgid = g["sgid"]
            items = [m for m in d["members"].get(sgid, []) if m.get("cldbid")]
            if is_separator(g.get("name", "")) and not items:
                continue  # separators from the TS program, e.g. “━━━━━”
            locked = self.group_locked(sgid)
            # only the bot assigns ranks and bait, protected groups only the admin account
            manage = may and not locked
            def take(m):
                return (f"<form method=post action=/action>{hidden(op='take_group', sgid=sgid, cldbid=m['cldbid'], name=m.get('client_nickname', ''))}"
                        f"<button class=x title='{tr('Remove from the group')}' aria-label='{tr('Remove {name} from the group', name=e(m.get('client_nickname', '')))}'>"
                        f"{li('x')}</button></form>" if manage else "")
            # At most 5 people on the card, otherwise 4 and “+ N”. Everyone is in the side panel, with search.
            sid = f"sl-g{sgid}"
            show = items if len(items) <= 5 else items[:4]
            chips = "".join(f"<span class=chip>{e(m.get('client_nickname') or m.get('cldbid'))}{take(m)}</span>" for m in show)
            if len(items) > 5:
                chips += drawer_link("/groups", sid, f"+ {len(items) - 4}", "chip more")
            if items:
                lines = "".join(
                    f"<div class=prow data-name='{e(str(m.get('client_nickname') or '').lower())}'>{avatar(m.get('client_nickname') or '?')}"
                    f"<div class=lp-nm><b>{e(m.get('client_nickname') or m.get('cldbid'))}</b><small>"
                    f"{ONLINE_TEXT if m.get('cldbid') in online else 'offline'}</small></div>{take(m)}</div>"
                    for m in sorted(items, key=lambda m: str(m.get('client_nickname') or '').lower()))
                plus_button = (f"<a class='btn u-mr-auto' href='/groups?plus={sgid}#plus'>{li('plus')}{tr('Person')}</a>"
                              if manage and sgid not in ranks else
                              f"<span class='dim u-mr-auto u-as-center u-fs-small'>{tr('Only the bot assigns it')}</span>"
                              if sgid in ranks else "")
                drawers.append(tray(
                    sid, icon(self.groups_icon(sgid, g.get("name", ""))), g.get("name", ""),
                    f"<div class=mg-search><input type=text data-search=gl-{sgid} placeholder='{tr('Search name')}' aria-label='{tr('Search name')}' "
                    f"autocomplete=off></div><div class=mg-list id=gl-{sgid}>{lines}</div>", is_open == sid, action=None,
                    footer=f"{plus_button}<button type=button class='btn quiet' data-drawer-close>{tr('Close')}</button>", close_link="/groups"))
            bait = sgid == self.bot.bait_sgid()
            if sgid in ranks:
                action = f"<span class=pill title='{e(locked)}'>{li('lock')}{tr('Rank')}</span>"
            elif bait:
                action = f"<span class='pill bad' title='{e(locked)}'>{li('target')}{tr('Trap')}</span>"
            elif sgid == default:
                action = f"<span class=pill title='{tr('Everyone without another server group gets it')}'>{tr('Default')}</span>"
            elif locked:
                action = f"<span class=pill title='{e(locked)}'>{li('lock')}{tr('admin only')}</span>" if may else ""
            elif manage:
                plate = (f"<span class=dim title='{tr('Protected: only via this website')}'>{li('plate')}</span>"
                          if sgid in map(str, self.bot.s["security"].get("only_website") or []) else "")
                action = (f"{plate}<a class='ibtn white' href='/groups?plus={sgid}#plus' title='{tr('Give someone the group')}' "
                          f"aria-label='{tr('Give someone “{name}”', name=e(g.get('name', '')))}'>{li('plus')}</a>")
            else:
                action = ""
            if self.is_admin() and sgid not in ranks:
                action += (f"<a class=ibtn href='/groups?more={sgid}#more' title='{tr('Group settings')}' "
                           f"aria-label='{tr('Settings of “{name}”', name=e(g.get('name', '')))}'>{li('dots')}</a>")
            if bait:
                content = f"<p class=blank>{tr('Nobody has it. Whoever assigns it in the TS program gets kicked from the server.')}</p>"
            elif sgid == default and not items:
                content = f"<p class=blank>{tr('Everyone without another server group has it.')}</p>"
            else:
                content = f"<div class=chips>{chips}</div>" if chips else f"<p class=blank>{tr('Nobody yet')}</p>"
            number = (drawer_link("/groups", sid, str(len(items)), "cnt click") if items else "<span class=cnt>0</span>")
            card = (f"<article class='panel gcard{' bait' if bait else ''}' data-drawer-card={sid}><div class=gkopf>"
                     f"{icon(self.groups_icon(sgid, g.get('name', '')))}<b>{e(g.get('name', ''))}</b>"
                     f"{'' if bait else number}<div class=right>{action}</div></div>{content}</article>")
            (rank_cards if sgid in ranks else normal).append(card)
        legend = ""
        if may:
            legend = (f"<div class=legend><span><span class='ibtn white mini'>{li('plus')}</span>"
                       f"{tr('give someone the group, even when they are offline')}</span>"
                       f"<span>{li('plate')}{tr('protected: admin account only')}</span>"
                       f"<span>{li('lock')}{tr('only the bot assigns it')}</span></div>")
        rank_part = (f"<section class=section><div class=ph><h2>{tr('Ranks')}</h2><span class=count>{li('lock')}"
                     f"{tr('the bot assigns them by hours')}</span></div><div class=groups data-flip>{''.join(rank_cards)}</div></section>"
                     if rank_cards else "")
        permissions = ""
        plus = (urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("plus") or [""])[0]
        panel = self.plus_panel(d, plus) if plus.isdigit() else ""
        more = (urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("more") or [""])[0]
        if more.isdigit() and not panel:
            panel = self.more_panel(d, more)
        return f"{legend}<div class=groups data-flip>{''.join(normal)}</div>{rank_part}{permissions}{panel}{''.join(drawers)}"

    # --- “⋮”: settings of a single group (admin only) ---

    def more_panel(self, d, sgid):
        """Side panel for the ⋮ of a group: change or remove the icon, jump to its permissions."""
        g = next((g for g in d["groups"] if g["sgid"] == sgid), None)
        if g is None or not self.is_admin() or sgid in self.rank_icons():
            return ""
        name = g.get("name", "")
        bait = sgid == self.bot.bait_sgid()
        now = str(g.get("iconid") or "0")
        has_icon = now not in ("", "0")
        is_known = ts_icon(now)
        if is_known:
            snapshot = tr("The dashboard already shows the icon from TeamSpeak.")
        elif has_icon:
            snapshot = (tr("The group has an icon in TeamSpeak, but the dashboard doesn't know the file yet. Upload the "
                        "same file here and it shows it."))
        else:
            snapshot = tr("The group has no icon yet.")
        gone = (f"<form method=post action=/groups>{hidden(op='icon_gone', sgid=sgid)}"
               f"<button class='btn small danger' data-question='{tr('Remove the icon of “{name}”?', name=e(name))}'>{tr('Remove icon')}</button></form>"
               if has_icon else "")
        icon_part = (f"<section class=more-part><h3>{li('image')}Icon</h3>"
                     f"<div class=icon-now>{icon(self.groups_icon(sgid, name))}<p>{snapshot}</p></div>"
                     f"<form method=post action=/icons enctype=multipart/form-data class=upload>"
                     f"<input type=hidden name=group value={sgid}>"
                     f"<input type=file name=icons accept='image/png,image/jpeg,image/gif' required aria-label='{tr('Icon file')}'>"
                     f"<button class='btn primary small'>{tr('Upload')}</button></form>"
                     f"<p class=hint>{tr('PNG, JPG or GIF, at most 8 KB. Upload the same file in the TS program too, otherwise it is missing there.')}</p>"
                     f"{gone}</section>")
        state_r = self.bot.permissions
        if bait:
            permissions = f"<p class=hint>{tr('The bot sets the bait group’s permissions itself (Admin → Security).')}</p>"
        elif self.bot.read_job:
            permissions = f"<p class=hint>{tr('The permissions are loading, you can open them here in a moment.')}</p>"
        elif state_r:
            permissions = (f"<a class='btn small' href='/groups?view=permissions&g=s{sgid}'>{tr('Open permissions of “{name}”', name=e(name))}"
                      f"{li('right')}</a>")
        else:
            permissions = (f"<p class=hint>{tr('For this the bot first reads the permissions of all groups (about half a minute).')}</p>"
                      f"<form method=post action=/groups>{hidden(op='read_permissions')}"
                      f"<button class='btn small'>{tr('Load permissions')}</button></form>")
        permissions_part = f"<section class=more-part><h3>{li('plate')}{tr('Permissions')}</h3>{permissions}</section>"
        kind = pill(tr("Bait"), "bad") if bait else pill(tr("Default")) if sgid == str(
            (self.bot.groups_state or {}).get("default") or "") else ""
        return (f"<a class='scrim opened' href=/groups aria-label='{tr('Close')}'></a>"
                f"<aside class='side_panel opened' id=more aria-labelledby=more-title>"
                f"<div class=panel-head><div class=top>{pill(e(name), 'accent')}{kind}"
                f"<a class='ibtn no-tip' href=/groups aria-label='{tr('Close')}'>{li('x')}</a></div>"
                f"<h2 id=more-title>{tr('Group “{name}”', name=e(name))}</h2><p>{tr('Settings for this one group only.')}</p></div>"
                f"<div class='panel-list more-list'>{icon_part}{permissions_part}</div></aside>")

    def set_group_icon(self, sgid, files):
        """Icon for exactly one server group (⋮ → Icon). Admin only, ranks excepted."""
        bot = self.bot
        if sgid not in bot.groups or sgid in self.rank_icons():
            return tr("I don't know this group.")
        if bot.q is None:
            return tr("Not connected to the TS server.")
        new, broken = save_icons(files[:1])
        if not new:
            return tr("Not an image or too large (at most 8 KB): {broken}.", broken=', '.join(broken)) if broken else tr("No file selected.")
        _, icon_id = new[0]
        name = bot.groups.get(sgid, sgid)
        items = (bot.groups_state or {}).get("items") or []
        now = next((str(x.get("iconid") or "0") for x in items if x.get("sgid") == sgid), "0")
        if now.lstrip("-").isdigit() and int(now) & 0xFFFFFFFF == icon_id:
            return tr("Fits: this is already the icon of “{name}” in TeamSpeak. The dashboard shows it from now on.", name=name)
        value = icon_value(icon_id)
        try:
            bot.q.cmd("servergroupaddperm", {"sgid": sgid, "permsid": "i_icon_id", "permvalue": value,
                                             "permnegated": 0, "permskip": 0})
        except QueryError as err:
            return tr("That didn't work: {error}", error=err)
        except (OSError, ValueError) as err:
            return tr("TS server not reachable: {error}", error=err)
        self.remember_icon(sgid, str(value))
        event(tr_bot("Website ({name}): New icon for the group “{name2}”.", name=self.account['name'], name2=name))
        return (tr("“{name}” has this icon now. It shows in the TS program as soon as the same file is uploaded "
                   "there too.", name=name))

    def remove_icon(self, sgid):
        bot = self.bot
        if sgid not in bot.groups or sgid in self.rank_icons():
            return tr("I don't know this group.")
        try:
            bot.q.cmd("servergroupdelperm", {"sgid": sgid, "permsid": "i_icon_id"})
        except QueryError as err:
            return tr("That didn't work: {error}", error=err)
        except (OSError, ValueError, AttributeError) as err:
            return tr("TS server not reachable: {error}", error=err)
        self.remember_icon(sgid, "0")
        event(tr_bot("Website ({name}): Icon of the group “{sgid}” removed.", name=self.account['name'], sgid=bot.groups.get(sgid, sgid)))
        return tr("Icon of “{sgid}” removed.", sgid=bot.groups.get(sgid, sgid))

    def remember_icon(self, sgid, value):
        """Show correctly right away, not only when the bot fetches the groups next time."""
        for x in (self.bot.groups_state or {}).get("items") or []:
            if x.get("sgid") == sgid:
                x["iconid"] = value
        for x in (self.bot.permissions or {}).get("groups") or []:
            if x["kind"] == "Server" and x["id"] == sgid:
                x["iconid"] = value
                if value == "0":
                    x["permissions"].pop("i_icon_id", None)
                else:
                    x["permissions"]["i_icon_id"] = {"permsid": "i_icon_id", "permvalue": value}

    # --- “+”: give someone a group, offline too ---

    def known_current(self):
        """
        Everyone who was ever on the server (clientdblist). The bot only fetches the list when someone opens the “+” and
        it is older than 10 minutes, in the background and with pauses against the flood protection. Returns the list or
        None while it is still loading.
        """
        bot = self.bot
        snapshot = bot.known
        fresh = snapshot and time.time() - snapshot["time"] < 600
        if not fresh and bot.q is not None:
            with LOCK:
                if not bot.known_job:
                    bot.known_job = True
                    threading.Thread(target=self.fetch_known, daemon=True).start()
        return snapshot["items"] if snapshot else None

    def fetch_known(self):
        bot = self.bot
        items = []
        try:
            q = bot.q
            start = 0
            while q is not None and start < 3000:
                try:
                    part = patient(q, "clientdblist", {"start": start, "duration": 200})
                except QueryError as err:
                    if getattr(err, "code", None) == 1281 or "empty" in str(err).lower():
                        break   # no more entries
                    raise
                items += part
                if len(part) < 200:
                    break
                start += 200
            bot.known = {"time": time.time(), "error": "",
                            "items": [{"cldbid": str(x.get("cldbid", "")), "name": x.get("client_nickname", ""),
                                       "last_seen": int(x.get("client_lastconnected") or 0)}
                                      for x in items if x.get("cldbid") and x.get("client_nickname")]}
        except (QueryError, OSError, ValueError) as err:
            log(tr_bot("Website: Listing all known people failed: {error}", error=err))
            bot.known = {"time": time.time(), "error": str(err), "items": (bot.known or {}).get("items") or []}
        finally:
            bot.known_job = False

    def plus_panel(self, d, sgid):
        """The side panel for the “+” of a group: all known people, online on top, then the most recently connected."""
        g = next((g for g in d["groups"] if g["sgid"] == sgid), None)
        if g is None or not self.may("manage") or self.group_locked(sgid):
            return ""
        values = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        such = re.sub(r"[\x00-\x1f]", "", (values.get("q") or [""])[0])[:30].strip()
        filt = (values.get("f") or [""])[0]
        inside = {str(m.get("cldbid")) for m in d["members"].get(sgid, []) if m.get("cldbid")}
        name = g.get("name", "")
        paths = {c["cid"]: c.get("channel_name", "") for c in d["channels"]}
        online = {}
        for c in d["clients"]:
            if c.get("client_database_id"):   # bots too, e.g. the music bot
                online[str(c["client_database_id"])] = paths.get(c["cid"], "")
        items = self.known_current()
        snapshot = self.bot.known or {}
        if items is None:
            content = loading_card(tr("Loading list"), "", tr("The bot fetches everyone who has ever been on the "
                                                                 "server. This takes a few seconds."), lines=6, seconds=2)
        else:
            crowd = {p["cldbid"]: p for p in items}
            # In case clientdblist does not deliver everything: whoever the bot knows from the online times is added.
            for k, p in (self.bot.data.get("times") or {}).items():
                if str(k) not in crowd and p.get("name"):
                    crowd[str(k)] = {"cldbid": str(k), "name": p["name"], "last_seen": int(p.get("last_seen") or 0)}
            for c in d["clients"]:   # whoever is here right now but not (yet) in the list
                k = str(c.get("client_database_id") or "")
                if k and k not in crowd:
                    crowd[k] = {"cldbid": k, "name": c.get("client_nickname", ""), "last_seen": int(time.time())}
            all_items = sorted(crowd.values(), key=lambda p: (p["cldbid"] not in online, -p["last_seen"], p["name"].lower()))
            if such:
                all_items = [p for p in all_items if such.lower() in p["name"].lower()]
            if filt == "on":
                all_items = [p for p in all_items if p["cldbid"] in online]
            elif filt == "off":
                all_items = [p for p in all_items if p["cldbid"] not in online]
            lines, section = [], ""
            for p in all_items[:200]:
                present = p["cldbid"] in online
                if ("Online" if present else "Offline") != section:
                    section = "Online" if present else "Offline"
                    lines.append(f"<div class=separator>{section}</div>")
                where = (f"{ONLINE_TEXT} · {e(online[p['cldbid']])}" if present
                      else tr("last seen: {last_seen}", last_seen=e(self.when(p['last_seen']))))
                if p["cldbid"] in inside:
                    button = f"<span class=pill>{li('tick')}{tr('already in')}</span>"
                else:
                    button = (f"<form method=post action=/action>{hidden(op='give_group', sgid=sgid, cldbid=p['cldbid'], name=p['name'])}"
                             f"<button class='btn small'>{li('plus')}{tr('Give')}</button></form>")
                lines.append(f"<div class='prow{' inside' if p['cldbid'] in inside else ''}' data-name='{e(p['name'].lower())}'>"
                              f"{avatar(p['name'])}<div><b>{e(p['name'])}</b><small>{where}</small></div><div class=right>{button}</div></div>")
            if len(all_items) > 200:
                lines.append(f"<p class=hint>{tr('{n} more. Search for the name to find them.', n=len(all_items) - 200)}</p>")
            error = (f"<p class=warn-box>{tr('The list may be incomplete: {error}', error=e(snapshot.get('error')))}</p>"
                      if snapshot.get("error") else "")
            nothing = tr("Nobody found for “{name}”.", name=e(such)) if such else tr("Nobody found.")
            content = error + ("".join(lines) if lines else f"<p class=nothing>{nothing}</p>")

        time_text = tr(" List from {time}.", time=time_of_day(snapshot['time'])) if snapshot.get("time") else ""

        def filter_link(value, text):
            target = urllib.parse.urlencode({k: v for k, v in (("plus", sgid), ("q", such), ("f", value)) if v})
            return f"<a href='/groups?{target}#plus'{' aria-current=true' if filt == value else ''}>{text}</a>"
        return (f"<a class='scrim opened' href=/groups aria-label='{tr('Close list')}'></a>"
                f"<aside class='side_panel opened' id=plus aria-labelledby=plus-title>"
                f"<div class=panel-head><div class=top>{pill(e(name), 'accent')}{pill(tr('{n} inside', n=len(inside)))}"
                f"<a class='ibtn no-tip' href=/groups aria-label='{tr('Close')}'>{li('x')}</a></div>"
                f"<h2 id=plus-title>{tr('Who should be in “{name}”?', name=e(name))}</h2>"
                f"<p>{tr('Everyone who has ever been on the server. Whoever is here right now is on top.')}</p>"
                f"<form method=get action=/groups class=search>{li('search')}<input type=hidden name=plus value={sgid}>"
                f"<input type=search name=q value='{e(such)}' placeholder='{tr('Search name')}' aria-label='{tr('Search name')}' "
                f"autocomplete=off data-search=plus-list maxlength=30>{hidden(f=filt) if filt else ''}</form>"
                f"<nav class=seg aria-label=Filter>{filter_link('', tr('All'))}{filter_link('on', 'Online')}"
                f"{filter_link('off', 'Offline')}</nav></div>"
                f"<div class=panel-list id=plus-list>{content}</div>"
                f"<div class=panel-footer>{tr('Offline people get the group right away and see it next time they connect.')}"
                f"{time_text}</div></aside>")

    @staticmethod
    def when(moment):
        """“today 14:02”, “yesterday 21:47”, otherwise the date."""
        if not moment:
            return tr("unknown")
        tag = time.localtime(moment)
        today = time.localtime()
        days = (time.mktime(today[:3] + (0, 0, 0, 0, 0, -1)) - time.mktime(tag[:3] + (0, 0, 0, 0, 0, -1))) // 86400
        if days == 0:
            return tr("today {time}", time=time_of_day(moment))
        if days == 1:
            return tr("yesterday {time}", time=time_of_day(moment))
        return time.strftime(tr("%Y-%m-%d"), tag)

    # --- Permissions like on Discord ---

    def read_permissions(self, slow=False):
        """
        Reads the permissions of all server and channel groups. Only on button press, because these are many commands in
        a row (flood protection). slow: a one-second pause before every command (see patient). Changes nothing.
        """
        q = self.bot.q
        if q is None:
            return tr("Not connected to the TS server.")
        cmd = (lambda command, values=None, flags=(): patient(q, command, values, flags)) if slow else q.cmd
        groups = []
        ranks = self.rank_icons()
        owner = str(self.bot.s["rooms"].get("owner_cgid") or "")
        try:
            info = (cmd("serverinfo") or [{}])[0]
            kinds = (("Server", "servergrouplist", "servergrouppermlist", "sgid", "virtualserver_default_server_group"),
                     ("Channel", "channelgrouplist", "channelgrouppermlist", "cgid", "virtualserver_default_channel_group"))
            # First both lists, then the page knows how many there are (“3 of 18”). 0 are templates, 2 query groups.
            all_groups = [(kind, permissions_cmd, keyname, default, g) for kind, list_cmd, permissions_cmd, keyname, default
                            in kinds for g in cmd(list_cmd) if g.get("type") == "1"]
            for i, (kind, permissions_cmd, keyname, default, g) in enumerate(all_groups):
                gid = g[keyname]
                if self.bot.read_job is not None:
                    self.bot.read_job["snapshot"] = tr_bot("Group “{name}”, {n} of {max}", name=g.get("name", ""), n=i + 1,
                                                        max=len(all_groups))
                items = cmd(permissions_cmd, {keyname: gid}, flags=("-permsid",))
                # The bot manages rank groups and room owner itself, they can't be changed here. Separators (name
                # without letters and digits) are not real groups, they stay as they are too. Recognize room owner by
                # name as well, in case the rooms were never saved.
                room = gid == owner or not owner and g.get("name", "") in all_translations(OWNER_GROUP)
                protected = ("rank" if kind == "Server" and gid in ranks else
                              "bait" if kind == "Server" and gid == self.bot.bait_sgid() else
                              "room" if kind == "Channel" and room else
                              "separator" if is_separator(g.get("name", "")) and not grants_admin(
                                  {p["permsid"]: p for p in items if p.get("permsid")}) else "")
                groups.append({"kind": kind, "id": gid, "key": kind[0].lower() + gid, "name": g.get("name", ""),
                                "default": gid == str(info.get(default)), "protected": protected,
                                "iconid": g.get("iconid"),
                                "permissions": {p["permsid"]: p for p in items if p.get("permsid")}})
        except QueryError as err:
            return tr("Could not read the permissions: {error}", error=err)
        except (OSError, ValueError) as err:
            return tr("TS server not reachable: {error}", error=err)
        # Only admins assign the channel group a channel's creator gets (“Channel Admin”).
        admin = str(info.get("virtualserver_default_channel_admin_group") or "")
        for g in groups:
            g["channel_admin"] = g["kind"] == "Channel" and (g["id"] == admin or not admin and g["name"].lower() == "channel admin")
        # Which groups are assigned only via the website (needed power 100), even if it was like that before.
        security = self.bot.s["security"]
        only = sorted(g["id"] for g in groups if g["kind"] == "Server" and not g["protected"]
                     and permission_value(g, ASSIGN_PERMISSIONS[0]) >= PROTECTION_ONLY_BOT)
        # Groups the hierarchy knows: all at the first time, later only those that still exist (see unplaced).
        present = [g["id"] for g in groups if g["kind"] == "Server"]
        known = self.bot.s.get("known_groups")
        known = present if not isinstance(known, list) else [k for k in map(str, known) if k in present]
        if only != sorted(map(str, security.get("only_website") or [])) or known != self.bot.s.get("known_groups"):
            security["only_website"] = only
            self.bot.s["known_groups"] = known
            try:
                save_settings(self.bot.s)
            except OSError:
                pass   # still applies until the restart, again at the next load
        self.bot.permissions = {"time": time.time(), "groups": groups}
        self.bot.permissions_error = None
        return tr("Loaded permissions of {count} groups.", count=len(groups))

    def read_groups_permissions(self):
        """
        Starts reading the group permissions in the background, one query per second and with a retry when the TS server
        reports too many requests (flood protection). Like on the Channels page. Changes nothing.
        """
        if self.bot.q is None:
            return tr("Not connected to the TS server.")
        with LOCK:
            if self.bot.read_job or self.bot.permissions_job:
                return tr("The bot is already busy with permissions. Please wait until it is done.")
            self.bot.read_job = {"snapshot": tr_bot("Groups")}
        threading.Thread(target=self.fetch_groups_permissions, daemon=True).start()
        return (tr("The bot is now reading the permissions of all groups, one request per second. This takes about "
                   "half a minute, the page reloads by itself."))

    def fetch_groups_permissions(self):
        """Reads in the background (see read_groups_permissions). The result is under Activity afterwards as well."""
        previous = self.bot.permissions
        try:
            text = self.read_permissions(slow=True)
        finally:
            self.bot.read_job = None
        self.bot.read_error = None if self.bot.permissions and self.bot.permissions is not previous else text
        event(text)

    def permissions_parts(self):
        """(all groups by key, changeable server groups, Guest, admin power) from the loaded permissions."""
        groups = self.bot.permissions["groups"]
        # The most protected groups (admins) first, so they are also first at the ticks.
        server = sorted((g for g in groups if g["kind"] == "Server" and not g["protected"]),
                        key=lambda g: -sum(permission_value(g, needed) for _, _, _, _, needed, _ in TARGET_PERMISSIONS))
        guest = next((g for g in server if g["default"]), None)
        # “Admin” is whoever has the most group assign power (Server Admin: 75). Only the bot's Web Query has 100.
        # A group that has 100 too (set in TeamSpeak) counts like the default admin, and 1 is only what the trap gives.
        admin = max((w if w < PROTECTION_ONLY_BOT else ADMIN_ADD_POWER
                     for w in (permission_value(g, "i_group_member_add_power") for g in server)), default=0)
        admin = admin if admin > 1 else ADMIN_ADD_POWER
        return {g["key"]: g for g in groups}, server, guest, admin

    @staticmethod
    def affects(group, power, needed, targets):
        """The target groups a group can hit right now (its power is enough for their needed power)."""
        p = permission_value(group, power)
        return {z["key"] for z in targets if p > 0 and p >= permission_value(z, needed)}

    def who_affects(self, power, needed, server):
        """
        (group, set of targets) for all groups that can move, kick or ban someone right now: server groups and channel
        groups with this power, without the ranks. Strongest first.
        """
        items = [(g, self.affects(g, power, needed, server)) for g in self.bot.permissions["groups"]
                 if g["protected"] != "rank" and (g["kind"] == "Server" and not g["protected"] or permission_value(g, power))]
        return sorted(items, key=lambda x: -permission_value(x[0], power))

    def who_may_whom(self, server):
        """Overview of all groups: who may move, kick and ban whom."""
        tables = []
        for _, text, _, power, needed, _ in TARGET_PERMISSIONS:
            lines = "".join(
                f"<tr><td>{e(g['name'])}{'' if g['kind'] == 'Server' else ' <small>Channel</small>'}</td>"
                + "".join(f"<td class=number>{'✓' if z['key'] in m else '<span class=muted>·</span>'}</td>" for z in server)
                + "</tr>" for g, m in self.who_affects(power, needed, server) if m)
            head = "".join(f"<th>{e(z['name'])}</th>" for z in server)
            blank = f"<tr><td>{tr('nobody')}</td></tr>"
            tables.append(f"<h4>{tr(text)[:1].upper() + tr(text)[1:]}</h4><div class=wide-scroll><table class='table matrix'><thead><tr>"
                            f"<th>{tr('may …')}</th>{head}</tr></thead><tbody>{lines or blank}</tbody></table></div>")
        return (f"<details class=overview><summary>{tr('Overview: who may do what to whom')}</summary><p class=hint>"
                f"{tr('Rows: who may do something, columns: to whom. Ranks count as Guest. Room owner is listed when they may kick.')}</p>"
                f"{''.join(tables)}</details>")

    @staticmethod
    def may_assign_group(giver, group):
        """Whether someone with the group giver may give the other group to people in the TeamSpeak program."""
        power = permission_value(giver, ASSIGN_POWER[0])
        return 0 < power >= permission_value(group, ASSIGN_PERMISSIONS[0])

    def music_group(self):
        """The server group of the music bot (Bot → Music bot → Group) from the loaded permissions, or None."""
        sgid = str(self.bot.s["music_bot"].get("group") or "")
        return next((g for g in (self.bot.permissions or {}).get("groups", []) if sgid and g["id"] == sgid
                     and g["kind"] == "Server" and not g["protected"] and not g["default"] and not grants_admin(g["permissions"])), None)

    def music_choices(self):
        """Groups that can be the music bot's: no admins, because many may move whoever is in it. Not Guest."""
        if not self.bot.permissions:
            return []
        server = self.permissions_parts()[1]
        return [g for st in self.levels_from(server, "i_channel_join_power") for g in st
                if not g["default"] and not grants_admin(g["permissions"])]

    def music_plan(self, new):
        """
        The changes when the music bot's group becomes another one (new: group or None). The new one only needs
        MUSIC_NEEDED to be moved, all others more, and who moves whom stays the same. The old one follows the hierarchy
        again. Whoever could move only the old one can move only the new one afterwards. Raises ValueError.
        """
        all_items, server, guest, _ = self.permissions_parts()
        old = self.music_group()
        levels = self.levels_from(server, "i_channel_join_power")
        level_from = {g["key"]: i for i, st in enumerate(levels) for g in st}
        by_level = level_numbers(levels, new["key"] if new else None)
        special = {g["key"] for g in (old, new) if g}
        person, free, power_is = {}, set(), {}
        for g in self.bot.permissions["groups"]:
            if g["protected"] or g["kind"] != "Server" and not permission_value(g, MOVE_POWER):
                continue
            hit = self.affects(g, MOVE_POWER, MOVE_NEEDED, server)
            others = hit - special
            if hit and not others:
                free.add(g["key"])
            # The old one is moved again by whoever reaches its level, or is above it and reaches the next one below
            if old and old is not new and others:
                at, top = level_from[old["key"]], min(level_from[z] for z in others)
                between = {z for z, i in level_from.items() if at < i < top} - special
                if top <= at or not between and level_from.get(g["key"], -1) < at:
                    others = others | {old["key"]}
            person[g["key"]], power_is[g["key"]] = others, permission_value(g, MOVE_POWER)
        needed_is = {g["key"]: by_level[g["key"]] if g is old else permission_value(g, MOVE_NEEDED) for g in server if g is not new}
        try:
            if new:
                power, needed = compute_moves(person, free, power_is, needed_is, by_level)
                needed[new["key"]] = MUSIC_NEEDED
            else:
                power, needed, _ = compute_targets(person, power_is, needed_is, by_level)
                power = {k: p if person[k] else 0 for k, p in power.items()}
        except Unsuitable:
            raise ValueError(tr("The numbers on your server do not follow the hierarchy yet. Press “Set numbers by hierarchy” "
                                "under Groups → Permissions first.")) from None
        wanted = collections.defaultdict(dict)
        for k, p in power.items():
            wanted[k][MOVE_POWER] = p or None
        for z, n in needed.items():
            wanted[z][MOVE_NEEDED] = n or None
        self.ranks_like_guest(wanted, guest)
        return self.as_changes(wanted, all_items)

    def ranks_like_guest(self, wanted, guest):
        """The ranks are copies of Guest and have to stay that, otherwise a guest loses permissions at the first rank."""
        for r in (g for g in self.bot.permissions["groups"] if guest and g["protected"] == "rank"):
            for _, _, _, power, needed, _ in TARGET_PERMISSIONS:
                for perm in (power, needed):
                    wanted[r["key"]][perm] = wanted[guest["key"]].get(perm, permission_value(guest, perm) or None)
            for perm, w in wanted[guest["key"]].items():
                if perm not in ASSIGN_PERMISSIONS:
                    wanted[r["key"]][perm] = w

    @staticmethod
    def as_changes(wanted, all_items):
        """wanted (key -> {permission: value or None}) as list of (group, permission, value), only what is different."""
        changes = []
        for k, permissions in wanted.items():
            g = all_items[k]
            for perm, w in permissions.items():
                actual = g["permissions"].get(perm)
                if w is None and actual is not None:
                    changes.append((g, perm, None))
                elif w is not None and (actual is None or actual.get("permvalue") != str(w) or actual.get("permnegated") == "1"):
                    changes.append((g, perm, w))
        return changes

    def giver_levels(self, group, server):
        """
        Levels of the hierarchy (strongest first) that can be picked under “Give the group to people”: without Guest. A
        group that can change the server (admin) is only given by groups that can do that anyway.
        """
        strong = grants_admin(group["permissions"])
        levels = [[g for g in st if not g["default"] and (not strong or grants_admin(g["permissions"]))]
                  for st in self.levels_from(server, "i_channel_join_power")]
        return [st for st in levels if st]

    def plan_givers(self, group, chosen, server, wanted):
        """
        Who may give a channel group to people: puts the numbers into wanted. Other groups keep who may give them.
        Nobody means: only the admins here on the website (PROTECTION_ONLY_BOT). For server groups see plan_give.
        """
        chosen = set(chosen) & {g["key"] for st in self.giver_levels(group, server) for g in st}
        if not chosen:
            self.only_website(group, wanted)
            return
        chosen |= {g["key"] for g in server if self.gives_all(g)}
        person = {g["key"]: (self.gives(g) - {group["key"]}) | ({group["key"]} if g["key"] in chosen else set()) for g in server}
        self.plan_assign(person, [group], server, wanted)

    @staticmethod
    def gives_all(g):
        """Whether the group gives every group that is not only given on the website (like the default Server Admin). Never
        Guest: everyone has it."""
        return permission_value(g, ASSIGN_POWER[0]) >= ADMIN_ADD_POWER and not g["default"]

    @staticmethod
    def is_only_website(g):
        return permission_value(g, ASSIGN_PERMISSIONS[0]) >= PROTECTION_ONLY_BOT

    @staticmethod
    def only_website(group, wanted):
        """Nobody gives the group in the TS program. Nobody may change its permissions there either, otherwise an admin
        could simply turn off the protection."""
        for perm in (*ASSIGN_PERMISSIONS, "i_group_needed_modify_power"):
            wanted[group["key"]][perm] = PROTECTION_ONLY_BOT

    def gives(self, giver):
        """
        Keys of the server and channel groups this group may give right now, without those only given on the website and
        without Guest (everyone has it, so its number never matters).
        """
        return {z["key"] for z in self.assignable() if not self.is_only_website(z) and self.may_assign_group(giver, z)}

    def assignable(self):
        """The groups whose givers the page computes: not those the bot manages and not Guest."""
        return [z for z in self.bot.permissions["groups"] if not z["protected"] and not (z["default"] and z["kind"] == "Server")]

    def givable(self, giver, server):
        """
        Keys of the server groups that can be picked in the column “give”: not Guest (everyone has it), and a group that
        can change the server (admin) is only given by groups that can do that anyway.
        """
        strong = grants_admin(giver["permissions"])
        return {g["key"] for g in server if not g["default"] and (strong or not grants_admin(g["permissions"]))}

    def plan_assign(self, person, opened, server, wanted):
        """
        Numbers for who may give which group (person: key of a server group -> keys of the groups it gives) into wanted.
        opened: groups picked right now, they may have been only given on the website so far.
        """
        all_items, _, _, admin = self.permissions_parts()
        keys = {g["key"] for g in opened}
        targets = [g for g in self.assignable() if g["key"] in keys or not self.is_only_website(g)]
        for g in opened:
            if self.is_only_website(g):
                wanted[g["key"]]["i_group_needed_modify_power"] = admin   # back to as much as the admins have
        power_is = {g["key"]: permission_value(g, ASSIGN_POWER[0]) for g in server}
        needed_is = {z["key"]: permission_value(z, ASSIGN_PERMISSIONS[0]) for z in targets}
        # So far only on the website: compute as if only the admins could give it. With its 100 the cheapest way would be
        # to lift the admins to 100, and that opens all other groups that are only given on the website.
        for k in keys:
            needed_is[k] = min(needed_is[k], admin)
        # While the trap is armed every group has assign power 1 and needs at least 2 (see trap.py).
        least = 1 if self.bot.bait_sgid() else 0
        power_is = {k: max(p, least) for k, p in power_is.items()}
        try:
            power, needed = compute_assign(person, [z["key"] for z in targets], power_is, needed_is, least)
        except Unsuitable as err:
            names = {g["key"]: g["name"] for g in targets + server}
            a, b = names[err.args[0]], names[err.args[1]]
            raise ValueError(tr("“{a}” and “{b}” may each give groups the other may not. TeamSpeak can't do that: it "
                                "works with levels, whoever ranks higher may do everything those below may do.",
                                a=a, b=b)) from None
        for key, n in power.items():
            if power_is[key] >= ADMIN_ADD_POWER and not all_items[key]["default"]:
                n = power[key] = max(n, power_is[key])   # an admin never loses what it gives
            if n != power_is[key]:
                for perm in ASSIGN_POWER:
                    wanted[key][perm] = n or None
        for key, n in needed.items():
            # giving and taking away go together: both numbers, also where only one of them was different
            if n != needed_is[key] or key in keys or any(permission_value(all_items[key], p) != n for p in ASSIGN_PERMISSIONS):
                for perm in ASSIGN_PERMISSIONS:
                    wanted[key][perm] = n
        self.check_assign(server, wanted, keys, least)

    def check_assign(self, server, wanted, opened, least):
        """
        After computing who may give what: no group without admin rights may newly give or take away a group that is
        only for admins, only given on the website or managed by the bot. TeamSpeak only compares numbers, so this can
        happen as a side effect. Raises ValueError, nothing is saved then.
        """
        def value(g, perm, after):
            if after and perm in wanted.get(g["key"], {}):
                return wanted[g["key"]][perm] or 0
            return permission_value(g, perm)

        groups = self.bot.permissions["groups"]
        # the bait is meant to be given by everyone, the bot sets everything else it manages to PROTECTION_ONLY_BOT
        special = [z for z in groups if z["protected"] != "bait" and (z.get("channel_admin") or grants_admin(z["permissions"])
                   or z["key"] not in opened and value(z, ASSIGN_PERMISSIONS[0], True) >= PROTECTION_ONLY_BOT)]
        for g in server:
            if grants_admin(g["permissions"]) or grants_admin({p: {"permvalue": str(v)} for p, v in wanted.get(g["key"], {}).items() if v}):
                continue
            for power, needed in zip(ASSIGN_POWER, ASSIGN_PERMISSIONS):
                before, after = max(value(g, power, False), least), value(g, power, True)
                for z in special:
                    if z is not g and 0 < after >= value(z, needed, True) and not 0 < before >= value(z, needed, False):
                        raise ValueError(tr("“{name}” would then be able to give “{group}” too, and only admins or the website "
                                            "may give that group.", name=g["name"], group=z["name"]))

    def plan_give(self, group, chosen, server, wanted):
        """
        Which groups this group may give to people (column “give”): puts the numbers into wanted. Whoever already gives
        groups and reaches as high gives the new ones too, TeamSpeak only compares numbers. Returns the names of these
        groups. For a group that gives everything (Server Admin) its power stays: what is above the picked row is then
        only given on the website.
        """
        all_items = {g["key"]: g for g in server}
        levels = self.levels_from(server, "i_channel_join_power")
        level_from = {g["key"]: i for i, st in enumerate(levels) for g in st}
        own = level_from[group["key"]]
        pickable = {k for k in self.givable(group, server) if level_from[k] >= own}
        chosen = set(chosen) & pickable
        if self.gives_all(group):
            for k in pickable - chosen:
                z = all_items[k]
                other = next((g for g in server if not self.gives_all(g) and not self.is_only_website(z)
                              and self.may_assign_group(g, z)), None)
                if other:
                    raise ValueError(tr("“{other}” may give “{group}”, so “{name}” always may too.", other=other["name"],
                                        group=z["name"], name=group["name"]))
                self.only_website(z, wanted)
            admin = self.permissions_parts()[3]
            for k in chosen:
                if self.is_only_website(all_items[k]):
                    for perm in (*ASSIGN_PERMISSIONS, "i_group_needed_modify_power"):
                        wanted[k][perm] = admin
            return []
        person = {g["key"]: self.gives(g) for g in server}
        # also what doesn't follow the hierarchy (higher groups) is gone once a row is picked
        person[group["key"]] = {k for k in person[group["key"]] if k not in level_from} | chosen
        goal, too = person[group["key"]], []
        for g in server:
            may = person[g["key"]]
            if g is group or not chosen or not (self.gives_all(g) or may and not may <= goal and not goal <= may
                                                and level_from[g["key"]] <= min(level_from[k] for k in chosen)):
                continue
            if chosen - may and not self.gives_all(g):
                too.append(g["name"])
            person[g["key"]] = may | chosen
        self.plan_assign(person, [all_items[k] for k in chosen], server, wanted)
        return too

    def plan_give_hierarchy(self, server, wanted):
        """
        Who may give which server group by the hierarchy (see set_numbers): every group gives from the highest level
        down that it could give so far, never a group above. Groups only given on the website stay that.
        """
        levels = self.levels_from(server, "i_channel_join_power")
        level_from = {g["key"]: i for i, st in enumerate(levels) for g in st}
        locked = {g["key"] for g in server if self.is_only_website(g)}
        person = {}
        for g in server:
            if g["default"]:
                person[g["key"]] = set()   # Guest gives nobody
                continue
            now, can = self.gives(g), self.givable(g, server) - locked
            hit = [level_from[k] for k in now & can if level_from[k] >= level_from[g["key"]]]
            person[g["key"]] = ({k for k in now if k not in level_from} |
                                {k for k in can if hit and level_from[k] >= min(hit)})
        for g in server:
            if self.gives_all(g):
                person[g["key"]] = set().union(self.gives(g), *person.values())
        new = collections.defaultdict(dict)
        try:
            self.plan_assign(person, [], server, new)
        except ValueError as err:
            return str(err)   # stays as it is, the question and the message say so
        for k, perms in new.items():
            wanted[k].update(perms)
        return ""

    def permissions_plan(self, group, raw):
        """
        Works out from the switches and the ladder of a group which TS permissions have to change. This affects other groups
        too: move, kick and ban depend on numbers that have to fit across all groups, and the ranks always get the same
        values as Guest. Returns (list of (group, permission, value or None), kick power of the room owner or None). If
        the ticks don't fit, ValueError.
        """
        all_items, server, guest, admin = self.permissions_parts()
        groups = self.bot.permissions["groups"]
        wanted = collections.defaultdict(dict)   # group key -> {permission: value or None}
        is_server = group["kind"] == "Server"

        # The switches of the group. Only those that were flipped, so unchanged ones stay as they are.
        # An older tab still shows old switches: only what was flipped there counts, the rest stays as it is now.
        toggle_switch = SERVER_SWITCH if is_server else CHANNEL_SWITCH
        now = {key for key, *_, permissions in toggle_switch if switch_on(group, permissions)}
        on = set(raw.get("toggle_switch", []))
        if "toggle_switch_previous" in raw:
            flipped = on ^ (set(" ".join(raw["toggle_switch_previous"]).split()) - {"-"})
            on = now - flipped | on & flipped
        for key, *_, permissions in toggle_switch:
            if (key in on) == (key in now):
                continue
            for perm, value in permissions.items():
                if key in on:
                    wanted[group["key"]][perm] = max(on_value(value), permission_value(group, perm))
                elif any(k in on and perm in r for k, *_, r in toggle_switch):
                    continue
                elif isinstance(value, tuple) and guest and group is not guest:
                    wanted[group["key"]][perm] = permission_value(guest, perm) or None
                elif isinstance(value, tuple):  # for Guest itself: like a fresh TS server (75)
                    wanted[group["key"]][perm] = 75
                else:
                    wanted[group["key"]][perm] = None

        def edited(name):
            """Whether a choice was changed (every choice sends along what was chosen before)."""
            return name in raw and raw[name] != raw.get(name + "_previous")

        # Who may give a channel group to people, “Channel Admin” always admins only. Server groups have a column for it.
        self.gives_too = []
        if edited("givers") and not is_server and not group.get("channel_admin"):
            self.plan_givers(group, " ".join(raw["givers"]).split(), server, wanted)
        if edited("target_give") and is_server and not group["default"]:
            self.gives_too = self.plan_give(group, " ".join(raw["target_give"]).split(), server, wanted)
        elif edited("target_give") and group["default"]:
            least = 1 if self.bot.bait_sgid() else None   # the trap needs 1 everywhere
            for perm in ASSIGN_POWER:
                wanted[group["key"]][perm] = least
        # How much may be uploaded (server groups only). Only changed fields, empty means unlimited.
        for perm, *_ in FILE_LIMITS if is_server else []:
            new = (raw.get("limit_" + perm) or [""])[0].strip()
            if new != (raw.get("limit_" + perm + "_previous") or [""])[0] and (new.isascii() and new.isdigit() or not new):
                wanted[group["key"]][perm] = min(int(new), 10 ** 6) if new else -1
        for g in groups:
            if g.get("channel_admin"):
                for perm in ASSIGN_PERMISSIONS:
                    if permission_value(g, perm) < admin:
                        wanted[g["key"]][perm] = admin

        # move, kick, ban: compute the numbers from whom all groups hit
        targets = [z["key"] for z in server]
        levels_now = self.levels_from(server, "i_channel_join_power")
        music = self.music_group()
        room_power = None
        rm = self.bot.s["rooms"]
        room = next((g for g in groups if g["protected"] == "room"), None) if "kick" in (rm.get("owner_may") or []) else None
        for key, _, verb, power, needed, extra in TARGET_PERMISSIONS:
            new = edited("target_" + key) and (is_server or key == "kick_channel")
            # The music bot's group has a number of its own, so it is not part of the ladder for moving
            bot = music["key"] if music and power == MOVE_POWER else None
            by_level = level_numbers(levels_now, bot)
            targets = [z["key"] for z in server if z["key"] != bot]
            who = {g["key"]: self.affects(g, power, needed, server) for g in groups
                   if not g["protected"] and (g["kind"] == "Server" or permission_value(g, power) or g is group and new)}
            free = {k for k, m in who.items() if bot in m}
            who = {k: m - {bot} for k, m in who.items()}
            if new:
                who[group["key"]] = set(" ".join(raw["target_" + key]).split()) & set(targets)
            if bot and "move_music_previous" in raw and is_server and group is not music:
                may = raw.get("move_music") or ["-"]
                if new or may != raw["move_music_previous"]:
                    (free.add if may == ["1"] else free.discard)(group["key"])
            # The room owner may kick everyone out of their room who may not kick anyone out of channels themselves.
            rule = {z for z in targets if not who.get(z)} if key == "kick_channel" and room else None
            power_is = {k: permission_value(all_items[k], power) for k in who}
            needed_is = {z: permission_value(all_items[z], needed) for z in targets}
            try:
                if bot:
                    levels, need = compute_moves(who, free, power_is, needed_is, by_level)
                    owner, needed_is[bot], need[bot] = None, permission_value(music, needed), MUSIC_NEEDED
                else:
                    levels, need, owner = compute_targets(who, power_is, needed_is, by_level, rule)
            except Unsuitable as err:
                a, b, only_a, only_b = (all_items[k]["name"] if k else "" for k in err.args)
                clash = Clash(tr("“{a}” may {verb} {only_a}, “{b}” may not. But “{b}” may {verb} {only_b}, “{a}” "
                                    "may not. TeamSpeak can't do that: it works with levels, whoever ranks higher "
                                    "may do everything those below may do.", a=a, only_a=only_a, verb=tr(verb), b=b, only_b=only_b))
                other = next((all_items[k] for k in err.args[:2] if k and k != group["key"]), None)
                if other and other["kind"] == "Server" and self.ladder_column(other, key, server)["row"] is None:
                    clash.other, clash.verb, clash.column = other, tr(verb), key
                raise clash from None
            for k, p in levels.items():
                if p != power_is[k]:
                    wanted[k][power] = p or None
            for z, n in need.items():
                if n != needed_is[z]:
                    wanted[z][needed] = n or None
            if new:
                for perm, w in extra.items():
                    wanted[group["key"]][perm] = w if levels[group["key"]] else None
            if owner is not None:
                room_power = owner
                if owner != permission_value(room, power):
                    wanted[room["key"]][power] = owner or None

        self.ranks_like_guest(wanted, guest)
        changes = self.as_changes(wanted, all_items)
        return changes, room_power

    def change_groups(self, raw):
        """Forms of the Groups page. Admin only. Returns (message, address for afterwards)."""
        def field(name, length=200):
            return (raw.get(name) or [""])[0].strip()[:length]

        op, key = field("op"), field("g", 20)
        back = f"/groups?view=permissions&g={urllib.parse.quote(key)}" if key else "/groups?view=permissions"
        if op == "read_permissions":
            return self.read_groups_permissions(), back
        if op.startswith("wizard_"):
            return self.change_groups_wizard(raw), "/groups?view=permissions"
        if op == "icon_gone":
            sgid = field("sgid", 10)
            return self.remove_icon(sgid), f"/groups?more={sgid}#more" if sgid.isdigit() else "/groups"
        if op == "keep_place":
            if self.bot.permissions and any(g["key"] == key and g["kind"] == "Server" for g in self.bot.permissions["groups"]):
                self.remember_group(key[1:])
            return "", back
        if self.bot.q is None:
            return tr("Not connected to the TS server."), back
        if not self.bot.permissions:
            return tr("Please load the permissions first."), back
        if self.bot.read_job:
            return tr("The bot is still reading the permissions. Please wait until it is done."), back
        # Saving also works while the bot is still transferring (it works in order). Copying and the like don't,
        # otherwise a copy would only get part of the changes.
        if op == "ranking":
            return self.save_ranking(raw), "/groups?view=hierarchy"
        if op == "set_numbers":
            return self.set_numbers(field("mark", 20)), back
        if self.bot.permissions_job and op not in ("save", "guest_permissions"):
            return tr("The bot is still transferring permissions. Please wait until it is done."), back
        all_items, server, guest, admin = self.permissions_parts()
        if op in ("new_group", "place_group"):
            return self.place_group(raw, op == "new_group")
        group = all_items.get(field("source", 20) if op == "copy" else key)
        if group is None:
            return tr("I don't know this group. Please reload the permissions."), "/groups?view=permissions"
        if group["protected"]:
            return tr("The bot manages this group itself, it can't be changed here."), back
        kind, field_name = ("server", "sgid") if group["kind"] == "Server" else ("channel", "cgid")
        name = re.sub(r"[\x00-\x1f]", "", field("name", 30)).strip()
        if op in ("copy", "rename"):
            if not name:
                return tr("Please enter a name."), back
            if op == "rename" and name == group["name"]:
                return tr("Nothing changed."), back
            if any(g["kind"] == group["kind"] and g["name"].lower() == name.lower() for g in all_items.values()):
                return (tr("A server group “{name}” already exists.", name=name) if group["kind"] == "Server" else
                        tr("A channel group “{name}” already exists.", name=name)), back
        try:
            if op == "save":
                try:
                    changes, room_power = self.permissions_plan(group, raw)
                except Clash as err:
                    if err.other is None:
                        return tr("Not saved: {error}", error=err), back
                    name = err.other["name"]
                    return Notice(tr("Not saved"), tr("“{verb}” does not fit yet: {name} has numbers that don't follow your hierarchy.",
                                                       verb=err.verb, name=name), kind="bad",
                                  link=(tr("Show {name}", name=name),
                                        f"/groups?view=permissions&g={err.other['key']}#show-{err.column}")), back
                except ValueError as err:
                    return tr("Not saved: {error}", error=err), back
                if room_power is not None:
                    self.bot.s["rooms"]["kick_power"] = room_power
                    save_settings(self.bot.s)
                # When switching to another group the page saves by itself and goes there afterwards.
                proceed = field("proceed", 20)
                if proceed in all_items:
                    back = f"/groups?view=permissions&g={proceed}"
                if not changes:
                    return ("" if proceed else tr("Nothing changed.")), back
                self.bot.queue_permissions(changes, group["name"])
                self.remember_only_website(*{g["key"]: g for g in [group] + [g for g, _, _ in changes]}.values())
                n = len(changes)
                text = (tr("Permissions of “{name}” saved (1 change). The bot transfers it to the TS server in the "
                           "background, you can keep going.", name=group["name"]) if n == 1 else
                        tr("Permissions of “{name}” saved ({n} changes). The bot transfers them to the TS server in "
                           "the background, you can keep going.", name=group["name"], n=n))
                if self.gives_too:
                    text += " " + tr("These groups may give the same ones now, TeamSpeak only compares numbers: {names}.",
                                     names=", ".join(self.gives_too))
            elif op == "guest_permissions":
                if guest is None:
                    return tr("I can't find the Guest group. Please reload the permissions."), back
                targets = [g for g in server if g is not guest] if field("everyone", 1) == "1" else [group]
                changes = [(g, p, int(guest["permissions"][p].get("permvalue") or 0)) for g in targets
                               for p in guest_missing(guest, g)]
                if not changes:
                    return tr("No permissions of Guest are missing."), back
                title = group["name"] if len(targets) == 1 else tr("{n} groups", n=len(targets))
                self.bot.queue_permissions(changes, title)
                names = ", ".join(sorted({g["name"] for g, _, _ in changes}))
                text = (tr("Missing permissions of “{name}” added: {count} permissions for {names}. The bot "
                           "transfers them to the TS server in the background.", name=guest['name'], count=len(changes), names=names))
            elif op == "copy":
                answer = self.bot.q.cmd(f"{kind}groupcopy", {"s" + field_name: group["id"], "t" + field_name: 0,
                                                              "name": name, "type": 1})
                new = new_groups_id(self.bot.q, kind, answer, name)
                self.bot.groups_time = 0
                text = tr("“{name}” copied, the new group is called “{name2}”.", name=group['name'], name2=name)
                if not new:
                    self.bot.permissions = None
                    return text + tr(" Please reload the permissions."), "/groups?view=permissions"
                # The copy has exactly the permissions of the original, so nothing has to be read again.
                copy = dict(group, id=new, key=group["key"][0] + new, name=name, default=False, channel_admin=False,
                             permissions={p: dict(w) for p, w in group["permissions"].items()})
                self.bot.permissions["groups"].append(copy)
                if group["kind"] == "Server":
                    self.remember_group(new)
                    self.remember_only_website(copy)
                    self.note_group(new, group["id"], name)
                    if group is self.music_group():   # only the music bot's group itself is that easy to move
                        numbers = level_numbers(self.levels_from(self.permissions_parts()[1], "i_channel_join_power"), group["key"])
                        self.bot.queue_permissions([(copy, MOVE_NEEDED, numbers[copy["key"]])], name)
                back = f"/groups?view=permissions&g={copy['key']}"
            elif op == "rename":
                self.bot.q.cmd(f"{kind}grouprename", {field_name: group["id"], "name": name})
                text = tr("“{name}” is now called “{name2}”.", name=group['name'], name2=name)
                group["name"] = name
                self.bot.groups_time = 0
            elif op == "delete":
                if group["default"] or group.get("channel_admin") or group["name"] == self.bot.s["bot_group"]:
                    return tr("The TS server or the bot needs this group, it can't be deleted."), back
                self.bot.q.cmd(f"{kind}groupdel", {field_name: group["id"], "force": 1})
                was_music = group is self.music_group()
                self.bot.permissions["groups"].remove(group)
                if was_music:
                    self.bot.s["music_bot"]["group"] = ""
                    save_settings(self.bot.s)
                if group["kind"] == "Server":
                    self.note_group(group["id"])
                self.bot.groups_time = 0
                text = tr("Group “{name}” deleted.", name=group['name'])
                back = "/groups?view=permissions"
            else:
                return tr("Unknown action."), back
        except QueryError as err:
            return tr("That didn't work: {error}", error=err), back
        except (OSError, ValueError) as err:
            return tr("TS server not reachable: {error}", error=err), back
        event(tr_bot("Website ({name}): {content}", name=self.account["name"], content=text))
        return text, back

    def group_icon(self, g):
        if g["kind"] == "Server":
            return self.groups_icon(g["id"], g["name"])
        return ts_icon(g.get("iconid")) or icon_for(g["name"], GROUPS_ICONS, "guest")

    def transfer_band(self):
        """
        Notice on the Groups and Channels pages while the bot transfers permissions or when something did not arrive.
        """
        job = self.bot.permissions_job
        if job:
            return loading_card(tr("Transferring permissions of “{title}”", title=e(job['title'])),
                              tr("1 change left") if job["opened"] == 1 else tr("{n} changes left", n=job["opened"]),
                              tr("About {seconds} seconds. You can keep changing and saving, the bot works through "
                                 "everything in order.", seconds=job["opened"] + 1), lines=0, seconds=4)
        if self.bot.permissions_error:
            return (f"<p class=warn-box>{e(self.bot.permissions_error)} "
                    f"{tr('So what is shown here may no longer match the TS server. Please reload the permissions.')}</p>")
        return ""

    def permissions_page(self):
        """Permissions like on Discord: all groups on the left, the switches of the chosen group on the right."""
        snapshot = self.bot.permissions
        read = self.bot.read_job
        load = "" if read else (
            f"<form method=post action=/groups>{hidden(op='read_permissions')}"
            f"<button class='btn{' small' if snapshot else ' primary'}'>{tr('Reload') if snapshot else tr('Load permissions')}</button></form>")
        notices = ""
        if read:
            notices = loading_card(tr("Loading permissions"), read.get("snapshot", ""),
                                   tr("One request per second so the TS server doesn't slow down. You can leave the "
                                      "page."),
                                   lines=5)
        elif self.bot.read_error:
            notices = f"<p class=warn-box>{tr('Loading failed: {error}', error=e(self.bot.read_error))}</p>"
        if self.bot.groups_wizard is not None:
            return self.groups_wizard_page(notices)
        wizard = ("" if read else f"<button type=button class='btn small' data-dialog=new-group>{li('plus')}{tr('New group')}</button>"
                     f"<form method=post action=/groups>{hidden(op='wizard_start')}"
                     f"<button class='btn small' title='{tr('Goes through all groups once: add Guest permissions, optionally an icon')}'>"
                     f"{tr('Set up groups')}</button></form>")
        if read:
            return f"<div id=permissions>{notices}</div>"
        if not snapshot:
            return (f"<div id=permissions>{notices}<section class='panel empty-card'><span class=empty-sym>{li('plate')}</span>"
                    f"<div><h2>{tr('Permissions not loaded yet')}</h2><p>"
                    f"{tr('Like Discord: per group, what it may do and whom it may move, kick or ban. For this the bot reads all permissions from the TS server once.')}"
                    f"</p></div><div class=buttons>{load}</div><p class='hint u-m0'>"
                    f"{tr('Takes about half a minute, you can close the page.')}</p></section></div>")
        all_items, server, guest, admin = self.permissions_parts()
        groups = snapshot["groups"]
        choice = (urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("g") or [""])[0]
        group = all_items.get(choice) or (server[0] if server else None)

        def record(g):
            if g["protected"] == "separator":
                return f"<hr class=separator title='{tr('Separator from the TS program')}'>"
            ic = icon(self.group_icon(g))
            if g["protected"]:
                return f"<span class=fold title='{tr('Managed by the bot')}'>{ic}<span>{e(g['name'])}</span><small>Bot</small></span>"
            on = " class=on aria-current=page" if g is group else ""
            return f"<a href='/groups?view=permissions&g={g['key']}'{on}>{ic}<span>{e(g['name'])}</span>{people(g)}</a>"

        ranks = [g for g in groups if g["protected"] == "rank"]
        rank_line = (f"<span class=fold title='{tr('Copies of Guest, only the bot assigns them')}'>{icon('rank1')}<span>"
                      f"{tr('{n} ranks', n=len(ranks))}</span><small>{tr('like Guest')}</small></span>" if ranks else "")
        members = (self.bot.groups_state or {}).get("members") or {}

        def people(g):
            """Number of people on the right, without Guest (everyone has it)."""
            n = len([m for m in members.get(g["id"], []) if m.get("cldbid")])
            return ("" if g["default"] or g["kind"] != "Server" or not n else
                    f"<span class=np title='{tr('1 person') if n == 1 else tr('{n} people', n=n)}'>{n}</span>")

        items = (f"<input type=search class='tree-search gsearch' placeholder='{tr('Search groups')}' aria-label='{tr('Search groups')}'>"
                 if len([g for g in groups if not g["protected"]]) > 10 else "")
        items += f"<span class=lbl2>{tr('Server groups by hierarchy')}</span>"
        for i, st in enumerate(self.levels_from(server, "i_channel_join_power")):
            items += (f"<div class=gl-st><span class=gl-n title='{tr('Level {n}', n=i + 1)}'>{i + 1}</span><div>"
                      + "".join(record(x) for x in st) + (rank_line if any(x["default"] for x in st) else "") + "</div></div>")
        further = [g for g in groups if g["kind"] == "Server" and g["protected"] and g["protected"] != "rank"]
        if further:
            items += f"<span class=lbl2>{tr('Managed by the bot')}</span>" + "".join(record(g) for g in further)
        items += f"<span class=lbl2>{tr('Channel groups')}</span>" + "".join(record(g) for g in groups if g["kind"] == "Channel")
        band = self.transfer_band()
        right = self.role(group, all_items, server, guest, admin) if group else f"<p class=muted>{tr('No groups found.')}</p>"
        ranking = (urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("view") or [""])[0] == "hierarchy"
        head = (f"<div class=header><div class=head-left>{wizard}</div><form method=post action=/groups class=reload>"
                f"{hidden(op='read_permissions')}<span class=dim>{tr('Permissions loaded at {time}', time=time_of_day(snapshot['time']))} · </span>"
                f"<button class=linkknopf>{tr('reload')}</button></form></div>")
        # Groups added or removed in the TeamSpeak program since loading
        now = {str(g["sgid"]) for g in (self.bot.groups_state or {}).get("items") or []
               if str(g.get("type", "1")) == "1"}
        different = len(now ^ {g["id"] for g in groups if g["kind"] == "Server"}) if now else 0
        if different:
            notices += ("<p class=warn-box>" + (tr("1 group was added or removed since loading. Please reload.") if different == 1 else
                        tr("{n} groups were added or removed since loading. Please reload.", n=different)) + "</p>")
        notices += self.new_group_hint(server)
        dialog = self.place_dialog("new-group")
        if ranking:
            return f"<div id=permissions>{notices}{band}{head}{self.ranking_page()}{dialog}</div>"
        return (f"<div id=permissions>{notices}{band}{head}<div class=grid-channel><nav class='panel roles gliste' "
                f"aria-label='{tr('Groups')}'>{items}</nav>{right}</div>{self.who_may_whom(server)}{dialog}</div>")

    # --- New groups: created here or in the TeamSpeak program, both get a place in the hierarchy ---

    def remember_group(self, sgid):
        """The hierarchy knows this server group from now on, so the page doesn't ask for its place (anymore)."""
        known = self.bot.s.get("known_groups")
        if isinstance(known, list) and str(sgid) not in map(str, known):
            known.append(str(sgid))
            try:
                save_settings(self.bot.s)
            except OSError:
                pass   # then the page asks again after a restart

    def note_group(self, sgid, like=None, name=""):
        """Created (like: ID of the original) or deleted here: the live list knows it before it is read again."""
        items = (self.bot.groups_state or {}).get("items")
        if items is None:
            return
        original = next((g for g in items if str(g["sgid"]) == str(like)), None)
        if like is None:
            items[:] = [g for g in items if str(g["sgid"]) != str(sgid)]
        elif original:
            items.append(dict(original, sgid=str(sgid), name=name))

    def unplaced(self, server):
        """Server groups made in the TeamSpeak program since the last reading. Not those fixed at the top or bottom."""
        known = self.bot.s.get("known_groups")
        if not isinstance(known, list):
            return []
        known = set(map(str, known))
        return [g for g in server if g["id"] not in known and not g["default"] and g["name"] != self.bot.s["bot_group"]
                and permission_value(g, "i_channel_join_power") < TOP_FIXED]

    def new_group_hint(self, server):
        """Asks for the place of a group made in the TeamSpeak program, one after the other."""
        new = self.unplaced(server)
        if not new:
            return ""
        g, did = new[0], "place-group"
        name = e(g["name"])
        return (f"<div class='warn-box new-hint'><p><b>{tr('{name} is new. Where does it belong?', name=name)}</b> "
                f"{tr('It was made in the TeamSpeak program. With a place in the hierarchy the bot works out its numbers.')}</p>"
                f"<div class=buttons><button type=button class='btn primary small' data-dialog={did}>{tr('Choose a place')}</button>"
                f"<form method=post action=/groups>{hidden(op='keep_place', g=g['key'])}<button class='btn small'>{tr('Leave it as it is')}"
                f"</button></form></div></div>{self.place_dialog(did, g)}")

    def sources(self):
        """Groups a new one may start with the rights of: no admins and none that go everywhere. Guest first."""
        _, levels = self.ranking_parts()
        return [g for st in reversed(levels) for g in sorted(st, key=lambda g: not g["default"]) if not grants_admin(g["permissions"])]

    def place_dialog(self, did, group=None):
        """
        Dialog with the hierarchy to pick a place from: a new group (name, rights to start with, place) or only the
        place of an existing one. script.js draws the places from data-levels.
        """
        head = (f"<div class=ng-head><h2 id={did}-t>{tr('New group') if group is None else tr('Where does {name} belong?', name=e(group['name']))}</h2>"
                f"<button type=button class='ibtn without' data-dialog-close aria-label='{tr('Close')}'>{li('x')}</button></div>")
        if not self.bot.channel_permissions:
            return (f"<dialog class='confirm newg' id={did} aria-labelledby={did}-t><form method=post action=/channels>{hidden(op='read')}"
                    f"<div class=b-content>{head}<p>{tr('The hierarchy also adjusts the channels. For that the bot needs their permissions.')}"
                    f"</p></div><div class=b-footer><button type=button class='btn quiet' data-dialog-close>{tr('Cancel')}</button>"
                    f"<button class='btn primary'>{tr('Load permissions')}</button></div></form></dialog>")
        fixed, levels = self.ranking_parts()
        rows = [{"names": [g["name"] for g in st], "fix": tr("always on top")} for st in self.levels_from(fixed, "i_channel_join_power")]
        lowest = levels[-1] if levels else []
        for st in levels:
            rest = [g for g in st if g is not group]
            if rest:
                rows.append({"names": [g["name"] for g in rest], "key": rest[0]["key"], "keys": [g["key"] for g in rest],
                             "fix": tr("always at the bottom") if st is lowest else ""})
        fields = hidden(op="new_group") if group is None else hidden(op="place_group", g=group["key"])
        inputs = ""
        if group is None:
            options = "".join(
                f"<option value={g['key']} data-hits={int(any(permission_value(g, power) for _, _, _, power, _, _ in TARGET_PERMISSIONS))}>"
                f"{e(g['name'])}{' (' + tr('safest') + ')' if g['default'] else ''}</option>" for g in self.sources())
            inputs = (f"<label class=field><span>{tr('Name')}</span><input type=text name=name maxlength=30 autocomplete=off required></label>"
                      f"<div class=field><span>{tr('Starts with the rights of')}</span><select class='dd l' name=source "
                      f"aria-label='{tr('Starts with the rights of')}'>{options}</select></div>")
        name = "" if group is None else f" data-name='{e(group['name'])}'"
        others = self.changed_by_hierarchy(group)
        if others:
            name += f" data-others='{e(json.dumps(others))}'"
        return (f"<dialog class='confirm newg' id={did} aria-labelledby={did}-t data-levels='{e(json.dumps(rows))}'{name}>"
                f"<form method=post action=/groups>{fields}<div class=b-content>{head}{inputs}<div class=field><span id={did}-p>"
                f"{tr('Place in the hierarchy')}</span><div class=spots role=radiogroup aria-labelledby={did}-p></div></div>"
                f"<p class=ng-sum>{li('info')}<span aria-live=polite></span></p></div><div class=b-footer>"
                f"<button type=button class='btn quiet' data-dialog-close>{tr('Cancel')}</button><button class='btn primary' data-ok>"
                f"{tr('Create group') if group is None else tr('Save')}</button></div></form></dialog>")

    def effects(self, changes=()):
        """
        {group key: what it may do} from the loaded permissions, with changes (see ranking_changes) as if they were
        already saved: whom it moves, kicks and bans, which channels it joins and where it uploads. Without the groups
        the bot manages itself (ranks, room owner).
        """
        groups = [g for g in self.bot.permissions["groups"] if not g["protected"]]
        channels = self.bot.channel_permissions["channels"]
        new = {}
        for target, perm, value in changes:
            new.setdefault(target["key"], {})[perm] = value or 0

        def value(x, perm):
            own = new.get(x["key"], {})
            return own[perm] if perm in own else permission_value(x, perm)

        targets = [g for g in groups if g["kind"] == "Server"]
        result = {}
        for g in groups:
            may = {(power, z["key"]) for _, _, _, power, needed, _ in TARGET_PERMISSIONS for z in targets
                   if 0 < value(g, power) >= value(z, needed)}
            if g in targets:
                may |= {(power, c["key"]) for _, _, power, needed, _ in CHANNEL_LADDERS for c in channels
                        if value(g, power) >= value(c, needed)}
            result[g["key"]] = may
        return result

    def changed_by_hierarchy(self, group=None):
        """
        Names of the groups whose rights change when the bot recalculates all numbers: on a server whose numbers don't
        follow the hierarchy yet, a place for a group changes others too. group: gets its place, so it doesn't count.
        """
        _, _, guest, _ = self.permissions_parts()
        all_items = {g["key"]: g for g in self.bot.permissions["groups"]}
        fixed, levels = self.ranking_parts()
        try:
            changes = self.ranking_changes([[g["key"] for g in st] for st in levels], all_items, fixed, guest)
        except ValueError:
            return []   # placing a group then fails with the same message
        before, after = self.effects(), self.effects(changes)
        own = group["key"] if group else None

        def others(may):
            return {x for x in may if x[1] != own}
        return [all_items[k]["name"] for k in before if k != own and others(before[k]) != others(after[k])]

    def place_group(self, raw, create):
        """
        Creates a server group with a place in the hierarchy (create) or gives one from the TeamSpeak program its place.
        Everything is checked and computed before the bot creates anything. Returns (message, address for afterwards).
        """
        def field(name, length):
            return (raw.get(name) or [""])[0].strip()[:length]

        back = "/groups?view=permissions"
        if not self.bot.channel_permissions:
            return tr("Please load the channel permissions first."), back
        all_items, server, guest, admin = self.permissions_parts()
        fixed, levels = self.ranking_parts()
        levels = [[g["key"] for g in st] for st in levels]
        place = field("spot", 40)
        if create:
            name = re.sub(r"[\x00-\x1f]", "", field("name", 30)).strip()
            source = next((g for g in self.sources() if g["key"] == field("source", 20)), None)
            if not name:
                return tr("Please enter a name."), back
            if any(g["kind"] == "Server" and g["name"].lower() == name.lower() for g in all_items.values()):
                return tr("A server group “{name}” already exists.", name=name), back
            if source is None:
                return tr("I don't know this group. Please reload the permissions."), back
            # first with a made-up ID, so nothing is created if the numbers don't add up
            group = dict(source, id="0", key="s0", name=name, default=False, protected="",
                         permissions={p: dict(w) for p, w in source["permissions"].items()})
        else:
            group = next((g for g in server if g["key"] == field("g", 20) and not g["default"] and g not in fixed), None)
            if group is None:
                return tr("I don't know this group. Please reload the permissions."), back
            name = group["name"]
        placed = insert_level(levels, group["key"], place)
        if placed is None:
            return tr("This place doesn't exist anymore. Please try again."), back
        try:
            changes = self.ranking_changes(placed[0], dict(all_items, **{group["key"]: group}), fixed, guest, group["key"], placed[1])
        except ValueError as err:
            return str(err), back
        if create:
            try:
                answer = self.bot.q.cmd("servergroupcopy", {"ssgid": source["id"], "tsgid": 0, "name": name, "type": 1})
                new = new_groups_id(self.bot.q, "server", answer, name)
            except QueryError as err:
                return tr("That didn't work: {error}", error=err), back
            except (OSError, ValueError) as err:
                return tr("TS server not reachable: {error}", error=err), back
            self.bot.groups_time = 0
            if not new:
                self.bot.permissions = None
                return tr("“{name}” was created, but it has no place yet. Please reload the permissions.", name=name), back
            group.update(id=new, key="s" + new)   # changes refers to the same object
            self.bot.permissions["groups"].append(group)
            self.note_group(new, source["id"], name)
        # Nobody but the admins may give a new group until it is set otherwise.
        changes += [(group, perm, admin) for perm in ASSIGN_PERMISSIONS if permission_value(group, perm) < admin]
        self.remember_group(group["id"])
        if changes:
            self.queue_ranking(changes, name)
        self.remember_only_website(group)   # a copy of a protected group is protected too
        text = (tr("“{name}” created. The bot transfers its numbers in the background.", name=name) if create else
                tr("“{name}” has its place now. The bot transfers the numbers in the background.", name=name))
        event(tr_bot("Website ({name}): {content}", name=self.account["name"], content=text))
        return text, f"{back}&g={group['key']}"

    def role(self, g, everyone, server, guest, admin):
        """
        A group as cards below each other: name and quick pick, the ladder for moving, kicking and banning, the switches
        by topic, files and who may give the group. Saved via the save bar (op=save).
        """
        is_server = g["kind"] == "Server"
        members = len([m for m in ((self.bot.groups_state or {}).get("members") or {}).get(g["id"], [])
                          if m.get("cldbid")]) if is_server else None
        kind = tr("Server group") if is_server else tr("Channel group")
        if g["default"]:
            kind += tr(", every newcomer gets it") if is_server else tr(", everyone in channels without another channel "
                                                                    "group has it")
        levels = self.levels_from(server, "i_channel_join_power")
        level = next((i for i, s in enumerate(levels) if g in s), None)
        if members is not None:
            info = kind + " · " + (tr("1 person") if members == 1 else tr("{n} people", n=members))
        else:
            info = kind
        if level is not None:
            info += " · " + tr("Level {n} of {max}", n=level + 1, max=len(levels))
        deletable = not (g["default"] or g.get("channel_admin") or g["name"] == self.bot.s["bot_group"])
        menu = (f"<details class='menu role-menu'><summary class='ibtn without' aria-label='{tr('More about {name}', name=e(g['name']))}'>"
                 f"{li('dots')}</summary><div class=pop>"
                 f"<div class=row><input type=text name=name form=g-rename maxlength=30 value='{e(g['name'])}' "
                 f"aria-label='{tr('New name')}' required><button class=btn form=g-rename>{tr('Rename')}</button></div>"
                 f"<div class=row><input type=text name=name form=g-copy maxlength=30 placeholder='{tr('Name of the copy')}' "
                 f"aria-label='{tr('Name of the copy')}' required><button class=btn form=g-copy>{tr('Copy')}</button></div>"
                 + (f"<button class='btn quiet danger' form=g-delete>{li('x')}{tr('Delete, also in TeamSpeak')}</button>"
                    if deletable else "")
                 + "</div></details>")
        outside = (f"<form id=g-rename method=post action=/groups>{hidden(op='rename', g=g['key'])}</form>"
                  f"<form id=g-copy method=post action=/groups>{hidden(op='copy', source=g['key'])}</form>"
                  f"<form id=g-delete method=post action=/groups data-question='{tr('Really delete this group? Everyone who has it loses it.')}'>"
                  f"{hidden(op='delete', g=g['key'])}</form>"
                  f"<form id=g-guest-0 method=post action=/groups>{hidden(op='guest_permissions', g=g['key'], everyone='0')}</form>"
                  f"<form id=g-guest-1 method=post action=/groups>{hidden(op='guest_permissions', g=g['key'], everyone='1')}</form>")
        head = (f"<div class=channel-title>{icon(self.group_icon(g))}<div class=role-name><h2>{e(g['name'])}</h2>"
                f"<small class=dim>{e(info)}</small></div>{menu}</div>")
        if g["protected"]:
            return (f"<section class='panel flat'><div class=channel-head>{head}<p class='hint u-m0'>"
                    f"{tr('The bot sets up this group itself (ranks or own rooms). It can’t be changed here.')}"
                    f"</p></div></section>{outside}")

        name = e(g["name"])
        switch_list = SERVER_SWITCH if is_server else CHANNEL_SWITCH
        switched = " ".join(key for key, *_, r in switch_list if switch_on(g, r)) or "-"

        def switches(card):
            return "".join(switch_entry("toggle_switch", tr(title), tr(note), switch_on(g, r), key)
                           for key, title, note, where, r in switch_list if where == card)

        if is_server:
            title = tr("Move, kick, ban and give groups")
            note = tr("What {name} may do with other groups. Click the strongest one, everyone below is always included. "
                      "Groups above {name} are out of reach.", name=name)
        else:
            title = tr("Kick from the channel")
            note = tr("Who {name} can do this to. Click the strongest group, everyone below is always included.", name=name)
        cards = sect("crowd", title, note, self.reach(g, levels, level, server))
        if is_server:
            files = "".join(self.limit_entry(g, perm, tr(text), tr(text2)) for perm, text, text2 in FILE_LIMITS)
            cards += (sect("message", tr("People and messages"), tr("How {name} can reach others.", name=name), switches("people"))
                      + sect("mic", "Channels", tr("What {name} can do with channels. Who may join which one is on the "
                                                   "Channels page.", name=name),
                             f"<div class=rows-head>{tr('See and join')}</div>{switches('join')}"
                             f"<div class=rows-head>{tr('Create and change')}</div>{switches('create')}")
                      + sect("folder", tr("Files"), tr("How much they may upload. Empty means no limit, 0 means nothing at "
                                                       "all."), files))
        else:
            cards += sect("pen", tr("In the channel"), tr("Only in the channel where someone has this group."), switches("channel"))
            cards += sect("person", tr("Give the group to people"),
                          tr("Who may give someone {name} or take it away. Stronger groups are always included.", name=name),
                          self.givers_entry(g, server))
        if "class=fix>" in cards:
            outside += self.hierarchy_dialog(g)

        warning = ""
        if is_server and guest:
            missing = guest_missing(guest, g) if g is not guest else []
            others = [x for x in server if x is not guest and guest_missing(guest, x)]

            def button(text, all_):
                return f"<button class=btn form=g-guest-{all_}>{text}</button>"

            if missing:
                short = (tr("{name} lacks 1 permission of {guest}.", name=name, guest=e(guest["name"])) if len(missing) == 1 else
                        tr("{name} lacks {n} permissions of {guest}.", name=name, n=len(missing), guest=e(guest["name"])))
                warning = (f"<div class=warn-box><p><b>{short}</b> "
                           f"{tr('Whoever gets it loses {guest} and otherwise can’t see anyone, for example.', guest=e(guest['name']))}"
                           f"</p><div class=buttons>{button(tr('Apply the permissions of {guest}', guest=e(guest['name'])), '0')}"
                           + (button(tr("Apply to all {count}", count=len(others)), "1") if len(others) > 1 else "")
                           + "</div></div>")

        # Quick pick: the switches and for which ladders “everyone below this group” is picked
        fast = {tr("Like Guest"): {"switches": [], "targets": []},
                tr("Member"): {"switches": ["poke", "channel_short"], "targets": []},
                "Moderator": {"switches": ["poke", "prio", "channel_short", "edit", "see_all"], "targets": ["move", "kick_channel"]},
                tr("Everything"): {"switches": [k for k, *_ in SERVER_SWITCH], "targets": [k for k, *_ in TARGET_PERMISSIONS]}}
        quick_pick = ("" if not is_server else
                       f"<div class=templates><span class=dim>{tr('Quick pick')}</span><div class=seg data-quick>"
                       + "".join(f"<button type=button data-pick='{e(json.dumps(v))}'>{t}</button>" for t, v in fast.items())
                       + f"<button type=button data-pick=''>{tr('Custom')}</button></div></div>")
        return (f"<form method=post action=/groups class='perm groups-form' data-draft data-name='{name}'>"
                f"{hidden(op='save', g=g['key'], toggle_switch_previous=switched)}<section class='panel flat'>"
                f"<div class=channel-head>{head}{warning}{quick_pick}"
                f"</div></section>{cards}</form>{outside}")

    def level_line(self, level, first=None):
        """
        One line per level, however many groups share it: the first two names, the rest behind “+6 more” (hover, focus
        or click, see script.js). On phones only the first name.
        """
        names = [g["name"] for g in sorted(level, key=lambda g: g is not first)]
        small = len(names) > 2
        second = "" if len(names) < 2 else f", {e(names[1])}" if not small else f"<span class=w>, {e(names[1])}</span>"
        shown = f"<span class=nm>{e(names[0])}{second}</span>"
        ranks = any(g["default"] for g in level) and any(g["protected"] == "rank" for g in self.bot.permissions["groups"])
        if ranks:
            shown += f" <small>+ {tr('Ranks')}</small>"
        if small:
            shown += (f"<span class=peek-k><button type=button class=peek data-names='{e(json.dumps(names[1:]))}' aria-expanded=false "
                      f"aria-label='{tr('{n} more groups on this level', n=len(names) - 2)}'><span class=w>"
                      f"{tr('+{n} more', n=len(names) - 2)}</span><span class=s>+{len(names) - 1}</span></button></span>")
        return f"<div class=lv-g>{shown}</div>"

    def ladder_column(self, g, key, server):
        """
        One column of the ladder: whom a group may move, kick, ban or which groups it may give, read from the real
        numbers. rows: per level from the own one down the groups that can be picked, hits: keys of those it hits now,
        row: the picked row (-1 nobody, None if the numbers don't follow the hierarchy), missed and above: why not.
        """
        levels = self.levels_from(server, "i_channel_join_power")
        own = next((i for i, st in enumerate(levels) if g in st), 0)
        if key == "give":
            title, verb, power, needed = tr("give"), tr("give"), ASSIGN_POWER[0], ASSIGN_PERMISSIONS[0]
            # Guest only has “Nobody”: everyone has it, so whatever it gives, everyone gives
            can = set() if g["default"] else self.givable(g, server)
            locked = {z["key"] for z in server if self.is_only_website(z)}
            hits = {z["key"] for z in server if not z["default"] and self.may_assign_group(g, z)} - locked
        else:
            title, verb, power, needed = next((tr(t), tr(v), p, n) for k, t, v, p, n, _ in TARGET_PERMISSIONS if k == key)
            bot = self.music_group() if key == "move" else None
            can, locked = {z["key"] for z in server if z is not bot}, set()
            hits = self.affects(g, power, needed, server) & can
        rows = [[z for z in st if z["key"] in can] for st in levels[own:]]
        top = next((i for i, st in enumerate(rows) if any(z["key"] in hits for z in st)), None)
        missed = [z for st in (rows[top:] if top is not None else []) for z in st if z["key"] not in hits | locked]
        inside = {z["key"] for st in rows for z in st}
        above = [z for z in server if z["key"] in hits - inside]
        return {"key": key, "title": title, "verb": verb, "power": permission_value(g, power), "rows": rows, "hits": hits,
                "row": None if missed or above else -1 if top is None else top, "missed": missed, "above": above,
                "locked": locked, "needs": {z["key"]: permission_value(z, needed) for z in server}}

    def ladder_numbers(self, g, column, levels, server):
        """Power per row of a column: what the group gets when that row is picked."""
        key, rows = column["key"], column["rows"]
        if key != "give":
            # The real numbers if they follow the hierarchy, otherwise those the bot sets.
            real = [[column["needs"][z["key"]] for z in st] for st in rows if st]
            if any(min(a) <= max(b) for a, b in zip(real, real[1:])):
                music = self.music_group() if key == "move" else None
                numbers = level_numbers(levels, music["key"] if music else None)
            else:
                numbers = column["needs"]
            least = MUSIC_NEEDED + 1 if key == "move" and self.music_group() else 1
            return [max([least] + [numbers[z["key"]] for z in st]) for st in rows]
        result = []
        for i, st in enumerate(rows):
            wanted = collections.defaultdict(dict)
            number = column["power"]
            if st and i != column["row"] and not self.gives_all(g):
                try:
                    self.plan_give(g, [z["key"] for low in rows[i:] for z in low], server, wanted)
                    number = wanted[g["key"]].get(ASSIGN_POWER[0], number) or 0
                except ValueError:
                    pass   # saving says why
            result.append(number)
        return result

    def reach(self, g, levels, level, server):
        """
        The ladder: the levels of the hierarchy from the own one down, a column each for move, kick, ban and give. The
        picked row and everything below it counts. Every radio button sends the keys of all groups it includes, “-”
        means nobody; …_previous says what was picked before (permissions_plan only changes what was edited). If the
        real numbers fit no row, none is picked: the cells show the real numbers then (data-odd), and above the ladder
        is what is in the way, with a button that sets all numbers.
        """
        rows = levels[level:] if level is not None else levels
        is_server = g["kind"] == "Server"
        keys = [t[0] for t in TARGET_PERMISSIONS if is_server or t[0] == "kick_channel"] + (["give"] if is_server else [])
        columns = [self.ladder_column(g, key, server) for key in keys]
        music = self.music_group() if is_server else None
        odd = [c for c in columns if c["row"] is None]
        head = ""
        for c in columns:
            c["need"] = self.ladder_numbers(g, c, levels, server)
            power = c["power"] if c["row"] is None or c["key"] == "give" else c["need"][c["row"]] if c["row"] >= 0 else 0
            if c["key"] == "move" and c["row"] == -1 and music and g is not music and c["power"]:
                power = MUSIC_NEEDED   # may move only the music bot
            names = [[z["name"] for z in st] for st in c["rows"]]
            extra = (f" data-odd='{c['power']}' data-hits='{e(json.dumps([z['name'] for z in server if z['key'] in c['hits']]))}'"
                     if c["row"] is None else "")
            head += (f"<th scope=col data-col=target_{c['key']} data-say='{e(c['verb'])}' data-need='{e(json.dumps(c['need']))}' "
                     f"data-names='{e(json.dumps(names))}'{extra}>{c['title']}<small><span class=pw-w>{tr('power')}</span> "
                     f"<b data-own=target_{c['key']}>{power}</b></small></th>")

        def cell(c, i, names):
            at, name = c["row"], f"target_{c['key']}"
            group = c["rows"][i] if i >= 0 else []
            label = f"{c['title']}: {names}"
            if i >= 0 and not group:
                title = (tr("Has its own switch: {title}", title=tr("Move the music bot")) if c["key"] == "move" else
                         tr("Guest comes by itself, admin groups are only given by admins."))
                return f"<td><span class=dash title='{title}'>–</span></td>"
            value = " ".join(z["key"] for st in c["rows"][i:] for z in st) if i >= 0 else "-"
            web = i >= 0 and all(z["key"] in c["locked"] for z in group)
            css = " none" if i < 0 else ""
            number = ""
            if at is None and i >= 0:
                off = any(z in c["missed"] for z in group)
                css += " real" + (" off" if off else " yes" if all(z["key"] in c["hits"] for z in group) else "")
                number = f"<span class=num>{max(c['needs'][z['key']] for z in group)}</span>"
            elif at is not None and 0 <= at <= i and not web:
                css += " in"
            css += " pick" if i == at else ""
            extra = f" title='{tr('Only given on the website. Pick it to change that.')}'" if web else ""
            return (f"<td><label class='cell{css}{' web' if web else ''}' data-c={name} data-i={i}{extra}><input type=radio name={name} value='{value}'"
                    f"{' checked' if i == at else ''} aria-label='{e(label)}'><span class=mk>{li('tick') if i >= 0 else ''}</span>"
                    f"{number}</label></td>")

        body = ""
        first = next((c for c in columns if c["key"] != "move" or not music), columns[0])
        for i, st in enumerate(rows):
            names = ", ".join(z["name"] for z in st)
            same = level is not None and i == 0
            note = (tr("same level") if same else "") if odd else (tr("same level, needs {n}", n=first["need"][i]) if same
                                                                   else tr("needs {n}", n=first["need"][i]))
            body += (f"<tr><th scope=row><div class=lv>{self.level_line(st, g)}<small>{note}</small></div></th>"
                     + "".join(cell(c, i, names) for c in columns) + "</tr>")
        body += (f"<tr><th scope=row><div class=lv><span class=dim>{tr('Nobody')}</span></div></th>"
                 + "".join(cell(c, -1, tr("Nobody")) for c in columns) + "</tr>")
        before = "".join(hidden(**{f"target_{c['key']}_previous": "odd" if c["row"] is None else "-" if c["row"] < 0 else
                                   " ".join(z["key"] for st in c["rows"][c["row"]:] for z in st)}) for c in columns)
        own = " data-own" if level is not None else ""
        return (f"{self.hierarchy_fix(g, odd, server)}<table class='reach{' five' if len(columns) > 4 else ''}'{own}><thead><tr><th scope=col>"
                f"<span class=actor>{tr('{name} may', name=e(g['name']))}</span></th>{head}</tr></thead><tbody>{body}</tbody></table>"
                f"{before}<p class=why>{li('info')}<span data-why aria-live=polite></span></p>"
                + (self.music_switch(g, columns[0], music) if music and g is not music else ""))

    def music_switch(self, g, column, music):
        """
        Whether the group may move the music bot (its group needs almost no power, see MUSIC_NEEDED). Whoever can move
        others always can, then the switch is on and fixed.
        """
        others = column["row"] is None or column["row"] >= 0
        free = not others and music["key"] in self.affects(g, MOVE_POWER, MOVE_NEEDED, [music])
        title = tr("Move the music bot")
        return (f"<label class='entry free{' fixed' if others else ''}' id=music-bot><span class=txt><b>{title}</b><small>"
                f"{tr('Always on when the group can move others.')}</small></span><span class=ctrl><span class=toggle_switch>"
                f"<input type=checkbox role=switch name=move_music value=1 data-wish={int(free)}{' checked' if others or free else ''}"
                f"{' disabled' if others else ''} aria-label='{title}'><span class=track></span></span></span></label>"
                f"{hidden(move_music_previous='1' if free else '-')}")

    def hierarchy_fix(self, g, odd, server):
        """
        Yellow note above the ladder if the numbers in TeamSpeak don't follow the hierarchy: what is in the way, each with
        a button that shows the place, and a button that sets all numbers (dialog, see hierarchy_dialog).
        """
        reasons = []
        for c in odd:
            by = {}
            for z in c["missed"]:
                by.setdefault(c["needs"][z["key"]], []).append(z["name"])
            if by:
                parts = ", ".join(tr("{names} needs {n}", names=", ".join(names), n=n) if len(names) == 1 else
                                  tr("{names} need {n}", names=", ".join(names), n=n) for n, names in by.items())
                rows = [i for i, st in enumerate(c["rows"]) if any(z in c["missed"] for z in st)]
                reasons.append((c, tr("{what}. {name} only has {power}.", what=parts, name=g["name"], power=c["power"]), rows))
            if c["above"]:
                names, n = ", ".join(z["name"] for z in c["above"]), max(c["needs"][z["key"]] for z in c["above"])
                reasons.append((c, tr("{names} ranks higher, but needs only {n}.", names=names, n=n) if len(c["above"]) == 1 else
                                tr("{names} rank higher, but need only {n} or less.", names=names, n=n), []))
        if not reasons:
            return ""
        lines = "".join(
            f"<li><button type=button class=jump data-jump=target_{c['key']} data-rows='{json.dumps(rows)}'><span class=t><b>{c['verb']}:</b> "
            f"{e(text)}</span><span class=go>{tr('Show')}{li('right')}</span></button></li>" for c, text, rows in reasons)
        title = (tr("1 number does not follow your hierarchy") if len(reasons) == 1 else
                 tr("{n} spots do not follow your hierarchy", n=len(reasons)))
        return (f"<div class=fix><div class=fix-head>{li('warn')}<div><b>{title}</b><p>"
                f"{tr('The numbers on the TeamSpeak server say something else than the order of your groups.')}</p></div></div>"
                f"<ul>{lines}</ul><div class=fix-foot><span>{tr('Sets every group at once. You see first what changes.')}</span>"
                f"<button type=button class='btn small primary' data-dialog=set-numbers>{tr('Set numbers by hierarchy')}</button></div></div>")

    def hierarchy_changes(self):
        """
        The changes that make all numbers for moving, kicking, banning and giving follow the hierarchy as it is now. The
        order and the channels stay as they are.
        """
        all_items, server, guest, _ = self.permissions_parts()
        levels = self.levels_from(server, "i_channel_join_power")
        music = self.music_group()
        bot = music["key"] if music else None
        room = (next((g["key"] for g in self.bot.permissions["groups"] if g["protected"] == "room"), None)
                if "kick" in (self.bot.s["rooms"].get("owner_may") or []) else None)
        wanted = collections.defaultdict(dict, compute_hierarchy([[g["key"] for g in st] for st in levels], all_items,
                                                                 level_numbers(levels), level_numbers(levels, bot), bot, room))
        self.give_left = self.plan_give_hierarchy(server, wanted)
        self.ranks_like_guest(wanted, guest)
        return self.as_changes(wanted, all_items)

    def hierarchy_rows(self, changes):
        """What the changes mean: [(group, [(verb, names won, names lost)])], only groups with a difference."""
        server = self.permissions_parts()[1]
        music = self.music_group()
        new = {}
        for target, perm, value in changes:
            new.setdefault(target["key"], {})[perm] = value or 0

        def value(x, perm, after):
            own = new.get(x["key"], {})
            return own[perm] if after and perm in own else permission_value(x, perm)

        columns = [(tr(v), p, n) for _, _, v, p, n, _ in TARGET_PERMISSIONS] + [(tr("give"), ASSIGN_POWER[0], ASSIGN_PERMISSIONS[0])]
        rows = []
        for g in self.bot.permissions["groups"]:
            parts = []
            for verb, power, needed in columns if not g["protected"] else []:
                if power == ASSIGN_POWER[0] and g["kind"] != "Server":
                    continue
                names = {}
                for after in (False, True):
                    names[after] = [z["name"] for z in server if 0 < value(g, power, after) >= value(z, needed, after)
                                    and not (power == MOVE_POWER and z is music) and not (power == ASSIGN_POWER[0] and z["default"])]
                won, lost = ([n for n in names[a] if n not in names[not a]] for a in (True, False))
                if won or lost:
                    parts.append((verb, won, lost))
            if parts:
                rows.append((g, parts))
        order = {g["key"]: i for i, g in enumerate(x for st in self.levels_from(server, "i_channel_join_power") for x in st)}
        return sorted(rows, key=lambda r: order.get(r[0]["key"], len(order)))

    def hierarchy_dialog(self, g):
        """The question before all numbers are set: what every group gets or loses. The mark says what was shown."""
        changes = self.hierarchy_changes()
        rows = self.hierarchy_rows(changes)

        def line(css, sign, text):
            return f"<span class={css}><i>{sign}</i><span>{text}</span></span>"

        lines = "".join(f"<li><b>{e(x['name'])}</b><div>" + "".join(
            (line("won", "+", tr("may {verb}: {names}", verb=e(verb), names=e(", ".join(won)))) if won else "")
            + (line("lost", "−", tr("may no longer {verb}: {names}", verb=e(verb), names=e(", ".join(lost)))) if lost else "")
            for verb, won, lost in parts) + "</div></li>" for x, parts in rows)
        text = (tr("Your order stays as it is, only the numbers behind it change. Afterwards:") if rows else
                tr("Your order stays as it is, only the numbers behind it change. No group gets or loses anything."))
        if self.give_left:
            text += (f"</p><p class='warn-box u-m-box'>" + tr("Who may give which group stays as it is: {error}", error=e(self.give_left)))
        return (f"<dialog class='confirm opens' id=set-numbers aria-labelledby=set-numbers-t><form method=post action=/groups>"
                f"{hidden(op='set_numbers', g=g['key'], mark=self.changes_mark(changes))}<div class=b-content><h2 id=set-numbers-t>"
                f"{tr('Set all numbers by the hierarchy?')}</h2><p>{text}</p>{f'<ul class=open-list>{lines}</ul>' if rows else ''}"
                f"<p>{tr('Who gets into which channel stays the same.')}</p></div><div class=b-footer><button type=button class='btn quiet' "
                f"data-dialog-close autofocus>{tr('Cancel')}</button><button class='btn primary'>{tr('Set numbers')}</button></div></form></dialog>")

    @staticmethod
    def changes_mark(changes):
        """Short mark of the changes the question showed, so nothing else is set than what was confirmed."""
        return hashlib.sha256(json.dumps(sorted([g["key"], p, v] for g, p, v in changes), default=str).encode()).hexdigest()[:16]

    def set_numbers(self, mark):
        """Sets all numbers by the hierarchy (button in the yellow note)."""
        changes = self.hierarchy_changes()
        left = self.give_left
        if not changes:
            return (tr("Nothing changed. Who may give which group can't follow the hierarchy: {error}", error=left) if left
                    else tr("Nothing changed."))
        if mark != self.changes_mark(changes):
            return tr("Not saved: the permissions have changed in the meantime. Please look at it again.")
        self.queue_ranking(changes, tr("Numbers by the hierarchy"))
        if left:
            return tr("Numbers set for moving, kicking and banning, the bot transfers {n} changes in the background. Who may give "
                      "which group stays as it is: {error}", n=len(changes), error=left)
        return tr("Numbers set. All groups follow your hierarchy now, the bot transfers {n} changes in the background.", n=len(changes))

    @staticmethod
    def limit_entry(g, perm, title, note):
        """How much may be uploaded, in MB. Empty means no limit."""
        value = (g["permissions"].get(perm) or {}).get("permvalue", "-1")
        value = "" if value == "-1" else value
        return (f"<div class=entry><div class=txt><b>{title}</b><small>{note}</small></div><div class=ctrl><span class=mb>"
                f"<input type=text inputmode=numeric class=i-s name=limit_{perm} value='{e(value)}' placeholder=∞ "
                f"aria-label='{title} (MB)'><span>MB</span></span>{hidden(**{f'limit_{perm}_previous': value})}</div></div>")

    def givers_entry(self, g, server):
        """Who may give the group to people in the TeamSpeak program: a list to tick, stronger groups come along."""
        title = tr("In the TeamSpeak program")
        if g.get("channel_admin"):
            return (f"<div class=entry><div class=txt><b>{title}</b><small>{tr('Fixed so that nobody else hands out Channel Admin.')}"
                    f"</small></div><div class=ctrl><span class=pill>{li('lock')}{tr('admins only')}</span></div></div>")
        levels = self.giver_levels(g, server)
        now = -1
        for i, st in enumerate(levels):
            if not all(self.may_assign_group(x, g) for x in st):
                break
            now = i
        shown = {x["key"] for st in levels[:now + 1] for x in st}
        more = [x["name"] for x in server if x["key"] not in shown and self.may_assign_group(x, g)]
        hint = (f"<p class='warn-box reach-hint'>{tr('In TeamSpeak these groups may give it too, although it does not follow the hierarchy: {names}.', names=e(', '.join(more)))}</p>"
                if more else "")
        return picker_entry("givers", title, levels, now, lowest=-1, label=tr("Who may give the group"),
                            note=tr("Here on the website, admins always can."),
                            nobody=tr("Nobody there, only admins here on the website.")) + hint

    # --- Ranking: levels of the server groups, the bot computes all numbers from them (permissions.compute_ranking) ---

    def ranking_parts(self):
        """(fixed groups on top, levels below as lists of groups) from the loaded permissions."""
        _, server, guest, _ = self.permissions_parts()
        fixed = [g for g in server if permission_value(g, "i_channel_join_power") >= TOP_FIXED and g is not guest]
        rest = [g for g in server if g not in fixed]
        levels = self.levels_from(rest, "i_channel_join_power")
        # Guest is always at the very bottom, even if the numbers say something else right now
        if guest is not None:
            levels = [st for st in ([g for g in st if g is not guest] for st in levels) if st]
            if levels and permission_value(levels[-1][0], "i_channel_join_power") == permission_value(guest, "i_channel_join_power"):
                levels[-1].append(guest)
            else:
                levels.append([guest])
        return fixed, levels

    def ranking_page(self):
        fixed, levels = self.ranking_parts()
        if not self.bot.channel_permissions:
            return (f"<section class='panel empty-card'><span class=empty-sym>{li('plate')}</span><div><h2>"
                    f"{tr('Load the channel permissions first')}</h2><p>"
                    f"{tr('The hierarchy also adjusts the channels. For that the bot needs their permissions.')}</p></div>"
                    f"<div class=buttons><form method=post action=/channels>{hidden(op='read')}"
                    f"<button class='btn primary'>{tr('Load permissions')}</button></form></div></section>")

        def chip(g, locked=False):
            name = e(g["name"])
            if locked:
                where = tr("Always at the very bottom") if g["default"] else tr("Always at the very top")
                return f"<span class='rchip fixed' data-key={g['key']} title='{where}'>{li('lock')}{icon(self.group_icon(g))}{name}</span>"
            return (f"<span class=rchip draggable=true data-key={g['key']} tabindex=0>{li('handle')}{icon(self.group_icon(g))}"
                    f"{name}<button type=button class='ibtn without' data-level_menu aria-label='{tr('Move {name}', name=name)}'>"
                    f"{li('dots')}</button></span>")

        top = (f"<li class='kkarte stk fixed'><span class=st-n>{li('lock')}</span><div class=st-chips>"
                + "".join(chip(g, True) for g in fixed) + f"</div><span class=st-info>{tr('may always do everything')}</span></li>") if fixed else ""
        lines = []
        for i, st in enumerate(levels):
            ranks = any(g["default"] for g in st)
            lines.append(f"<li class='kkarte stk' data-level><span class=st-n>{i + 1}</span><div class=st-chips>"
                          + "".join(chip(g, g["default"]) for g in st)
                          + (f"<span class='rchip fold'>{icon('rank1')}{tr('Ranks')}</span>" if ranks else "")
                          + f"</div><span class=st-info>{tr('Default for newcomers and all ranks') if ranks else ''}</span></li>")
        value = e(json.dumps([[g["key"] for g in st] for st in levels], separators=(",", ":")))
        explain = [(tr("Joining and uploading"), tr("If a level may enter a channel, everyone above may too.")),
                   (tr("Move, kick, ban"), tr("Only works on people on lower levels. Groups on the same "
                                                          "level only if you allow it there.")),
                   (tr("Same level"), tr("Same rights for channels, otherwise they stay different.")),
                   (tr("When saving"), tr("The bot recalculates all numbers. If that opens channels for more "
                                             "groups, the page asks first.")),
                   (tr("Fixed at top and bottom"), tr("Groups that may go everywhere are at the top. Guest and the ranks "
                                                  "are at the bottom."))]
        right = (f"<section class='panel flat'><div class=ph><h2>{tr('How the hierarchy works')}</h2></div><div class=entries>"
                  + "".join(f"<div class=entry><div class=txt><b>{b}</b><small>{t}</small></div></div>" for b, t in explain)
                  + "</div></section>")
        return (f"<div class=same><form method=post action=/groups class='panel flat ranking' data-draft>"
                f"{hidden(op='ranking')}<input class=still type=text name=levels value='{value}' tabindex=-1 aria-hidden=true>"
                f"<div class=ph><h2>{tr('Hierarchy')}</h2><span class=count>{tr('{n} levels · drag or ⋮ to move', n=len(levels))}"
                f"</span></div><ol class='kliste levels-list'>{top}{''.join(lines)}</ol></form>"
                f"<div class=column>{right}</div></div>")

    def ranking_changes(self, levels, all_items, fixed, guest, new=None, like=None):
        """
        The permission changes for these levels (lists of keys) as list of (group or channel, permission, value or None).
        new: key of a group that gets its place right now, like: the group whose rights it gets for channels. Raises
        ValueError with a message if the calculation doesn't add up.
        """
        channels = self.bot.channel_permissions["channels"]
        fixed = [g["key"] for g in fixed]
        # the room owner only gets kick power if they may kick (Bot → Features → Own rooms)
        room = (next((g["key"] for g in self.bot.permissions["groups"] if g["protected"] == "room"), None)
                if "kick" in (self.bot.s["rooms"].get("owner_may") or []) else None)
        music = self.music_group()
        music = music["key"] if music else None
        groups = dict(all_items, **{new: like_neighbour(all_items[new], all_items[like], music)}) if new else all_items
        values = keep_values(levels, groups, new, music) if new else None
        wanted = compute_ranking(levels, groups, channels, fixed, room=room, new=new, values=values, music=music)
        error = check_ranking(levels, wanted, groups, channels, fixed, music)
        if error:
            log(tr_bot("Hierarchy not saved: {error}", error="; ".join(error[:5])))
            raise ValueError(tr("Not saved: the calculation doesn't add up (details in the console). Please report this."))
        # The ranks are copies of Guest and get the same values
        if guest is not None:
            for r in (g for g in self.bot.permissions["groups"] if g["protected"] == "rank"):
                wanted[r["key"]] = dict(wanted.get(guest["key"], {}))
        objects = dict(all_items, **{k["key"]: k for k in channels})
        changes = []
        for k, permissions in wanted.items():
            target = objects[k]
            for perm, w in permissions.items():
                actual = target["permissions"].get(perm)
                if w is None and actual is not None:
                    changes.append((target, perm, None))
                elif w is not None and (actual is None or actual.get("permvalue") != str(w) or actual.get("permnegated") == "1"):
                    changes.append((target, perm, w))
        return changes

    def queue_ranking(self, changes, title):
        """Transfers the changes and remembers the new kick power of the room owner for setting up that group later."""
        self.bot.queue_permissions(changes, title)
        rooms = self.bot.s["rooms"]
        for g, perm, value in changes:
            if g.get("protected") == "room" and perm == "i_client_kick_from_channel_power" and value != rooms.get("kick_power"):
                rooms["kick_power"] = value or 0
                save_settings(self.bot.s)

    def ranking_plan(self, raw):
        """(changes, levels as lists of keys) for the order from the form. Raises ValueError with a message."""
        if not self.bot.channel_permissions:
            raise ValueError(tr("Please load the channel permissions first."))
        all_items, server, guest, _ = self.permissions_parts()
        fixed, now = self.ranking_parts()
        expected = {g["key"] for st in now for g in st}
        try:
            levels = [[str(k) for k in st] for st in json.loads((raw.get("levels") or ["[]"])[0]) if st]
        except (ValueError, TypeError):
            raise ValueError(tr("The hierarchy did not arrive properly. Please reload the page."))
        flat = [k for st in levels for k in st]
        if sorted(flat) != sorted(expected) or len(flat) != len(set(flat)):
            raise ValueError(tr("The groups have changed in the meantime. Please reload the permissions."))
        if guest is not None and guest["key"] not in levels[-1]:
            raise ValueError(tr("“{name}” has to be at the very bottom.", name=guest['name']))
        return self.ranking_changes(levels, all_items, fixed, guest), levels

    def ranking_opens(self, changes, levels):
        """
        Channels that more groups get into or may upload to with these changes: [{"channel", "join", "upload"}] with the
        names of the groups, strongest first. A channel stays with the lowest group that may enter. If that group moves
        down, everyone above its new place gets in too; a group that moves up gets into the channels from there on. Moving
        them back does not close the channels again. Uploading only counts for groups that get into the channel.
        """
        before, after = self.effects(), self.effects(changes)
        names = {g["key"]: g["name"] for g in self.bot.permissions["groups"]}
        join_power, upload_power = (power for _, _, power, _, _ in CHANNEL_LADDERS)
        rows = []
        for channel in self.bot.channel_permissions["channels"]:
            join, upload = (join_power, channel["key"]), (upload_power, channel["key"])
            flat = [k for st in levels for k in st if join in after[k]]
            row = {"channel": channel["name"], "join": [names[k] for k in flat if join not in before[k]],
                   "upload": [names[k] for k in flat if upload in after[k] and upload not in before[k]]}
            if row["join"] or row["upload"]:
                rows.append(row)
        return rows

    @staticmethod
    def opens_mark(rows):
        """Short mark of what the question before saving showed, so nothing else gets opened than what was confirmed."""
        return hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16] if rows else ""

    def ranking_check(self, raw):
        """Question of the page before saving (script.js): which channels does this order open, and for whom?"""
        rows = []
        if self.bot.q is not None and self.bot.permissions and not self.bot.read_job:
            try:
                rows = self.ranking_opens(*self.ranking_plan(raw))
            except ValueError:
                pass   # saving says what is wrong
        return {"ok": True, "rows": rows, "mark": self.opens_mark(rows)}

    def save_ranking(self, raw):
        """
        New ranking: check, compute all numbers (permissions.compute_ranking) and transfer in the background. If it opens
        channels, only with the mark of the question (ranking_check).
        """
        try:
            changes, levels = self.ranking_plan(raw)
        except ValueError as err:
            return str(err)
        if not changes:
            return tr("Nothing changed.")
        if (raw.get("opens") or [""])[0] != self.opens_mark(self.ranking_opens(changes, levels)):
            return tr("Not saved: this order opens channels for more groups. Please set it again and save, the page then "
                      "shows which ones.")
        self.queue_ranking(changes, tr("Order of the groups"))
        n = len(changes)
        return (tr("Hierarchy saved (1 change to groups and channels). The bot transfers it in the background.")
                if n == 1 else tr("Hierarchy saved ({n} changes to groups and channels). The bot transfers them in "
                                  "the background, one per second.", n=n))
