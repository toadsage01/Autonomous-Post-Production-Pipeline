/* premiere_probe.jsx - timeline snapshot probe for the Praper Media capture pipeline.
 *
 * One invocation = ONE snapshot of the active sequence, written as a JSON line to
 *   <DATA_ROOT>/<EDITOR_ID>/premiere/YYYY-MM-DD.jsonl
 * plus a state file (state.txt) used to compute deltas vs the previous snapshot
 * (markers added, cuts made, trims). It never mutates the project.
 *
 * Deployment (pick one):
 *   1. premiere-pro-mcp (github.com/leancoderkavy/premiere-pro-mcp, MIT):
 *      its `execute_extendscript` tool runs this file on a schedule from the host.
 *   2. Any CEP panel: CSInterface.evalScript('$.evalFile("<path>/premiere_probe.jsx")')
 *   3. Manual run from ExtendScript Toolkit targeting Premiere Pro.
 *
 * ES3-compatible ExtendScript only (var, no JSON object assumed, no const/let).
 */
(function () {
    // ---------------- user config ----------------
    var EDITOR_ID = "E001";                       // set per workstation
    var DATA_ROOT = "~/behavior-capture/data";    // ~ = user home; override freely

    // ---------------- tiny helpers ----------------
    function pad2(n) { return (n < 10 ? "0" : "") + n; }
    function isoNow() {
        var d = new Date();
        return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate()) +
               "T" + pad2(d.getHours()) + ":" + pad2(d.getMinutes()) + ":" + pad2(d.getSeconds());
    }
    function dayNow() {
        var d = new Date();
        return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate());
    }
    function esc(s) {
        s = String(s);
        var out = "";
        for (var i = 0; i < s.length; i++) {
            var c = s.charAt(i), code = s.charCodeAt(i);
            if (c === '"') { out += '\\"'; }
            else if (c === '\\') { out += '\\\\'; }
            else if (c === '\n') { out += '\\n'; }
            else if (c === '\r') { out += '\\r'; }
            else if (c === '\t') { out += '\\t'; }
            else if (code < 32) { out += ' '; }
            else { out += c; }
        }
        return out;
    }
    function jstr(s) { return '"' + esc(s) + '"'; }
    function jnum(n) {
        n = Number(n);
        if (!isFinite(n)) { return "0"; }
        return (Math.round(n * 100) / 100).toString();
    }
    function rootDir() {
        var p = DATA_ROOT;
        if (p.charAt(0) === "~") { p = Folder("~").fsName + p.substring(1); }
        return new Folder(p + "/" + EDITOR_ID + "/premiere");
    }

    // ---------------- state (key=value lines) ----------------
    function readState(dir) {
        var st = { markers: -1, clips: -1, pos: {} };
        var f = new File(dir.fsName + "/state.txt");
        if (!f.exists) { return st; }
        f.open("r");
        var txt = f.read();
        f.close();
        var lines = txt.split("\n");
        for (var i = 0; i < lines.length; i++) {
            var ln = lines[i];
            if (ln.indexOf("markers=") === 0) { st.markers = parseInt(ln.substring(8), 10); }
            else if (ln.indexOf("clips=") === 0) { st.clips = parseInt(ln.substring(6), 10); }
            else if (ln.indexOf("pos=") === 0) {
                var parts = ln.substring(4).split("|");
                if (parts.length >= 3) { st.pos[parts[0]] = parts[1] + "|" + parts[2]; }
            }
        }
        return st;
    }
    function writeState(dir, st) {
        var f = new File(dir.fsName + "/state.txt");
        f.open("w");
        f.write("markers=" + st.markers + "\nclips=" + st.clips + "\n");
        var n = 0;
        for (var name in st.pos) {
            if (st.pos.hasOwnProperty(name)) {
                f.write("pos=" + name + "|" + st.pos[name] + "\n");
                if (++n >= 250) { break; }
            }
        }
        f.close();
    }

    // ---------------- snapshot ----------------
    function snapshot() {
        var seq = null;
        try {
            if (app && app.project && app.project.activeSequence) { seq = app.project.activeSequence; }
        } catch (e) { seq = null; }
        if (!seq) {
            return { ok: false, note: "no active sequence" };
        }
        var s = { ok: true, sequence: "", duration_s: 0, vtracks: 0, atracks: 0,
                  markers: 0, clips: [], clip_count: 0 };
        try { s.sequence = seq.name; } catch (e) {}
        try { s.duration_s = seq.end.seconds; } catch (e) {}
        try { s.markers = seq.markers.numMarkers; } catch (e) { s.markers = 0; }
        try {
            s.vtracks = seq.videoTracks.numTracks;
            for (var t = 0; t < seq.videoTracks.numTracks; t++) {
                var tr = seq.videoTracks[t];
                for (var i = 0; i < tr.clips.numItems && s.clips.length < 400; i++) {
                    var c = tr.clips[i];
                    var item = { n: "", s: 0, e: 0 };
                    try { item.n = c.name; } catch (e2) {}
                    try { item.s = c.start.seconds; } catch (e2) {}
                    try { item.e = c.end.seconds; } catch (e2) {}
                    s.clips.push(item);
                }
            }
        } catch (e) {}
        try { s.atracks = seq.audioTracks.numTracks; } catch (e) {}
        s.clip_count = s.clips.length;
        return s;
    }

    // ---------------- deltas ----------------
    function computeDeltas(cur, prev) {
        var d = { markers_added: 0, markers_removed: 0, cuts: 0, uncuts: 0, trims: 0 };
        if (prev.markers >= 0) {
            var dm = cur.markers - prev.markers;
            if (dm > 0) { d.markers_added = dm; } else { d.markers_removed = -dm; }
        }
        if (prev.clips >= 0) {
            var dc = cur.clip_count - prev.clips;
            if (dc > 0) { d.cuts = dc; } else { d.uncuts = -dc; }
        }
        var posNow = {};
        for (var i = 0; i < cur.clips.length && i < 250; i++) {
            posNow[cur.clips[i].n] = jnum(cur.clips[i].s) + "|" + jnum(cur.clips[i].e);
        }
        if (prev.pos) {
            for (var name in posNow) {
                if (posNow.hasOwnProperty(name) && prev.pos.hasOwnProperty(name) && prev.pos[name] !== "0|0") {
                    if (posNow[name] !== prev.pos[name]) { d.trims++; }
                }
            }
        }
        return d;
    }

    // ---------------- main ----------------
    var dir = rootDir();
    if (!dir.exists) { dir.create(); }
    var prev = readState(dir);
    var cur = snapshot();

    var line;
    if (!cur.ok) {
        line = '{"ts":' + jstr(isoNow()) + ',"src":"premiere","note":"no active sequence"}';
    } else {
        var dd = computeDeltas(cur, prev);
        var sample = [];
        for (var k = 0; k < Math.min(5, cur.clips.length); k++) {
            sample.push('{"n":' + jstr(cur.clips[k].n) + ',"s":' + jnum(cur.clips[k].s) + ',"e":' + jnum(cur.clips[k].e) + '}');
        }
        line = '{"ts":' + jstr(isoNow()) + ',"src":"premiere","sequence":' + jstr(cur.sequence) +
               ',"duration_s":' + jnum(cur.duration_s) +
               ',"markers":' + cur.markers +
               ',"markers_added":' + dd.markers_added +
               ',"markers_removed":' + dd.markers_removed +
               ',"clips":' + cur.clip_count +
               ',"cuts":' + dd.cuts +
               ',"uncuts":' + dd.uncuts +
               ',"trims":' + dd.trims +
               ',"vtracks":' + cur.vtracks + ',"atracks":' + cur.atracks +
               ',"clip_sample":[' + sample.join(",") + ']}';
        var newPos = {};
        for (var m = 0; m < Math.min(250, cur.clips.length); m++) {
            newPos[cur.clips[m].n] = jnum(cur.clips[m].s) + "|" + jnum(cur.clips[m].e);
        }
        writeState(dir, { markers: cur.markers, clips: cur.clip_count, pos: newPos });
    }

    var out = new File(dir.fsName + "/" + dayNow() + ".jsonl");
    out.open("e");
    out.write(line + "\n");
    out.close();
})();
