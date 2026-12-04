// Typing-signature encoder: pure logic, no browser dependencies.
//
// Version n of a character is the n-th code point listed for it in the
// Part 1 mapping file. The version is chosen from the time since the
// previous keystroke: 0-49.999 ms is version 1, 50-99.999 ms version 2, ...,
// 950 ms and longer (or no previous keystroke) version 20.

export const VERSIONS = 20;
export const BAND_MS = 50;

/** Version (1-20) for a gap of `ms` milliseconds; null means no previous keystroke. */
export function versionFor(ms) {
  if (ms === null || ms === undefined) return VERSIONS;
  // Milliseconds keep the band edges exact (0.15 / 0.05 is not 3 in floating point).
  return Math.min(Math.floor(ms / BAND_MS) + 1, VERSIONS);
}

/** Build lookup tables from a mapping document (single-character units only). */
export function buildIndex(mapping) {
  const forward = new Map(); // character -> [code point strings, version 1..20]
  const reverse = new Map(); // encoded code point string -> { char, version }
  for (const unit of mapping.units) {
    if ([...unit.text].length !== 1) continue; // ligatures are not used
    const encoded = unit.codepoints.map((u) => String.fromCodePoint(parseInt(u.slice(2), 16)));
    forward.set(unit.text, encoded);
    encoded.forEach((e, i) => reverse.set(e, { char: unit.text, version: i + 1 }));
  }
  return { forward, reverse };
}

/** Encode typed text (normally one character) with the version for gap `ms`. */
export function encodeTyped(index, text, ms) {
  const version = versionFor(ms);
  return mapChars(text.normalize("NFC"), (ch) => {
    const versions = index.forward.get(ch);
    return versions ? versions[version - 1] : ch;
  });
}

/**
 * Encode pasted text: characters already encoded with this mapping keep their
 * version, other mapped characters become version 1, the rest are unchanged.
 */
export function encodePasted(index, text) {
  return mapChars(text.normalize("NFC"), (ch) => {
    if (index.reverse.has(ch)) return ch;
    const versions = index.forward.get(ch);
    return versions ? versions[0] : ch;
  });
}

/** The versions of the encoded characters in `text`, in order. */
export function signature(index, text) {
  const result = [];
  for (const ch of text) {
    const hit = index.reverse.get(ch);
    if (hit) result.push(hit.version);
  }
  return result;
}

// Iterate by code point, not UTF-16 unit, so supplementary characters work.
function mapChars(text, fn) {
  let out = "";
  for (const ch of text) out += fn(ch);
  return out;
}
