# trip-vlog: one command runs SPAutoCut's trip pipeline, reads its QA and sends one push

```mermaid
flowchart TD
    Q{"how does the owner run a trip's vlogs<br/>and learn how the run went?"} -->|chosen| A["a: a skill trip-vlog in media-workflows:<br/>/trip-vlog TRIP runs stitch, LUTs, one video per day,<br/>reads the QA and fixes an error,<br/>keeps TRIP/_vlog/run.log, one push at the end"]
    Q -->|rejected| B["b: a note file the agent is pointed at each run -<br/>the owner must remember to point it there"]
    Q -->|rejected| C["c: no note, the owner asks in words -<br/>the steps drift from run to run"]
    Q -->|rejected| D["d: one orchestrator script in SPAutoCut -<br/>fixing a QA error and the push need an agent;<br/>the arithmetic is in tested scripts already"]
```

Status: accepted (owner, 2026-12-07, "ก" to each of three questions on decision ticket `run-status`, map ai-vlog-pipeline in the SPAutoCut repository; built on ticket `run-status-build`). The SPAutoCut decision log holds the three answers. This ADR records where the skill lives and what it does.

`trip-vlog` sits beside `cut-vlog` in the opt-in `media-workflows` plugin. SPAutoCut decided on 2026-12-06 that the skills that drive its pipeline live there. The skill holds no logic of its own that a script could hold.

**What the scripts do.** These are in the SPAutoCut checkout:
- `log_colour.py stitch|luts` stitches the clips and finds the LUTs.
- `day_split.py direct` cuts one 9:16 video per day and reframes each to 16:9.
- `day_split.py qa` reads AutoCut's QA (`<video>.qa.json`) and exits 1 when a video has an error.

**What the skill adds** is what needs an agent:
- the order of the steps;
- fixing a day whose video has a QA error, with at most two rebuilds;
- `run.log`;
- one push notification through the harness's push mechanism, at the end or on a failure.

**What it never does:**
- upload a video;
- touch the device folders;
- write outside `<trip>/_vlog/` and `<trip>/dji 360 stitched/`.

## Consequences

- `media-workflows` goes to 0.2.0. Its description now covers both skills, and "Mac + Edits only" becomes "Mac only".
- The skill needs an SPAutoCut checkout. It looks for one in the current folder and asks for the path otherwise. It hard-codes no path.
- AutoCut's QA checks only the 9:16 edit. The 16:9 file is the same edit reframed and gets no QA of its own; the skill says so in every final message.
- A failed step stops the run. Whether a run resumes or starts again is SPAutoCut ticket `run-recovery`.
