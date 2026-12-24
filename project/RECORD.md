# Project record

Written 24 December 2026, matching the app at commit `5aedcdf` (cache version `dictionary-v4`).
Live at https://shripathak.github.io/DistractionFreeDictionary/

## What it is for

A dictionary to use while reading a physical book. The original requirements:

1. It works on a phone.
2. It can be shared with other people who have a phone.
3. While it is open, the phone does not lock itself.
4. The screen is free of distraction: a place to type a word, then its meaning, and nothing else.

"Phone" means iPhone or Android. The owner has tested it on both and it works.

Keep every change true to requirement 4. The owner likes to see a change in look or
behaviour (screenshots are fine) and approve it before it goes live.

## Decisions and reasons

| Decision | Reason |
| --- | --- |
| Web app added to the Home Screen, not an App Store app | Shared by sending a link; no store approval |
| English and Hindi, and words can be typed in either | Asked for by the owner |
| Works offline after the first download | So it works anywhere you read |
| Hosted on GitHub Pages from a public repository | Chosen over Netlify Drop; free, one link to share |
| English meanings above Hindi ones | Asked for by the owner |
| "Book page" look (warm paper, book typeface, numbered senses) | Chosen over "Clean" and "Centred"; see `designs/` |
| Up to four quiet word suggestions, and "Did you mean" for misspellings | Spelling was hard while typing. Chosen over showing help only for misspellings, or using the iPhone's own autocorrect (which may change unusual or old words) |
| Credits kept in the repository, not on screen | Requirement 4 |

## How it works

| File | Job |
| --- | --- |
| `index.html` | The one screen: an input, a results area, and all the styling (light and dark follow the phone) |
| `app.js` | Lookup, spelling help, keeping the screen on |
| `sw.js` | Offline copy of the app and word data |
| `manifest.webmanifest`, `icon-*.png` | Home Screen name and icon |
| `data/` | Word data (about 46 MB uncompressed) |
| `CREDITS.txt`, `*-LICENSE.txt` | Required credits for the word sources |
| `project/` | This record, the data build scripts and design pictures. The app never loads it |

**Screen:** blank apart from the cursor. Tapping anywhere on the blank screen opens the keyboard.
Suggestions appear 0.12 s after typing and the meaning 0.9 s after, or at once on Search.
Long words shrink to fit. Tapping the box again selects the old word so you can type over it.

**Screen stays on:** `app.js` requests a screen wake lock, and asks again on each tap and
whenever the app comes back into view. From the iPhone Home Screen this needs iOS 18.4 or later.

**English lookup:** the exact word, plus its base form for irregular words (`data/forms.json`);
if neither exists, common endings are removed (running, run); hyphenated words are also tried
with a space or joined.

**Hindi lookup:** Hindi words lead to English words with short English glosses. Spelling marks
are normalised and common plural and case endings are tried.

**Spelling help:** `data/words-en.json` and `words-hi.json` list headwords, most common first.
While typing, words starting with the typed letters are shown. If a search finds nothing,
the closest spellings are offered (three letters or more).

**Data layout:** `en-<first letter>.json` holds `{"en": {word: [[part of speech, meaning]]},
"hi": {word: [[part of speech, Hindi]]}}`. `hi-<first character code>.json` holds
`{Hindi word: [[English word, part of speech, gloss]]}`. `files.json` lists every data file
to save for offline use.

## Publishing a change

1. Edit the files on a branch.
2. Test with `python3 -m http.server` from the repository root (offline mode works on localhost).
   Try an English word, a Hindi word, a misspelling, dark mode, and an update from the old version.
3. Raise `VERSION` in `sw.js` (for example `dictionary-v5`). Without this, phones keep the old app.
4. Merge into `main`. GitHub Pages publishes it within a few minutes.
5. On a phone: open the app online, wait a few seconds, close it fully and open it again.

A new app file must also be added to `SHELL` in `sw.js`.

### Trap: changing the word data

`sw.js` copies data files saved by an earlier version instead of downloading them again.
Raising `VERSION` alone therefore does **not** update changed word data on phones that
already have the app. A data change must also change `sw.js` or the data file names, for
example by moving the data to a new folder (`data2/`) and updating `app.js`, `sw.js`,
`files.json` and the build scripts to match. Test the update from the old version.

## Rebuilding the word data

Checked on 24 December 2026: these steps reproduce every file in `data/` byte for byte
(Python 3.13, `wordfreq` 3.1.1).

```sh
# from the repository root
SRC=$(mktemp -d)
for p in wn:wordnet-db@3.1.14 defs:@langle/en-defs@2026.1223.0 hi:@langle/en-hi@2026.1223.1 \
         web:websters-english-dictionary@2.0.0 lex:wink-lexicon@2.2.0; do
  mkdir "$SRC/${p%%:*}"
  tar xzf "$SRC/$(npm pack "${p#*:}" --pack-destination "$SRC" --silent)" -C "$SRC/${p%%:*}"
done
python3 -m venv "$SRC/venv" && "$SRC/venv/bin/pip" install wordfreq==3.1.1
python3 project/build.py "$SRC" data
"$SRC/venv/bin/python" project/build_words.py
git status   # no changes means the data matches
```

Run `build.py` first: it rewrites `files.json`, and `build_words.py` then adds the two word lists.
Neither script deletes old files.

The short hand-written meanings for basic and old words are the `BASIC` list in `build.py`.
The sources are described in `CREDITS.txt`. If a package version can no longer be downloaded,
the files in `data/` are the only copy of that content, so do not delete them.

## Known limits

- Some Hindi meanings were written by AI and can be rough.
- There is no separate Hindi dictionary: Hindi words come from reversing the English to Hindi
  list, so some, especially literary ones, are missing.
- On Android, open the same link in Chrome and choose Add to Home screen. Battery Saver may stop the
  screen staying on.
- A new user should open it on Wi-Fi and leave it for a few minutes so the words download.
- Everything in this repository is public. Do not add anything private.
