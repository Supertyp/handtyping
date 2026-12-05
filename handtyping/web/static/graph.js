// The signature graph: one point per encoded character, joined like a fever
// chart. Higher means a longer gap before the keystroke (slower typing).
// Each point sits in the middle of its 50 ms band; 21 faint lines mark the
// band edges from 0 s (bottom) to 1 s (top). Points have a fixed spacing, so a
// long text makes the graph wider (it scrolls) rather than squeezing it.

import { VERSIONS } from "./encoder.js";

export const GRAPH = {
  bandHeight: 10, // px per 50 ms band (whole pixels keep band middles exact)
  spacing: 10, // px between points
  top: 12,
  bottom: 12,
  left: 48, // room for the axis labels
  right: 16,
};

const plotHeight = GRAPH.bandHeight * VERSIONS;
const height = GRAPH.top + plotHeight + GRAPH.bottom;
const yForBandEdge = (k) => GRAPH.top + plotHeight - k * GRAPH.bandHeight;
const yForVersion = (v) => GRAPH.top + plotHeight - (v - 0.5) * GRAPH.bandHeight;
const xForIndex = (i) => GRAPH.left + GRAPH.spacing / 2 + i * GRAPH.spacing;

/** SVG markup for `versions`, at least `minWidth` pixels wide. */
export function graphSvg(versions, minWidth = 0) {
  const width = Math.max(minWidth, GRAPH.left + versions.length * GRAPH.spacing + GRAPH.right);
  const parts = [];
  for (let k = 0; k <= VERSIONS; k++) {
    const y = yForBandEdge(k);
    const major = k % 10 === 0;
    parts.push(`<line class="band" x1="${GRAPH.left}" x2="${width - GRAPH.right / 2}" y1="${y}" y2="${y}"${major ? ' data-major=""' : ""}/>`);
  }
  for (const [k, label] of [[0, "0 s"], [10, "0.5 s"], [20, "1 s"]]) {
    parts.push(`<text class="axis" x="${GRAPH.left - 6}" y="${yForBandEdge(k)}" text-anchor="end" dominant-baseline="middle">${label}</text>`);
  }
  const coords = versions.map((v, i) => [xForIndex(i), yForVersion(v)]);
  if (coords.length) {
    parts.push(`<polyline class="curve" points="${coords.map(([x, y]) => `${x},${y}`).join(" ")}"/>`);
  }
  coords.forEach(([x, y], i) => {
    parts.push(`<circle class="point" cx="${x}" cy="${y}" r="2.5" data-version="${versions[i]}"><title>version ${versions[i]}</title></circle>`);
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-label="Typing signature graph">${parts.join("")}</svg>`;
}

/** Draw `versions` into `container` and scroll to the newest point. */
export function drawGraph(container, versions) {
  container.innerHTML = graphSvg(versions, container.clientWidth);
  container.scrollLeft = container.scrollWidth;
}
