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
from hambot.web import settings as settings_page  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
