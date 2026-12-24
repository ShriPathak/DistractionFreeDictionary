#!/usr/bin/env python3
"""Writes data/words-en.json and data/words-hi.json (headwords, most common first)
for spelling help, and lists them in data/files.json.

Usage (from the app folder, needs `pip install wordfreq`): build_words.py
"""
import glob, json, re
from wordfreq import get_frequency_dict

def write(lang, words):
    freq = get_frequency_dict(lang, wordlist="best")
    ordered = sorted(words, key=lambda w: (-freq.get(w, 0), len(w), w))
    with open(f"data/words-{lang}.json", "w", encoding="utf-8") as fh:
        json.dump(ordered, fh, ensure_ascii=False, separators=(",", ":"))
    print(lang, len(ordered))

en, hi = set(), set()
for f in glob.glob("data/en-*.json"):
    d = json.load(open(f, encoding="utf-8"))
    en.update(d["en"], d["hi"])
freq = get_frequency_dict("en", wordlist="best")
# common inflected forms too (running, children), so their spelling is helped as well
en.update(w for w in json.load(open("data/forms.json", encoding="utf-8")) if w in freq)
for f in glob.glob("data/hi-*.json"):
    hi.update(json.load(open(f, encoding="utf-8")))
write("en", [w for w in en if re.fullmatch(r"[a-z][a-z'-]+", w)])
write("hi", [w for w in hi if re.fullmatch(r"[\u0900-\u0963\u0970-\u097f]{2,}", w)])

files = json.load(open("data/files.json"))
files += [f for f in ("data/words-en.json", "data/words-hi.json") if f not in files]
json.dump(files, open("data/files.json", "w"))
