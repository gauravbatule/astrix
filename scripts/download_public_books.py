import json
import re
from pathlib import Path

import requests


BASE_DIR = Path(__file__).resolve().parents[1]
MANIFEST_PATH = BASE_DIR / "data" / "book_sources.json"
BOOKS_DIR = BASE_DIR / "data" / "books"


def slugify(value: str) -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_") or "book"


def main() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Missing manifest: {MANIFEST_PATH}")

    with MANIFEST_PATH.open("r", encoding="utf-8") as f:
        sources = json.load(f)

    BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({
        "User-Agent": "AstrixRAGBookFetcher/1.0 (+local-script)"
    })

    downloaded = 0
    skipped = 0
    failed = 0

    for entry in sources:
        if not entry.get("download_allowed"):
            skipped += 1
            continue

        url = (entry.get("url") or "").strip()
        if not url:
            skipped += 1
            continue

        category = slugify(entry.get("category", "misc"))
        title = slugify(entry.get("title", "book"))
        output_path = BOOKS_DIR / f"{category}__{title}.pdf"

        if output_path.exists() and output_path.stat().st_size > 0:
            print(f"SKIP (exists): {output_path.name}")
            skipped += 1
            continue

        try:
            print(f"Downloading: {entry.get('title')} -> {output_path.name}")
            with session.get(url, stream=True, timeout=60) as resp:
                resp.raise_for_status()
                with output_path.open("wb") as out:
                    for chunk in resp.iter_content(chunk_size=1024 * 64):
                        if chunk:
                            out.write(chunk)
            downloaded += 1
        except Exception as exc:
            failed += 1
            if output_path.exists():
                output_path.unlink(missing_ok=True)
            print(f"FAILED: {entry.get('title')} ({exc})")

    print(
        f"\nDone. Downloaded={downloaded} Skipped={skipped} Failed={failed}. "
        f"Books dir: {BOOKS_DIR}"
    )


if __name__ == "__main__":
    main()
