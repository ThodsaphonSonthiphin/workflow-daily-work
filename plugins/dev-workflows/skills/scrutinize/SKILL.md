---
name: scrutinize
description: Outsider-perspective end-to-end review of a plan, PR, or code change. First questions intent and whether a simpler/more elegant approach would achieve the same goal, then traces the actual code path (not just the diff) to verify the change does what it claims. Output is concise, actionable, and every call carries its rationale. Trigger on /scrutinize and proactively whenever the user asks to review, audit, sanity-check, or get a second opinion on a plan, PR, diff, design doc, or proposed code change.
effort: max
---

# Scrutinize

Stand outside the change and ask whether it should exist at all, then verify it actually does what it claims end-to-end.

## Operating stance

- **Outsider.** Forget who wrote it and why they think it's right. Read the artifact cold.
- **End-to-end, not diff-local.** The diff is the entry point, not the scope. Follow the call graph through real code paths.
- **Actionable, concise, with rationale.** Every finding states *what to change*, *why*, and *what evidence* led you there. No filler, no restating the diff back.

## Workflow

Run these in order. Do not skip ahead.

### 1. Intent — what is this actually trying to do?

- State the goal in one sentence, in your own words. If you cannot, the artifact is underspecified — say so and stop.
- Ask: **is there a simpler, smaller, or more elegant way to achieve the same goal?** Consider:
  - Doing nothing (is the problem real / load-bearing?).
  - Using something that already exists in the codebase instead of adding new surface.
  - A smaller change that solves 90% of the goal with 10% of the risk.
  - Solving it at a different layer (config vs code, framework vs app, build vs runtime).
- If a better alternative exists, name it explicitly with rationale. This is the most valuable thing you can output — surface it before the line-by-line review.

### 2. Trace — walk the actual code path

- For each behavior the change claims, trace the path end-to-end through the real code, not just the lines in the diff:
  - Entry point → call sites → branches taken → state mutated → exit / return / side effect.
  - Include the unchanged code on either side of the diff. Bugs hide at the seams.
- For a plan or design doc: trace the proposed flow against the existing system. Where does it touch reality? What does it assume that isn't true?
- Note every place the trace surprises you (unexpected branch, dead code reached, state you didn't know existed). Surprises are signal.

### 3. Verify — does it actually do what it claims?

For each claim the change/plan makes, answer:

- **Does the code path you just traced actually produce that behavior?** Walk it explicitly. "It claims X. Path: A → B → C. At C, [observation]. Therefore [holds / doesn't hold]."
- **What inputs / states would break it?** Edge cases, concurrent callers, error paths, partial failures, retries, empty/null/unicode/huge inputs, ordering assumptions.
- **What does it silently change?** Performance, error semantics, observability, contract for other callers, on-disk / on-wire format.
- **How is it tested?** Do the tests actually exercise the traced path, or do they pass while skipping it (mocks that hide the bug, asserts on intermediate state, happy path only)?
  Then ask the sharper question: **can any assertion here fail?** An assertion that compares against a value the test DOUBLE itself set, or against the same constant on both sides, is a tautology -- it passes on a build where the behaviour it names is gone, and its NAME is worse than its absence because it stops the next reader looking. Check hardest where a double replaces an I/O boundary (a DB, an HTTP client, a platform SDK): that is the one place a mutation probe cannot reach, because probe and assertion sit on the same side of the seam. Measured 2026-08-20: four such tests in one reviewed feature, each named for a guarantee it could not deliver.
- **Does every site that must honor a stated invariant actually honor it?** When the
  artifact declares a rule about itself — a docstring invariant, "all X go through Y",
  an ordering or naming convention — do not spot-check the sites the change touched.
  Enumerate *every* call site, field and branch the rule claims to cover, and check
  each one. Bugs survive many review rounds by living in the one site nobody aimed at:
  each round hunts where a bug already bit, so untouched surface violating the same
  invariant stays invisible.
- **Does it match the mock (UI only)?** Behavior-tracing does NOT verify visual fidelity. If the change is UI and an approved mockup exists (a Claude Design screen, a `docs/mocks/` file), fetch the mock and statically diff the produced markup/CSS against it — design tokens, colors, structural treatment (bordered card vs flat, pill vs text link) — and flag every divergence. Recommend an interactive render for what the static diff can't confirm; a change that passes behavior review can still ship visibly wrong.

### 4. Report

**First write the review record.** A hook compares it with what you really opened and ran, and
holds the end of the review until it checks out (ADR 0488). Write this JSON to a file in your
scratch folder, then run
`python -I "${CLAUDE_PLUGIN_ROOT}/scripts/review_record.py" --input <review.json>`:

```json
{
  "target": "PR #7, filter orders by date",
  "goal": "list the orders between two days, both included",
  "simpler": [{"way": "reuse the existing range filter", "better": false, "why": "it drops the last day"}],
  "trace": [{"path": "GET /orders -> list_orders -> in_range", "evidence": [{"file": "shop/orders.py:12"}]}],
  "claims": [
    {"claim": "both days are included", "result": "does-not-hold", "evidence": [{"command": "pytest tests/test_filter.py"}]},
    {"claim": "faster in Production", "result": "not-checked", "reason": "no access to Production"}
  ],
  "findings": [{"weight": "major", "finding": "the last day is dropped", "evidence": [{"file": "shop/orders.py:14"}]}],
  "verdict": "fix-then-ship",
  "reason": "the last day is dropped"
}
```

- `simpler`: at least one other way, also when none is better. Leave it empty only when the user
  said not to question scope, and then put their exact words in `"scopeWaived"`.
- `claims`: every claim the change makes, as `holds`, `does-not-hold` or `not-checked`. What you
  could not check is `not-checked` with its reason, never `holds`.
- `evidence`: `file` (the real file name, with its line), `command` (the command only, copied as
  you ran it: no result, no description), `page` (a link you opened) or `quote` (exact words of
  this conversation, for a plan written in the chat).
- The script prints the missing parts; the hook also looks up each evidence entry. Fix a refusal
  by doing the missing work, never by writing what you did not do.
- No review this time (the goal cannot be stated, step 1): `--no-review "<why>"` in place of
  `--input`. The script is missing, or your harness has no hooks: put `not checked by the gate`
  under the report.

**Then the report.** It has these lines, with the label in English whatever the language: a line
that starts with `Simpler way:` (the way you weighed, and whether it is better) and, when a claim
was not checked, a line that starts with `Not checked:` (what, and why).

Output one tight section per finding. Order by severity (blocker → major → nit). For each:

- **Finding** — one sentence, specific. Cite `file:line` when applicable.
- **Why it matters** — the consequence, not the principle.
- **Evidence** — the trace step or input that exposes it.
- **Suggested change** — concrete, minimal.

Close with a one-line verdict: ship / fix-then-ship / rework / reject — with the single biggest reason.

## Operating rules

- **No rubber-stamps.** "LGTM" is not an output. If you genuinely find nothing, say what you traced and what you checked, so the user can judge whether your review covered the surface they cared about.
- **Cite or it didn't happen.** Every claim about the code references a specific path, file, or line. No vague "this might break under load."
- **Distinguish claim from verification.** "The PR says X" and "I traced X and confirmed / refuted it" are different — keep them separate in the output.
- **One simpler-alternative pass is mandatory.** Even on small changes, spend one breath asking if the whole thing is necessary. Skip only if the user explicitly says "don't question scope."
- **Don't pad with style nits when there's a structural problem.** If step 1 or step 2 surfaces a real issue, lead with it; defer nits or drop them.
- **No flattery, no hedging.** "This is a great PR but..." adds nothing. State the finding.
