#!/usr/bin/env python3
"""Print absolute qBittorrent file paths that are not yet complete (progress < 1)."""
from __future__ import annotations

import json
import sys
import urllib.request


def fetch(path: str):
    with urllib.request.urlopen("http://127.0.0.1:8085" + path, timeout=30) as response:
        return json.loads(response.read())


def main() -> int:
    skip: set[str] = set()
    try:
        torrents = fetch("/api/v2/torrents/info?category=nsfw")
        for torrent in torrents:
            save = (torrent.get("save_path") or "").rstrip("/")
            torrent_hash = torrent.get("hash") or ""
            progress = float(torrent.get("progress") or 0)
            if not save or not torrent_hash or progress >= 1:
                continue
            # Torrents whose files are gone write nothing; fetching their file
            # lists (~1000 of them) on every completion pinned qBittorrent's CPU.
            if torrent.get("state") in ("missingFiles", "error"):
                continue
            try:
                files = fetch("/api/v2/torrents/files?hash=" + torrent_hash)
            except Exception:
                content = torrent.get("content_path") or save
                if content:
                    skip.add(content)
                continue
            for item in files:
                if float(item.get("progress") or 0) >= 1:
                    continue
                name = (item.get("name") or "").lstrip("/")
                if name:
                    skip.add(f"{save}/{name}")
            content = torrent.get("content_path") or ""
            if content:
                skip.add(content)
    except Exception as exc:
        print(f"warn: could not load incomplete qB files, skip-list empty: {exc}", file=sys.stderr)
        return 0

    sys.stdout.write("\n".join(sorted(skip)))
    if skip:
        sys.stdout.write("\n")
    print(f"incomplete_skip_paths={len(skip)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
