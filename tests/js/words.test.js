// Word tiles: finding and grouping words (AC-30 to AC-33, AC-35).
import { test } from "node:test";
import assert from "node:assert/strict";
import { buildIndex, encodeTyped } from "../../handtyping/web/static/encoder.js";
import { finishedWords, groupWords, wordTiles } from "../../handtyping/web/static/words.js";

// Mapping with every character used below except "x" (to test unencoded
// letters) and the new line (the real font doesn't encode it either).
const CHARS = [...new Set("theTandogrüßGb'’ ,.1(ir")];
const MAPPING = {
  units: CHARS.map((ch, u) => ({
    text: ch,
    codepoints: Array.from({ length: 20 }, (_, i) => "U+" + (0xe000 + u * 20 + i).toString(16).toUpperCase()),
  })),
};
const index = buildIndex(MAPPING);

/** Encode text; `versions` gives each character's version (default 5). */
function enc(text, versions = []) {
  return [...text].map((ch, i) => encodeTyped(index, ch, ((versions[i] ?? 5) - 1) * 50)).join("");
}
const words = (text) => finishedWords(index, text).map((w) => w.key);

test("words are runs of letters; case is ignored (AC-30)", () => {
  assert.deepEqual(words(enc("The the, the.")), ["the", "the", "the"]);
  const [w] = finishedWords(index, enc("The "));
  assert.equal(w.word, "The");
  assert.equal(w.key, "the");
});

test("apostrophes inside a word and accented letters belong to it (AC-30)", () => {
  assert.deepEqual(words(enc("don't grüße don’t ")), ["don't", "grüße", "don’t"]);
});

test("digits, punctuation and new lines separate words (AC-30)", () => {
  assert.deepEqual(words(enc("a1b,the\nand.")), ["a", "b", "the", "and"]);
});

test("apostrophes not between letters separate words", () => {
  assert.deepEqual(words(enc("'the' and' ")), ["the", "and"]);
});

test("the word at the end of the text isn't finished yet (AC-31)", () => {
  assert.deepEqual(words(enc("the and")), ["the"]);
  assert.deepEqual(words(enc("the and ")), ["the", "and"]);
  assert.deepEqual(words(enc("the don'")), ["the"]); // an apostrophe may still be followed by a letter
});

test("words with a character that isn't encoded get no tile", () => {
  assert.deepEqual(words(enc("the ") + "tax " + enc("and ")), ["the", "and"]);
  assert.deepEqual(words("the and "), []); // plain, unencoded text
});

test("each occurrence keeps the versions of its characters and both neighbours (AC-32)", () => {
  const text = enc("the The ", [20, 3, 7, 9, 2, 4, 6, 12]);
  assert.deepEqual(
    finishedWords(index, text).map((w) => w.versions),
    [[1, 20, 3, 7, 9], [9, 2, 4, 6, 12]], // start of text before "the" counts as version 1
  );
});

test('"it" has 4 points and "tree" 6 (AC-35)', () => {
  const [it, tree] = finishedWords(index, enc(" it tree "));
  assert.equal(it.versions.length, 4);
  assert.equal(tree.versions.length, 6);
});

test("punctuation neighbours give their own versions (AC-35)", () => {
  const text = enc("(the, ", [8, 2, 3, 4, 15, 1]);
  assert.deepEqual(finishedWords(index, text)[0].versions, [8, 2, 3, 4, 15]);
});

test("a space between two words counts for both", () => {
  const [a, b] = finishedWords(index, enc("the and ", [5, 5, 5, 17, 5, 5, 5, 2]));
  assert.equal(a.versions.at(-1), 17);
  assert.equal(b.versions[0], 17);
});

test("no encoded neighbour counts as version 1 (AC-35)", () => {
  // start of text before, new line after (not encoded):
  assert.deepEqual(finishedWords(index, enc("the", [9, 9, 9]) + "\n")[0].versions, [1, 9, 9, 9, 1]);
  // new line before, emoji after:
  assert.deepEqual(finishedWords(index, enc(" ") + "\n" + enc("it", [7, 7]) + "😀")[0].versions, [1, 7, 7, 1]);
});

test("tiles: one per word with its curves, count and average (AC-32)", () => {
  const text = enc("the and The ", [20, 3, 7, 1, 5, 5, 5, 9, 2, 4, 6, 1]);
  const [the, and] = wordTiles(index, text);
  assert.equal(the.word, "the");
  assert.equal(the.count, 2);
  assert.deepEqual(the.curves, [[1, 20, 3, 7, 1], [9, 2, 4, 6, 1]]);
  assert.deepEqual(the.average, [5, 11, 3.5, 6.5, 1]);
  assert.deepEqual(and, { word: "and", count: 1, curves: [[1, 5, 5, 5, 9]], average: [1, 5, 5, 5, 9], letters: ["", "a", "n", "d", ""] });
  assert.deepEqual(the.letters, ["", "t", "h", "e", ""]); // outer points: blank labels
});

test("tiles are ordered by count, ties by first appearance (AC-33)", () => {
  const order = (t) => wordTiles(index, enc(t)).map((x) => x.word);
  assert.deepEqual(order("and and the the the a "), ["the", "and", "a"]);
  assert.deepEqual(order("b a d a b d "), ["b", "a", "d"]);
});

test("different-length occurrences average over the positions they have", () => {
  // Rare: a capital that lower-cases to two characters. Built by hand.
  const [tile] = groupWords([
    { word: "ab", key: "ab", versions: [2, 4] },
    { word: "aB", key: "ab", versions: [6, 8, 10] },
  ]);
  assert.deepEqual(tile.average, [4, 6, 10]);
  assert.deepEqual(tile.letters, ["", "a", "b", ""]);
});
