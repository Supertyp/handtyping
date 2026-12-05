// Step 1: encoder logic (AC-20, AC-21, AC-24, AC-26, AC-27).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  VERSIONS, versionFor, buildIndex, encodeTyped, encodePasted, signature,
} from "../../handtyping/web/static/encoder.js";

// A small mapping in the Part 1 file format. Versions of "a" are
// U+E100..U+E113, of "ä" U+E200.., of " " U+E300..; "x" uses the
// supplementary PUA (U+F0000..). "fi" is a ligature unit.
function hexes(start) {
  return Array.from({ length: 20 }, (_, i) => "U+" + (start + i).toString(16).toUpperCase());
}
const MAPPING = {
  format_version: 1,
  copies_per_unit: 20,
  units: [
    { text: "a", codepoints: hexes(0xe100) },
    { text: "ä", codepoints: hexes(0xe200) },
    { text: " ", codepoints: hexes(0xe300) },
    { text: "f", codepoints: hexes(0xe400) },
    { text: "i", codepoints: hexes(0xe500) },
    { text: "x", codepoints: hexes(0xf0000) },
    { text: "fi", codepoints: hexes(0xe600) },
  ],
};
const index = buildIndex(MAPPING);
const cp = (n) => String.fromCodePoint(n);

test("20 versions", () => {
  assert.equal(VERSIONS, 20);
});

test("time bands of 50 ms choose the version (AC-20)", () => {
  const cases = [
    [0, 1], [49, 1], [49.999, 1], [50, 2], [99.9, 2], [100, 3],
    [150, 4], [500, 11], [949.9, 19], [950, 20], [999, 20], [1000, 20], [5000, 20],
  ];
  for (const [ms, version] of cases) {
    assert.equal(versionFor(ms), version, `${ms} ms`);
  }
});

test("first keystroke (no previous one) is version 20 (AC-21)", () => {
  assert.equal(versionFor(null), 20);
});

test("typed character is stored as the mapping's n-th code point", () => {
  assert.equal(encodeTyped(index, "a", 0), cp(0xe100));
  assert.equal(encodeTyped(index, "a", 50), cp(0xe101));
  assert.equal(encodeTyped(index, "a", null), cp(0xe113));
  assert.equal(encodeTyped(index, " ", 120), cp(0xe302));
});

test("supplementary-plane code points are handled", () => {
  const out = encodeTyped(index, "x", 60);
  assert.equal(out, cp(0xf0001));
  assert.equal(out.length, 2); // a surrogate pair in JavaScript
  assert.deepEqual(signature(index, out + out), [2, 2]);
});

test("accent typed as a + combining diaeresis becomes one encoded ä (AC-23 logic)", () => {
  assert.equal(encodeTyped(index, "ä", 0), cp(0xe200));
});

test("unmapped characters stay unchanged; ligatures are never used (AC-24)", () => {
  assert.equal(encodeTyped(index, "\n", 0), "\n");
  assert.equal(encodeTyped(index, "😀", 0), "😀");
  const fi = encodeTyped(index, "f", 0) + encodeTyped(index, "i", 0);
  assert.equal(fi, cp(0xe400) + cp(0xe500));
  assert.equal(encodePasted(index, "fi"), cp(0xe400) + cp(0xe500));
});

test("pasted plain text becomes version 1 (AC-26)", () => {
  const out = encodePasted(index, "a fa\nä😀");
  assert.equal(out, cp(0xe100) + cp(0xe300) + cp(0xe400) + cp(0xe100) + "\n" + cp(0xe200) + "😀");
  assert.deepEqual(signature(index, out), [1, 1, 1, 1, 1]);
});

test("pasted encoded text keeps its versions (AC-27)", () => {
  const typed = encodeTyped(index, "a", 300) + encodeTyped(index, " ", 20) + encodeTyped(index, "x", 999);
  assert.deepEqual(signature(index, typed), [7, 1, 20]);
  assert.equal(encodePasted(index, typed), typed);
});

test("mixed paste: encoded kept, plain mapped to version 1, rest unchanged", () => {
  const typed = encodeTyped(index, "a", 300);
  assert.deepEqual(signature(index, encodePasted(index, "a" + typed + "?")), [1, 7]);
});

test("signature ignores characters that are not encoded", () => {
  assert.deepEqual(signature(index, "plain\n" + encodeTyped(index, "a", 150)), [4]);
});
