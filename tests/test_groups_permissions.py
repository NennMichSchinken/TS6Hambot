"""Groups and Channels pages: ladder, who may give a group, new groups with a place, numbers stay as they are."""

import copy
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("HAMBOT_DATA", tempfile.mkdtemp(prefix="hambot-test-"))

from hambot.permissions import (  # noqa: E402
    ASSIGN_PERMISSIONS, ASSIGN_POWER, compute_ranking, grants_admin, insert_level, keep_values, permission_value, TARGET_PERMISSIONS)
from hambot.web import groups as groups_module  # noqa: E402
from hambot.web.server import Website  # noqa: E402


def group(sgid, name, level, hits=0, kind="Server", **more):
    """A group like after saving the hierarchy: one number for joining, uploading and being hit."""
    perms = {"i_channel_join_power": level, "i_ft_file_upload_power": level,
             "i_group_needed_member_add_power": 75, "i_group_needed_member_remove_power": 75}
    for _, _, _, power, needed, _ in TARGET_PERMISSIONS:
        perms[needed] = level
        perms[power] = hits
    perms.update(more.pop("perms", {}))
    if kind == "Channel":
        perms = {"i_client_kick_from_channel_power": hits}
    return dict({"kind": kind, "id": sgid, "key": kind[0].lower() + sgid, "name": name, "default": False, "protected": "",
                 "channel_admin": False, "iconid": "0",
                 "permissions": {p: {"permsid": p, "permvalue": str(v)} for p, v in perms.items() if v}}, **more)


def channel(cid, name, join=0, upload=0, default=False):
    return {"kind": "ChannelItself", "id": cid, "key": "k" + cid, "pid": "0", "name": name, "default": default,
            "password": False, "places": None, "permissions": {
                p: {"permsid": p, "permvalue": str(v)} for p, v in
                (("i_channel_needed_join_power", join), ("i_ft_needed_file_upload_power", upload)) if v}}


class Page(Website):
    """The pages without a web server: changes are applied to the read permissions like the bot does it."""

    def __init__(self):
        self.path = "/groups?view=permissions"
        self.account = {"name": "admin", "admin": True}
        admin = {"i_group_member_add_power": 75, "i_group_member_remove_power": 75, "i_permission_modify_power": 75}
        self.groups = [
            group("2", "Admin", 75, 75, perms=dict(admin, i_channel_join_power=100, i_ft_file_upload_power=100)),
            group("3", "Moderator", 30, 20), group("4", "Member", 20), group("5", "DJ", 10), group("6", "Clan", 10),
            group("8", "Guest", 0, default=True), group("20", "Newcomer", 0, protected="rank"),
            group("7", "Operator", 0, 10, kind="Channel"), group("9", "Room owner", 0, 10, kind="Channel", protected="room")]
        self.channels = [channel("1", "Lobby", default=True), channel("2", "Members", 20, 76), channel("3", "Staff", 30, 76)]
        self.sent = []
        self.bot = mock.Mock()
        self.groups_icon = lambda sgid, name: "member"
        self.bot.s = {"security": {"only_website": []}, "rooms": {"owner_may": [], "kick_power": 0}, "music_bot": {"group": ""}, "bot_group": "Bot", "game_servers": [],
                      "known_groups": [g["id"] for g in self.groups if g["kind"] == "Server"]}
        self.bot.permissions = {"time": 0, "groups": self.groups}
        self.bot.channel_permissions = {"time": 0, "channels": self.channels, "spacer": []}
        self.bot.groups_wizard = None
        self.bot.bait_sgid.return_value = ""   # no trap
        self.bot.snapshot = {}
        self.bot.permissions_job = self.bot.read_job = self.bot.permissions_error = None
        self.bot.groups_state = {"items": [], "members": {}}
        self.bot.queue_permissions.side_effect = self.queue
        self.bot.q.cmd.side_effect = lambda command, *_: [{"sgid": "50"}] if command == "servergroupcopy" else []

    def queue(self, changes, title):
        for target, perm, value in changes:
            self.sent.append((target["name"], perm, value))
            if value is None:
                target["permissions"].pop(perm, None)
            else:
                target["permissions"][perm] = {"permsid": perm, "permvalue": str(value)}

    def get(self, name):
        return next(g for g in self.groups if g["name"] == name)

    def who(self, name, power="i_client_move_power", needed="i_client_needed_move_power"):
        targets = [g for g in self.groups if g["kind"] == "Server" and not g["protected"]]
        return {g["name"] for g in targets if g["key"] in self.affects(self.get(name), power, needed, targets)}

    def givers(self, name):
        return {g["name"] for g in self.groups if g["kind"] == "Server" and self.may_assign_group(g, self.get(name))}

    def may_join(self, name):
        target = next(c for c in self.channels if c["name"] == name)
        return {g["name"] for g in self.groups if g["kind"] == "Server" and not g["protected"]
                and permission_value(g, "i_channel_join_power") >= permission_value(target, "i_channel_needed_join_power")}


def fields(html):
    """What a browser would send for the form with data-draft: {name: [values]}."""
    form = html[html.index("data-draft"):]
    form = form[:form.index("</form>")]
    raw = {}
    for tag in re.findall(r"<input[^>]*>", form):
        name = re.search(r"name='?([\w-]+)", tag)
        value = re.search(r"value='([^']*)'|value=([^\s>]+)", tag)
        if not name or " disabled" in tag or re.search(r"type='?(checkbox|radio)", tag) and " checked" not in tag:
            continue
        raw.setdefault(name.group(1), []).append((value.group(1) or value.group(2) or "") if value else "on" if "checkbox" in tag else "")
    for select in re.findall(r"<select.*?</select>", form, re.S):
        if " disabled" in select.split(">", 1)[0]:
            continue
        raw[re.search(r"name='?([\w-]+)", select).group(1)] = [re.search(r"value='([^']*)' selected", select).group(1)]
    return {k: [v for v in vs if v] for k, vs in raw.items() if any(vs)}


class Base(unittest.TestCase):
    def setUp(self):
        for name in ("save_settings", "event"):
            p = mock.patch.object(groups_module, name)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch("hambot.web.security.save_settings")
        p.start()
        self.addCleanup(p.stop)
        self.page = Page()

    def form(self, name):
        g = self.page.get(name)
        return fields(self.page.role(g, *self.page.permissions_parts()))

    def save(self, name, **changes):
        raw = dict(self.form(name), **{k: [v] for k, v in changes.items()})
        return self.page.change_groups(raw)[0]


class Ladder(Base):
    def test_unchanged_form_changes_nothing(self):
        for g in [g for g in self.page.groups if not g["protected"]]:
            before = copy.deepcopy(self.page.groups)
            self.assertIn("Nothing changed", self.save(g["name"]), g["name"])
            self.assertEqual(self.page.groups, before)

    def test_row_includes_everyone_below_and_changes_one_number(self):
        raw = self.form("Moderator")
        self.assertEqual(raw["target_move"], ["s4 s5 s6 s8"])
        self.save("Moderator", target_move="s5 s6 s8")
        self.assertEqual(self.page.sent, [("Moderator", "i_client_move_power", 10)])
        self.assertEqual(self.page.who("Moderator"), {"DJ", "Clan", "Guest"})

    def test_nobody_and_ban_with_its_extra_permissions(self):
        self.save("Moderator", target_ban="-")
        self.assertEqual(self.page.who("Moderator", "i_client_ban_power", "i_client_needed_ban_power"), set())
        self.save("Moderator", target_ban="s8")
        self.assertEqual(self.page.who("Moderator", "i_client_ban_power", "i_client_needed_ban_power"), {"Guest"})
        self.assertEqual(permission_value(self.page.get("Moderator"), "b_client_ban_create"), 1)

    def test_own_level_is_offered_groups_above_are_not(self):
        html = self.page.role(self.page.get("Member"), *self.page.permissions_parts())
        rows = re.findall(r"name=target_move value='([^']*)'", html)
        self.assertEqual(rows, ["s4 s5 s6 s8", "s5 s6 s8", "s8", "-"])

    def test_server_without_a_hierarchy_gets_numbers_by_level(self):
        for g in self.page.groups:   # like a fresh TS server: everyone needs the same
            for _, _, _, _, needed, _ in TARGET_PERMISSIONS:
                if g["kind"] == "Server" and g["name"] != "Admin":
                    g["permissions"][needed] = {"permsid": needed, "permvalue": "50"}
        self.save("Moderator", target_move="s5 s6 s8")
        self.assertEqual(self.page.who("Moderator"), {"DJ", "Clan", "Guest"})
        self.assertEqual(self.page.who("Admin"), {g["name"] for g in self.page.groups if g["kind"] == "Server" and not g["protected"]})

    def test_hint_when_the_numbers_do_not_follow_the_hierarchy(self):
        self.page.get("Moderator")["permissions"]["i_client_move_power"]["permvalue"] = "100"
        html = self.page.role(self.page.get("Moderator"), *self.page.permissions_parts())
        self.assertIn("class=fix", html)
        self.assertIn("Admin ranks higher, but needs only 75.", html)
        self.assertIn("id=set-numbers", html)
        self.save("Moderator")   # without a change nothing happens
        self.assertEqual(self.page.sent, [])
        self.assertNotIn("class=fix", self.page.role(self.page.get("Member"), *self.page.permissions_parts()))

    def test_rights_that_fit_no_row_are_shown_and_can_be_taken_away(self):
        kick = ("i_client_kick_from_server_power", "i_client_needed_kick_from_server_power")
        self.page.get("Guest")["permissions"][kick[1]] = {"permsid": kick[1], "permvalue": "60"}
        self.page.get("Moderator")["permissions"][kick[0]] = {"permsid": kick[0], "permvalue": "25"}
        self.assertEqual(self.page.who("Moderator", *kick), {"Member", "DJ", "Clan"})
        html = self.page.role(self.page.get("Moderator"), *self.page.permissions_parts())
        self.assertIn("<b data-own=target_kick_server>25</b>", html)
        self.assertNotRegex(html, r"name=target_kick_server [^>]*checked")
        self.save("Moderator")   # other things saved: stays as it is
        self.assertEqual(self.page.who("Moderator", *kick), {"Member", "DJ", "Clan"})
        self.save("Moderator", target_kick_server="-")
        self.assertEqual(self.page.who("Moderator", *kick), set())

    def test_older_tab_does_not_turn_a_switch_back_on(self):
        moderator = self.page.get("Moderator")
        for perm in ("b_client_remoteaddress_view", "b_client_is_priority_speaker", "b_client_use_priority_speaker"):
            moderator["permissions"][perm] = {"permsid": perm, "permvalue": "1"}
        old, new = self.form("Moderator"), self.form("Moderator")
        self.assertIn("see_ip", new["toggle_switch"])
        new["toggle_switch"].remove("see_ip")
        self.page.change_groups(new)
        self.assertEqual(permission_value(moderator, "b_client_remoteaddress_view"), 0)
        self.page.change_groups(dict(old, limit_i_ft_max_file_size_mb=["5"]))
        self.assertEqual(permission_value(moderator, "b_client_remoteaddress_view"), 0)
        old["toggle_switch"].remove("see_ip")   # turned off in both
        self.page.change_groups(old)
        self.assertEqual(permission_value(moderator, "b_client_remoteaddress_view"), 0)

    def test_odd_digit_in_a_limit_is_no_error(self):
        self.assertNotIn("invalid literal", self.save("Moderator", limit_i_ft_max_file_size_mb="²"))
        self.assertEqual(self.page.sent, [])

    def test_foreign_keys_are_ignored(self):
        self.save("Moderator", target_move="s8 s20 s999 k1")
        self.assertEqual(self.page.who("Moderator"), {"Guest"})

    def test_names_are_escaped(self):
        self.page.get("DJ")["name"] = "<img src=x onerror=alert(1)>'\""
        for html in (self.page.permissions_page(), self.page.role(self.page.get("Moderator"), *self.page.permissions_parts())):
            self.assertNotIn("<img src=x", html)
            self.assertNotRegex(html, r"data-[\w-]+='[^']*onerror[^']*\"")


class Give(Base):
    """Column “give” of the ladder: which groups a group may give to people in the TeamSpeak program."""

    def give(self, name):
        """The server groups this group may give."""
        return {g["name"] for g in self.page.groups if g["kind"] == "Server" and not g["protected"] and not g["default"]
                and self.page.may_assign_group(self.page.get(name), g)}

    def protect(self, *names):
        for name in names:
            for perm in (*ASSIGN_PERMISSIONS, "i_group_needed_modify_power"):
                self.page.get(name)["permissions"][perm] = {"permsid": perm, "permvalue": "100"}

    def test_row_gives_that_group_and_everyone_below(self):
        self.assertEqual(self.form("Moderator")["target_give"], ["-"])
        self.save("Moderator", target_give="s5 s6")
        self.assertEqual(self.give("Moderator"), {"DJ", "Clan"})
        self.assertEqual(self.give("Admin"), {"Admin", "Moderator", "Member", "DJ", "Clan"})
        self.assertEqual(self.give("Member"), set())
        self.assertLess(permission_value(self.page.get("Moderator"), ASSIGN_POWER[0]), 75)
        self.assertEqual(permission_value(self.page.get("Admin"), ASSIGN_POWER[0]), 75)
        self.assertEqual(self.form("Moderator")["target_give"], ["s5 s6"])
        self.save("Moderator", target_give="s3 s4 s5 s6")
        self.assertEqual(self.give("Moderator"), {"Moderator", "Member", "DJ", "Clan"})
        self.save("Moderator", target_give="-")
        self.assertEqual(self.give("Moderator"), set())

    def test_stronger_group_may_give_less_than_a_weaker_one(self):
        """What did not work before 1.3.1: a group gives DJ but not Member, and Member gives both."""
        self.save("Member", target_give="s4 s5 s6")
        text = self.save("Moderator", target_give="s5 s6")
        self.assertNotIn("Not saved", text)
        self.assertEqual(self.give("Moderator"), {"DJ", "Clan"})
        self.assertEqual(self.give("Member"), {"Member", "DJ", "Clan"})

    def test_only_groups_from_the_own_level_down(self):
        self.save("DJ", target_give="s2 s3 s4 s5 s8 s999 k1")
        self.assertEqual(self.give("DJ"), {"DJ"})
        self.assertEqual(permission_value(self.page.get("Guest"), ASSIGN_PERMISSIONS[0]), 75)

    def test_all_groups_at_once_never_reach_admin_power(self):
        for name, keys in (("Member", "s4 s5 s6"), ("DJ", "s5 s6"), ("Clan", "s5 s6"), ("Moderator", "s3 s4 s5 s6")):
            self.save(name, target_give=keys)
        self.assertEqual(self.give("Clan"), {"DJ", "Clan"})
        self.assertLess(permission_value(self.page.get("Moderator"), ASSIGN_POWER[0]), 75)

    def test_admin_group_can_not_be_given_by_weaker_groups(self):
        self.page.get("Clan")["permissions"]["i_permission_modify_power"] = {"permsid": "i_permission_modify_power", "permvalue": "75"}
        html = self.page.role(self.page.get("Member"), *self.page.permissions_parts())
        self.assertNotIn("s6", " ".join(re.findall(r"name=target_give value='([^']*)'", html)))
        self.save("Member", target_give="s5 s6")
        self.assertEqual(self.give("Member"), {"DJ"})

    def test_guest_can_not_be_given(self):
        self.save("Moderator", target_give="s8")
        self.assertEqual(self.give("Moderator"), set())
        self.assertEqual(permission_value(self.page.get("Guest"), ASSIGN_PERMISSIONS[0]), 75)
        html = self.page.role(self.page.get("Guest"), *self.page.permissions_parts())
        self.assertEqual(re.findall(r"name=target_give value='([^']*)'", html), ["-"])

    def test_above_the_row_of_the_admins_only_the_website_gives(self):
        self.save("Admin", target_give="s4 s5 s6")
        self.assertEqual(self.give("Admin"), {"Member", "DJ", "Clan"})
        self.assertEqual(self.page.bot.s["security"]["only_website"], ["2", "3"])
        self.assertEqual(permission_value(self.page.get("Moderator"), "i_group_needed_modify_power"), 100)
        self.assertEqual(permission_value(self.page.get("Admin"), ASSIGN_POWER[0]), 75)
        self.assertEqual(self.form("Admin")["target_give"], ["s4 s5 s6"])
        self.save("Admin", target_give="s2 s3 s4 s5 s6")
        self.assertEqual(self.give("Admin"), {"Admin", "Moderator", "Member", "DJ", "Clan"})
        self.assertEqual(self.page.bot.s["security"]["only_website"], [])
        self.assertEqual(permission_value(self.page.get("Moderator"), "i_group_needed_modify_power"), 75)

    def test_admins_always_give_what_others_give(self):
        self.save("Moderator", target_give="s4 s5 s6")
        before = copy.deepcopy(self.page.groups)
        self.assertIn("“Moderator” may give “Member”", self.save("Admin", target_give="s5 s6"))
        self.assertEqual(self.page.groups, before)

    def test_protected_group_stays_protected_until_its_row_is_picked(self):
        for name in ("Operator", "Room owner"):   # like on a real server: everything needs 75
            for perm in ASSIGN_PERMISSIONS:
                self.page.get(name)["permissions"][perm] = {"permsid": perm, "permvalue": "75"}
        self.protect("Admin", "Member", "DJ", "Clan")
        html = self.page.role(self.page.get("Admin"), *self.page.permissions_parts())
        self.assertNotIn("class=fix", html)   # on purpose, nothing is wrong with it
        self.assertIn(" web'", html)
        self.save("Moderator", target_give="s5 s6")
        self.assertEqual(self.give("Moderator"), {"DJ", "Clan"})
        self.assertEqual(self.give("Admin"), {"Moderator", "DJ", "Clan"})
        self.assertEqual(permission_value(self.page.get("DJ"), "i_group_needed_modify_power"), 75)
        self.assertEqual(permission_value(self.page.get("Member"), "i_group_needed_modify_power"), 100)
        self.assertEqual(permission_value(self.page.get("Admin"), ASSIGN_POWER[0]), 75)

    def test_trap_keeps_its_power_and_opens_no_group(self):
        self.page.bot.bait_sgid.return_value = "99"
        self.protect("DJ")   # the page still has the numbers from before the trap
        self.page.get("Operator")["permissions"].pop(ASSIGN_PERMISSIONS[0], None)
        for chosen in ("s5 s6", "s4 s5 s6", "-", "s3 s4 s5 s6"):
            self.save("Moderator", target_give=chosen)
            for name in ("Moderator", "Member", "DJ"):
                self.assertGreaterEqual(permission_value(self.page.get(name), ASSIGN_PERMISSIONS[0]), 2, (chosen, name))
            self.assertEqual(self.give("Guest"), set())
        self.assertNotIn((ASSIGN_POWER[0], None), [(perm, value) for _, perm, value in self.page.sent])

    def test_admins_with_100_do_not_lower_the_protection_of_new_groups(self):
        for perm in ASSIGN_POWER:
            self.page.get("Admin")["permissions"][perm]["permvalue"] = "100"
            for g in self.page.groups:
                if g["kind"] == "Server" and g["name"] != "Admin":
                    g["permissions"][perm] = {"permsid": perm, "permvalue": "1"}   # the trap
        self.assertEqual(self.page.permissions_parts()[3], 75)

    def test_groups_above_are_named(self):
        for perm in ASSIGN_POWER:
            self.page.get("Clan")["permissions"][perm] = {"permsid": perm, "permvalue": "74"}
        for perm in ASSIGN_PERMISSIONS:
            self.page.get("Member")["permissions"][perm] = {"permsid": perm, "permvalue": "50"}
        self.assertEqual(self.give("Clan"), {"Member"})
        html = self.page.role(self.page.get("Clan"), *self.page.permissions_parts())
        self.assertIn("Member ranks higher, but needs only 50.", html)
        self.save("Clan", target_give="-")
        self.assertEqual(self.give("Clan"), set())


class GiveNeverReachesAdmins(Give):
    """Found in the release check of 1.3.1: side effects of the column give must never reach groups for admins."""

    def put(self, name, **perms):
        for perm, value in perms.items():
            self.page.get(name)["permissions"][perm] = {"permsid": perm, "permvalue": str(value)}

    def takers(self, name):
        return {g["name"] for g in self.page.groups if g["kind"] == "Server"
                and 0 < permission_value(g, ASSIGN_POWER[1]) >= permission_value(self.page.get(name), ASSIGN_PERMISSIONS[1])}

    def test_a_group_that_can_change_the_server_stays_out_of_reach(self):
        self.put("Member", b_virtualserver_modify_name=1)   # Member can change the server now
        self.assertNotIn("Not saved", self.save("Moderator", target_give="s3 s5 s6"))
        self.save("Member", target_give="s4 s5 s6")
        self.assertNotIn("Moderator", self.page.givers("Member"))
        self.assertNotIn("Moderator", self.takers("Member"))

    def test_taking_away_follows_giving(self):
        self.put("Admin", i_group_needed_member_remove_power=0)
        self.save("Moderator", target_give="s5 s6")
        self.assertEqual(self.takers("Admin") & {"Moderator", "Member", "DJ", "Clan"}, set())
        self.assertEqual(self.takers("DJ"), self.page.givers("DJ"))

    def test_guest_can_be_set_to_give_nobody(self):
        self.put("Guest", i_group_member_add_power=50, i_group_member_remove_power=50)
        self.put("DJ", i_group_needed_member_add_power=10)
        self.assertIn("Guest", self.page.givers("DJ"))
        self.assertNotIn("Nothing changed", self.save("Guest", target_give="-"))
        self.assertNotIn("Guest", self.page.givers("DJ"))

    def test_music_group_is_never_an_admin_group(self):
        self.page.bot.s["music_bot"]["group"] = "2"   # e.g. an ID from another server
        self.assertIsNone(self.page.music_group())
        self.save("Moderator", limit_i_ft_max_file_size_mb="5")
        self.assertGreater(permission_value(self.page.get("Admin"), "i_client_needed_move_power"), 1)

    def test_set_numbers_says_when_giving_stays(self):
        self.put("Member", b_virtualserver_modify_name=1, i_group_needed_member_add_power=20, i_group_needed_member_remove_power=20)
        self.put("Moderator", i_group_member_add_power=20, i_group_member_remove_power=20,
                 i_client_needed_move_power=5)   # Moderator gives Member, which can change the server
        changes = self.page.hierarchy_changes()
        self.assertIn(("give", [], ["Member"]), dict((g["name"], p) for g, p in self.page.hierarchy_rows(changes))["Moderator"])
        self.assertIn("All groups follow", self.page.set_numbers(self.page.changes_mark(changes)))
        self.assertNotIn("Moderator", self.page.givers("Member"))
        self.put("DJ", i_client_needed_move_power=25)
        with mock.patch.object(self.page, "plan_assign", side_effect=ValueError("TeamSpeak can't do that")):
            changes = self.page.hierarchy_changes()
            self.assertIn("Who may give which group stays as it is", self.page.hierarchy_dialog(self.page.get("DJ")))
            text = self.page.set_numbers(self.page.changes_mark(changes))
        self.assertNotIn("All groups follow", text)
        self.assertIn("Who may give which group stays as it is: TeamSpeak can't do that", text)


class ChannelGroupGivers(Base):
    """Channel groups keep their card: who may give the group to people."""

    def setUp(self):
        super().setUp()
        for perm in ASSIGN_PERMISSIONS:
            self.page.get("Operator")["permissions"][perm] = {"permsid": perm, "permvalue": "75"}

    def test_stronger_groups_come_along(self):
        self.assertEqual(self.page.givers("Operator"), {"Admin"})
        self.save("Operator", givers="s2 s3 s4")
        self.assertEqual(self.page.givers("Operator"), {"Admin", "Moderator", "Member"})
        self.assertEqual(self.page.givers("DJ"), {"Admin"})
        self.save("Operator", givers="-")
        self.assertEqual(self.page.givers("Operator"), set())

    def test_server_groups_below_do_not_stand_in_the_way(self):
        """Moderator gives the channel group, Member gives DJ: TeamSpeak then lets Moderator give DJ too."""
        self.save("Operator", givers="s2 s3")
        text = self.save("Member", target_give="s5 s6")
        self.assertIn("Moderator", text)
        self.assertEqual(self.page.givers("DJ"), {"Admin", "Moderator", "Member"})
        self.assertEqual(self.page.givers("Operator"), {"Admin", "Moderator"})

    def test_server_group_form_no_longer_takes_givers(self):
        self.save("DJ", givers="s2 s3")
        self.assertEqual(self.page.sent, [])


class MusicBot(Base):
    """The music bot's group needs power 1 to be moved, everyone else at least 2: some may move only the music bot."""

    def pick(self, sgid="6"):
        group = next((g for g in self.page.groups if g["id"] == sgid and g["kind"] == "Server"), None)
        self.page.queue(self.page.music_plan(group), "")
        self.page.bot.s["music_bot"]["group"] = sgid if group else ""
        self.page.sent.clear()

    def state(self):
        return {g["name"]: self.page.who(g["name"]) for g in self.page.groups if g["kind"] == "Server" and not g["protected"]}

    def needed(self, name):
        return permission_value(self.page.get(name), "i_client_needed_move_power")

    def test_picking_the_group_keeps_who_moves_whom(self):
        before = self.state()
        self.pick()
        self.assertEqual((self.needed("Clan"), self.needed("Guest"), self.needed("Newcomer")), (1, 2, 2))
        self.assertEqual(self.state(), before)

    def test_switch_moves_only_the_music_bot(self):
        self.pick()
        self.assertNotIn("move_music", self.form("DJ"))
        self.save("DJ", move_music="1")
        self.assertEqual(self.page.who("DJ"), {"Clan"})
        self.assertEqual(self.page.who("Member"), set())
        self.assertEqual(self.form("DJ")["move_music"], ["1"])
        raw = self.form("DJ")
        del raw["move_music"]
        self.page.change_groups(raw)
        self.assertEqual(self.page.who("DJ"), set())

    def test_group_that_moves_guests_still_moves_only_what_it_should(self):
        self.pick()
        self.save("Member", target_move="s8")
        self.assertEqual(self.page.who("Member"), {"Clan", "Guest"})
        self.save("DJ", move_music="1")
        self.assertEqual((self.page.who("DJ"), self.page.who("Member")), ({"Clan"}, {"Clan", "Guest"}))
        self.save("Member", target_move="-")
        self.assertEqual(self.page.who("Member"), set())

    def test_saving_other_things_keeps_the_switch(self):
        self.pick()
        self.save("DJ", move_music="1")
        self.page.sent.clear()
        for name in ("DJ", "Member", "Moderator", "Admin", "Guest", "Clan", "Operator"):
            self.assertIn("Nothing changed", self.save(name), name)
        self.save("Moderator", target_move="s8")
        self.save("DJ", target_kick_channel="s8")
        self.assertEqual(self.page.who("DJ"), {"Clan"})

    def test_page_shows_no_switch_without_a_group_and_none_at_the_group_itself(self):
        def html(name):
            return self.page.role(self.page.get(name), *self.page.permissions_parts())
        self.assertNotIn("move_music", html("DJ"))
        self.pick()
        self.assertIn("move_music", html("DJ"))
        self.assertNotIn("move_music", html("Clan"))
        self.assertNotIn("move_music", html("Operator"))
        self.assertIn(" disabled", re.search(r"<input[^>]*name=move_music[^>]*>", html("Moderator")).group(0))

    def test_own_level_of_the_music_bot_can_not_be_picked_for_moving(self):
        self.page.get("DJ")["permissions"]["i_channel_join_power"]["permvalue"] = "11"
        self.pick()
        html = self.page.role(self.page.get("Moderator"), *self.page.permissions_parts())
        self.assertNotIn("class=fix", html)
        self.assertEqual(re.findall(r"name=target_move value='([^']*)'", html), ["s3 s4 s5 s8", "s4 s5 s8", "s5 s8", "s8", "-"])
        self.assertIn("class=dash", html)

    def test_hierarchy_keeps_the_switch(self):
        self.pick()
        self.save("DJ", move_music="1")
        before = self.state()
        order = [["s3"], ["s4"], ["s6"], ["s5"], ["s8"]]
        text, _ = self.page.change_groups({"op": ["ranking"], "levels": [json.dumps(order)]})
        self.assertIn("Hierarchy saved", text)
        self.assertEqual(self.page.who("DJ"), {"Clan"})
        self.assertEqual(self.page.who("Moderator"), before["Moderator"])
        self.assertEqual((self.needed("Clan"), self.needed("Guest")), (1, 2))
        self.assertIn("Nothing changed", self.page.change_groups({"op": ["ranking"], "levels": [json.dumps(order)]})[0])

    def test_new_group_next_to_it_is_not_as_easy_to_move(self):
        self.pick()
        self.save("DJ", move_music="1")
        for spot in ("with:s6", "above:s6", "above:s8"):
            page_before = copy.deepcopy(self.page.groups)
            self.page.change_groups({"op": ["new_group"], "name": ["VIP"], "source": ["s8"], "spot": [spot]})
            self.assertGreater(self.needed("VIP"), 1, spot)
            self.assertEqual(self.page.who("DJ"), {"Clan"}, spot)
            self.page.groups[:] = page_before

    def test_new_group_changes_only_its_own_numbers(self):
        self.page.change_groups({"op": ["ranking"], "levels": [json.dumps([["s3"], ["s4"], ["s5", "s6"], ["s8"]])]})
        self.pick()
        self.page.change_groups({"op": ["new_group"], "name": ["VIP"], "source": ["s8"], "spot": ["above:s5"]})
        self.assertEqual({name for name, perm, _ in self.page.sent if "move" in perm}, {"VIP"})

    def test_copy_is_not_as_easy_to_move(self):
        self.pick()
        self.page.change_groups({"op": ["copy"], "source": ["s6"], "g": ["s6"], "name": ["Clan 2"]})
        self.assertGreater(self.needed("Clan 2"), 1)

    def test_deleted_group_is_no_longer_the_music_bots(self):
        self.pick()
        self.page.change_groups({"op": ["delete"], "g": ["s6"]})
        self.assertEqual(self.page.bot.s["music_bot"]["group"], "")

    def test_other_group_and_none(self):
        before = self.state()
        self.pick()
        self.save("DJ", move_music="1")
        self.pick("4")
        self.assertEqual((self.needed("Member"), self.page.who("DJ")), (1, {"Member"}))
        self.assertEqual(self.page.who("Moderator"), before["Moderator"])
        self.pick("")
        self.assertEqual(self.state(), before)

    def test_admin_groups_and_guest_can_not_be_picked(self):
        self.assertEqual({g["name"] for g in self.page.music_choices()}, {"Moderator", "Member", "DJ", "Clan"})


class SetNumbers(Base):
    """“Set numbers by hierarchy”: all numbers for moving, kicking, banning and giving at once."""

    def tangle(self):
        def put(name, perm, value):
            self.page.get(name)["permissions"][perm] = {"permsid": perm, "permvalue": str(value)}
        put("Guest", "i_client_needed_move_power", 50)
        put("Newcomer", "i_client_needed_move_power", 50)
        put("Member", "i_client_move_power", 30)      # moves Moderator too, but not Guest
        put("Moderator", "i_client_move_power", 60)
        put("DJ", "i_client_needed_kick_from_channel_power", 70)

    def press(self, name="Moderator"):
        html = self.page.role(self.page.get(name), *self.page.permissions_parts())
        mark = re.search(r"name=op value='set_numbers'>.*?name=mark value='(\w+)'", html).group(1)
        return self.page.change_groups({"op": ["set_numbers"], "g": ["s3"], "mark": [mark]})

    def test_afterwards_everything_follows_the_hierarchy(self):
        self.tangle()
        join = {c["name"]: self.page.may_join(c["name"]) for c in self.page.channels}
        text, back = self.press()
        self.assertIn("Numbers set", text)
        self.assertEqual(back, "/groups?view=permissions&g=s3")
        for g in [g for g in self.page.groups if not g["protected"]]:
            self.assertNotIn("class=fix", self.page.role(g, *self.page.permissions_parts()), g["name"])
        self.assertEqual(self.page.who("Member"), {"DJ", "Clan", "Guest"})
        self.assertEqual(self.page.who("Moderator"), {"Moderator", "Member", "DJ", "Clan", "Guest"})   # it could before
        self.assertEqual({c["name"]: self.page.may_join(c["name"]) for c in self.page.channels}, join)
        self.assertEqual(permission_value(self.page.get("Newcomer"), "i_client_needed_move_power"),
                         permission_value(self.page.get("Guest"), "i_client_needed_move_power"))

    def test_works_without_the_channel_permissions(self):
        self.tangle()
        self.page.bot.channel_permissions = None
        self.assertIn("Numbers set", self.press()[0])

    def test_sets_only_what_was_shown(self):
        self.tangle()
        before = copy.deepcopy(self.page.groups)
        text, _ = self.page.change_groups({"op": ["set_numbers"], "g": ["s3"], "mark": ["0123456789abcdef"]})
        self.assertIn("Not saved", text)
        self.assertEqual(self.page.groups, before)

    def test_keeps_the_music_bot_and_the_website_protection(self):
        self.page.queue(self.page.music_plan(self.page.get("Clan")), "")
        self.page.bot.s["music_bot"]["group"] = "6"
        self.save("DJ", move_music="1")
        for perm in (*ASSIGN_PERMISSIONS, "i_group_needed_modify_power"):
            self.page.get("Member")["permissions"][perm] = {"permsid": perm, "permvalue": "100"}
        self.tangle()
        self.press()
        self.assertEqual(self.page.who("DJ"), {"Clan"})
        self.assertEqual(self.page.givers("Member"), set())

    def test_error_leads_to_the_group_in_the_way(self):
        self.tangle()
        notice = self.save("DJ", target_move="s5 s6 s8")
        self.assertEqual((notice.kind, notice.title), ("bad", "Not saved"))
        self.assertIn("Member", notice.text)
        self.assertEqual(notice.link, ("Show Member", "/groups?view=permissions&g=s4#show-move"))


class NewGroup(Base):
    def state(self):
        names = [g["name"] for g in self.page.groups if g["kind"] == "Server" and not g["protected"]]
        return ({n: self.page.who(n) for n in names}, {c["name"]: self.page.may_join(c["name"]) for c in self.page.channels})

    def create(self, **raw):
        raw = dict({"op": "new_group", "name": "VIP", "source": "s8", "spot": "above:s5"}, **raw)
        return self.page.change_groups({k: [v] for k, v in raw.items()})

    def test_own_level_keeps_the_rights_of_all_others(self):
        hits, join = self.state()
        text, back = self.create()
        self.assertIn("VIP", text)
        self.assertEqual(back, "/groups?view=permissions&g=s50")
        new_hits, new_join = self.state()
        for name, before in hits.items():
            self.assertEqual(new_hits[name] - {"VIP"}, before, name)
        for name, before in join.items():
            self.assertEqual(new_join[name] - {"VIP"}, before, name)
        self.assertIn("VIP", new_hits["Moderator"])       # whoever hits a group below and is above it hits the new one too
        self.assertNotIn("VIP", new_hits["Member"])
        self.assertNotIn("VIP", new_join["Members"])
        self.assertIn("50", self.page.bot.s["known_groups"])
        # only the new group gets numbers, and whoever kicks DJ out of a channel kicks the group above it too
        self.assertEqual({name for name, _, _ in self.page.sent}, {"VIP", "Operator"})

    def test_copy_of_a_strong_group_placed_low_opens_nothing(self):
        hits, join = self.state()
        self.create(source="s3", spot="with:s5")
        new_hits, new_join = self.state()
        self.assertEqual(new_hits["VIP"], {"Guest"})
        for name, before in join.items():
            self.assertEqual(new_join[name] - {"VIP"}, before, name)
            self.assertEqual("VIP" in new_join[name], "DJ" in before, name)
        for name, before in hits.items():
            self.assertEqual(new_hits[name] - {"VIP"}, before, name)

    def test_no_free_number_recalculates_all_and_keeps_the_rights(self):
        for i, g in enumerate(("Guest", "DJ", "Member", "Moderator")):
            for perm in list(self.page.get(g)["permissions"]):
                if perm.startswith(("i_channel_join", "i_ft_file", "i_client_needed")):
                    self.page.get(g)["permissions"][perm]["permvalue"] = str(i)
        for perm in [p for p in self.page.get("Clan")["permissions"] if p.startswith(("i_channel_join", "i_ft_file", "i_client_needed"))]:
            self.page.get("Clan")["permissions"][perm]["permvalue"] = "1"
        self.page.channels[1]["permissions"]["i_channel_needed_join_power"]["permvalue"] = "2"
        self.page.channels[2]["permissions"]["i_channel_needed_join_power"]["permvalue"] = "3"
        hits, join = self.state()
        self.create()
        new_hits, new_join = self.state()
        for name, before in join.items():
            self.assertEqual(new_join[name] - {"VIP"}, before, name)
        self.assertEqual(new_hits["Moderator"] - {"VIP"}, hits["Moderator"])

    def test_dialog_says_when_other_groups_change_too(self):
        self.assertNotIn("data-others", self.page.place_dialog("new-group"))
        perm = "i_client_needed_ban_power"   # Clan can't be banned, set by hand in TeamSpeak
        self.page.get("Clan")["permissions"][perm] = {"permsid": perm, "permvalue": "60"}
        self.page.get("Moderator")["permissions"]["i_client_ban_power"]["permvalue"] = "30"
        before = self.state()
        said = re.search(r"data-others='([^']*)'", self.page.place_dialog("new-group"))
        self.create()
        hits, join = self.state()
        ban = ("i_client_ban_power", perm)
        self.assertIn("Clan", self.page.who("Moderator", *ban))
        self.assertIsNotNone(said)
        self.assertIn("Moderator", said.group(1))
        self.assertEqual(join["Staff"] - {"VIP"}, before[1]["Staff"])

    def test_copy_of_a_protected_group_is_protected_too(self):
        for perm in ASSIGN_PERMISSIONS:
            self.page.get("Member")["permissions"][perm] = {"permsid": perm, "permvalue": "100"}
        self.page.bot.s["security"]["only_website"] = ["4"]
        self.create(source="s4", spot="with:s4")
        self.assertEqual(sorted(self.page.bot.s["security"]["only_website"]), ["4", "50"])
        self.page.bot.q.cmd.side_effect = lambda command, *_: [{"sgid": "51"}]
        self.page.change_groups({"op": ["copy"], "source": ["s4"], "name": ["Copy"]})
        self.assertEqual(sorted(self.page.bot.s["security"]["only_website"]), ["4", "50", "51"])

    def test_only_what_worked_is_under_activity(self):
        self.create(name="")
        self.create(spot="with:s8")
        groups_module.event.assert_not_called()
        self.create()
        groups_module.event.assert_called_once()

    def test_bad_input_creates_nothing(self):
        for raw in ({"name": ""}, {"name": "member"}, {"source": "s2"}, {"source": "s20"}, {"source": "x"}, {"spot": "with:s8"},
                    {"spot": "above:s2"}, {"spot": "with:s2"}, {"spot": "below:s5"}, {"spot": ""}, {"spot": "above:s999"}):
            self.create(**raw)
        self.assertEqual(self.page.bot.q.cmd.call_args_list, [])
        self.assertEqual(self.page.sent, [])

    def test_hint_for_a_group_from_the_teamspeak_program(self):
        self.page.groups.append(group("30", "Streamer", 0, perms={p: 0 for p in ASSIGN_PERMISSIONS}))
        self.assertIn("Streamer is new", self.page.permissions_page())
        hits, join = self.state()
        self.page.change_groups({"op": ["place_group"], "g": ["s30"], "spot": ["above:s4"]})
        self.assertNotIn("is new", self.page.permissions_page())
        new_hits, new_join = self.state()
        self.assertIn("Streamer", new_join["Members"])
        self.assertNotIn("Streamer", new_join["Staff"])
        self.assertEqual(self.page.givers("Streamer"), {"Admin"})
        for name, before in join.items():
            self.assertEqual(new_join[name] - {"Streamer"}, before - {"Streamer"}, name)

    def test_hint_can_be_turned_down(self):
        self.page.groups.append(group("30", "Streamer", 0))
        self.page.change_groups({"op": ["keep_place"], "g": ["s30"]})
        self.assertNotIn("is new", self.page.permissions_page())
        self.assertEqual(self.page.sent, [])

    def test_known_groups_unknown_after_an_update_ask_nothing(self):
        self.page.bot.s["known_groups"] = None
        self.assertNotIn("is new", self.page.permissions_page())


class FreshServer(Base):
    """A TS server nobody changed yet: Guest and Normal as TeamSpeak delivers them (read from 6.0.0-beta14 and beta15)."""

    GUEST = ("b_virtualserver_token_use", "b_channel_create_temporary", "b_client_info_view")
    NORMAL = GUEST + ("b_virtualserver_servergroup_list", "b_virtualserver_servergroup_client_list",
                      "b_virtualserver_channelgroup_list", "b_virtualserver_channelgroup_client_list")

    def setUp(self):
        super().setUp()
        needed = {needed: 25 for _, _, _, _, needed, _ in TARGET_PERMISSIONS}
        self.page.groups[:] = [g for g in self.page.groups if g["name"] in ("Admin", "Guest", "Operator")]
        self.page.get("Guest")["permissions"] = {p: {"permsid": p, "permvalue": str(v)} for p, v in
                                                 dict(needed, **dict.fromkeys(self.GUEST, 1)).items()}
        self.page.groups.append(group("7", "Normal", 50, perms=dict.fromkeys(self.NORMAL, 1)))

    def test_reading_and_redeeming_a_key_is_no_admin_right(self):
        def rights(*names):
            return {n: {"permsid": n, "permvalue": "1"} for n in names}
        self.assertFalse(grants_admin(rights(*self.GUEST)))
        self.assertFalse(grants_admin(rights(*self.NORMAL)))
        for name in ("b_virtualserver_token_list", "b_virtualserver_token_add", "b_virtualserver_servergroup_create",
                     "b_virtualserver_servergroup_delete", "b_virtualserver_channelgroup_create",
                     "b_virtualserver_modify_name", "b_virtualserver_stop"):
            self.assertTrue(grants_admin(rights(name, *self.GUEST)), name)

    def test_rights_that_lead_to_the_whole_server_are_admin_rights(self):
        """From the manual of the TS server (6.0.0-beta15): keys and logins of others, the server as a file."""
        for name in ("b_virtualserver_apikey_manage", "b_virtualserver_snapshot_create", "b_virtualserver_snapshot_deploy",
                     "b_serverquery_login_create", "b_serverquery_login_delete", "b_serverquery_login_list",
                     "b_permission_modify_power_ignore", "b_virtualserver_create", "b_virtualserver_start",
                     "b_virtualserver_change_template", "b_virtualserver_change_machine_id"):
            self.assertTrue(grants_admin({name: {"permsid": name, "permvalue": "1"}}), name)
        for name in ("b_serverquery_login", "b_virtualserver_apikey_add", "b_client_create_modify_serverquery_login",
                     "b_virtualserver_short_urls_create"):   # only for the own account, Normal has some of them
            self.assertFalse(grants_admin({name: {"permsid": name, "permvalue": "1"}}), name)

    def test_new_group_works(self):
        self.assertEqual([g["name"] for g in self.page.sources()], ["Guest", "Normal"])
        text, _ = self.page.change_groups({"op": ["new_group"], "name": ["Member"], "source": ["s8"], "spot": ["above:s8"]})
        self.assertIn("created", text)
        self.assertEqual(self.page.who("Member"), set())
        self.assertIn("Member", self.page.who("Admin"))


class Ranking(Base):
    def test_own_level_stays_when_the_hierarchy_is_saved(self):
        self.save("Moderator", target_move="s3 s4 s5 s6 s8")
        self.assertIn("Moderator", self.page.who("Moderator"))
        self.page.save_ranking({"levels": ['[["s3"],["s4"],["s5"],["s6"],["s8"]]']})
        self.assertEqual(self.page.who("Moderator"), {"Moderator", "Member", "DJ", "Clan", "Guest"})

    def test_room_owner_only_gets_kick_power_if_allowed(self):
        owner = self.page.get("Room owner")
        owner["permissions"] = {}
        levels = {"levels": ['[["s3"],["s4"],["s5"],["s6"],["s8"]]']}
        self.page.save_ranking(levels)
        self.assertEqual(owner["permissions"], {})
        self.page.bot.s["rooms"]["owner_may"] = ["kick"]
        self.page.save_ranking(levels)
        power = permission_value(owner, "i_client_kick_from_channel_power")
        self.assertGreater(power, 0)
        self.assertEqual(self.page.bot.s["rooms"]["kick_power"], power)

    DOWN = {"levels": ['[["s4"],["s5"],["s6"],["s3"],["s8"]]']}   # Moderator from the top to right above Guest

    def test_channels_that_open_are_shown_before_saving(self):
        answer = self.page.ranking_check(self.DOWN)
        self.assertEqual(answer["rows"], [{"channel": "Members", "join": ["DJ", "Clan"], "upload": []},
                                          {"channel": "Staff", "join": ["Member", "DJ", "Clan"], "upload": []}])
        self.assertEqual(self.page.sent, [])   # only a question, nothing is changed

    def test_opening_channels_needs_the_mark_of_the_question(self):
        self.assertIn("Not saved", self.page.save_ranking(self.DOWN))
        self.assertIn("Not saved", self.page.save_ranking(dict(self.DOWN, opens=["something else"])))
        self.assertEqual(self.page.sent, [])
        mark = self.page.ranking_check(self.DOWN)["mark"]
        self.assertIn("Hierarchy saved", self.page.save_ranking(dict(self.DOWN, opens=[mark])))
        self.assertEqual(self.page.may_join("Staff"), {"Admin", "Moderator", "Member", "DJ", "Clan"})

    def test_question_says_what_saving_really_does(self):
        names = [c["name"] for c in self.page.channels]
        before = {n: self.page.may_join(n) for n in names}
        answer = self.page.ranking_check(self.DOWN)
        self.page.save_ranking(dict(self.DOWN, opens=[answer["mark"]]))
        opened = {n: self.page.may_join(n) - before[n] for n in names if self.page.may_join(n) - before[n]}
        self.assertEqual({r["channel"]: set(r["join"]) for r in answer["rows"]}, opened)

    def test_moving_back_does_not_close_again(self):
        """What the question says: the channel stays with the lowest group that may enter by now."""
        self.page.save_ranking(dict(self.DOWN, opens=[self.page.ranking_check(self.DOWN)["mark"]]))
        back = {"levels": ['[["s3"],["s4"],["s5"],["s6"],["s8"]]']}
        self.page.save_ranking(dict(back, opens=[self.page.ranking_check(back)["mark"]]))
        self.assertIn("Clan", self.page.may_join("Staff"))

    def test_uploading_only_counts_for_who_gets_in(self):
        staff = next(c for c in self.page.channels if c["name"] == "Staff")
        staff["permissions"]["i_ft_needed_file_upload_power"]["permvalue"] = "30"
        lobby = next(c for c in self.page.channels if c["name"] == "Lobby")
        lobby["permissions"]["i_ft_needed_file_upload_power"] = {"permsid": "i_ft_needed_file_upload_power", "permvalue": "30"}
        rows = {r["channel"]: r for r in self.page.ranking_check(self.DOWN)["rows"]}
        self.assertEqual(rows["Staff"]["upload"], ["Member", "DJ", "Clan"])
        self.assertEqual(rows["Lobby"], {"channel": "Lobby", "join": [], "upload": ["Member", "DJ", "Clan"]})

    def test_no_question_when_nothing_opens(self):
        same = {"levels": ['[["s3"],["s4"],["s5","s6"],["s8"]]']}
        self.assertEqual(self.page.ranking_check(same), {"ok": True, "rows": [], "mark": ""})
        self.assertNotIn("Not saved", self.page.save_ranking(same))

    def test_check_with_a_broken_order_stays_calm(self):
        for levels in ("", "{", '[["s3"]]', '[["s8"],["s3"],["s4"],["s5"],["s6"]]'):
            self.assertEqual(self.page.ranking_check({"levels": [levels]})["rows"], [])

    def test_insert_level(self):
        levels = [["a"], ["b", "c"], ["g"]]
        self.assertEqual(insert_level(levels, "n", "above:a")[0], [["n"], ["a"], ["b", "c"], ["g"]])
        self.assertEqual(insert_level(levels, "n", "with:c")[0], [["a"], ["b", "c", "n"], ["g"]])
        self.assertEqual(insert_level(levels, "a", "above:g")[0], [["b", "c"], ["a"], ["g"]])
        self.assertIsNone(insert_level(levels, "n", "with:g"))
        self.assertIsNone(insert_level(levels, "a", "with:a"))

    def test_keep_values_only_with_room_in_between(self):
        groups = {g["key"]: g for g in self.page.groups}
        groups["n"] = group("50", "New", 0)
        self.assertEqual(keep_values([["s3"], ["s4"], ["n"], ["s5", "s6"], ["s8"]], groups, "n"), [30, 20, 15, 10, 0])
        self.assertEqual(keep_values([["n"], ["s3"], ["s4"], ["s5", "s6"], ["s8"]], groups, "n"), [40, 30, 20, 10, 0])
        groups["s4"] = group("4", "Member", 11)
        self.assertIsNone(keep_values([["s3"], ["s4"], ["n"], ["s5", "s6"], ["s8"]], groups, "n"))
        self.assertTrue(compute_ranking([["s3"], ["s8"]], groups, [], ["s2"]))


class Channels(Base):
    def form(self, name):
        target = next(c for c in self.page.channels if c["name"] == name)
        server = self.page.permissions_parts()[1]
        return target, fields(self.page.channel_form(target, server, self.page.channels))

    def plan(self, name, **changes):
        target, raw = self.form(name)
        raw.update({k: [v] for k, v in changes.items()})
        self.page.queue(self.page.channel_plan(target, raw), name)

    def test_unchanged_form_changes_nothing(self):
        for c in self.page.channels:
            self.plan(c["name"])
        self.assertEqual(self.page.sent, [])

    def test_groups_to_tick(self):
        _, raw = self.form("Members")
        self.assertEqual(raw["join"], ["s2 s3 s4"])
        self.plan("Members", join="s2 s3 s4 s5 s6")
        self.assertEqual(self.page.may_join("Members"), {"Admin", "Moderator", "Member", "DJ", "Clan"})
        self.assertEqual(self.page.may_join("Staff"), {"Admin", "Moderator"})

    def test_older_tab_does_not_open_talking_again(self):
        target, old = self.form("Members")
        self.assertEqual(old["talk_previous"], ["1"])
        new = {k: v for k, v in old.items() if k != "talk"}
        self.page.queue(self.page.channel_plan(target, new), "Members")
        self.assertEqual(permission_value(target, "i_client_needed_talk_power"), 100)
        self.page.queue(self.page.channel_plan(target, dict(old, places=["5"])), "Members")
        self.assertEqual(permission_value(target, "i_client_needed_talk_power"), 100)
        _, raw = self.form("Members")
        self.page.queue(self.page.channel_plan(target, dict(raw, talk=["1"])), "Members")
        self.assertEqual(permission_value(target, "i_client_needed_talk_power"), 0)

    def test_odd_digit_in_max_people_is_no_error(self):
        self.plan("Members", places="²")
        self.assertEqual(self.page.sent, [])

    def test_default_channel_stays_open(self):
        target = self.page.channels[0]
        html = self.page.channel_form(target, self.page.permissions_parts()[1], self.page.channels)
        self.assertIn(" disabled", re.search(r"<select[^>]*name=join[^>]*>", html).group(0))
        self.plan("Lobby", join="s2")
        self.assertIn("Guest", self.page.may_join("Lobby"))


if __name__ == "__main__":
    unittest.main()
