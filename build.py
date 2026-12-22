#!/usr/bin/env python3
"""Build a Brave Search Goggle from maintained AI slop blocklists.

Every site found in a source list is discarded. Source lists are treated as
untrusted text: only strictly validated hostnames and paths reach the output.
"""

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Limits enforced by Brave Search.
MAX_BYTES = 2_000_000
MAX_RULES = 100_000
MAX_RULE_LENGTH = 500

MAX_DOWNLOAD = 20_000_000

HOST = re.compile(
    r"(?=.{4,253}\Z)(?:[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?\.)+"
    r"(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})\Z"
)
PATH = re.compile(r"/[A-Za-z0-9/_.@~%+-]*\Z")

LINE_FORMATS = {
    # ||example.com/path^$doc,reason="..."
    "adblock": re.compile(r"\|\|([^/^$\s]+)(/[^^$\s]*)?\^?(?:\$.*)?\Z"),
    # 0.0.0.0 example.com
    "hosts": re.compile(r"(?:0\.0\.0\.0|127\.0\.0\.1)\s+([^\s#/]+)()\s*(?:#.*)?\Z"),
    # *://*.example.com/path/*
    "ublacklist": re.compile(r"(?:\*|https?)://(?:\*\.)?([^/\s*]+)(/[^\s*]*)\*?\Z"),
    # example.com/path or *.example.com
    "domains": re.compile(r"(?:\*\.)?([^/\s*]+)(/\S*)?\Z"),
}


def normalize(host, path):
    """Return a validated (host, path) pair, or None if it is unsafe or invalid."""
    host = host.lower().rstrip(".")
    if not host.isascii():
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError:
            return None
    host = host.removeprefix("www.")
    path = (path or "").rstrip("/")
    if not HOST.match(host) or (path and not PATH.match(path)):
        return None
    return host, path


def parse(text, fmt, section=None):
    """Extract entries. `section` keeps only lines below a matching heading."""
    pattern = LINE_FORMATS[fmt]
    entries = set()
    active = section is None
    for raw in text.splitlines():
        line = raw.strip()
        if section is not None and re.match(r"#\s*-{3,}", line):
            active = section in line
            continue
        match = pattern.match(line) if active else None
        entry = normalize(*match.groups()) if match else None
        if entry:
            entries.add(entry)
            if fmt == "domains" and line.startswith("*."):
                entries.add((f"*.{entry[0]}", ""))
    return entries


def to_rule(host, path):
    if host.startswith("*."):
        # Brave does not document whether site= covers subdomains, so match the URL.
        return f"{host[1:]}/$discard"
    if not path:
        return f"$discard,site={host}"
    # "^" matches a URL separator or the end of the URL.
    return f"{path}^$discard,site={host}"


def render(metadata, entries):
    blocked = {host for host, path in entries if not path}
    # A path rule is redundant once its whole site is discarded.
    kept = sorted(e for e in entries if not e[1] or e[0] not in blocked)
    rules = [to_rule(*entry) for entry in kept]
    rules = [rule for rule in rules if len(rule) <= MAX_RULE_LENGTH]
    header = [f"! {key}: {value}" for key, value in metadata.items()]
    text = "\n".join([*header, "", *rules]) + "\n"
    if len(rules) > MAX_RULES:
        raise ValueError(f"{len(rules)} rules exceed Brave's limit of {MAX_RULES}")
    if len(text.encode()) > MAX_BYTES:
        raise ValueError(f"output exceeds Brave's limit of {MAX_BYTES} bytes")
    return text, len(rules)


def fetch(url, attempts=3):
    if not url.startswith("https://"):
        raise ValueError(f"refusing non-HTTPS source: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "ink-goggles"})
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read(MAX_DOWNLOAD + 1)
            break
        except OSError:
            if attempt == attempts:
                raise
            time.sleep(2 * attempt)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError(f"source is too large: {url}")
    return data.decode("utf-8")


def load(source, fetcher):
    if "file" in source:
        return (ROOT / source["file"]).read_text(encoding="utf-8")
    return fetcher(source["url"])


def collect(sources, fetcher=fetch):
    entries = set()
    for source in sources:
        found = parse(load(source, fetcher), source["format"], source.get("section"))
        print(f"{source['name']}: {len(found)} entries")
        # A sudden collapse means the list moved, broke or changed format.
        # Failing keeps the previously published goggle in place.
        if len(found) < source["min_entries"]:
            raise ValueError(
                f"{source['name']}: expected at least {source['min_entries']} entries"
            )
        entries |= found
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "sources.json")
    parser.add_argument("--output", type=Path, default=ROOT / "ink.goggle")
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    try:
        text, count = render(config["metadata"], collect(config["sources"]))
    except (OSError, ValueError) as error:
        sys.exit(f"error: {error}")
    args.output.write_text(text, encoding="utf-8", newline="\n")
    print(f"{args.output.name}: {count} rules, {len(text.encode())} bytes")


if __name__ == "__main__":
    main()
