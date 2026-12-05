// Part 2 step 4: graph geometry (AC-28).
import { test } from "node:test";
import assert from "node:assert/strict";
import { graphSvg, GRAPH } from "../../handtyping/web/static/graph.js";

const attrs = (svg, cls, name) =>
  [...svg.matchAll(new RegExp(`class="${cls}"[^>]*?\\b${name}="([^"]*)"`, "g"))].map((m) => m[1]);
const nums = (list) => list.map(Number);

test("one point per version, in order", () => {
  const svg = graphSvg([20, 1, 7]);
  assert.deepEqual(nums(attrs(svg, "point", "data-version")), [20, 1, 7]);
  const xs = nums(attrs(svg, "point", "cx"));
  assert.ok(xs[0] < xs[1] && xs[1] < xs[2]);
  assert.equal(xs[1] - xs[0], GRAPH.spacing);
});

test("slower typing is drawn higher (smaller y)", () => {
  const ys = nums(attrs(graphSvg([1, 2, 10, 20]), "point", "cy"));
  assert.ok(ys[0] > ys[1] && ys[1] > ys[2] && ys[2] > ys[3]);
});

test("points sit in the middle of their band", () => {
  const svg = graphSvg([1, 20]);
  const bandYs = nums(attrs(svg, "band", "y1")).sort((a, b) => b - a); // bottom (0 s) first
  const [y1, y20] = nums(attrs(svg, "point", "cy"));
  assert.equal(y1, (bandYs[0] + bandYs[1]) / 2);
  assert.equal(y20, (bandYs[19] + bandYs[20]) / 2);
});

test("21 faint lines mark the edges of the 20 bands", () => {
  assert.equal(attrs(graphSvg([]), "band", "y1").length, 21);
});

test("the points are joined into one line", () => {
  const svg = graphSvg([3, 4, 5]);
  const [points] = attrs(svg, "curve", "points");
  assert.equal(points.trim().split(/\s+/).length, 3);
});

test("flat line for equal versions", () => {
  const ys = nums(attrs(graphSvg([1, 1, 1, 1]), "point", "cy"));
  assert.equal(new Set(ys).size, 1);
});

test("graph grows wider with more points instead of squeezing them", () => {
  const width = (svg) => Number(svg.match(/<svg[^>]*\bwidth="(\d+(?:\.\d+)?)"/)[1]);
  const few = graphSvg([1, 2], 600);
  const many = graphSvg(Array(200).fill(5), 600);
  assert.equal(width(few), 600);
  assert.ok(width(many) > 600);
  const xs = nums(attrs(many, "point", "cx"));
  assert.equal(xs[1] - xs[0], GRAPH.spacing);
});

test("axis is labelled in seconds", () => {
  const svg = graphSvg([]);
  for (const label of ["0 s", "0.5 s", "1 s"]) assert.ok(svg.includes(`>${label}<`), label);
});
