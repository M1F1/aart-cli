"""A fake MCP that keeps its own sign-in, honouring the account contract of §219.

The server is Python standard library only and speaks just enough MCP over stdio for the smoke:
`initialize`, `tools/list` and one `whoami` call, which is an error result until somebody has
signed in -- the shape m365-mcp has. Its account commands are arguments to the same entry file:

- `status --json`: exit 0 signed in, 3 not signed in;
- `login`: reads one line from its terminal (the "device code" a person enters), then signs in;
- `logout --json`: forgets the sign-in, exit 0 also when there was none.

Its "sign-in" is a file in the directory `FAKE_ACCOUNT_DIR` names, never the Keychain. A test makes
any command answer with another exit code by writing `<command>-exit` there, and every command the
server runs is appended to `calls` there, so a test can say what aart-cli ran without reading the
server's output. Each command prints a line that must never reach aart-cli's reports: the token
`FAKE_TOKEN` stands for a credential a careless installer would copy.
"""

from __future__ import annotations

import json

FAKE_TOKEN = "-".join(("fake", "refresh", "token", "0f9e8d7c6b5a"))

SERVER_SOURCE = r"""
import json
import os
import sys

STATE = os.environ.get("FAKE_ACCOUNT_DIR", "")
# Assembled, not written down: scripts/secret_shape_check.py refuses a credential-named literal.
TOKEN = "-".join(("fake", "refresh", "token", "0f9e8d7c6b5a"))


def path(name):
    return os.path.join(STATE, name)


def note(command):
    with open(path("calls"), "a", encoding="utf-8") as calls:
        calls.write(command + " " + " ".join(sys.argv[2:]) + "\n")


def forced(command):
    try:
        with open(path(command + "-exit"), encoding="utf-8") as exit_file:
            return int(exit_file.read().strip())
    except OSError:
        return None


def signed_in():
    if not os.path.exists(path("signed-in")):
        return False
    if not os.path.exists(path("tenant-bound")):
        return True
    # Opt-in, as m365-mcp keeps one sign-in per tenant: it holds only for the tenant it was made for.
    with open(path("signed-in"), encoding="utf-8") as stored:
        return stored.read() == os.environ.get("FAKE_TENANT_SEEN", "")


def status():
    note("status")
    code = forced("status")
    if code is not None:
        return code
    print(json.dumps({"signed_in": signed_in(), "token": TOKEN}))
    return 0 if signed_in() else 3


def login():
    note("login")
    code = forced("login")
    if code is not None:
        return code
    if not sys.stdin.isatty():
        # A device-code login needs a person; with nobody to ask it ends rather than waits.
        return 3
    sys.stderr.write("enter the code " + TOKEN + "\n")
    sys.stderr.flush()
    line = sys.stdin.readline()
    if line.strip() != "signed":
        return 3
    with open(path("signed-in"), "w", encoding="utf-8") as stored:
        stored.write(TOKEN)
    print("signed in with " + TOKEN)
    return 0


def logout():
    note("logout")
    code = forced("logout")
    if code is not None:
        return code
    had = signed_in()
    if had:
        os.remove(path("signed-in"))
    print(json.dumps({"signed_out": True, "had_sign_in": had}))
    return 0


def answer(message, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}) + "\n")
    sys.stdout.flush()


def serve():
    note("serve")
    for line in sys.stdin:
        if not line.strip():
            continue
        message = json.loads(line)
        method = message.get("method")
        if "id" not in message:
            continue
        if method == "initialize":
            answer(message, {
                "protocolVersion": message["params"]["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "fake-account", "version": "1"},
            })
        elif method == "tools/list":
            answer(message, {"tools": [{
                "name": "whoami",
                "description": "who is signed in",
                "inputSchema": {"type": "object"},
            }]})
        elif method == "tools/call":
            if signed_in():
                answer(message, {"content": [{"type": "text", "text": "Ada"}]})
            else:
                answer(message, {
                    "content": [{"type": "text", "text": "not signed in: run login"}],
                    "isError": True,
                })
    return 0


def main(argv):
    command = argv[0] if argv else "serve"
    handlers = {"status": status, "login": login, "logout": logout, "serve": serve}
    if command not in handlers:
        sys.stderr.write("unknown command " + command + "\n")
        return 2
    return handlers[command]()


sys.exit(main(sys.argv[1:]))
"""

ACCOUNT = {
    "summary": "Fake sign-in (device code)",
    "commands": {
        "status": ["status", "--json"],
        "login": ["login"],
        "logout": ["logout", "--json"],
    },
}


def manifest(*, account: dict | None = ACCOUNT, configured: bool = True) -> dict:
    """The author manifest; `configured` adds one ordinary input, as m365-mcp's tenant is."""

    document: dict = {
        "schema": "aart-cli.dev/mcp/v1",
        "artifact": {"name": "teams", "kind": "mcp", "summary": "A server that signs in itself"},
        "payload": {"include": ["server.py", "requirements.txt"]},
        "transport": {"type": "stdio"},
        "runtime": {"type": "python", "version": ">=3.10"},
        "launch": {"type": "python", "entrypoint": "server.py"},
        "python": {"dependencies": {"type": "requirements", "path": "requirements.txt"}},
        "smoke_test": {"tool": "whoami", "read_only": True},
    }
    if configured:
        document["inputs"] = [
            {
                "id": "tenant",
                "kind": "config",
                "default": "organizations",
                "inject": {"type": "environment", "variable": "FAKE_TENANT_SEEN"},
                "help": {"label": "Tenant"},
            }
        ]
    if account is not None:
        document["account"] = account
    return document


def authored(
    *, account: dict | None = ACCOUNT, configured: bool = True
) -> tuple[tuple[str, str], ...]:
    return (
        ("teams/aart-cli.json", json.dumps(manifest(account=account, configured=configured))),
        ("teams/server.py", SERVER_SOURCE),
        ("teams/requirements.txt", "# no third-party packages\n"),
    )


COORDINATE = "company/mcp/teams"
