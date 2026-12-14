#!/usr/bin/env python3
"""Assemble the deployable static site into ``dist/``.

Copies exactly the web assets listed in the README "Deployment" section from
the repository root into ``dist/`` (replacing any previous output), so the
folder can be uploaded to the Apache document root as-is. Files are copied
verbatim: no minification step exists to drift out of sync with the sources,
and Apache's ``mod_deflate`` rules already compress text assets in transit.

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


def deployable_files(root):
    """Yield every deployable path relative to the site root."""
    yield from ROOT_FILES
    for directory in DIRECTORIES:
        for dirpath, dirnames, filenames in os.walk(os.path.join(root, directory)):
            dirnames[:] = [name for name in dirnames if name != "__pycache__"]
            for name in sorted(filenames):
                if name in (".DS_Store", "Thumbs.db", "desktop.ini"):
                    continue
                yield os.path.relpath(
                    os.path.join(dirpath, name), root
                ).replace(os.sep, "/")


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(script_dir)
    dist = os.path.join(root, "dist")

    # Refuse to delete anything that is not the dist folder inside the repo.
    if os.path.basename(os.path.abspath(dist)) != "dist" or (
        os.path.dirname(os.path.abspath(dist)) != os.path.abspath(root)
    ):
        print("refusing to replace an unexpected output path:", dist)
        return 1

    relatives = list(deployable_files(root))
    missing = [
        rel for rel in relatives
        if not os.path.isfile(os.path.join(root, *rel.split("/")))
    ]
    if missing:
        print("deployable file(s) missing from the repository:")
        for rel in missing:
            print(f"  {rel}")
        return 1

    if os.path.isdir(dist):
        for entry in os.scandir(dist):
            if entry.is_dir(follow_symlinks=False):
                shutil.rmtree(entry.path)
            else:
                os.unlink(entry.path)
    total_bytes = 0
    for rel in relatives:
        source = os.path.join(root, *rel.split("/"))
        target = os.path.join(dist, *rel.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(source, target)
        total_bytes += os.path.getsize(target)

    print(f"wrote {len(relatives)} file(s) ({total_bytes} bytes) to dist/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
