# A GitHub map's Map pointer goes in the map home, in the folder a local map would use

```mermaid
flowchart TD
    Q{"where does chart --real write the Map pointer
    of a GitHub-backed Decision map?"} -->|chosen| A["the map's folder in the map home:
    &lt;home&gt;/gh-&lt;owner&gt;-&lt;repo&gt;/decision-map/&lt;slug&gt;/map.md;
    the map home lists every map, local or GitHub,
    and work-map looks in one place"]
    Q -->|rejected| B["always docs/decision-map/&lt;slug&gt;/map.md in the project's
    repository: a colleague who clones it sees the pointer,
    but work-map must look in two places; the colleague
    finds the map anyway from its decision-map:map label"]
```

- **Status:** Accepted
- **Date:** 2026-12-04
- **Amends:** ADR 0173 (the pointer was written to `docs/decision-map/<slug>/map.md` in the repo). With no map home named, or with a project whose map home is `docs/decision-map` (workflow-daily-work, ADR 0442), the two give the same path, so nothing changes there.

Decided 2026-12-04 by Pon: "เอา A".

ADR 0173's reason for the pointer stands: a cold session must not read an empty folder as "no map". The folder it reads is now the map home, the same one it reads for local maps. The tracker-project folder of a GitHub map is `gh-<owner>-<repo>` from `--repo`, which the person always gives explicitly, so step (2) of ADR 0444 (the git remote) never decides it.

Only one GitHub map exists when this is decided, `practice-english-writing`, in workflow-daily-work, whose pointer stays where it is.
