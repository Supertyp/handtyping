// Word tiles: find the finished words in the text and group them.
//
// A word is a run of letters; an apostrophe (' or ’) between two letters
// belongs to it; anything else separates words. A word counts once a
// separator follows it. Words that differ only in capitals share a tile.
// Words containing a character that isn't encoded are left out.
//
// Each occurrence's curve also has the keystroke just before and just after
// the word (whatever character it was). If there is no encoded character
// there (start of text, new line, ...), that point counts as a 0 s gap:
// version 1. The outer points get blank labels.

const NO_NEIGHBOUR = 1; // version for a 0 s gap

const LETTER = /\p{L}/u;
const APOSTROPHES = new Set(["'", "’"]);

/** [{char, version}] for each code point; version is null if not encoded. */
function decode(index, text) {
  return [...text].map((ch) => {
    const hit = index.reverse.get(ch);
    return hit ? { char: hit.char, version: hit.version } : { char: ch, version: null };
  });
}

/** Finished words in text order: [{word, key, versions}], where versions are
 * [before, ...the word's characters, after]. */
export function finishedWords(index, text) {
  const chars = decode(index, text);
  const isLetter = (i) => i >= 0 && i < chars.length && LETTER.test(chars[i].char);
  const inWord = (i) =>
    isLetter(i) || (APOSTROPHES.has(chars[i]?.char) && isLetter(i - 1) && isLetter(i + 1));

  const result = [];
  let i = 0;
  while (i < chars.length) {
    if (!isLetter(i)) {
      i++;
      continue;
    }
    const start = i;
    while (i < chars.length && inWord(i)) i++;
    const finished = i < chars.length && !(i === chars.length - 1 && APOSTROPHES.has(chars[i].char));
    const part = chars.slice(start, i);
    if (finished && part.every((c) => c.version !== null)) {
      const word = part.map((c) => c.char).join("");
      const before = chars[start - 1]?.version ?? NO_NEIGHBOUR;
      const after = chars[i].version ?? NO_NEIGHBOUR;
      result.push({ word, key: word.toLowerCase(), versions: [before, ...part.map((c) => c.version), after] });
    }
  }
  return result;
}

/** Group occurrences into tiles, ordered by count (ties: first appearance). */
export function groupWords(occurrences) {
  const tiles = new Map();
  for (const occ of occurrences) {
    if (!tiles.has(occ.key)) {
      tiles.set(occ.key, { word: occ.key, count: 0, curves: [], average: [], letters: ["", ...occ.key, ""] });
    }
    const tile = tiles.get(occ.key);
    tile.count++;
    tile.curves.push(occ.versions);
  }
  for (const tile of tiles.values()) {
    const length = Math.max(...tile.curves.map((c) => c.length));
    for (let p = 0; p < length; p++) {
      const values = tile.curves.filter((c) => p < c.length).map((c) => c[p]);
      tile.average.push(values.reduce((a, b) => a + b, 0) / values.length);
    }
  }
  // Array.prototype.sort is stable, so equal counts keep first-appearance order.
  return [...tiles.values()].sort((a, b) => b.count - a.count);
}

/** The tiles for `text`. */
export function wordTiles(index, text) {
  return groupWords(finishedWords(index, text));
}
