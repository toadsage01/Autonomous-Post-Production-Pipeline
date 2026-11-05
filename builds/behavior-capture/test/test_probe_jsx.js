#!/usr/bin/env node
/* test/test_probe_jsx.js - run premiere_probe.jsx against a fake Premiere DOM.
 *
 * The probe is ES3 ExtendScript; this harness provides the host objects
 * (app.project.activeSequence, File, Folder) backed by the real filesystem,
 * then eval()s the JSX for each scenario. Validates the JSONL lines and the
 * state/delta logic without a Windows/macOS machine or a Premiere install:
 *   node test/test_probe_jsx.js
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const HOME = fs.mkdtempSync("/tmp/probe-test-");
const DAY = new Date();
const pad = (n) => (n < 10 ? "0" : "") + n;
const DAYSTR = DAY.getFullYear() + "-" + pad(DAY.getMonth() + 1) + "-" + pad(DAY.getDate());

// ---------- ExtendScript host stubs ----------
function makeClip(name, s, e) {
  return { name, start: { seconds: s }, end: { seconds: e } };
}
function makeTrack(clips) {
  return { clips: { numItems: clips.length, [Symbol.iterator]: undefined } };
}
// videoTracks[t].clips[i] index access needs a function-object; emulate with Proxy
function seq(name, dur, markerCount, clipList, vtracks, atracks) {
  const clipsObj = {};
  clipList.forEach((c, i) => (clipsObj[i] = c));
  clipsObj.numItems = clipList.length;
  const vts = {};
  vts.numTracks = vtracks;
  vts[0] = { clips: clipsObj };
  const ats = { numTracks: atracks };
  return {
    name,
    end: { seconds: dur },
    markers: { numMarkers: markerCount },
    videoTracks: vts,
    audioTracks: ats,
  };
}

function clipSetA() {
  // 8 clips, baseline
  return [
    makeClip("A001_C012", 0, 12.4), makeClip("A001_C012_audio", 12.4, 21.9),
    makeClip("A002_C004", 21.9, 40.2), makeClip("A002_C004_audio", 40.2, 55.1),
    makeClip("A003_C001", 55.1, 61.0), makeClip("A003_C001_audio", 61.0, 72.4),
    makeClip("A004_C009", 72.4, 101.8), makeClip("A004_C009_audio", 101.8, 122.5),
  ];
}
function clipSetB() {
  // 17 clips: same first 8 but A002_C004 trimmed (21.9 -> 23.4) + 9 new cuts
  const a = clipSetA();
  a[2] = makeClip("A002_C004", 23.4, 40.2);
  const extra = [];
  for (let i = 0; i < 9; i++) extra.push(makeClip("NEW_" + i, 122.5 + i * 10, 131.5 + i * 10));
  return a.concat(extra);
}

let ACTIVE = null; // current sequence or null

function FileStub(p) {
  // ExtendScript constructors work with or without `new`
  if (!(this instanceof FileStub)) return new FileStub(p);
  this._p = p;
  this.exists = fs.existsSync(p);
}
FileStub.prototype.open = function (mode) {
  this._mode = mode;
  this._fh = mode === "r" ? fs.openSync(this._p, "r") : fs.openSync(this._p, mode === "e" ? "a" : "w");
  return true;
};
FileStub.prototype.read = function () {
  return fs.readFileSync(this._p, "utf8");
};
FileStub.prototype.write = function (s) {
  fs.writeSync(this._fh, s);
};
FileStub.prototype.close = function () {
  fs.closeSync(this._fh);
};

function FolderStub(p) {
  // ExtendScript constructors work with or without `new`; expand "~" like a shell
  if (!(this instanceof FolderStub)) return new FolderStub(p);
  if (p === "~") p = HOME;
  else if (p.startsWith("~/")) p = HOME + p.slice(1);
  this._p = p;
  this.fsName = p;
  this.exists = fs.existsSync(p);
}
FolderStub.prototype.create = function () {
  fs.mkdirSync(this._p, { recursive: true });
  return this;
};

function runProbeOnce() {
  const code = fs.readFileSync(path.join(__dirname, "..", "premiere_probe.jsx"), "utf8");
  const sandbox = {
    app: { project: { get activeSequence() { return ACTIVE; } } },
    File: FileStub,
    Folder: FolderStub,
    Date, Math, isFinite, parseInt, String, Number,
  };
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox, { filename: "premiere_probe.jsx" });
}

// ---------- scenarios ----------
const outDir = path.join(HOME, "behavior-capture", "data", "E001", "premiere");
const jsonl = path.join(outDir, DAYSTR + ".jsonl");

runProbeOnce(); // nothing active -> note line
ACTIVE = seq("EP12_REACTION_raw_v2", 14250, 3, clipSetA(), 3, 4);
runProbeOnce(); // baseline snapshot
ACTIVE = seq("EP12_REACTION_raw_v2", 14250, 7, clipSetB(), 3, 4);
runProbeOnce(); // deltas: +4 markers, +9 cuts, 1 trim

// ---------- assertions ----------
const lines = fs.readFileSync(jsonl, "utf8").trim().split("\n");
const state = fs.readFileSync(path.join(outDir, "state.txt"), "utf8");
let fail = 0;
function check(cond, msg) {
  console.log((cond ? "PASS" : "FAIL") + "  " + msg);
  if (!cond) fail++;
}

check(lines.length === 3, "3 JSONL lines written (got " + lines.length + ")");
const l1 = JSON.parse(lines[0]);
const l2 = JSON.parse(lines[1]);
const l3 = JSON.parse(lines[2]);

check(l1.note === "no active sequence", "first run: no-sequence note (got " + JSON.stringify(l1) + ")");
check(l2.sequence === "EP12_REACTION_raw_v2", "snapshot sequence name");
check(l2.markers === 3 && l2.markers_added === 0, "baseline: markers=3, added=0 (first run has no previous state)");
check(l2.clips === 8 && l2.cuts === 0 && l2.trims === 0, "baseline: clips=8, cuts=0, trims=0");
check(l2.vtracks === 3 && l2.atracks === 4, "track counts recorded");
check(Array.isArray(l2.clip_sample) && l2.clip_sample.length === 5, "clip_sample has 5 entries");

check(l3.markers === 7 && l3.markers_added === 4, "delta: markers 3->7 = added 4");
check(l3.clips === 17 && l3.cuts === 9, "delta: clips 8->17 = 9 cuts");
check(l3.trims === 1, "delta: A002_C004 moved 21.9->23.4 = 1 trim (got " + l3.trims + ")");

check(/markers=7/.test(state), "state.txt persists markers=7");
check(/clips=17/.test(state), "state.txt persists clips=17");
check(state.includes("A002_C004|23.4|40.2"), "state.txt stores trimmed position");

// JSON validity of every line (probe output must be machine-parseable)
check(lines.every((l) => { try { JSON.parse(l); return true; } catch (e) { return false; } }),
      "every JSONL line parses as JSON");

console.log(fail === 0 ? "\nALL PROBE TESTS PASSED" : "\n" + fail + " TEST(S) FAILED");
process.exit(fail === 0 ? 0 : 1);
