#!/usr/bin/env python3
"""Read the d3.pyi stub of the installed Designer from a running d3service.

The Designer installer puts d3.pyi in the skill folder, and d3service serves
it as the skill file skill://d3-designer/d3.pyi. Use this script when this
copy of the skill has no d3.pyi, for example when Claude runs on another
machine. The script copies the stub from d3service to a file in the skill
folder, which is where d3-pyi-lookup.py reads it. The stub goes to the file
and not to the output: only one line is printed.

Run it again after Designer is updated. It always replaces the file.

Usage:
    python fetch_d3_pyi.py
    python fetch_d3_pyi.py --url http://192.168.1.20/api/mcp/rpc

The default URL is http://localhost/api/mcp/rpc.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_URL = "http://localhost/api/mcp/rpc"
STUB_URI = "skill://d3-designer/d3.pyi"

# The skill folder is the folder above this scripts folder.
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB_FILE = os.path.join(SKILL_DIR, "d3.pyi")


def read_stub(url):
    """Return the text of the stub, read with resources/read from d3service."""
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "resources/read",
        "params": {"uri": STUB_URI},
    }).encode("utf-8")
    request = Request(url, data=body, headers={
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "d3-designer-skill/1.0",
    })
    try:
        with urlopen(request, timeout=60) as response:
            reply = json.loads(response.read().decode("utf-8"))
    except (URLError, OSError, ValueError) as exc:
        raise SystemExit(f"Error: cannot read the stub from {url}: {exc}")

    if "error" in reply:
        raise SystemExit(
            f"Error: {url} does not serve {STUB_URI}: {reply['error'].get('message', reply['error'])}\n"
            "This Designer may be older than the release that ships the stub."
        )
    try:
        text = reply["result"]["contents"][0]["text"]
    except (KeyError, IndexError, TypeError):
        raise SystemExit(f"Error: the reply from {url} has no stub text")
    if not text.lstrip().startswith(("import ", "from ", "class ", "def ", "#", '"""', "@")):
        raise SystemExit(f"Error: the reply from {url} does not look like a Python stub")
    return text


def write_stub(text):
    """Write the stub to STUB_FILE. The old file stays until the new file is complete."""
    temp_file = STUB_FILE + ".tmp"
    try:
        with open(temp_file, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(temp_file, STUB_FILE)
    except OSError as exc:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        raise SystemExit(f"Error: cannot write {STUB_FILE}: {exc}\nRun this script as a user that can write to the skill folder.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Read the d3.pyi type stub of the installed Designer from a running d3service."
    )
    parser.add_argument(
        "--url",
        default=DEFAULT_URL,
        help="MCP address of d3service (default: %s)." % DEFAULT_URL,
    )
    args = parser.parse_args(argv)

    text = read_stub(args.url)
    write_stub(text)
    print(f"Wrote {len(text.encode('utf-8'))} bytes to {STUB_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
