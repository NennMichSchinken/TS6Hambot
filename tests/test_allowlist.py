"""
The allowlist of the TS server: own step in the setup (can be skipped), the bot writes the file itself with
docker-compose.bot.yml, switch under Admin → Connection. Standard library only:

    python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

# The data folder has to be set before hambot is imported: tests never touch a real manage.json.
os.environ.setdefault("HAMBOT_DATA", tempfile.mkdtemp(prefix="hambot-test-"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hambot import query, startup  # noqa: E402
from hambot.web import admin as admin_page, settings as settings_page, setup as setup_page  # noqa: E402

LOCAL = "127.0.0.1\n::1\n"


class Page(setup_page.SetupPages):
    """Enough of the website for the setup pages."""
    def __init__(self, place, setup="connect", own_ip="172.18.0.2"):
        self.bot = mock.Mock()
        self.bot.s = {"setup": setup, "setup_place": place, "api_key": "KEY", "ts_address": "ts6",
                      "webquery_port": 10443, "allowlist_self": None}
        self.bot.own_ip = own_ip
        self.bot.behind_router = False
        self.bot.connection = {"connected": True, "address": "ts6:10443", "since": 0, "reason": ""}
        self.account = {"name": "admin"}

    def color(self):
        return "mint"

    def theme(self):
        return "dark"

    def post(self, **form):
        with mock.patch.object(setup_page, "save_settings"), mock.patch.object(setup_page, "event"):
            return self.change_setup(form, {}, {})


class InBotCompose(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="hambot-cert-")
        self.file = os.path.join(self.folder, "query_ip_allowlist.txt")
        env = {"HAMBOT_COMPOSE": "bot", "HAMBOT_TS_CERT": os.path.join(self.folder, "query.pem"),
               "HAMBOT_TS_ADDRESS": "", "HAMBOT_TS_PORT": ""}
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)

    def content(self):
        with open(self.file, encoding="utf-8") as f:
            return f.read()


class WriteTheFile(InBotCompose):
    def setUp(self):
        super().setUp()
        self.s = {"allowlist_self": True, "allowlist_ip": ""}
        with open(self.file, "w", encoding="utf-8", newline="\n") as f:
            f.write(LOCAL)

    def test_own_address_and_this_machine(self):
        self.assertTrue(query.update_allowlist(self.s, "172.18.0.2"))
        self.assertEqual(self.content(), LOCAL + "172.18.0.2\n")
        self.assertTrue(query.in_allowlist("172.18.0.2"))
        self.assertEqual(os.listdir(self.folder), ["query_ip_allowlist.txt"])   # no half file left behind

    def test_new_address_replaces_the_old_one(self):
        query.update_allowlist(self.s, "172.18.0.2")
        query.update_allowlist(self.s, "172.18.0.7")
        self.assertEqual(self.content(), LOCAL + "172.18.0.7\n")

    def test_lines_of_other_people_stay(self):
        with open(self.file, "ab") as f:
            f.write("10.0.0.5\n# Büro\n".encode("latin-1"))   # not UTF-8, that stopped the bot
        query.update_allowlist(self.s, "172.18.0.2")
        self.s["allowlist_self"] = False
        query.update_allowlist(self.s, "172.18.0.2")
        with open(self.file, "rb") as f:
            self.assertEqual(f.read(), LOCAL.encode() + "10.0.0.5\n# Büro\n".encode("latin-1"))

    def test_nobody_decided_yet_leaves_the_file_alone(self):
        self.s["allowlist_self"] = None
        self.assertTrue(query.update_allowlist(self.s, "172.18.0.2"))
        self.assertEqual(self.content(), LOCAL)

    def test_without_connection_the_old_address_stays(self):
        query.update_allowlist(self.s, "172.18.0.2")
        self.assertTrue(query.update_allowlist(self.s, None))
        self.assertTrue(query.in_allowlist("172.18.0.2"))

    def test_a_missing_file_comes_back(self):
        os.unlink(self.file)
        query.update_allowlist(self.s, "172.18.0.2")
        self.assertEqual(self.content(), LOCAL + "172.18.0.2\n")

    def test_never_anything_but_an_address(self):
        query.update_allowlist(self.s, "0.0.0.0/0")
        self.assertEqual(self.content(), LOCAL)

    def test_folder_that_cant_be_written_is_no_crash(self):
        with mock.patch.dict(os.environ, {"HAMBOT_TS_CERT": os.path.join(self.folder, "missing", "query.pem")}), \
                mock.patch.object(query, "log"):
            self.assertFalse(query.update_allowlist(self.s, "172.18.0.2"))

    def test_nothing_outside_the_bot_only_compose(self):
        with mock.patch.dict(os.environ, {"HAMBOT_COMPOSE": ""}):
            self.assertFalse(query.update_allowlist(self.s, "172.18.0.2"))
        self.assertEqual(self.content(), LOCAL)


class BehindARouter(unittest.TestCase):
    """A TS server on the internet sees the public address, not the one the bot knows."""
    def test_internal_address_to_the_internet(self):
        self.assertTrue(query.behind_router("192.168.1.10", "8.8.8.8"))   # release-check: ok

    def test_same_network_or_public_address(self):
        self.assertFalse(query.behind_router("192.168.1.10", "192.168.1.20"))
        self.assertFalse(query.behind_router("8.8.4.4", "8.8.8.8"))   # release-check: ok
        self.assertFalse(query.behind_router(None, "8.8.8.8"))   # release-check: ok


class NamesFromDocker(unittest.TestCase):
    def test_underscore_is_fine(self):
        with mock.patch.object(settings_page.socket, "getaddrinfo", lambda *a: [(0, 0, 0, "", ("172.18.0.3", 0))]):
            self.assertEqual(settings_page.check_address("teamspeak_server_1", True), ("teamspeak_server_1", None))


class FileFromTheStart(InBotCompose):
    """A TS server whose allowlist file is missing shuts itself down: the prepare service has to create it."""
    def prepare(self):
        with mock.patch.object(startup, "console"):
            startup.ts_cert(self.folder)

    def test_prepare_creates_it(self):
        self.prepare()
        self.assertEqual(self.content(), LOCAL)

    def test_prepare_keeps_the_address_of_the_bot(self):
        self.prepare()
        query.update_allowlist({"allowlist_self": True}, "172.18.0.2")
        self.prepare()   # runs again at every update
        self.assertIn("172.18.0.2", self.content())


class SetupWithDocker(InBotCompose):
    def test_comes_after_connecting(self):
        page = Page("docker")
        page.post(op="proceed")
        self.assertEqual(page.bot.s["setup"], "allowlist")
        self.assertEqual(page.setup_step(), 4)

    def test_next_puts_the_bot_in(self):
        page = Page("docker", "allowlist")
        page.post(op="proceed")
        self.assertIs(page.bot.s["allowlist_self"], True)
        self.assertEqual(page.bot.s["setup"], "features")
        self.assertIn("172.18.0.2", self.content())

    def test_skip_leaves_the_bot_out(self):
        page = Page("docker", "allowlist")
        page.post(op="allow", allow="skip")
        self.assertEqual(page.bot.s["setup"], "allowlist")   # picking a card only picks, Next goes on
        page.post(op="proceed")
        self.assertIs(page.bot.s["allowlist_self"], False)
        self.assertEqual(page.bot.s["setup"], "features")
        self.assertEqual(self.content(), LOCAL)

    def first_sign_in(self, connected):
        """Key in .env: there was no setup at all before, so nobody was asked."""
        page = Page("docker", "")
        page.account["new_password"] = True
        page.bot.connection["connected"] = connected
        self.assertEqual(page.setup_step(), 1)
        page.change_password = lambda form, data: page.account.pop("new_password") and ""
        page.post(op="password")
        return page.bot.s["setup"]

    def test_key_from_env_goes_straight_to_the_question(self):
        self.assertEqual(self.first_sign_in(connected=True), "allowlist")

    def test_key_from_env_without_connection_shows_the_preparation(self):
        self.assertEqual(self.first_sign_in(connected=False), "start")

    def test_a_bot_in_use_stays_out_of_the_setup(self):
        page = Page("docker", "")
        self.assertIsNone(page.setup_step())
        page.bot.s["allowlist_self"] = False
        page.account["new_password"] = True
        self.assertIsNone(page.setup_step())

    def test_back_from_the_features(self):
        page = Page("docker", "features")
        page.post(op="back")
        self.assertEqual(page.bot.s["setup"], "allowlist")

    def test_page(self):
        page = Page("docker", "allowlist")
        html = page.setup_page(4, "", {})
        self.assertIn("Step 4 of 6", html)
        self.assertIn("TSSERVER_QUERY_ALLOW_LIST: /cert/query_ip_allowlist.txt", html)
        page.bot.s["allowlist_self"] = False
        self.assertNotIn("TSSERVER_QUERY_ALLOW_LIST", page.setup_page(4, "", {}))

    def test_page_after_a_lost_connection(self):
        html = Page("docker", "allowlist", own_ip=None).setup_page(4, "", {})
        self.assertIn("Step 4 of 6", html)
        self.assertIn("as soon as it is connected", html)
        self.assertNotIn("<code></code>", html)

    def test_tick_only_when_the_address_is_in_the_file(self):
        page = Page("docker", "allowlist")
        self.assertNotIn("<li class='completed'>", page.setup_page(4, "", {}))
        page.post(op="proceed")
        self.assertIn("<li class='completed'>", page.setup_page(4, "", {}))

    def test_failed_write_stays_on_the_step(self):
        page = Page("docker", "allowlist")
        with mock.patch.object(setup_page, "update_allowlist", lambda s, ip: False):
            self.assertIn("could not be written", page.post(op="proceed"))
        self.assertEqual(page.bot.s["setup"], "allowlist")
        self.assertIsNone(page.bot.s["allowlist_self"])

    def test_next_sent_twice_does_not_answer_the_question(self):
        page = Page("docker")
        page.post(op="proceed", step="3")
        page.post(op="proceed", step="3")
        self.assertEqual(page.bot.s["setup"], "allowlist")
        self.assertIsNone(page.bot.s["allowlist_self"])

    def test_only_the_docker_way_to_pick(self):
        page = Page("same", "start")   # e.g. picked before in another installation
        html = page.setup_page(2, "", {})
        self.assertEqual(html.count("name=place"), 1)
        self.assertNotIn("TSSERVER_QUERY_ADMIN_API_KEY:", html)   # no key in .env: the TS server makes its own
        with mock.patch.dict(os.environ, {"HAMBOT_TS_API_KEY": "KEY"}):
            self.assertIn("TSSERVER_QUERY_ADMIN_API_KEY:", page.setup_page(2, "", {}))


class SetupElsewhere(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.dict(os.environ, {"HAMBOT_COMPOSE": "", "HAMBOT_TS_CERT": "", "HAMBOT_TS_ADDRESS": ""})
        patch.start()
        self.addCleanup(patch.stop)

    def test_full_compose_with_key_needs_no_setup(self):
        page = Page("docker", "")
        page.account["new_password"] = True
        self.assertIsNone(page.setup_step())

    def test_no_step_where_the_bot_is_in_it_already(self):
        for place in ("same", "docker"):
            page = Page(place)
            page.post(op="proceed")
            self.assertEqual(page.bot.s["setup"], "features", place)
            self.assertIn("Step 3 of 5", page.setup_page(3, "", {}))

    def test_panel_shows_the_line_to_copy(self):
        page = Page("panel", "allowlist")
        html = page.setup_page(4, "", {})
        self.assertIn("<pre class=ew-code>172.18.0.2</pre>", html)
        self.assertNotIn("TSSERVER_QUERY_ALLOW_LIST", html)
        page.post(op="proceed")
        self.assertEqual(page.bot.s["setup"], "features")

    def test_behind_a_router_the_internal_address_is_not_offered(self):
        page = Page("extern", "allowlist", own_ip="192.168.1.10")
        page.bot.behind_router = True
        html = page.setup_page(4, "", {})
        self.assertIn("public address", html)
        self.assertNotIn("192.168.1.10", html)


class SwitchUnderConnection(InBotCompose):
    def switch(self, value):
        page = mock.Mock()
        page.bot.s = {"allowlist_self": None}
        page.bot.own_ip = "172.18.0.2"
        page.account = {"name": "admin"}
        with mock.patch.object(settings_page, "save_settings"), mock.patch.object(settings_page, "event"):
            settings_page.SettingsPages.store_settings(page, {"part": ["allowlist"], "active": [value]})
        return page.bot.s["allowlist_self"]

    def test_on_and_off(self):
        self.assertIs(self.switch("1"), True)
        self.assertEqual(self.content(), LOCAL + "172.18.0.2\n")
        self.assertIs(self.switch("0"), False)
        self.assertEqual(self.content(), LOCAL)

    def test_nothing_saved_when_the_file_fails(self):
        with mock.patch.object(settings_page, "update_allowlist", lambda s, ip: False):
            self.assertIsNone(self.switch("1"))


class UpdateCommand(unittest.TestCase):
    """Without -f, "docker compose up" would start the full setup with a second, empty TS server."""
    def drawer(self, compose):
        state = {"new": "9.9.9", "dots": [], "url": "https://example.org"}
        with mock.patch.dict(os.environ, {"HAMBOT_DOCKER": "1", "HAMBOT_COMPOSE": compose}), \
                mock.patch.dict(admin_page.update.STATE, state):
            return admin_page.AdminPages.update_drawer(mock.Mock(), True)

    def test_only_the_bot(self):
        self.assertIn("docker compose -f docker-compose.bot.yml up -d --build", self.drawer("bot"))

    def test_full_setup(self):
        self.assertIn("\ndocker compose up -d --build", self.drawer(""))


if __name__ == "__main__":
    unittest.main()
