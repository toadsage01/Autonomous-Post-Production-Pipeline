---
name: trim-review
description: Find dead stretches in a raw reaction video and hand the editor a Premiere-ready rough cut, or score a cut against the editor's own trims. Use for reaction-video trimming, dead-air removal or editor-parity checks.
---

1. Call `analyze_reaction` with the raw file and an output folder.
2. Report the trimmed seconds and list segments with `review: true`; those are the uncertain ones.
3. Never propose trimming a segment whose signals show reactor speech.
4. Point the editor to the rough-cut XML (pre-trimmed) or the markers XML (full timeline with flags).
5. If the editor's Premiere export (FCP7 XML) is available, call `score_cut` and report
   dead-time recall and false-cut seconds. Parity means recall >= 0.75 with false cuts <= 1% of kept time.
