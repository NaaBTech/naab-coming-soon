#!/usr/bin/env python3
"""Check that every internal link in the site resolves to a file.

Only links that point inside the repository are checked. External links,
anchors, mail addresses and other schemes are left alone, because they are
not files in this repository and checking them would depend on the network.

Usage:
    python scripts/check_internal_links.py [site_root]

Exit code is 0 when every internal link resolves, 1 otherwise.
"""

import html.parser
import os
import sys
from urllib.parse import unquote, urlsplit

# The outcome of resolving one target.
SKIP = "skip"
OK = "ok"
BROKEN = "broken"

# Schemes and prefixes that are not a file in this repository. The scheme of
# a split URL has no trailing colon.
SKIP_SCHEMES = ("http", "https", "mailto", "tel", "javascript", "data", "ftp")
SKIP_PREFIXES = ("//", "#")


class LinkParser(html.parser.HTMLParser):
    """Collect the href and src targets of a document."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.targets = []

    def handle_starttag(self, tag, attributes):
        for name, value in attributes:
            if name in ("href", "src") and value:
                self.targets.append(value)


def collect_targets(document):
    """Return the link targets of one document."""
    parser = LinkParser()
    try:
        parser.feed(document)
        parser.close()
    except Exception as error:  # noqa: BLE001
        print(f"  could not parse the document: {error}")
    return parser.targets


def resolve(target, source, root):
    """Return SKIP, OK or BROKEN for one target."""
    parts = urlsplit(target.strip())
    if parts.scheme in SKIP_SCHEMES:
        return SKIP
    path = unquote(parts.path)
    if not path or path.startswith(SKIP_PREFIXES):
        return SKIP
    if path.startswith("/"):
        candidate = os.path.join(root, path.lstrip("/"))
    else:
        candidate = os.path.join(os.path.dirname(source), path)
    norm_root = os.path.normpath(root)
    candidate = os.path.normpath(candidate)
    try:
        inside_root = os.path.commonpath([norm_root, candidate]) == norm_root
    except ValueError:
        inside_root = False
    if not inside_root:
        return BROKEN
    if os.path.isdir(candidate):
        index = os.path.join(candidate, "index.html")
        return OK if os.path.isfile(index) else BROKEN
    return OK if os.path.exists(candidate) else BROKEN


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    problems = []
    checked = 0
    documents = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            name for name in dirnames
            if name not in (".git", "dist", "node_modules", "__pycache__")
        ]
        for name in sorted(filenames):
            if not name.endswith(".html"):
                continue
            path = os.path.join(dirpath, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            documents += 1
            with open(path, encoding="utf-8", errors="replace") as handle:
                document = handle.read()
            for target in collect_targets(document):
                status = resolve(target, path, root)
                if status == SKIP:
                    continue
                checked += 1
                if status == BROKEN:
                    problems.append(f"{relative}: {target}")

    print(f"checked {checked} internal link(s) in {documents} document(s)")
    if problems:
        print(f"\n{len(problems)} internal link(s) do not resolve:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print("every internal link resolves")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
