---
name: trip-vlog
description: 'Make the vlogs of a trip or a day from a trip folder on a Mac with SPAutoCut (the AutoCut fork): stitch the DJI Osmo 360 .OSV clips, find the D-Log M LUTs, cut one 9:16 and one 16:9 video per day into <trip>/_vlog/, read AutoCut''s QA, fix a video with a QA error, keep <trip>/_vlog/run.log, and send one push notification when the run ends or fails. Use when the user says /trip-vlog, make the trip vlog, run the pipeline on this trip folder, ทำ vlog ทริป, ทำคลิปจากโฟลเดอร์ทริป, ตัดคลิปทริปนี้, or asks to re-run one day of a trip. Do not use it for an Edits project (that is cut-vlog), to upload or post a video, or on a folder that is not a trip folder with one subfolder per device.'
argument-hint: "<trip folder>"
---

# Trip vlog

**For the owner — one run in five lines:**
1. Copy each device's files, as recorded, into the trip folder: one subfolder per device (`dji 360`, `dji action 5 pro`, `s24 ultra`). The folder's name is the trip's name.
2. Run `/trip-vlog <trip folder>`.
3. Wait for the push notification (on the Mac, or the phone with Remote Control on).
4. Watch every video in `<trip folder>/_vlog/`.
5. Upload the ones you keep by hand.

The method is fixed, and every step leaves a line in `run.log`:

```
0 pre-flight → 1 stitch → 2 LUTs → 3 one video per day, 9:16 then 16:9 → 4 QA (fix errors) → 5 run.log + push
```

## Where things live

| What | Where |
|---|---|
| the footage | `<trip>/<device>/`, as copied from the cards and the phone; never changed, moved or deleted |
| stitched 360 clips | `<trip>/dji 360 stitched/` (read as footage) |
| everything the run makes | `<trip>/_vlog/`: `<day>-9x16.mp4`, `<day>-16x9.mp4`, `<day>.fcproj`, the QA (`<day>-9x16.qa.json`, `.qa.png`), contact sheets, `days.json`, `luts.json`, `run.log` |
| the scripts | in the SPAutoCut checkout: `spautocut/scripts/log_colour.py` and `spautocut/scripts/day_split.py` |

A folder whose name starts with `_` or `.` is never read as footage, so a second run never reads its own videos.

## Phase 0 — Pre-flight

1. **The SPAutoCut checkout (`<repo>`).** The current folder when it holds `spautocut/scripts/day_split.py`; else ask the user where their SPAutoCut checkout is. Stop if there is none.
2. **The trip folder (`<trip>`).** The argument. It must be a folder. Quote it in every command: trip names have spaces and Thai letters.
3. **The tools.**
   - `<repo>/target/release/filmcraft-cli` must exist. If it is missing, say that a build takes several minutes and run `cargo build --release -p filmcraft-cli` in `<repo>`.
   - `rosmo360` is needed only when there is an `.OSV`. `log_colour.py` looks on the PATH, then in `~/.local/rosmo360/bin/`.
   - `exiftool` must be on the PATH.
4. **Make `_vlog` and start the log.** Create `<trip>/_vlog/`. Every step from here appends to `<trip>/_vlog/run.log`: first a header line, then the step's own output. Run each step as:

   ```bash
   set -o pipefail
   printf '== %s %s\n' "$(date '+%F %T')" "<step>" >> "<trip>/_vlog/run.log"
   <command> 2>&1 | tee -a "<trip>/_vlog/run.log"
   ```

   Run the long steps (stitch, the videos) in the background when your harness can do that, and wait for them to finish. Never poll in a tight loop.
5. **Show the plan.** Run `python3 "<repo>/spautocut/scripts/day_split.py" days "<trip>"`, then tell the user in a few lines:
   - the trip's name;
   - the days and their file counts;
   - how many `.OSV` clips still need stitching;
   - the undated files, which go in no video.

   Stop if no day was found. Otherwise go on without asking: one command runs the whole trip.

## Phase 1 — Stitch

Only when the plan listed `.OSV` clips that are not stitched yet:

```bash
python3 "<repo>/spautocut/scripts/log_colour.py" stitch "<trip>"
```

It writes `<trip>/dji 360 stitched/<clip>.mp4`, dated with the clip's recording time. It skips a clip that is already stitched.

## Phase 2 — LUTs

```bash
python3 "<repo>/spautocut/scripts/log_colour.py" luts "<trip>" --out "<trip>/_vlog/luts.json"
```

A D-Log M clip whose camera has no `.cube` in `~/SPAutoCut-luts` is named on stderr. That clip stays flat: say so in the final message.

## Phase 3 — One video per day

```bash
python3 "<repo>/spautocut/scripts/day_split.py" direct "<trip>" --aspects 9:16,16:9 -- --input-luts "<trip>/_vlog/luts.json"
```

- Put the user's own wishes in `--brief "…"` (before the `--`). Add `--free-order` when they let the director pick the order.
- Each day is cut once in 9:16. The 16:9 file is the same edit reframed: the same shots and the same length.
- To make one day again, add `--day <YYYY-MM-DD>`.

## Phase 4 — QA

```bash
python3 "<repo>/spautocut/scripts/day_split.py" qa "<trip>"
```

- **Exit 0:** no video has a QA error. Warnings are in the output and in `run.log`.
- **Exit 1:** a video has an error.
  1. Read its messages, and look at its `<day>-9x16.qa.png` and `<day>-9x16.sheet.jpg`.
  2. Make that day again with `--day`, with a change that answers the finding.
  3. Run `qa` again.
  4. At most two rebuilds per day. After that the day is **failed**: name it, with its errors, in the push and in the final message.

AutoCut's QA checks the 9:16 edit. The 16:9 file is that edit reframed and has no QA file of its own; the owner's watch covers it. Never call a video with a QA error ready.

## Phase 5 — Log the end and send the push

1. Append one closing line to `run.log`: `== <time> done: <N> day(s), <M> video(s), QA errors <E>, warnings <W>`. A failed run gets `== <time> failed: <day> <step>: <reason>`.
2. Send one push notification through your harness's push mechanism. In Claude Code that is the push notification tool.
   - One line, under 200 characters, in the user's language.
   - Ready: `<trip>: 3 วัน 6 video พร้อม, QA error 0, warning 4` ("3 days, 6 videos ready").
   - Failed: `<trip>: พังที่ 2026-11-29 direct: <reason>` ("failed at …").
   - If the harness has no push, or reports it was not sent because the user is watching, say that in the final message.
3. The final message lists:
   - the videos, with their paths;
   - the warnings, one line each;
   - the undated files that went in no video;
   - the clips left flat for want of a LUT;
   - a reminder that 16:9 has no QA of its own;
   - "watch them, then upload by hand".

## When a step fails

A step that exits non-zero:
1. Append its error to `run.log`.
2. Send the failed push.
3. Stop.

Do not run the step again blindly: the same input fails the same way. Say what failed and what you think caused it. Then wait for the user.

## Never

- **Upload or post a video.** The owner uploads by hand after watching.
- **Change, move or delete a file under the device folders.** They are the originals.
- **Write anywhere but `<trip>/_vlog/` and `<trip>/dji 360 stitched/`.** The one exception is the CLI build in `<repo>`.
- **Send a push for progress.** There is one push per run, at its end.
