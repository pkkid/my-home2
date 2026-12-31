#!/usr/bin/env python3
"""Fails if anything that would be pushed or published could reveal the address.

    pipeline/privacy_check.py [extra paths...]
    some-command-that-prints-terms | pipeline/privacy_check.py --terms [extra paths...]

Checks every file git would track, plus any extra paths (such as build/online), for: where the house is, written as
numbers, street addresses, a state with a ZIP code, listing links, GPS metadata, coordinate strings, and reference
files. Where the house is comes from the owner's videos each time. It is never stored or printed.
The owner keeps no list of private words. With --terms, more words come in through stdin, one per line.
Matches are reported by file and rule only, so the output is safe to share.
"""
import json, multiprocessing, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
extras = [a for a in sys.argv[1:] if a != "--terms"]
terms = []
if "--terms" in sys.argv:
    terms = [t.strip().lower() for t in sys.stdin.read().splitlines() if len(t.strip()) > 3]
    if not terms:
        sys.exit("privacy check: no search terms on stdin, refusing to pass")


def places():
    """Where the videos were filmed. Without them the check would be blind, so it refuses to pass."""
    found = set()
    for video in sorted((ROOT / "reference").glob("video-*.mp4")):
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=location", "-of", "json", video],
                             capture_output=True, text=True, check=True).stdout
        at = re.match(r"([+-]\d+\.\d+)([+-]\d+\.\d+)", json.loads(out)["format"].get("tags", {}).get("location", ""))
        if at:
            found.add((abs(float(at[1])), abs(float(at[2]))))
    if not found:
        sys.exit("privacy check: no location in reference/video-*.mp4 to compare with, refusing to pass")
    return found


HOUSE = places()

names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT,
                       capture_output=True, text=True, check=True).stdout.split("\0")
files = [ROOT / n for n in names if n]
for extra in extras:
    files += [f for f in pathlib.Path(extra).rglob("*") if f.is_file()]

LISTING = re.compile(rb"(redfin|zillow|realtor|trulia)\.com/[a-z]", re.I)
COORDS = re.compile(rb"[+-]\d{2}\.\d{4,}[+-]\d{3}\.\d{4,}")
NUMBER = re.compile(rb"(?<![\d.])\d{2,3}\.\d{2,}")
STREET = re.compile(rb"(?<![\w.#-])\d{1,5} (?:[NSEW]\.? )?(?:[A-Z][a-z]+ ){1,3}(?:Street|St|Road|Rd|Lane|Ln|Drive|Dr|Avenue|Ave"
                    rb"|Court|Ct|Circle|Cir|Way|Place|Pl|Terrace|Boulevard|Blvd|Trail|Hill)\b")
ZIP = re.compile(rb"\b(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]"
                 rb"|W[AIVY]),? \d{5}(?:-\d{4})?\b")
GPS = (b"GPSLatitude", b"GPSLongitude", b"exif:GPS", b"\xa9xyz")


def near(data):
    """Whether both numbers of the house stand close together, within about a kilometer of the real place."""
    seen = [(m.start(), float(m[0])) for m in NUMBER.finditer(data)]
    for lat, lon in HOUSE:
        lats = [i for i, x in seen if abs(x - lat) < 0.01]
        lons = [i for i, x in seen if abs(x - lon) < 0.01]
        if any(abs(a - b) < 200 for a in lats for b in lons):
            return True
    return False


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
    if near(data):
        problems.append((rel, "where the house is"))
    if STREET.search(data):
        problems.append((rel, "street address"))
    if ZIP.search(data):
        problems.append((rel, "state and ZIP code"))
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
print(f"privacy check: {len(files)} files, {len(problems)} problems")
sys.exit(1 if problems else 0)
