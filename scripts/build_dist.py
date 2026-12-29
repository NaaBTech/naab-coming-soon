#!/usr/bin/env python3
"""Assemble the deployable static site into ``dist/``.

Copies exactly the web assets listed in the README "Deployment" section from
the repository root into ``dist/`` (replacing any previous output), so the
folder can be uploaded to the Apache document root as-is. Files are copied
verbatim: no minification step exists to drift out of sync with the sources,
and Apache's ``mod_deflate`` rules already compress text assets in transit.
Hidden files and folders inside the asset directories (``.env``, ``.git``,
editor state, ...) are never copied, so a stray local file cannot be
deployed by accident, and symbolic links are refused outright: a link
inside an asset directory could otherwise deploy a file from outside the
repository under an innocent name. Each asset directory also has an
extension allowlist (``ALLOWED_EXTENSIONS``): a visible file of an
unexpected type (``js/credentials.json``, ``css/config.php``, a ``.bak``
backup) fails the build instead of being deployed, so adding a new kind
of asset is a deliberate allowlist change. ``dist/`` is a snapshot:
re-run this script after any source change, or the folder silently goes
stale.

Only the Python standard library is used.

Usage:
    python scripts/build_dist.py

Exit code is 0 when ``dist/`` was written, 1 otherwise.
"""

import os
import shutil
import sys

# Files and directories that make up the deployable site, relative to the
# repository root. Keep this list in sync with the README deployment list.
ROOT_FILES = (
    ".htaccess",
    "404.html",
    "THIRD_PARTY_NOTICES.md",
    "android-chrome-192x192.png",
    "android-chrome-512x512.png",
    "android-chrome-maskable-512x512.png",
    "apple-touch-icon.png",
    "favicon-16x16.png",
    "favicon-32x32.png",
    "favicon.ico",
    "index.html",
    "robots.txt",
    "site.webmanifest",
)
DIRECTORIES = ("css", "fonts", "img", "js")

# The only file types each asset directory may deploy. Anything else
# visible in those directories (a credentials file, a PHP config, an
# editor backup, an archive) fails the build rather than shipping.
ALLOWED_EXTENSIONS = {
    "css": frozenset((".css",)),
    "fonts": frozenset((".woff2", ".woff", ".ttf", ".otf")),
    "img": frozenset(
        (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".ico")
    ),
    "js": frozenset((".js", ".mjs")),
}

# Local junk that must never deploy, matched case-insensitively because
# Windows creates these names with varying case (Thumbs.db, THUMBS.DB, ...).
JUNK_NAMES = frozenset(("thumbs.db", "desktop.ini", "ehthumbs.db"))
JUNK_SUFFIXES = ("~", ".swp", ".swo", ".pyc", ".pyo", ".orig", ".rej")


def deployable_files(root):
    """Return (deployable, symlink, unexpected) paths relative to the root.

    Symbolic links are reported separately instead of being followed:
    copying through a link would deploy whatever it points at, which may
    live outside the repository. Visible files whose extension is not on
    their directory's allowlist are reported as unexpected.
    """
    relatives = []
    symlinks = []
    unexpected = []
    for rel in ROOT_FILES:
        if os.path.islink(os.path.join(root, rel)):
            symlinks.append(rel)
        relatives.append(rel)
    for directory in DIRECTORIES:
        base = os.path.join(root, directory)
        if os.path.islink(base):
            symlinks.append(directory + "/")
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            kept = []
            for name in sorted(dirnames):
                if name == "__pycache__" or name.startswith("."):
                    continue
                if os.path.islink(os.path.join(dirpath, name)):
                    symlinks.append(
                        os.path.relpath(os.path.join(dirpath, name), root)
                        .replace(os.sep, "/") + "/"
                    )
                    continue
                kept.append(name)
            dirnames[:] = kept
            for name in sorted(filenames):
                lowered = name.lower()
                if (
                    name.startswith(".")
                    or lowered in JUNK_NAMES
                    or lowered.endswith(JUNK_SUFFIXES)
                ):
                    continue
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                if os.path.islink(path):
                    symlinks.append(rel)
                    continue
                if os.path.splitext(lowered)[1] not in ALLOWED_EXTENSIONS[directory]:
                    unexpected.append(rel)
                    continue
                relatives.append(rel)
    return relatives, symlinks, unexpected


def remove_entry(path):
    """Remove one file or directory tree inside dist/, clearing the
    read-only bit Windows may have set on copied files first."""
    def on_error(func, target, _exc_info):
        os.chmod(target, 0o700)
        func(target)

    if os.path.isdir(path) and not os.path.islink(path):
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=on_error)
        else:
            shutil.rmtree(path, onerror=on_error)
    else:
        try:
            os.unlink(path)
        except PermissionError:
            os.chmod(path, 0o700)
            os.unlink(path)


def main():
    if len(sys.argv) > 1:
        print("usage: python scripts/build_dist.py", file=sys.stderr)
        return 1
    script_dir = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(script_dir)
    dist = os.path.join(root, "dist")

    # Refuse to delete anything that is not the dist folder inside the repo.
    # A symlinked dist/ would make the cleanup below empty the link target,
    # wherever that points, so it is refused rather than followed.
    if os.path.basename(os.path.abspath(dist)) != "dist" or (
        os.path.dirname(os.path.abspath(dist)) != os.path.abspath(root)
    ):
        print("refusing to replace an unexpected output path:", dist, file=sys.stderr)
        return 1
    if os.path.islink(dist):
        print("refusing to replace dist/: it is a symbolic link", file=sys.stderr)
        return 1
    if os.path.exists(dist) and not os.path.isdir(dist):
        print("refusing to replace dist/: it exists and is not a directory",
              file=sys.stderr)
        return 1

    relatives, symlinks, unexpected = deployable_files(root)
    if symlinks or unexpected:
        if symlinks:
            print("refusing to deploy symbolic link(s):", file=sys.stderr)
            for rel in symlinks:
                print(f"  {rel}", file=sys.stderr)
        if unexpected:
            print(
                "refusing to deploy file(s) of an unexpected type "
                "(remove them, or extend ALLOWED_EXTENSIONS deliberately):",
                file=sys.stderr,
            )
            for rel in unexpected:
                print(f"  {rel}", file=sys.stderr)
        return 1
    # A missing asset directory yields no files from os.walk, and an empty
    # one yields none either, so check that every directory exists and
    # contributes at least one deployable file, as well as every file.
    missing = [
        directory + "/ (missing or empty)"
        for directory in DIRECTORIES
        if not os.path.isdir(os.path.join(root, directory))
        or not any(rel.startswith(directory + "/") for rel in relatives)
    ]
    missing += [
        rel for rel in relatives
        if not os.path.isfile(os.path.join(root, *rel.split("/")))
    ]
    if missing:
        print("deployable file(s) missing from the repository:", file=sys.stderr)
        for rel in missing:
            print(f"  {rel}", file=sys.stderr)
        return 1

    try:
        if os.path.isdir(dist):
            for entry in os.scandir(dist):
                remove_entry(entry.path)
        total_bytes = 0
        for rel in relatives:
            source = os.path.join(root, *rel.split("/"))
            target = os.path.join(dist, *rel.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(source, target)
            total_bytes += os.path.getsize(target)
    except OSError as error:
        print(f"could not write dist/ ({error}); it may be incomplete",
              file=sys.stderr)
        return 1

    print(f"wrote {len(relatives)} file(s) ({total_bytes} bytes) to dist/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
