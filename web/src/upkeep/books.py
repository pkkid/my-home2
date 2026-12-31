"""The openings of old books that visitors can read in the house, all in the public domain. Reads the plain texts of Project Gutenberg from a folder (pg<number>.txt) and writes web/src/upkeep/books.json.
Run from the repo: python3 web/src/upkeep/books.py <folder>"""
import json, re, sys
from pathlib import Path
WORDS = 1500      # about so many of each, up to the end of a paragraph
SHORT = {"walden": 1000, "whale": 1200}
LEAVE_OUT = [(", and alternating from week to week between cocaine and ambition, the drowsiness of the drug, and the fierce energy of his own keen nature", ""), ("He had risen out of his drug-created dreams and was hot", "He was hot")]      # a family plays this
BOOKS = [("alice", 11, "Alice's Adventures in Wonderland", "Lewis Carroll", "Alice was beginning to get very tired"), ("holmes", 1661, "A Scandal in Bohemia", "Arthur Conan Doyle", "To Sherlock Holmes she is always"), ("time", 35, "The Time Machine", "H. G. Wells", "The Time Traveller (for so it will"), ("whale", 2701, "Moby-Dick", "Herman Melville", "Call me Ishmael."),
         ("pride", 1342, "Pride and Prejudice", "Jane Austen", "It is a truth universally"), ("walden", 205, "Walden", "Henry David Thoreau", "When I wrote the following pages"), ("oz", 55, "The Wonderful Wizard of Oz", "L. Frank Baum", "Dorothy lived in the midst"), ("island", 120, "Treasure Island", "Robert Louis Stevenson", "Squire Trelawney, Dr. Livesey, and the"), ("garden", 113, "The Secret Garden", "Frances Hodgson Burnett", "When Mary Lennox was sent"), ("monster", 84, "Frankenstein", "Mary Shelley", "You will rejoice to hear")]
out = {}
for key, nr, title, author, first in BOOKS:
    t = Path(sys.argv[1], f"pg{nr}.txt").read_text("utf-8-sig").replace("\r", ""); flat = re.sub(r"[ \n]+", " ", first); m = re.search(re.escape(flat).replace(r"\ ", r"\s+"), t, re.I)
    assert m, title
    t = re.sub(r"\[Illustration.*?\]", "", t[m.start():m.start() + 30000], flags=re.S); paras, n = [], 0
    for p in re.split(r"\n\s*\n", t):
        p = re.sub(r"\s+", " ", p).strip().replace("—”", "...”").replace("—", ", ").replace(" ,", ",").replace(",,", ",").replace(", ,", ",")
        for a, b in LEAVE_OUT: p = p.replace(a, b)
        p = re.sub(r"(take possession) before \w+", r"\1 in the autumn", p)
        if not p or re.fullmatch(r"[*\]\s]+", p): continue
        if re.match(r"(CHAPTER|Chapter|Letter \d|II\.?$|\d$)", p): break
        paras.append(re.sub(r"_([^_]+)_", r"\1", p)); n += len(p.split())
        if n > SHORT.get(key, WORDS): break
    out[key] = {"title": title, "author": author, "text": paras}; print(key, n, len(paras), paras[0][:70], "...", paras[-1][-60:])
Path(__file__).with_name("books.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n")
