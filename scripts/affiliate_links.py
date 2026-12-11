"""Build the 'Shop the story' block for each reel from affiliate/products.json.

Usage:  python scripts/affiliate_links.py <associates-tag> [job_id ...]
Prints a ready-to-paste description block per reel (amazon.in search links carrying the tag).
"""
import json
import sys
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "affiliate" / "products.json").read_text())


def link(query: str, tag: str) -> str:
    return "https://www.amazon.in/s?" + urlencode({"k": query, "tag": tag})


def block(job_id: str, tag: str) -> str:
    reel = DATA["reels"][job_id]
    lines = ["🛒 Shop the story:"]
    lines += [f"• {name}: {link(q, tag)}" for name, q in reel["items"]]
    lines.append(DATA["disclosure"])
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    tag = sys.argv[1]
    ids = sys.argv[2:] or sorted(DATA["reels"])
    for jid in ids:
        print(f"## {jid} — {DATA['reels'][jid]['title']}\n{block(jid, tag)}\n")
