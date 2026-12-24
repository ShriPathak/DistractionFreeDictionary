'use strict';
const q = document.getElementById('q');
const out = document.getElementById('out');
const cache = new Map();

/* ---- keep the screen on ---- */
let lock = null;
let asking = false;
async function stayAwake() {
  if (asking || !('wakeLock' in navigator) || document.visibilityState !== 'visible') return;
  if (lock && !lock.released) return;
  asking = true;
  try { lock = await navigator.wakeLock.request('screen'); }
  catch (e) { /* refused for now; the next tap tries again */ }
  asking = false;
}
// iOS drops the lock whenever the app is hidden, and may want a tap first.
document.addEventListener('visibilitychange', stayAwake);
window.addEventListener('pageshow', stayAwake);
for (const type of ['pointerdown', 'touchend', 'click', 'keydown'])
  document.addEventListener(type, stayAwake, { passive: true });
stayAwake();

/* ---- data ---- */
function load(name) {
  if (!cache.has(name)) {
    const p = fetch(`data/${name}.json`).then(r => {
      if (r.status === 404) return {};
      if (!r.ok) throw new Error(r.status);
      return r.json();
    });
    p.catch(() => cache.delete(name));
    cache.set(name, p);
  }
  return cache.get(name);
}
const own = (o, k) => (Object.prototype.hasOwnProperty.call(o, k) ? o[k] : undefined);
const enShard = w => (/^[a-z]/.test(w) ? w[0] : '_');
async function english(word) {
  const shard = await load(`en-${enShard(word)}`);
  const en = own(shard.en || {}, word);
  const hi = own(shard.hi || {}, word);
  return en || hi ? { word, en: en || [], hi: hi || [] } : null;
}

/* ---- English: find the word, or the word it comes from ---- */
function stems(w) {
  const found = [];
  const rules = [[/ies$/, 'y'], [/ied$/, 'y'], [/ier$/, 'y'], [/iest$/, 'y'], [/ily$/, 'y'],
    [/es$/, ''], [/s$/, ''], [/ed$/, ''], [/ed$/, 'e'], [/ing$/, ''], [/ing$/, 'e'],
    [/er$/, ''], [/er$/, 'e'], [/est$/, ''], [/est$/, 'e'], [/ly$/, ''], [/'s$/, ''], [/s'$/, 's']];
  for (const [end, put] of rules) {
    if (!end.test(w)) continue;
    const s = w.replace(end, put);
    if (s.length < 2) continue;
    found.push(s);
    // stopped -> stop, running -> run
    if (put === '' && /([b-df-hj-np-tv-z])\1$/.test(s)) found.unshift(s.slice(0, -1));
  }
  return found;
}
async function lookupEnglish(word) {
  const results = [];
  const seen = new Set();
  async function add(w) {
    if (seen.has(w)) return false;
    seen.add(w);
    const r = await english(w);
    if (r) results.push(r);
    return !!r;
  }
  const exact = await add(word);
  const irregular = own(await load('forms'), word) || [];
  for (const base of irregular) await add(base);
  if (!exact && !irregular.length) {
    for (const s of stems(word)) if (await add(s)) break;
  }
  if (!results.length && word.includes('-')) {
    await add(word.replace(/-/g, ' ')) || await add(word.replace(/-/g, ''));
  }
  return results;
}

/* ---- Hindi ---- */
const hindiKey = s => s.normalize('NFD').replace(/[\u093c\u200c\u200d]/g, '').replace(/\u0901/g, '\u0902')
  .normalize('NFC').replace(/\s+/g, ' ').replace(/^[ ।.!?]+|[ ।.!?]+$/g, '');
async function hindi(word) {
  const first = word.charCodeAt(0);
  if (first < 0x900 || first > 0x97f) return null;
  const shard = await load(`hi-${first.toString(16).padStart(4, '0')}`);
  return own(shard, word) || null;
}
async function lookupHindi(text) {
  const word = hindiKey(text);
  // common plural and case endings, tried only when the word itself is missing
  const rules = [[/$/, ''], [/ियों$/, 'ी'], [/ियाँ$|ियां$/, 'ी'], [/ओं$/, ''], [/ों$/, 'ा'], [/ों$/, ''],
    [/एं$|एँ$/, ''], [/ें$/, ''], [/े$/, 'ा'], [/ीं$/, 'ी']];
  for (const [end, put] of rules) {
    if (!end.test(word)) continue;
    const w = word.replace(end, put);
    const found = w && await hindi(w);
    if (found) return { word: w, senses: found };
  }
  return null;
}

/* ---- screen ---- */
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function group(senses) {
  const byPos = new Map();
  for (const [pos, meaning] of senses) byPos.set(pos, [...(byPos.get(pos) || []), meaning]);
  return byPos;
}
// Long words get smaller type so the whole word stays on screen.
function fit() {
  q.style.fontSize = '';
  const room = q.clientWidth - 24; // the clear button
  if (q.scrollWidth <= room) return;
  q.style.fontSize = `${Math.max(22, Math.floor(40 * room / q.scrollWidth))}px`;
}
let turn = 0;
async function search() {
  const mine = ++turn;
  const typed = q.value.replace(/[’‘]/g, "'").replace(/\s+/g, ' ')
    .replace(/^[\s"“”'.,;:!?()\[\]-]+|[\s"“”'.,;:!?()\[\]-]+$/g, '').toLowerCase();
  const nodes = [];
  try {
    if (/[\u0900-\u097f]/.test(typed)) {
      const r = await lookupHindi(typed);
      if (r) {
        if (r.word !== hindiKey(typed)) nodes.push(el('h2', r.word));
        for (const [word, pos, gloss] of r.senses) {
          const entry = el('div', '', 'entry');
          entry.append(el('b', word));
          if (gloss) entry.append(el('i', pos), el('p', gloss));
          nodes.push(entry);
        }
      }
    } else if (typed) {
      for (const r of await lookupEnglish(typed)) {
        if (r.word !== typed) nodes.push(el('h2', r.word));
        for (const [pos, list] of group(r.en)) {
          const senses = el('ol');
          senses.append(...list.map(meaning => el('li', meaning)));
          nodes.push(el('h3', pos), senses);
        }
        if (r.en.length && r.hi.length) nodes.push(el('hr'));
        for (const [pos, list] of group(r.hi)) {
          const words = new Set(list.flatMap(m => m.split(/,\s*(?![^()]*\))/)));
          const block = el('p', '', 'hi');
          block.append(el('i', pos), [...words].join(', '));
          nodes.push(block);
        }
      }
    }
    if (typed && !nodes.length) nodes.push(el('p', 'No meaning found', 'none'));
  } catch (e) {
    nodes.length = 0;
    nodes.push(el('p', 'Connect to the internet once to finish downloading', 'none'));
  }
  if (mine === turn) out.replaceChildren(...nodes);
}

let timer;
q.addEventListener('input', () => {
  fit();
  clearTimeout(timer);
  if (!q.value.trim()) { turn++; out.replaceChildren(); return; }
  timer = setTimeout(search, 600);
});
q.addEventListener('keydown', e => {
  if (e.key !== 'Enter') return;
  e.preventDefault();
  clearTimeout(timer);
  search();
  q.blur(); // put the keyboard away so the meaning has the screen
});
// On an empty page a tap anywhere opens the keyboard.
document.addEventListener('click', e => { if (!q.value && e.target !== q) q.focus(); });
// Tapping the box again selects the old word, so the next one can be typed straight over it.
q.addEventListener('focus', () => setTimeout(() => q.select(), 0));

/* ---- works offline after the first visit ---- */
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
