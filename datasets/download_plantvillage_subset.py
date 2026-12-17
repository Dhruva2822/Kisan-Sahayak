"""Download a balanced stratified subset of PlantVillage raw/color images from the local git tree."""

import argparse
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote

import httpx

ROOT_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = ROOT_DIR / "datasets" / "plant_village"
RAW_BASE_URL = "https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/"


def list_tree_images() -> dict[str, list[str]]:
    proc = subprocess.run(
        ["git", "-C", str(REPO_DIR), "ls-tree", "-r", "--name-only", "HEAD", "--", "raw/color"],
        capture_output=True,
        text=True,
        check=True,
    )
    by_class: dict[str, list[str]] = defaultdict(list)
    for line in proc.stdout.splitlines():
        rel = line.strip()
        if not rel.startswith("raw/color/"):
            continue
        parts = rel.split("/")
        if len(parts) >= 4:
            cls_name = parts[2]
            if rel.lower().endswith((".jpg", ".jpeg", ".png")):
                by_class[cls_name].append(rel)
    return by_class


def download_one(client: httpx.Client, rel_path: str) -> bool:
    target = REPO_DIR / rel_path
    if target.exists() and target.stat().st_size > 0:
        return True
    target.parent.mkdir(parents=True, exist_ok=True)
    url = RAW_BASE_URL + quote(rel_path, safe="/")
    for _ in range(3):
        try:
            resp = client.get(url, timeout=20.0)
            if resp.status_code == 200 and len(resp.content) > 500:
                target.write_bytes(resp.content)
                return True
        except Exception:
            pass
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-class", type=int, default=200)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    by_class = list_tree_images()
    selected: list[str] = []
    for cls_name in sorted(by_class.keys()):
        selected.extend(sorted(by_class[cls_name])[: args.per_class])

    print(f"Downloading up to {args.per_class}/class across {len(by_class)} classes ({len(selected)} images total)...")
    ok = 0
    failed = 0
    limits = httpx.Limits(max_connections=args.workers, max_keepalive_connections=args.workers)
    with httpx.Client(limits=limits, follow_redirects=True) as client:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(download_one, client, rel) for rel in selected]
            for idx, fut in enumerate(as_completed(futures), 1):
                if fut.result():
                    ok += 1
                else:
                    failed += 1
                if idx % 500 == 0 or idx == len(selected):
                    print(f"Progress: {idx}/{len(selected)} (ok={ok}, failed={failed})")
    print(f"Finished: {ok} downloaded, {failed} failed.")


if __name__ == "__main__":
    main()
