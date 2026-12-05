// Writing page: encode typed and pasted text with the typing signature.
//
// Typed characters are replaced by the version chosen from the time since the
// previous keystroke that changed the text (typing, deleting, pasting).
// Cursor movement doesn't count. Deleting is left to the browser.

import { buildIndex, encodeTyped, encodePasted, signature } from "./encoder.js";
import { drawGraph } from "./graph.js";
import { drawTiles } from "./tiles.js";
import { wordTiles } from "./words.js";

const textArea = document.getElementById("text");
const graph = document.getElementById("graph");
const tilesBox = document.getElementById("tiles");
const listeners = [];
let index = null;
let lastKeystroke = null; // performance.now() of the previous text-changing keystroke
let compositionStart = null;

/** Milliseconds since the previous keystroke (null if none), and start a new gap. */
function keystroke() {
  const now = performance.now();
  const gap = lastKeystroke === null ? null : now - lastKeystroke;
  lastKeystroke = now;
  return gap;
}

function insert(text, start = textArea.selectionStart, end = textArea.selectionEnd) {
  textArea.setRangeText(text, start, end, "end");
  changed();
}

function changed() {
  const versions = signature(index, textArea.value);
  for (const fn of listeners) fn(versions, textArea.value);
}

/** Called with (versions, text) whenever the text changes. */
export function onSignature(fn) {
  listeners.push(fn);
}

textArea.addEventListener("beforeinput", (event) => {
  switch (event.inputType) {
    case "insertText":
      event.preventDefault();
      insert(encodeTyped(index, event.data ?? "", keystroke()));
      break;
    case "insertLineBreak":
    case "insertParagraph":
    case "deleteContentBackward":
    case "deleteContentForward":
    case "deleteWordBackward":
    case "deleteWordForward":
    case "deleteSoftLineBackward":
    case "deleteSoftLineForward":
    case "deleteHardLineBackward":
    case "deleteHardLineForward":
    case "deleteByCut":
      keystroke(); // the browser does the edit; it still counts for timing
      break;
    default:
      break; // compositions are handled when they end; paste/drop below
  }
});

textArea.addEventListener("input", (event) => {
  if (!event.isComposing) changed();
});

// Accents typed with a dead key arrive as an input-method composition.
// When it ends, replace the composed text with its encoded form.
textArea.addEventListener("compositionstart", () => {
  compositionStart = textArea.selectionStart;
});
textArea.addEventListener("compositionend", (event) => {
  const text = event.data ?? "";
  const start = compositionStart ?? textArea.selectionStart - text.length;
  compositionStart = null;
  if (text) insert(encodeTyped(index, text, keystroke()), start, start + text.length);
});

function pasted(text) {
  keystroke();
  insert(encodePasted(index, text));
}

textArea.addEventListener("paste", (event) => {
  event.preventDefault();
  pasted(event.clipboardData.getData("text/plain"));
});

textArea.addEventListener("drop", (event) => {
  event.preventDefault();
  textArea.focus();
  pasted(event.dataTransfer.getData("text/plain"));
});

onSignature((versions) => drawGraph(graph, versions));
onSignature((_, text) => drawTiles(tilesBox, wordTiles(index, text)));

async function start() {
  textArea.disabled = true;
  const mapping = await fetch("/write/mapping").then((r) => r.json());
  index = buildIndex(mapping);
  await document.fonts.load('1em "HandtypingWriter"');
  textArea.disabled = false;
  changed();
  document.body.dataset.ready = "";
}

start();
