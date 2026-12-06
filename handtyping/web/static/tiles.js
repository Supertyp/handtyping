// Word tiles: a small graph per word, on the same vertical scale as the main
// graph (20 bands from 0 s at the bottom to 1 s at the top). Each occurrence
// of the word is a thin curve; a bold curve shows the average per letter.

import { VERSIONS } from "./encoder.js";

// At most 24 letters plus the points before and after the word.
export const MAX_POINTS = 26;
export const TILE = { bandHeight: 5, spacing: 16, top: 8, bottom: 18, left: 10, right: 10, minWidth: 160 };

const plotHeight = TILE.bandHeight * VERSIONS;
const height = TILE.top + plotHeight + TILE.bottom;
const yForBandEdge = (k) => TILE.top + plotHeight - k * TILE.bandHeight;
const yForVersion = (v) => TILE.top + plotHeight - (v - 0.5) * TILE.bandHeight;
const xForIndex = (i) => TILE.left + TILE.spacing / 2 + i * TILE.spacing;

const escape = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const polyline = (cls, values) =>
  `<polyline class="${cls}" points="${values.map((v, i) => `${xForIndex(i)},${yForVersion(v)}`).join(" ")}"/>`;

/** HTML for one tile: {word, count, curves, average, letters}. */
export function tileHtml(tile) {
  const n = Math.min(MAX_POINTS, Math.max(tile.average.length, tile.letters.length));
  const width = Math.max(TILE.minWidth, TILE.left + n * TILE.spacing + TILE.right);
  const parts = [];
  for (let k = 0; k <= VERSIONS; k++) {
    const y = yForBandEdge(k);
    parts.push(`<line class="tile-band" x1="${TILE.left}" x2="${width - TILE.right}" y1="${y}" y2="${y}"${k % 10 === 0 ? ' data-major=""' : ""}/>`);
  }
  for (const curve of tile.curves) parts.push(polyline("occurrence", curve.slice(0, n)));
  parts.push(polyline("average", tile.average.slice(0, n)));
  tile.letters.slice(0, n).forEach((letter, i) => {
    parts.push(`<text class="tile-letter" x="${xForIndex(i)}" y="${height - 4}" text-anchor="middle">${escape(letter)}</text>`);
  });
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" aria-hidden="true">${parts.join("")}</svg>`;
  return `<figure class="tile" data-word="${escape(tile.word)}"><figcaption><span class="tile-word">${escape(tile.word)}</span> <span class="tile-count">×${tile.count}</span></figcaption>${svg}</figure>`;
}

/** Draw all tiles into `container`. */
export function drawTiles(container, tiles) {
  container.innerHTML = tiles.map(tileHtml).join("");
}
