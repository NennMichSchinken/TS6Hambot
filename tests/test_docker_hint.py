"""
Only the bot in Docker (docker-compose.bot.yml): when the name of the TS container can't be found, the message says so
and names the docker network connect command. Standard library only:

    python -m unittest discover -s tests -v
"""
import os
import socket
import sys
import tempfile
import unittest
from unittest import mock

# The data folder has to be set before hambot is imported: tests never touch a real manage.json.
os.environ["HAMBOT_DATA"] = tempfile.mkdtemp(prefix="hambot-test-")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hambot import query  # noqa: E402
from hambot.web import settings as settings_page, setup as setup_page  # noqa: E402

BOT_ONLY = {"HAMBOT_COMPOSE": "bot", "HAMBOT_TS_NETWORK": "teamspeak"}


def no_name(*args, **kwargs):
    raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")


class DockerNameHint(unittest.TestCase):
    def test_nothing_outside_the_bot_only_compose(self):
        with mock.patch.dict(os.environ, {"HAMBOT_COMPOSE": ""}):
            self.assertIsNone(query.docker_name_hint("ts6"))

    def test_names_network_and_command(self):
        with mock.patch.dict(os.environ, BOT_ONLY):
            hint = query.docker_name_hint("ts6")
        self.assertIn("docker network connect teamspeak ts6", hint)

    def test_strange_network_name_is_not_shown(self):
        with mock.patch.dict(os.environ, {"HAMBOT_COMPOSE": "bot", "HAMBOT_TS_NETWORK": "x<b>; rm -rf /"}):
            hint = query.docker_name_hint("ts6")
        self.assertIn("docker network connect NETWORK ts6", hint)
        self.assertNotIn("<b>", hint)

    def test_connection_check_shows_the_hint(self):
        q = query.Query("ts6", 10443, "key", 1, https=True, fingerprint="AA" * 32)
        with mock.patch.dict(os.environ, BOT_ONLY), mock.patch.object(socket, "getaddrinfo", no_name), \
                mock.patch.object(socket, "create_connection", no_name):
            reason = q.check()
        self.assertIn("docker network connect teamspeak ts6", reason)

    def test_address_form_shows_the_hint(self):
        with mock.patch.dict(os.environ, BOT_ONLY), mock.patch.object(socket, "getaddrinfo", no_name):
            address, error = settings_page.check_address("ts6", True)
        self.assertIsNone(address)
        self.assertIn("docker network connect teamspeak ts6", error)

    def test_address_form_without_docker_keeps_its_text(self):
        with mock.patch.dict(os.environ, {"HAMBOT_COMPOSE": ""}), mock.patch.object(socket, "getaddrinfo", no_name):
            address, error = settings_page.check_address("ts6", True)
        self.assertNotIn("docker network connect", error)


FP_BOT = ":".join(["AB"] * 32)
FP_OTHER = ":".join(["CD"] * 32)
FROM_DOCKER = {"HAMBOT_TS_ADDRESS": "ts6", "HAMBOT_TS_PORT": "10443"}


class SetupStep3:
    """Enough of the website for SetupPages.change_setup in step 3."""
    def __init__(self):
        self.bot = mock.Mock()
        self.bot.s = {"setup": "connect", "api_key": "", "webquery_port": 10443}
        self.account = {"name": "admin"}

    def setup_step(self):
        return 3


def check(form, seen):
    page, data = SetupStep3(), {}
    with mock.patch.object(setup_page, "check_address", lambda a, https: (a, None)), \
            mock.patch.object(setup_page, "server_fingerprint", lambda ip, port: seen), \
            mock.patch.object(setup_page, "docker_fingerprint", lambda: FP_BOT):
        text = setup_page.SetupPages.change_setup(page, form, {}, data)
    return text, data


class AddressFromDocker(unittest.TestCase):
    def test_nothing_without_docker(self):
        with mock.patch.dict(os.environ, {"HAMBOT_TS_ADDRESS": ""}):
            self.assertIsNone(query.address_from_environment())

    def test_address_and_port(self):
        with mock.patch.dict(os.environ, FROM_DOCKER):
            self.assertEqual(query.address_from_environment(), ("ts6", 10443))

    def test_setup_uses_the_docker_address_not_the_form(self):
        form = {"op": "check", "address": "other", "port": "1234", "api_key": "KEY"}
        with mock.patch.dict(os.environ, FROM_DOCKER):
            text, data = check(form, FP_BOT)
        self.assertEqual((data["setup_fp"]["address"], data["setup_fp"]["port"]), ("ts6", "10443"))

    def test_admin_page_refuses_another_address(self):
        page = mock.Mock()
        page.bot.s = {"api_key": "OLDKEY", "ts_address": "ts6", "webquery_port": 10443, "webquery_https": True,
                      "webquery_fingerprint": FP_BOT, "server_id": 1}
        page.setup_free = False
        page.confirm_password = lambda pw: True
        raw = {"part": ["ts_server"], "password": ["pw"], "address": ["10.0.0.9"], "port": ["10443"],
               "kind": ["https"], "fingerprint": [FP_BOT], "api_key": ["NEWKEY"]}
        probe = mock.Mock()
        with mock.patch.dict(os.environ, FROM_DOCKER), mock.patch.object(settings_page, "Query", probe):
            text = settings_page.SettingsPages.store_settings(page, raw)
        probe.assert_not_called()
        self.assertEqual(page.bot.s["ts_address"], "ts6")
        self.assertIn("TS_ADDRESS", text)


class SetupComparesWithTheBotCertificate(unittest.TestCase):
    FORM = {"op": "check", "address": "ts6", "port": "10443", "api_key": "KEY"}

    def test_other_certificate_gets_no_key(self):
        text, data = check(self.FORM, FP_OTHER)
        self.assertNotIn("setup_fp", data)
        self.assertIn("another certificate", text)

    def test_own_certificate_goes_on(self):
        text, data = check(self.FORM, FP_BOT)
        self.assertEqual(data["setup_fp"]["fp"], FP_BOT)


class SetupPageForBotOnly(unittest.TestCase):
    def test_step2_shows_port_key_line_and_docker_run(self):
        page = mock.Mock()
        page.bot.s = {"webquery_port": 10555}
        page.setup_place = lambda: "docker"
        with mock.patch.dict(os.environ, {"HAMBOT_COMPOSE": "bot", "HAMBOT_TS_CERT": ""}):
            html = "".join(str(x) for x in setup_page.SetupPages.ew_step2(page, None))
        self.assertIn('TSSERVER_QUERY_HTTPS_PORT: &quot;10555&quot;', html)
        self.assertIn("TSSERVER_QUERY_ADMIN_API_KEY", html)
        self.assertIn("docker run", html)


if __name__ == "__main__":
    unittest.main()
