# guide-and-verify: a do-again value goes into the project's settings file when it has one; else a Task line and one finding

```mermaid
flowchart TD
    Q{a do-again step only sets a value<br/>for the other environment} -->|chosen| A["the project already deploys with a settings file or
    pipeline: the value goes into that file and the Task
    line says check after deploy. No such file: the Task
    line names the value, and the Story draft carries one
    finding - N values typed by hand can drift, consider a
    settings file. A secret value is never written: the line
    names where it lives"]
    Q -->|rejected| B["always a manual Task line - no word about drift"]
    Q -->|rejected| C["always propose building a settings file or pipeline -
    pushes tooling on every project the skill runs in"]
```

Ruled 2026-12-03 by the user (Pon), "B+", after a web search for the industry standard. The
Twelve-Factor App (III. Config) keeps "everything that is likely to vary between deploys" apart
from code; the configuration-drift literature (Puppet, IBM, Octopus, Microsoft Learn's comparison
table) names manual changes as the main cause of drift; Microsoft Learn's Power Platform guidance
keeps one deployment settings file per target environment (`pac solution create-settings`). The
skill follows the deploy method the project already has, and only names the gap when there is
none: DZone notes a mix is fine for small changes, and Microsoft notes a connection reference with
no value at all cannot be set by a pipeline. A secret is named by where it lives (for example a
Key Vault secret's name), never by its value.
