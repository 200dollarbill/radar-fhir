// Every text a user sees on the pages is simple Indonesian (2026-12-02 spec, Part 2).
// HTML: text nodes and title/placeholder/aria-label attributes. JS: string and template
// literals that hold a space, outside comments, console calls and imports. A hit is a
// whole English word from ENGLISH_WORDS. Technical terms stay English (spec glossary) and
// are not in the list; nor are loanwords Indonesian uses (server, browser, detail) or the
// pages use as names (Log, Label, File, Capture, Review, akun login).
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

export const ENGLISH_WORDS = new Set([
  "must", "not", "found", "invalid", "expected", "unknown", "unsupported", "required",
  "only", "may", "cannot", "failed", "failure", "disabled", "wrong", "missing", "already",
  "allowed", "error", "should", "does", "is", "are", "the", "with", "and", "or", "of",
  "for", "to", "at", "be", "needs", "requires", "has", "no", "access", "denied",
  "connect", "connected", "disconnect", "disconnected", "record", "recording", "stop",
  "use", "board", "session", "sessions", "patient", "doctor", "check", "again", "last",
  "raw", "movement", "in", "out", "open", "ended", "started", "kind", "registered",
  "current", "create", "test", "window", "start", "click", "waiting", "saved", "saving",
  "samples", "chunks", "rejected", "lines", "gaps", "storage",
  "unreachable", "running", "nothing", "it", "its", "this", "that", "here", "show", "load",
  "username", "password", "logout", "logged", "plane", "band", "breathing", "keeps",
  "shape", "loses", "means", "simulated", "end", "default", "fit", "points", "circle", "arc", "under", "spread", "radius", "limit", "sign", "arbitrary", "used", "because", "around", "fitted", "flat", "wiring", "aim", "compares", "six", "ways", "turning", "into", "on", "units", "loaded", "could", "read", "missing", "sees", "same", "right", "left",
]);
// Technical terms the glossary keeps; removed before the word check.
const KEEP = [/pulse band/gi, /\bwaveform\b/gi, /\bI\/Q\b/g, /\bmethod\b/gi, /\bBOARD\?/g];

const WORD = /[A-Za-z]+(?:-[A-Za-z]+)*/g;

function englishWords(text) {
  let t = text;
  for (const k of KEEP) t = t.replace(k, " ");
  return (t.match(WORD) ?? []).filter((w) => ENGLISH_WORDS.has(w.toLowerCase()));
}

function htmlTexts(src) {
  const out = [];
  const body = src.replace(/<script[\s\S]*?<\/script>/g, "").replace(/<style[\s\S]*?<\/style>/g, "");
  const lineOf = (i) => body.slice(0, i).split("\n").length;
  for (const m of body.matchAll(/>([^<]+)</g)) {
    if (m[1].trim()) out.push({ line: lineOf(m.index), text: m[1].trim() });
  }
  for (const m of body.matchAll(/\b(?:title|placeholder|aria-label)="([^"]*)"/g)) {
    out.push({ line: lineOf(m.index), text: m[1] });
  }
  return out;
}

function jsTexts(src) {
  const out = [];
  src.split("\n").forEach((line, i) => {
    const code = line.replace(/^\s*\/\/.*$/, "").replace(/\s\/\/ .*$/, "");
    if (/console\.|^\s*import |^\s*\*|^\s*\/\*/.test(code)) return;
    // firmware protocol line; CSS class names; FHIR coding display (data, not page text)
    if (/`BOARD |className\s*=|\bdisplay: "/.test(code)) return;
    for (const m of code.matchAll(/"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'|`((?:[^`\\]|\\.)*)`/g)) {
      // ${...} parts are code; a nested template leaves an unbalanced "${", cut there
      const text = (m[1] ?? m[2] ?? m[3]).replace(/\$\{[^}]*\}/g, " ").replace(/\$\{.*$/, "");
      if (/^\//.test(text)) continue; // API path
      if (/\s/.test(text.trim())) out.push({ line: i + 1, text });
    }
  });
  return out;
}

export function englishHits(file) {
  const src = readFileSync(new URL(`../${file}`, import.meta.url), "utf8");
  const texts = file.endsWith(".html") ? htmlTexts(src) : jsTexts(src);
  return texts.filter((t) => englishWords(t.text).length > 0);
}

import { readdirSync, statSync } from "node:fs";
const ROOT = new URL("../", import.meta.url);
// Every page and script under website/, except tests, the evaluation tool and
// src/observation.js (its only English text is FHIR display data).
// src/jsonlines.js and src/dsp/demod.js: parse reasons and programmer errors, never shown.
const SKIP = new Set(["tests", "eval", "node_modules", "src/observation.js", "src/jsonlines.js",
  "src/dsp/demod.js"]);
function walk(dir) {
  return readdirSync(new URL(dir, ROOT)).flatMap((name) => {
    const rel = dir + name;
    if (SKIP.has(rel)) return [];
    if (statSync(new URL(rel, ROOT)).isDirectory()) return walk(rel + "/");
    return /\.(html|js|mjs)$/.test(name) ? [rel] : [];
  });
}
export const FILES = walk("").sort();

test("dates and times are formatted in Indonesian (id-ID)", () => {
  for (const file of FILES.filter((f) => f.endsWith(".js"))) {
    const src = readFileSync(new URL(`../${file}`, import.meta.url), "utf8");
    for (const m of src.matchAll(/toLocale(?:Date|Time)?String\(([^,)]*)/g)) {
      assert.equal(m[1].trim(), '"id-ID"', `${file}: ${m[0]}`);
    }
  }
});

test("guard catches English and passes Indonesian", () => {
  assert.deepEqual(englishWords("Connect board"), ["Connect", "board"]);
  assert.deepEqual(englishWords("Sambungkan papan"), []);
  assert.deepEqual(englishWords("Waveform gerakan, pulse band, I/Q"), []);
});

for (const file of FILES) {
  test(`${file}: no English words for users`, () => {
    const hits = englishHits(file);
    assert.deepEqual(hits, [], hits.map((h) => `${file}:${h.line}: ${h.text}`).join("\n"));
  });
}
