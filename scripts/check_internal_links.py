#!/usr/bin/env python3
"""Check that every internal link and asset reference in the site resolves to a file.

Only references in HTML (`href`/`src`/`srcset` and friends, social-image
`meta` content, honouring a `<base href>`), CSS (`url(...)` and string-form
`@import`), SVG (`href`/`xlink:href`/`src` attributes and `url(...)` in
embedded styles), and web app manifests (`start_url`, `icons[].src`,
`screenshots[].src`, shortcut `url` and icons) that point inside the
repository are checked. External links, anchors, mail addresses and other
schemes are left alone, because they are not files in this repository and
checking them would depend on the network.

The ``.htaccess`` at the checked root (repository root and ``dist/``
deploy root alike) must also carry the project's strong HSTS policy in
its exact chosen form; see the check in ``main()``.

Existence is checked case-sensitively even on case-insensitive filesystems
(Windows, default macOS): the site is served by Apache on Linux, where
`CSS/Style.css` does not resolve to `css/style.css`, so a link that only
works locally must still be reported here.

Usage:
    python scripts/check_internal_links.py [site_root]

Exit code is 0 when every internal link resolves, 1 otherwise (including a
missing site root or a root containing no documents, so pointing the script
at the wrong folder cannot report a false success).
"""

import functools
import html.parser
import json
import os
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit

# The outcome of resolving one target.
SKIP = "skip"
OK = "ok"
BROKEN = "broken"

# Attributes whose value is a URL of a file this repository may contain.
LINK_ATTRIBUTES = frozenset(
    (
        "href", "src", "poster", "action", "formaction", "cite",
        "background", "longdesc", "manifest",
    )
)
SRCSET_ATTRIBUTES = frozenset(("srcset", "imagesrcset"))
# <meta> keys whose content is an image URL; a relative one must resolve,
# an absolute one is skipped like any other external link.
META_IMAGE_KEYS = frozenset(
    ("og:image", "og:image:url", "og:image:secure_url", "twitter:image", "twitter:image:src")
)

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
    """Collect the link targets and the <base href> of a document."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.targets = []
        self.base = None

    def handle_starttag(self, tag, attributes):
        # Browsers honour only the first occurrence of a duplicated
        # attribute, so later ones must not be checked (or trusted).
        values = {}
        for name, value in attributes:
            if name not in values:
                values[name] = value
        if tag == "base":
            # The first <base href> rebases every relative URL in the
            # document; it is not itself a file reference to check.
            if self.base is None and values.get("href"):
                self.base = values["href"]
            return
        if tag == "meta":
            key = (values.get("property") or values.get("name") or "").lower()
            if key in META_IMAGE_KEYS and values.get("content"):
                self.targets.append(values["content"])
            elif (values.get("http-equiv") or "").lower() == "refresh":
                # content="5; url=target.html" — the part after url= is a
                # navigation target like any other link.
                match = re.search(
                    r"url\s*=\s*(.+)$", values.get("content") or "",
                    re.IGNORECASE,
                )
                if match:
                    self.targets.append(match.group(1).strip(" \t\"'"))
            return
        for name, value in values.items():
            if not value:
                continue
            if name in LINK_ATTRIBUTES or (tag == "object" and name == "data"):
                self.targets.append(value)
            elif name in SRCSET_ATTRIBUTES:
                self.targets.extend(parse_srcset(value))
            elif name == "ping":
                # ping holds a space-separated list of URLs.
                self.targets.extend(value.split())


def collect_targets(document):
    """Return (link targets, base href or None) of one HTML document."""
    parser = LinkParser()
    try:
        parser.feed(document)
        parser.close()
    except Exception as error:  # noqa: BLE001
        print(f"  could not parse the document: {error}")
    return parser.targets, parser.base


CSS_TOKEN_RE = re.compile(
    r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|/\*.*?\*/",
    re.DOTALL,
)
CSS_URL_RE = re.compile(
    r"(?<![\w-])url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)'\"\s]+))\s*\)",
    re.IGNORECASE,
)


# The string form of @import; the url(...) form is caught by CSS_URL_RE.
CSS_IMPORT_RE = re.compile(r"@import\s+(?:\"([^\"]*)\"|'([^']*)')", re.IGNORECASE)


CSS_STRING_RE = re.compile(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'")


def _strip_css_comments(stylesheet):
    """Remove CSS comments while leaving comment-like text inside strings intact."""
    return CSS_TOKEN_RE.sub(
        lambda match: "" if match.group(0).startswith("/*") else match.group(0),
        stylesheet,
    )


def collect_css_targets(stylesheet):
    """Return (url(...)/@import targets, None) of one CSS stylesheet."""
    cleaned = _strip_css_comments(stylesheet)
    # A url(...) that starts inside a string literal is text, not a
    # reference (e.g. content: "url(example.png)"); the quoted form
    # url("...") starts outside its string, so it is still collected.
    string_spans = [match.span() for match in CSS_STRING_RE.finditer(cleaned)]

    def inside_string(position):
        return any(start < position < end for start, end in string_spans)

    targets = [
        next(group for group in match.groups() if group is not None)
        for pattern in (CSS_URL_RE, CSS_IMPORT_RE)
        for match in pattern.finditer(cleaned)
        if not inside_string(match.start())
    ]
    return targets, None


SVG_LINK_ATTRIBUTES = frozenset(("href", "xlink:href", "src"))


class SVGLinkParser(html.parser.HTMLParser):
    """Collect link attributes, url(...) attribute values, and <style> URLs from SVG."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.targets = []
        self._in_style = False

    def handle_starttag(self, tag, attributes):
        if tag == "style":
            self._in_style = True
        values = {}
        for name, value in attributes:
            if name not in values:
                values[name] = value
        for name, value in values.items():
            if not value:
                continue
            if name in SVG_LINK_ATTRIBUTES:
                self.targets.append(value)
            elif "url(" in value.lower():
                css_targets, _ = collect_css_targets(value)
                self.targets.extend(css_targets)

    def handle_endtag(self, tag):
        if tag == "style":
            self._in_style = False

    def handle_data(self, data):
        if self._in_style and "url(" in data.lower():
            css_targets, _ = collect_css_targets(data)
            self.targets.extend(css_targets)


def collect_svg_targets(svg_text):
    """Return (href/src/url targets, None) of one SVG document.

    An SVG can reference sibling files (``<image href="...">``,
    ``<use href="sprite.svg#id">``, ``style="fill: url(...)"``) that no
    HTML or CSS scan would see. Fragment-only references
    (``url(#gradient)``, ``href="#icon"``) are left to resolve(), which
    skips them.
    """
    parser = SVGLinkParser()
    parser.feed(svg_text)
    parser.close()
    return parser.targets, None


def _manifest_list(data, key):
    """Return data[key] if it is a list (or empty when absent/null)."""
    value = data.get(key)
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"manifest field '{key}' must be a JSON array")
    return value


def collect_manifest_targets(manifest_text):
    """Return (file targets, None) of one web app manifest."""
    data = json.loads(manifest_text)
    if not isinstance(data, dict):
        raise ValueError("manifest root must be a JSON object")
    targets = []
    if isinstance(data.get("start_url"), str):
        targets.append(data["start_url"])
    for icon in _manifest_list(data, "icons"):
        if isinstance(icon, dict) and isinstance(icon.get("src"), str):
            targets.append(icon["src"])
    for screenshot in _manifest_list(data, "screenshots"):
        if isinstance(screenshot, dict) and isinstance(screenshot.get("src"), str):
            targets.append(screenshot["src"])
    for shortcut in _manifest_list(data, "shortcuts"):
        if not isinstance(shortcut, dict):
            continue
        if isinstance(shortcut.get("url"), str):
            targets.append(shortcut["url"])
        for icon in _manifest_list(shortcut, "icons"):
            if isinstance(icon, dict) and isinstance(icon.get("src"), str):
                targets.append(icon["src"])
    return targets, None


@functools.lru_cache(maxsize=None)
def _listdir(path):
    return frozenset(os.listdir(path))


def exists_case_sensitively(candidate, root):
    """True when every component of candidate (inside root) matches the
    exact case of the directory entry on disk."""
    relative = os.path.relpath(candidate, root)
    if relative == ".":
        return os.path.isdir(root)
    current = root
    for part in relative.split(os.sep):
        if part in ("", "."):
            continue
        try:
            entries = _listdir(current)
        except OSError:
            return False
        if part not in entries:
            return False
        current = os.path.join(current, part)
    return True


def resolve(target, source, root, base=None):
    """Return SKIP, OK or BROKEN for one target."""
    parts = urlsplit(target.strip())
    # Any scheme (http:, mailto:, data:, ...) or network location
    # (//host/...) points outside this repository, and a bare fragment or
    # query has no path to resolve.
    if parts.scheme or parts.netloc:
        return SKIP
    # Browsers treat backslashes in a URL path as slashes.
    path = unquote(parts.path).replace("\\", "/")
    if not path:
        return SKIP
    if path.startswith("/"):
        candidate = os.path.join(root, path.lstrip("/"))
    elif base:
        base_parts = urlsplit(base.strip())
        if base_parts.scheme or base_parts.netloc:
            # Relative URLs resolve against the external base, not here.
            return SKIP
        base_path = unquote(base_parts.path).replace("\\", "/")
        if not base_path:
            candidate = os.path.join(os.path.dirname(source), path)
        else:
            if base_path.startswith("/"):
                base_url_path = base_path
            else:
                base_url_path = "/" + os.path.relpath(
                    os.path.join(os.path.dirname(source), base_path), root
                ).replace(os.sep, "/")
                if base_path.endswith("/") and not base_url_path.endswith("/"):
                    base_url_path += "/"
            joined = urljoin(base_url_path, path)
            candidate = os.path.join(root, joined.lstrip("/"))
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
        ok = exists_case_sensitively(index, norm_root) and os.path.isfile(index)
        return OK if ok else BROKEN
    ok = exists_case_sensitively(candidate, norm_root) and os.path.isfile(candidate)
    return OK if ok else BROKEN


def main():
    if len(sys.argv) > 2:
        print("usage: python scripts/check_internal_links.py [site_root]", file=sys.stderr)
        return 1
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    if not os.path.isdir(root):
        print(f"site root is not a directory: {root}", file=sys.stderr)
        return 1
    problems = []
    seen_problems = set()
    checked = 0
    documents = 0

    def report(problem):
        if problem not in seen_problems:
            seen_problems.add(problem)
            problems.append(problem)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            name for name in dirnames
            if name not in (".git", "dist", "node_modules", "__pycache__")
        ]
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            lowered = name.lower()
            if lowered.endswith((".html", ".htm")):
                targets_fn = collect_targets
            elif lowered.endswith(".css"):
                targets_fn = collect_css_targets
            elif lowered.endswith(".svg"):
                targets_fn = collect_svg_targets
            elif lowered.endswith(".webmanifest"):
                targets_fn = collect_manifest_targets
            else:
                continue

            documents += 1
            try:
                # utf-8-sig also accepts a BOM, which Windows editors add
                # and browsers tolerate, but json.loads would reject.
                with open(path, encoding="utf-8-sig") as handle:
                    content = handle.read()
            except (OSError, UnicodeDecodeError) as error:
                report(f"{relative}: could not read as UTF-8 ({error})")
                continue
            try:
                targets, base = targets_fn(content)
            except Exception as error:  # noqa: BLE001
                report(f"{relative}: could not parse ({error})")
                continue
            for target in targets:
                status = resolve(target, path, root, base)
                if status == SKIP:
                    continue
                checked += 1
                if status == BROKEN:
                    report(f"{relative}: {target}")

    # Strong HSTS (NaaBTech decision), checked at both the repository
    # root and a dist/ deploy root (both ship .htaccess): exactly one
    # Strict-Transport-Security directive, in the exact chosen form --
    # max-age one year, includeSubDomains, no preload, and the expr=
    # condition that limits it to HTTPS responses. Any drift (a weaker
    # max-age, a dropped includeSubDomains, an added preload, a missing
    # HTTPS condition, a second directive, a missing .htaccess) fails
    # here instead of shipping silently.
    expected_hsts = (
        "Header always set Strict-Transport-Security "
        "\"max-age=31536000; includeSubDomains\" "
        "\"expr=%{HTTPS} == 'on' || "
        "tolower(req_novary('X-Forwarded-Proto')) == 'https'\""
    )
    htaccess = os.path.join(root, ".htaccess")
    if not os.path.isfile(htaccess):
        report(".htaccess: missing; strong HSTS cannot be verified")
    else:
        try:
            with open(htaccess, encoding="utf-8-sig") as handle:
                htaccess_text = handle.read()
        except (OSError, UnicodeDecodeError) as error:
            report(f".htaccess: could not read as UTF-8 ({error})")
        else:
            hsts_lines = [
                line.strip()
                for line in htaccess_text.splitlines()
                if "Strict-Transport-Security" in line
                and not line.strip().startswith("#")
            ]
            if hsts_lines != [expected_hsts]:
                report(
                    ".htaccess: Strict-Transport-Security must appear "
                    f"exactly once, as: {expected_hsts}"
                )

    # Org consistency (NaaBTech standard), checked only at the repository
    # root (identified by the README badge slug; a dist/ deploy root has no
    # README and is exempt): org footer/governance links in README and the
    # LF hygiene files must stay present, so they cannot drift silently.
    readme = os.path.join(root, "README.md")
    if os.path.isfile(readme):
        try:
            with open(readme, encoding="utf-8-sig") as handle:
                readme_text = handle.read()
        except (OSError, UnicodeDecodeError) as error:
            report(f"README.md: could not read as UTF-8 ({error})")
            readme_text = ""
        if "naab-coming-soon" in readme_text:
            for needle in (
                "Part of [NaaB Tech](https://github.com/NaaBTech)",
                "https://github.com/NaaBTech/.github/blob/main/CONTRIBUTING.md",
                "https://github.com/NaaBTech/.github/blob/main/SECURITY.md",
                "[LICENSE](LICENSE)",
                "[CHANGELOG.md](CHANGELOG.md)",
                "max-age=31536000; includeSubDomains",
                "auditing every subdomain",
            ):
                if needle not in readme_text:
                    report(f"README.md: org consistency element missing: {needle}")
            for name, needle in (
                (".editorconfig", "end_of_line = lf"),
                (".gitattributes", "text=auto eol=lf"),
                ("CHANGELOG.md", "## [Unreleased]"),
            ):
                path = os.path.join(root, name)
                if not os.path.isfile(path):
                    report(f"{name}: missing org hygiene file")
                else:
                    try:
                        with open(path, encoding="utf-8-sig") as handle:
                            content = handle.read()
                    except (OSError, UnicodeDecodeError) as error:
                        report(f"{name}: could not read as UTF-8 ({error})")
                    else:
                        if needle not in content:
                            report(f"{name}: org hygiene rule missing: {needle}")

    print(f"checked {checked} internal link(s) in {documents} document(s)")
    if documents == 0:
        print(f"no HTML, CSS, SVG or manifest documents found under {root}", file=sys.stderr)
        return 1
    if problems:
        print(f"\n{len(problems)} issue(s) found:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print("every internal link resolves")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
