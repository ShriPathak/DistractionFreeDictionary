#!/usr/bin/env python3
"""Builds the dictionary data files into ./site/data.

Usage: build.py SRC_DIR OUT_DIR
SRC_DIR holds the unpacked npm packages, one folder each:
  wn/   wordnet-db            (Princeton WordNet)
  defs/ @langle/en-defs       (Wiktionary definitions, CC BY-SA 4.0)
  hi/   @langle/en-hi         (Wiktionary Hindi translations, CC BY-SA 4.0)
  web/  websters-english-dictionary (Webster 1913, public domain)
  lex/  wink-lexicon          (irregular word forms, MIT)
"""
import glob, json, os, re, sys, unicodedata
from collections import defaultdict

src, out = sys.argv[1], sys.argv[2]
POS = {"noun": "noun", "verb": "verb", "adj": "adjective", "adv": "adverb"}

def key(w):
    return re.sub(r"\s+", " ", w.replace("_", " ").replace("’", "'")).strip().lower()

def load(folder):
    d = {}
    for f in sorted(glob.glob(f"{src}/{folder}/package/dict-*.json")):
        d.update(json.load(open(f, encoding="utf-8")))
    return d

def tidy(s, limit=220):
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return s

# Words the other sources skip or explain badly.
BASIC = {
 "the": ("article", "Points to a particular person or thing already known or mentioned."),
 "a": ("article", "Used before a noun to mean one, or any one, of its kind."),
 "an": ("article", "The form of 'a' used before a vowel sound."),
 "of": ("preposition", "Belonging to, made from, or connected with."),
 "and": ("conjunction", "Joins words or ideas; also, in addition."),
 "or": ("conjunction", "Introduces another choice."),
 "but": ("conjunction", "Yet; on the other hand; except."),
 "nor": ("conjunction", "And not either; used after 'neither' or another negative."),
 "if": ("conjunction", "On the condition that; whether."),
 "although": ("conjunction", "In spite of the fact that; though."),
 "albeit": ("conjunction", "Although; even though."),
 "because": ("conjunction", "For the reason that."),
 "unless": ("conjunction", "Except if."),
 "whereas": ("conjunction", "While on the other hand; in contrast."),
 "lest": ("conjunction", "For fear that; so that something does not happen."),
 "whom": ("pronoun", "The form of 'who' used as the object of a verb or preposition."),
 "whose": ("pronoun", "Belonging to whom or to which."),
 "which": ("pronoun", "What one or ones; also refers back to something just mentioned."),
 "would": ("verb", "Past of 'will'; used for imagined situations, polite requests and past habits."),
 "should": ("verb", "Used to say what is right, advisable or expected."),
 "with": ("preposition", "In the company of; using; having."),
 "without": ("preposition", "Not having, using or accompanied by."),
 "from": ("preposition", "Starting at; coming out of."),
 "upon": ("preposition", "On; immediately after."),
 "amid": ("preposition", "In the middle of; surrounded by."),
 "among": ("preposition", "In the middle of a group; one of."),
 "betwixt": ("preposition", "Between (old-fashioned)."),
 "despite": ("preposition", "Without being affected by; in spite of."),
 "toward": ("preposition", "In the direction of."),
 "towards": ("preposition", "In the direction of."),
 "quoth": ("verb", "Said (old-fashioned), as in 'quoth he'."),
 "thou": ("pronoun", "You (old form, one person, as the subject)."),
 "thee": ("pronoun", "You (old form, one person, as the object)."),
 "thy": ("determiner", "Your (old form)."),
 "thine": ("pronoun", "Yours; your (old form)."),
 "hath": ("verb", "Has (old form)."),
 "doth": ("verb", "Does (old form)."),
}

english = defaultdict(list)  # key -> [[part of speech, meaning]]

# 1. WordNet: senses are listed most common first; order parts of speech by use.
uses = defaultdict(int)
tagpos = {"1": "noun", "2": "verb", "3": "adj", "4": "adv", "5": "adj"}
for line in open(f"{src}/wn/package/dict/index.sense"):
    sk, _, _, n = line.split()
    lemma, rest = sk.split("%")
    uses[(lemma, tagpos[rest[0]])] += int(n)
wn = defaultdict(list)
for p in POS:
    glosses = {}
    for line in open(f"{src}/wn/package/dict/data.{p}", encoding="latin-1"):
        if line.startswith("  "):
            continue
        off, gloss = line.split(" ", 1)[0], line.split("|", 1)[1]
        glosses[off] = gloss.split('; "')[0].strip().rstrip(";")
    for line in open(f"{src}/wn/package/dict/index.{p}"):
        if line.startswith("  "):
            continue
        f = line.split()
        lemma, count = f[0], int(f[2])
        offs = f[-count:]
        wn[key(lemma)].append((uses[(lemma, p)], len(offs), p, [glosses[o] for o in offs]))
for w, groups in wn.items():
    groups.sort(key=lambda g: (-g[0], -g[1]))
    for i, (_, _, p, gl) in enumerate(groups):
        for g in gl[: 3 if i == 0 else 2]:
            english[w].append([POS[p], tidy(g[0].upper() + g[1:])])
in_wordnet = set(english)

# 2. Wiktionary for words WordNet lacks.
for w, senses in load("defs").items():
    k = key(w)
    if k not in english:
        english[k] = [[s[0], tidy(s[1])] for s in senses[:4]]

# Irregular forms (went -> go, mice -> mouse).
forms = defaultdict(set)
for name in ("noun", "verb", "adjective"):
    text = open(f"{src}/lex/package/src/wn-{name}-exceptions.js", encoding="utf-8").read()
    words = dict(re.findall(r"^const (\w+) = '([^'\n]*)';", text, re.M))
    for a, b in re.findall(r"""^exceptions(?:\.|\[\s*')([^=\]']+?)(?:'\s*\])? = ([^;\n]+);""", text, re.M):
        for ref in re.findall(r"\w+", b):
            if ref in words and key(a) != key(words[ref]):
                forms[key(a)].add(key(words[ref]))

# 3. Webster 1913 for old and literary words still missing.
wpos = {}
for w, text in json.load(open(f"{src}/web/package/dictionary.json", encoding="utf-8")).items():
    k = key(w)
    if k in english or k in forms or not text:
        continue
    parts = []
    for para in re.split(r"\n+|(?:^|(?<=\. ))\d+\. ", text):
        para = re.sub(r"^\([a-z]\)\s*", "", para.strip())
        if len(para) < 8 or re.match(r"(See |Note:|Syn\.|\[Obs|imp\.|p\. p\.|p\. pr\.|pl\. |obs\. |of )", para):
            continue
        first = re.split(r"(?<=[a-z\)\]][.;]) (?=[A-Z\"])", para)[0]
        parts.append(["", tidy(first, 160)])
        break
    if parts:
        english[k] = parts

for w, (p, meaning) in BASIC.items():
    english[w] = [[p, meaning]] + [s for s in english.get(w, []) if w in in_wordnet][:2]

# Hindi meanings, and the reverse (Hindi word -> English words).
def hkey(s):
    s = unicodedata.normalize("NFD", s)
    s = s.replace("\u093c", "").replace("\u200c", "").replace("\u200d", "").replace("\u0901", "\u0902")
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip(" ।.!?")

hindi = {}
reverse = defaultdict(dict)  # hindi key -> {english: (rank, pos, gloss)}
popularity = {w: sum(g[0] for g in groups) for w, groups in wn.items()}
raw = load("hi")
raw.update(json.load(open(f"{src}/hi/package/capital.json", encoding="utf-8")))
for word, entry in raw.items():
    senses = entry[0]
    k = key(word)
    hindi.setdefault(k, [[s[0], s[1]] for s in senses[:5]])
    for i, s in enumerate(senses):
        for term in re.split(r"[,;/।|]", re.sub(r"\([^)]*\)", "", s[1])):
            h = hkey(term)
            if not h or not re.search(r"[\u0900-\u097f]", h):
                continue
            gloss = s[2] if len(s) > 2 else ""
            if not gloss:
                same = [m for p, m in english.get(k, []) if p == s[0]] or [m for _, m in english.get(k, [])]
                gloss = same[0] if same else ""
            # everyday single words first, then words whose main sense this is
            rank = (" " in k, word[:1].isupper(), i > 1, -popularity.get(k, 0), len(k))
            if k not in reverse[h] or rank < reverse[h][k][0]:
                reverse[h][k] = (rank, s[0], tidy(gloss, 140))
rev = {h: [[w, v[1], v[2]] for w, v in sorted(m.items(), key=lambda x: x[1][0])[:6]] for h, m in reverse.items()}

def shard_en(w):
    return w[0] if "a" <= w[0] <= "z" else "_"

def shard_hi(w):
    return format(ord(w[0]), "04x")

os.makedirs(out, exist_ok=True)
files = []
def dump(name, obj):
    with open(f"{out}/{name}.json", "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    files.append(f"data/{name}.json")

shards = defaultdict(lambda: {"en": {}, "hi": {}})
for w, v in english.items():
    if w:
        shards[shard_en(w)]["en"][w] = v
for w, v in hindi.items():
    if w:
        shards[shard_en(w)]["hi"][w] = v
for s, v in sorted(shards.items()):
    dump(f"en-{s}", v)
hshards = defaultdict(dict)
for w, v in rev.items():
    s = shard_hi(w) if "\u0900" <= w[0] <= "\u097f" else "_"
    hshards[s][w] = v
for s, v in sorted(hshards.items()):
    dump(f"hi-{s}", v)
dump("forms", {k: sorted(v) for k, v in forms.items()})
json.dump(files, open(f"{out}/files.json", "w"))
print(len(english), "English,", len(hindi), "with Hindi,", len(rev), "Hindi words,", len(forms), "forms,", len(files), "files")
