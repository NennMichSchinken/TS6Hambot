"""Connection to the TS server via the Web Query, with a gap between commands against the flood protection."""

import concurrent.futures
import contextlib
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import tempfile
import threading
import time
import urllib.parse

from .common import log
from .i18n import mark, tr_bot


def own_network_addresses(host):
    """All addresses of host in the own network (private or loopback). ValueError if there is none."""
    import ipaddress
    try:
        found = [a[4][0] for a in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)]
    except (OSError, UnicodeError) as err:
        raise OSError(tr_bot("Can't find the address {host} ({error}).", host=host, error=err)) from None
    own = []
    for address in dict.fromkeys(found):
        try:
            ip = ipaddress.ip_address(address.split("%")[0])
        except ValueError:
            continue
        if ip.is_private or ip.is_loopback:
            own.append(address)
    if not own:
        raise ValueError(tr_bot("{host} is not in the own network any more: the API key only goes there encrypted "
                                "(https).", host=host))
    return own


# Shown in the console (tr_bot) and on the website (tr), so only marked here
NAME_NOT_IN_NETWORK = mark("Can't find “{host}” in the Docker network {network}. Is TS_ADDRESS the name of your TS "
                           "container? If the container is not in that network yet: docker network connect {network} {host}")


def docker_name_hint(host, translate=tr_bot):
    """
    Text for a name that can't be found when only the bot runs in Docker (docker-compose.bot.yml): then the TS
    container is usually not in the bot's network yet. Names the command that puts it there. None outside that setup.
    """
    if os.environ.get("HAMBOT_COMPOSE") != "bot":
        return None
    network = os.environ.get("HAMBOT_TS_NETWORK") or ""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", network):
        network = "NETWORK"
    return translate(NAME_NOT_IN_NETWORK, host=host, network=network)


# Docker sets address and port (HAMBOT_TS_ADDRESS, HAMBOT_TS_PORT) and the start applies them again every time, so a
# change on the website would be gone after the next restart.
DOCKER_SETS_ADDRESS = mark("Set by Docker (TS_ADDRESS in the bot's .env, or its compose file). Change it there and "
                           "start the bot again.")


def address_from_environment():
    """(address, port or None) when Docker sets them, otherwise None."""
    host = str(os.environ.get("HAMBOT_TS_ADDRESS") or "").strip()
    if not host:
        return None
    port = str(os.environ.get("HAMBOT_TS_PORT") or "").strip()
    return host, (int(port) if port.isdigit() else None)


def bot_compose():
    """Only the bot runs in Docker, next to a TS server that was there before (docker-compose.bot.yml)."""
    return os.environ.get("HAMBOT_COMPOSE") == "bot"


def allowlist_file():
    """
    docker-compose.bot.yml: the allowlist lies next to the certificate in the volume hambot-ts-cert, the TS server reads
    it from there (TSSERVER_QUERY_ALLOW_LIST). "" outside that setup.
    """
    cert = str(os.environ.get("HAMBOT_TS_CERT") or "").strip()
    if not bot_compose() or not cert:
        return ""
    return os.path.join(os.path.dirname(cert), "query_ip_allowlist.txt")


def _ip_text(value):
    """The address in its one spelling, "" if it isn't a single address."""
    try:
        return str(ipaddress.ip_address(str(value or "").strip()))
    except ValueError:
        return ""


def _allowlist_lines(path):
    # Other people edit this file too: a byte that isn't UTF-8 (e.g. an umlaut from an old editor) stays as it is.
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return f.read().splitlines()
    except FileNotFoundError:
        return None


def in_allowlist(ip):
    """True if the address is in allowlist_file() right now."""
    path, ip = allowlist_file(), _ip_text(ip)
    try:
        return bool(path and ip) and ip in [_ip_text(line) for line in _allowlist_lines(path) or []]
    except OSError:
        return False


ALLOWLIST_LOCK = threading.Lock()   # the main loop and the website both write the file


def update_allowlist(settings, ip):
    """
    Puts the bot's own address into allowlist_file() or takes it out again, as settings["allowlist_self"] says. All
    other lines stay: they belong to somebody else. TeamSpeak reads the file again every few seconds, so after an
    update with a new container address it is right again by itself. Remembers the address in
    settings["allowlist_ip"], saving the settings is up to the caller. False only if the file can't be written.
    """
    path = allowlist_file()
    if not path:
        return False
    with ALLOWLIST_LOCK:
        wanted, ip, old = settings.get("allowlist_self"), _ip_text(ip), _ip_text(settings.get("allowlist_ip"))
        new = ""
        try:
            lines = _allowlist_lines(path)
            if lines is not None and (wanted is None or (wanted and not ip)):
                return True   # nobody decided yet, or the address is only known once the bot is connected
            before = lines
            mine = {a for a in (old, ip) if a} - {"127.0.0.1", "::1"}
            lines = [line for line in (["127.0.0.1", "::1"] if lines is None else lines) if _ip_text(line) not in mine]
            if wanted and ip and ip not in [_ip_text(line) for line in lines]:
                lines.append(ip)
            if lines != before:
                # Swapped in one go, so the TS server never reads half a file. It runs as another user and has to read
                # it: 0644, like the certificate.
                fd, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix="query_ip_allowlist.", suffix=".new")
                with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
                    f.write("".join(f"{line}\n" for line in lines))
                    f.flush()
                    os.fsync(f.fileno())
                os.chmod(new, 0o644)
                os.replace(new, path)
            settings["allowlist_ip"] = ip if wanted else ""
            return True
        except OSError as err:
            if new:
                with contextlib.suppress(OSError):
                    os.unlink(new)
            log(tr_bot("Allowlist {path} not written: {error}", path=path, error=err))
            return False


class _OwnNetworkConnection(http.client.HTTPConnection):
    """
    Unencrypted connection only into the own network. The name is resolved here and the connection goes to exactly one
    of these addresses: if the name pointed elsewhere later (DNS rebinding), the API key would still stay home.
    """
    def connect(self):
        error = None
        for address in own_network_addresses(self.host):
            try:
                self.sock = socket.create_connection((address, self.port), self.timeout)
                return
            except OSError as err:
                error = err
        raise error


# Largest answer of the TS server that is read (a list of all clients ever seen stays far below).
ANSWER_MAX = 32 * 2**20

class QueryError(Exception):
    def __init__(self, code, message):
        super().__init__(tr_bot("{message} (error {code})", message=message, code=code))
        self.code = code


class WrongFingerprint(ssl.SSLError):
    """The TS server shows another certificate than the pinned one. The API key was not sent."""

    def __init__(self, seen):
        super().__init__(tr_bot("Fingerprint does not match, the server shows {seen}", seen=seen))
        self.seen = seen


def fingerprint_normal(text):
    """“ab:cd…”, “ABCD…” or with spaces → “AB:CD:…” (64 hex characters), otherwise ""."""
    hexa = "".join(z for z in str(text or "") if not z.isspace() and z != ":").upper()
    if len(hexa) != 64 or any(z not in "0123456789ABCDEF" for z in hexa):
        return ""
    return ":".join(hexa[i:i + 2] for i in range(0, 64, 2))


def _tls_kontext():
    # The TS server's certificate is self-signed, no authority can vouch for it. Instead of turning off the check, the
    # bot compares the fingerprint with the remembered one after the handshake (pinning).
    kontext = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    kontext.check_hostname = False
    kontext.verify_mode = ssl.CERT_NONE
    kontext.minimum_version = ssl.TLSVersion.TLSv1_2
    return kontext


class _PinnedConnection(http.client.HTTPSConnection):
    """https connection that checks the fingerprint of the certificate before the first request."""

    def __init__(self, host, port, fingerprint, timeout):
        super().__init__(host, port, timeout=timeout, context=_tls_kontext())
        self.fingerprint = fingerprint

    def connect(self):
        super().connect()
        seen = fingerprint_normal(hashlib.sha256(self.sock.getpeercert(binary_form=True)).hexdigest())
        if not hmac.compare_digest(seen, self.fingerprint):
            self.close()
            raise WrongFingerprint(seen)


def server_fingerprint(host, port, timeout=10):
    """Fingerprint (SHA-256) of the certificate the TS server shows. Sends nothing but the TLS handshake."""
    with socket.create_connection((host, int(port)), timeout=timeout) as raw:
        with _tls_kontext().wrap_socket(raw) as s:
            return fingerprint_normal(hashlib.sha256(s.getpeercert(binary_form=True)).hexdigest())


class Query:
    """Sends commands to the Web Query of the TS server, e.g. GET /1/clientlist?-times."""

    # The TS server blocks addresses that send too many commands in a short time (flood protection). That's why there is
    # always at least this gap between two commands, even when bot and website want something at the same time.
    GAP = 0.5
    GAP_MAX = 2.0  # if the TS server still reports too many requests, GAP doubles up to this
    _tick = threading.Lock()
    _last = 0.0
    # Priority: while a thread is in Query.priority() (the trap), the others (fetching groups, game servers, Twitch,
    # website) wait with new commands. The gap against the flood protection stays, only the order changes.
    _priority = threading.Condition()
    _urgent = None   # thread that has priority right now

    @classmethod
    @contextlib.contextmanager
    def priority(cls):
        with cls._priority:
            cls._urgent = threading.get_ident()
        try:
            yield
        finally:
            with cls._priority:
                cls._urgent = None
                cls._priority.notify_all()

    def __init__(self, host, port, api_key, server_id, https=True, fingerprint=""):
        self.host = host
        self.port = port
        self.api_key = api_key
        self.server_id = server_id
        self.https = https
        self.fingerprint = fingerprint_normal(fingerprint)

    def __str__(self):
        return f"{self.host}:{self.port}"

    def _connection(self):
        if not self.https:
            return _OwnNetworkConnection(self.host, self.port, timeout=10)
        if not self.fingerprint:
            # Without a remembered fingerprint it would not be certain that the own TS server sits at the other end.
            # Then the API key does not go out at all.
            raise WrongFingerprint("")
        return _PinnedConnection(self.host, self.port, self.fingerprint, timeout=10)

    def cmd(self, command, params=None, flags=(), server=True):
        with Query._priority:
            me = threading.get_ident()
            Query._priority.wait_for(lambda: Query._urgent in (None, me), timeout=15)
        with Query._tick:
            wait = Query._last + self.GAP - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            Query._last = time.monotonic()
        path = f"/{self.server_id}/{command}" if server else f"/{command}"
        parts = []
        if params:
            parts.append(urllib.parse.urlencode(params, safe="", quote_via=urllib.parse.quote))
        parts += flags
        if parts:
            path += "?" + "&".join(parts)
        conn = self._connection()
        try:
            conn.request("GET", path, headers={"x-api-key": self.api_key, "User-Agent": "ts6-manage-bot"})
            resp = conn.getresponse()
            raw = resp.read(ANSWER_MAX + 1)
            try:
                if len(raw) > ANSWER_MAX:
                    raise ValueError(tr_bot("answer of the TS server is bigger than {mb} MB", mb=ANSWER_MAX // 2**20))
                data = json.loads(raw)
                if not isinstance(data, dict):
                    raise ValueError(tr_bot("unknown answer of the TS server"))
            except ValueError:
                if resp.status >= 400:
                    raise QueryError(resp.status, resp.reason) from None
                raise
        except http.client.HTTPException as err:   # cut off or no HTTP at all: for the bot the same as a lost connection
            if isinstance(err, OSError):
                raise
            raise ConnectionError(f"{type(err).__name__}: {err}") from err
        finally:
            conn.close()
        status = data.get("status") or {}
        code = int(status.get("code") or 0)
        if code == 1281:  # "database empty result set": empty list, not a real error
            return []
        if code == 524 and Query.GAP < self.GAP_MAX:
            # “client is flooding”: this TS server is stricter. From now on a bigger gap for all commands.
            Query.GAP = min(self.GAP_MAX, Query.GAP * 2)
            log(tr_bot("The TS server reports too many requests. From now on the bot sends commands at most every "
                       "{gap} seconds.", gap=format(Query.GAP, 'g')))
        if code:
            raise QueryError(code, status.get("message") or "unknown")
        body = data.get("body")
        if isinstance(body, list):
            return body
        return [body] if body else []

    def check(self):
        """Returns None if the TS server answers and accepts the key, otherwise the reason as text."""
        try:
            self.cmd("serverlist", server=False)
            return None
        except QueryError as e:
            return tr_bot("The TS server answers but refuses: {error}. Is the API key right?", error=e)
        except WrongFingerprint as e:
            if not self.fingerprint:
                return tr_bot("The certificate fingerprint is missing (Admin → Connection).")
            return (tr_bot("The TS server's certificate has a different fingerprint ({seen}) than the saved one. The "
                           "API key was not sent. If the TS server got a new certificate, enter the new fingerprint "
                           "from its console under Admin → Connection.", seen=e.seen))
        except (OSError, ValueError) as e:
            if isinstance(e, ssl.SSLError) and "WRONG_VERSION_NUMBER" in str(e).upper():
                return tr_bot("The TS server does not speak https on this port. Turn on the Web Query with https on "
                              "the TS server (TSSERVER_QUERY_HTTPS_ENABLED, with a certificate) and restart it.")
            if (isinstance(e, ConnectionResetError) or isinstance(e.__cause__, http.client.BadStatusLine)) and not self.https:
                return (tr_bot("Connection closed right away. Does the Web Query there already run with https? Then "
                               "choose “encrypted” under Admin → Connection. Otherwise the TS server is probably "
                               "blocking the bot for too many requests, restarting the TS server lifts the block."))
            if isinstance(e, socket.gaierror):
                hint = docker_name_hint(self.host)
                if hint:
                    return hint
            if isinstance(e, TimeoutError):
                return tr_bot("no answer (timeout). A firewall is blocking or the address is wrong.")
            if isinstance(e, ConnectionRefusedError):
                return (tr_bot("Connection refused. Nothing runs on this port at that address: Is the Web Query on "
                               "(TS console: \"Web Query an auf Port ...\") and is the address right?"))
            if isinstance(e, ConnectionResetError):
                return (tr_bot("Connection closed right away. The TS server is probably still blocking the bot for "
                               "too many requests. Restarting the TS server lifts the block."))
            return tr_bot("Error: {error}", error=e)


def sender_ip(host, port):
    """
    Which own address the bot arrives with at the TS server (for query_ip_allowlist.txt of the TS server). A UDP socket
    only “connects” for show, no packet goes out. None if it doesn't work.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect((str(host), int(port)))
            return s.getsockname()[0]
    except (OSError, ValueError):
        return None


def behind_router(own, host):
    """
    True if the TS server is on the internet but the bot's own address is an internal one: then the server sees the
    public address of the bot's network, and the internal one is useless in its allowlist.
    """
    try:
        if ipaddress.ip_address(str(own)).is_global:
            return False
        ips = {ipaddress.ip_address(a[4][0].split("%")[0]) for a in socket.getaddrinfo(str(host).strip("[]"), None)}
    except (OSError, ValueError, UnicodeError):
        return False
    return bool(ips) and all(ip.is_global for ip in ips)


def own_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("1.1.1.1", 53))  # UDP: sends nothing, only picks the outgoing interface
            return s.getsockname()[0]
    except OSError:
        return None


def port_open(ip, port):
    try:
        with socket.create_connection((ip, port), timeout=0.5):
            return True
    except OSError:
        return False


def internal_net():
    """The other addresses in the own internal network (172.18.0.1 to .254 without the own one)."""
    ip = own_ip()
    if not ip:
        return []
    net = ip.rsplit(".", 1)[0]
    return [f"{net}.{i}" for i in range(1, 255) if f"{net}.{i}" != ip]


def scan_tcp(port):
    """Addresses in the internal network where this TCP port is open."""
    candidates = internal_net()
    with concurrent.futures.ThreadPoolExecutor(64) as pool:
        return [c for c, ok in zip(candidates, pool.map(lambda c: port_open(c, port), candidates)) if ok]


def find_server(settings):
    """
    Connects to the TS server at ts_address. Returns (Query, None) or (None, reason as text).

    The containers on the same Kinetic machine only reach each other via the internal Docker network (172.18.0.x). This
    address can change after a restart of the TS server. There is deliberately no search: the API key only goes to the
    entered address, never to other servers in the internal network that could otherwise read it. If the address
    changes, the dashboard shows a notice after a minute, and the admin enters the new one under Admin → Connection.
    """
    port = int(settings["webquery_port"])
    key = str(settings["api_key"]).strip()
    sid = int(settings["server_id"])
    host = str(settings["ts_address"]).strip()
    if not host or not key:
        # Not set up yet: the start already says so, don't write it into the console every minute.
        missing = tr_bot("Address and API key") if not host and not key else (tr_bot("Address") if not host else tr_bot("API key"))
        return None, tr_bot("Not set up yet: {missing} is missing (dashboard: Admin → Connection).", missing=missing)
    https = settings.get("webquery_https") is not False
    query = Query(host, port, key, sid, https, settings.get("webquery_fingerprint") or "")
    reason = query.check()
    if reason is None:
        return query, None
    log(tr_bot("TS server at {host}:{port} not reachable: {reason}", host=host, port=port, reason=reason))
    return None, reason


def patient(q, command, values=None, flags=()):
    """
    For long series of commands (loading permissions): a one-second pause before every command. If the TS server still
    reports too many requests (error 524), it waits a while and tries again, at most three times.
    """
    for attempt in range(4):
        time.sleep(1 if attempt == 0 else 20)
        try:
            return q.cmd(command, values, flags=flags)
        except QueryError as err:
            if err.code != 524 or attempt == 3:
                raise
            log(tr_bot("The TS server reports too many requests, {command} will be repeated in 20 seconds.", command=command))


def new_groups_id(q, kind, answer, name):
    """
    ID of a group just created or copied (kind "server" or "channel"). TS6 does not always send it with *groupadd and
    *groupcopy, the group is created anyway: then look it up by its name in the group list. Returns "" if it isn't there
    either.
    """
    field = "sgid" if kind == "server" else "cgid"
    gid = str((answer or [{}])[0].get(field) or "")
    if gid.isdigit():
        return gid
    time.sleep(1)
    # only normal groups (type 1), templates and query groups may have the same name
    return next((str(g[field]) for g in q.cmd(f"{kind}grouplist")
                 if g.get("name") == name and str(g.get("type", "1")) == "1"), "")
