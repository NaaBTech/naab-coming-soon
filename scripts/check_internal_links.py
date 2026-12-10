#!/usr/bin/env python3
"""Check that every internal link and asset reference in the site resolves to a file.

Only references in HTML (`href`/`src`/`srcset`), CSS (`url(...)`), and web app
manifests (`start_url`, `icons[].src`, `screenshots[].src`, shortcut `url` and
icons) that point inside the repository are checked. External links,
anchors, mail addresses and other schemes are left alone, because they are
not files in this repository and checking them would depend on the network.

Usage:
    python scripts/check_internal_links.py [site_root]

Exit code is 0 when every internal link resolves, 1 otherwise.
"""

import html.parser
import json
import os
import re
import sys
from urllib.parse import unquote, urlsplit

# The outcome of resolving one target.
SKIP = "skip"
OK = "ok"
BROKEN = "broken"

def parse_srcset(value):
    """Return the URL of every candidate in a srcset attribute value.

    A candidate URL runs until whitespace, so a data: URI may itself contain
    the commas that separate the other candidates. A URL that ends in commas
    has no descriptor; otherwise everything up to the next comma (the size
    or density descriptor) is skipped.
    """
    urls = []
    index = 0
    length = len(value)
    while index < length:
        while index < length and value[index] in " \t\n\r\f,":
            index += 1
        if index >= length:
            break
        start = index
        while index < length and value[index] not in " \t\n\r\f":
            index += 1
        url = value[start:index]
        if url.endswith(","):
            urls.append(url.rstrip(","))
            continue
        urls.append(url)
        while index < length and value[index] != ",":
            index += 1
    return urls


class LinkParser(html.parser.HTMLParser):
    """Collect the href, src and srcset targets of a document."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.targets = []

    def handle_starttag(self, tag, attributes):
        for name, value in attributes:
            if name in ("href", "src") and value:
                self.targets.append(value)
            elif name == "srcset" and value:
                self.targets.extend(parse_srcset(value))


def collect_targets(document):
    """Return the link targets of one document."""
    parser = LinkParser()
    try:
        parser.feed(document)
        parser.close()
    except Exception as error:  # noqa: BLE001
        print(f"  could not parse the document: {error}")
    return parser.targets


CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
CSS_URL_RE = re.compile(
    r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)'\"\s]+))\s*\)",
    re.IGNORECASE,
)


def collect_css_targets(stylesheet):
    """Return url(...) asset targets of one CSS stylesheet."""
    cleaned = CSS_COMMENT_RE.sub("", stylesheet)
    return [
        next(group for group in match.groups() if group is not None)
        for match in CSS_URL_RE.finditer(cleaned)
    ]


def collect_manifest_targets(manifest_text):
    """Return the file targets of one web app manifest."""
    data = json.loads(manifest_text)
    if not isinstance(data, dict):
        raise ValueError("manifest root must be a JSON object")
    targets = []
    if isinstance(data.get("start_url"), str):
        targets.append(data["start_url"])
    for icon in data.get("icons") or []:
        if isinstance(icon, dict) and isinstance(icon.get("src"), str):
            targets.append(icon["src"])
    for screenshot in data.get("screenshots") or []:
        if isinstance(screenshot, dict) and isinstance(screenshot.get("src"), str):
            targets.append(screenshot["src"])
    for shortcut in data.get("shortcuts") or []:
        if not isinstance(shortcut, dict):
            continue
        if isinstance(shortcut.get("url"), str):
            targets.append(shortcut["url"])
        for icon in shortcut.get("icons") or []:
            if isinstance(icon, dict) and isinstance(icon.get("src"), str):
                targets.append(icon["src"])
    return targets


def resolve(target, source, root):
    """Return SKIP, OK or BROKEN for one target."""
    parts = urlsplit(target.strip())
    # Any scheme (http:, mailto:, data:, ...) or network location
    # (//host/...) points outside this repository, and a bare fragment or
    # query has no path to resolve.
    if parts.scheme or parts.netloc:
        return SKIP
    path = unquote(parts.path)
    if not path:
        return SKIP
    if path.startswith("/"):
        candidate = os.path.join(root, path.lstrip("/"))
    else:
        candidate = os.path.join(os.path.dirname(source), path)
    norm_root = os.path.abspath(root)
    candidate = os.path.abspath(candidate)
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
            path = os.path.join(dirpath, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            lowered = name.lower()
            if lowered.endswith(".html"):
                targets_fn = collect_targets
            elif lowered.endswith(".css"):
                targets_fn = collect_css_targets
            elif lowered.endswith(".webmanifest"):
                targets_fn = collect_manifest_targets
            else:
                continue

            documents += 1
            with open(path, encoding="utf-8", errors="replace") as handle:
                content = handle.read()
            try:
                targets = targets_fn(content)
            except Exception as error:  # noqa: BLE001
                problems.append(f"{relative}: could not parse ({error})")
                continue
            for target in targets:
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
