#!/usr/bin/env python3
"""Fails if anything that would be pushed or published could reveal the address.

The search terms are never stored in the repo. Pipe them in, one per line:

    some-command-that-prints-terms | pipeline/privacy_check.py [extra paths...]

Checks every file git would track, plus any extra paths (such as web/dist), for:
the terms, listing links, GPS metadata, coordinate strings, and reference files.
Matches are reported by file and rule only, so the output is safe to share.
"""
import multiprocessing, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
terms = [t.strip().lower() for t in sys.stdin.read().splitlines() if len(t.strip()) > 3]
if not terms:
    sys.exit("privacy check: no search terms on stdin, refusing to pass")

names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT,
                       capture_output=True, text=True, check=True).stdout.split("\0")
files = [ROOT / n for n in names if n]
for extra in sys.argv[1:]:
    files += [f for f in pathlib.Path(extra).rglob("*") if f.is_file()]

LISTING = re.compile(rb"(redfin|zillow|realtor|trulia)\.com/[a-z]", re.I)
COORDS = re.compile(rb"[+-]\d{2}\.\d{4,}[+-]\d{3}\.\d{4,}")
GPS = (b"GPSLatitude", b"GPSLongitude", b"exif:GPS", b"\xa9xyz")


def look(f):
    """What is wrong with one file."""
    if not f.is_file():
        return []
    problems = []
    rel = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
    data = f.read_bytes()
    low = data.lower()
    name = str(rel).lower()
    for i, t in enumerate(terms):
        variants = {t, t.replace(" ", "-"), t.replace(" ", "+"), t.replace(" ", "%20"), t.replace(" ", "_")}
        if any(v.encode() in low or v in name for v in variants):
            problems.append((rel, f"address term {i + 1}"))
    if LISTING.search(data):
        problems.append((rel, "listing link"))
    if f.suffix not in {".bin", ".glb", ".ktx2", ".blend"} and COORDS.search(data):
        problems.append((rel, "coordinates"))
    if any(g in data for g in GPS) and f.name != pathlib.Path(__file__).name:
        problems.append((rel, "GPS metadata"))
    if str(rel).startswith("reference/"):
        problems.append((rel, "private reference file"))
    return problems


# Forked, so that the terms stay in memory. An error in one file stops the check instead of passing it.
with multiprocessing.get_context("fork").Pool(6) as pool:
    problems = [p for found in pool.imap(look, files, chunksize=8) for p in found]

for rel, why in problems:
    print(f"BLOCKED  {rel}: {why}")
print(f"privacy check: {len(files)} files, {len(terms)} terms, {len(problems)} problems")
sys.exit(1 if problems else 0)
