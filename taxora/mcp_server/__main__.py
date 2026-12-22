"""Start the local MCP server.

    python -m taxora.mcp_server --workspace FOLDER [--port 8765] [--token-file FILE] [--unlock]
    python -m taxora.mcp_server --workspace FOLDER --stdio
"""
from __future__ import annotations

import argparse
import getpass
import logging
import os
import secrets
import stat
import sys
from pathlib import Path

from taxora import encrypted_storage as enc
from taxora.mcp_server.http import MIN_TOKEN, PATH, make_server
from taxora.mcp_server.protocol import LOG, Protocol
from taxora.mcp_server.tools import Tools


def load_token(path=None):
    """A new random token, or the one kept in ``path`` (created readable by its owner only)."""
    if path is None:
        return secrets.token_urlsafe(32)
    path = Path(path)
    if not path.exists():
        token = secrets.token_urlsafe(32)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as handle:
            handle.write(token + "\n")
        return token
    if os.name == "posix" and stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise ValueError(f"{path} can be read by other users; run chmod 600 on it or delete it.")
    token = path.read_text(encoding="ascii").strip()
    if len(token) < MIN_TOKEN:
        raise ValueError(f"The token in {path} is too short; delete the file to make a new one.")
    return token


def unlock(folder, *, prompt=getpass.getpass, out=None):
    """Ask the person for the password of each encrypted client file. Enter skips; a wrong password stays locked."""
    passwords = {}
    for path in sorted(Path(folder).glob("*.taxora")):
        path = path.resolve()
        if not enc.is_password_encrypted(path):
            continue
        password = prompt(f"Password for {path.name} (Enter to keep it locked): ")
        if not password:
            continue
        try:
            enc._decrypt_password(path, password)
        except enc.EncryptedStorageError:
            print(f"{path.name}: wrong password; it stays locked.", file=out or sys.stderr)
            continue
        passwords[path] = password
    return passwords


def main(argv=None) -> int:
    from taxora.__main__ import _default_workspace
    parser = argparse.ArgumentParser(prog="python -m taxora.mcp_server", description="Local MCP server for an AI assistant.")
    parser.add_argument("--workspace", type=Path, default=_default_workspace())
    parser.add_argument("--port", type=int, default=8765, help="Port on 127.0.0.1.")
    parser.add_argument("--token-file", type=Path, help="Keep the same token between starts.")
    parser.add_argument("--allow-origin", action="append", default=[], help="Browser origin to accept, e.g. app://atlas.")
    parser.add_argument("--unlock", action="store_true", help="Ask for passwords of encrypted clients.")
    parser.add_argument("--stdio", action="store_true", help="Speak MCP on standard input and output instead of HTTP.")
    args = parser.parse_args(argv)

    logging.basicConfig(stream=sys.stderr, format="%(asctime)s %(message)s")
    LOG.setLevel(logging.INFO)
    try:
        passwords = {}
        if args.unlock:
            if args.stdio or not sys.stdin.isatty():
                raise ValueError("--unlock needs a person at a terminal and cannot be used with --stdio.")
            passwords = unlock(args.workspace)
        protocol = Protocol(Tools(args.workspace, passwords=passwords))
        if args.stdio:
            return serve_stdio(protocol, sys.stdin.buffer, sys.stdout.buffer)
        token = load_token(args.token_file)
        server = make_server(protocol, token, args.port, args.allow_origin)
    except (ValueError, OSError) as exc:
        print("Taxora: " + str(exc), file=sys.stderr)
        return 1
    print(f"MCP server: http://127.0.0.1:{server.server_address[1]}{PATH}", file=sys.stderr)
    print(f"Token file: {args.token_file}" if args.token_file else f"Authorization: Bearer {token}", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def serve_stdio(protocol, stdin, stdout) -> int:
    """Newline-delimited JSON-RPC. Only the program that started this process can talk to it, so there is no token."""
    import json

    from taxora.mcp_server.http import MAX_BODY
    from taxora.mcp_server.protocol import error
    while True:
        line = stdin.readline(MAX_BODY + 1)
        if not line:
            return 0
        if len(line) > MAX_BODY:
            while line and not line.endswith(b"\n"):
                line = stdin.readline(MAX_BODY)
            response = error(None, -32600, "Request too large")
        elif not line.strip():
            continue
        else:
            response = protocol.handle_text(line.decode("utf-8", "replace"))
        if response is not None:
            stdout.write(json.dumps(response).encode("utf-8") + b"\n")
            stdout.flush()


if __name__ == "__main__":
    raise SystemExit(main())
