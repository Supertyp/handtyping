// Word tiles, step 3: drawing a tile (AC-32).
import { test } from "node:test";
import assert from "node:assert/strict";
import { tileHtml, TILE, MAX_POINTS } from "../../handtyping/web/static/tiles.js";
import { graphSvg, GRAPH } from "../../handtyping/web/static/graph.js";

const TILE_DATA = { word: "the", count: 2, curves: [[20, 3, 7], [2, 4, 6]], average: [11, 3.5, 6.5], letters: ["t", "h", "e"] };

const polylines = (html, cls) =>
  [...html.matchAll(new RegExp(`<polyline class="${cls}" points="([^"]*)"`, "g"))].map((m) =>
    m[1].trim().split(/\s+/).map((p) => p.split(",").map(Number)),
  );

test("one thin curve per occurrence and one bold average", () => {
  const html = tileHtml(TILE_DATA);
  assert.equal(polylines(html, "occurrence").length, 2);
  assert.equal(polylines(html, "average").length, 1);
});

test("curve heights follow the versions on the main graph's scale", () => {
  const html = tileHtml(TILE_DATA);
  const relative = (y) => (TILE.top + TILE.bandHeight * 20 - y) / (TILE.bandHeight * 20); // 0 bottom .. 1 top
  const [first, second] = polylines(html, "occurrence");
  assert.deepEqual(first.map(([, y]) => relative(y)), [20, 3, 7].map((v) => (v - 0.5) / 20));
  assert.deepEqual(second.map(([, y]) => relative(y)), [2, 4, 6].map((v) => (v - 0.5) / 20));
  const [avg] = polylines(html, "average");
  assert.deepEqual(avg.map(([, y]) => relative(y)), [11, 3.5, 6.5].map((v) => (v - 0.5) / 20));
  // Same relative position as a point on the main graph:
  const mainY = Number(graphSvg([7]).match(/class="point" cx="[^"]*" cy="([^"]*)"/)[1]);
  assert.equal(relative(first[2][1]), (GRAPH.top + GRAPH.bandHeight * 20 - mainY) / (GRAPH.bandHeight * 20));
});

test("x positions line up letter by letter across curves", () => {
  const [a, b] = polylines(tileHtml(TILE_DATA), "occurrence");
  assert.deepEqual(a.map(([x]) => x), b.map(([x]) => x));
});

test("21 band lines, the word, its count and its letters are shown", () => {
  const html = tileHtml(TILE_DATA);
  assert.equal((html.match(/class="tile-band"/g) || []).length, 21);
  assert.match(html, /<span class="tile-word">the<\/span>/);
  assert.match(html, /<span class="tile-count">×2<\/span>/);
  const letters = [...html.matchAll(/<text class="tile-letter"[^>]*>([^<]*)<\/text>/g)].map((m) => m[1]);
  assert.deepEqual(letters, ["t", "h", "e"]);
});

test("words are escaped for HTML", () => {
  const html = tileHtml({ word: "a<b", count: 1, curves: [[1, 1, 1]], average: [1, 1, 1], letters: ["a", "<", "b"] });
  assert.ok(!html.includes("a<b"));
  assert.ok(html.includes("a&lt;b"));
});

test("outer points have blank labels and their own x positions (AC-35)", () => {
  const tile = { word: "it", count: 1, curves: [[4, 2, 3, 9]], average: [4, 2, 3, 9], letters: ["", "i", "t", ""] };
  const html = tileHtml(tile);
  const letters = [...html.matchAll(/<text class="tile-letter"[^>]*>([^<]*)<\/text>/g)].map((m) => m[1]);
  assert.deepEqual(letters, ["", "i", "t", ""]);
  const [curve] = polylines(html, "occurrence");
  assert.equal(curve.length, 4);
  assert.equal(new Set(curve.map(([x]) => x)).size, 4);
});

test("very long words are cut to 26 points (24 letters plus the outer points)", () => {
  const n = 30;
  const letters = ["", ...Array(n).fill("a"), ""];
  const tile = { word: "a".repeat(n), count: 1, curves: [Array(n + 2).fill(3)], average: Array(n + 2).fill(3), letters };
  const html = tileHtml(tile);
  assert.equal(MAX_POINTS, 26);
  assert.equal(polylines(html, "occurrence")[0].length, MAX_POINTS);
});
