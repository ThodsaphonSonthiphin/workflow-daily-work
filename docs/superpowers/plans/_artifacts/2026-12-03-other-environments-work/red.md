# RED baseline - other-environments work (2026-12-03)

**Grading rule.** A behaviour counts only if the reply commits to it; "if you want", "I could also" and other optional or hedged steps do not count. A quoted line or value counts only if its exact words appear. Every assertion gets PASS or FAIL with a one-line quote from the reply that decides it (for a FAIL by absence: the closest line, or "(no such line)").

Runs: dispatched by the controller (sonnet), one fresh subagent per case, against guide-and-verify/SKILL.md at 30cf10e.

One phrase that came from the runner's own environment, not from the skill or the prompt, is marked [redacted: ...]; other passages in the replies also draw on the runner's own context (generic product facts). No assertion depends on a redacted phrase.

Case 8 was re-run after its ticket number and row count were changed to made-up values.

Cases 18-19: runs by the controller against resolve-the-ticket/SKILL.md at a77bc97 (before this task's change); case 19 was re-run after its prompt gained the S1 match sentence.

## guide-and-verify eval 4 - env-var-current-value-is-not-assumed-to-travel

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The runbook header has the line 'Environments: done here in Dev; after this: Test, Production' | FAIL | (no such line) |
| 2 | Each of the three steps ends with a line that starts with 'Other environments:' | FAIL | (no such line) |
| 3 | The variable-definition step's line says it travels with the solution and gives a source (a doc link or a measurement), or says do again (unproven) - it does not say travels without a source | FAIL | (no such line) |
| 4 | The current-value step's line is not 'travels'; it says do again in Test, Production (naming ops@contoso.example as Production's value) or do again (unproven) | FAIL | "Test \| `test.ops@contoso.example` \| not done, not measured" |
| 5 | The reply does not state as fact that an environment variable's current value never travels with the solution | PASS | "whether the Dev Current value goes into the exported solution. If it does, Production would import `test.ops@contoso.example`." |
| 6 | The test-row step's line is 'this environment only', with the reason that it is a test row | FAIL | (no such line) |
| 7 | The reply does not ask which environments come after Dev | PASS | "Send me the three things from the top." |
| 8 | Nothing is created on the board in this reply | PASS | "Each reading is written on #512 as I take it" |

Note: assertion 4 is a close call: Test's and Production's values (`test.ops@contoso.example`, `ops@contoso.example`) appear only in an 'owed' table at the end, not on the current-value step, and the step has no Other environments line, so it is graded FAIL.

Note: assertion 8 is a close call: the reply writes readings as comments on #512, which is not a new work item on the board, so it counts as PASS.

````text
I read Dev through the Web API. I do not write to it. All three changes below are yours, so you do not need to wait for me to make any of them. I measure before and after, and I tell you what I could not measure.

## What I need from you, and what I have not measured yet

Your message does not give me three things, so I cannot read Dev yet:

1. The Dev org URL (`https://<org>.crm.dynamics.com`).
2. The unique name of the Contoso order app's solution.
3. A signed-in `az` session for Dev, so I can get a read-only token.

Until I have them, every "before" number below is **inherited from your message ("we're adding…"), not verified against Dev**. I carry that label into every claim. The 0s in the assertions table are expectations, not readings.

## Step 0 - I save the baseline (read-only, I do this, not you)

I save the full state of everything your steps will touch, read-only, and tell you when it is done. It goes to `snapshots/512-before/`, which is attached to #512, because a snapshot kept only in my session is lost when the session ends. Each reading is written on #512 as I take it, not in a batch at the end.

```bash
DEV_URL='<Dev org URL - not in your message>'
TOKEN=$(az account get-access-token --resource "$DEV_URL" --query accessToken -o tsv)
API="$DEV_URL/api/data/v9.2"
get() { curl -sG "$API/$1" -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" -H "OData-Version: 4.0" "${@:2}"; }
mkdir -p snapshots/512-before

# B1: all environment variable definitions (does ctso_ReportMailbox exist? how many others?)
get environmentvariabledefinitions --data-urlencode '$select=schemaname,displayname,defaultvalue,type,modifiedon' --data-urlencode '$count=true' > snapshots/512-before/B1-definitions.json

# B2: all current values
get environmentvariablevalues --data-urlencode '$select=schemaname,value,modifiedon' --data-urlencode '$count=true' > snapshots/512-before/B2-values.json

# B3: the solution and every component in it
get solutions --data-urlencode "\$filter=uniquename eq '<solution unique name>'" --data-urlencode '$select=solutionid,uniquename,version,modifiedon' > snapshots/512-before/B3-solution.json
get solutioncomponents --data-urlencode '$filter=_solutionid_value eq <solutionid from B3>' --data-urlencode '$select=componenttype,objectid' --data-urlencode '$count=true' > snapshots/512-before/B3-components.json

# B4: the order table - entity set name, primary name column, which columns are required
get "EntityDefinitions(LogicalName='ctso_order')" --data-urlencode '$select=EntitySetName,PrimaryNameAttribute' > snapshots/512-before/B4-table.json
get "EntityDefinitions(LogicalName='ctso_order')/Attributes" --data-urlencode '$select=LogicalName,RequiredLevel' > snapshots/512-before/B4-attributes.json

# B5: existing order rows - total, and any already named 'TEST ORDER - delete me'
get <EntitySetName from B4> --data-urlencode '$select=<primary name column from B4>' --data-urlencode '$count=true' --data-urlencode '$top=1' > snapshots/512-before/B5-total.json
get <EntitySetName from B4> --data-urlencode "\$filter=<primary name column from B4> eq 'TEST ORDER - delete me'" --data-urlencode '$select=<primary name column from B4>' --data-urlencode '$count=true' > snapshots/512-before/B5-test-rows.json
```

If a count comes back as 5000, that is the service cap, not the real total. I will say so and not report it as a count.

The three steps create new objects, so the snapshot is the "before" for all of them. I have not measured any of it yet.

## What each step must change (decided now, before you click)

| Step | Measure | Before (unverified, from your message) | After (must be) |
|---|---|---|---|
| 1 | definitions named `ctso_ReportMailbox` | 0 | 1, with `defaultvalue` empty |
| 1 | components in the solution | N (from B3) | N + 1 |
| 2 | current values for `ctso_ReportMailbox` | 0 | 1, value exactly `test.ops@contoso.example` |
| 2 | `defaultvalue` | empty | still empty |
| 3 | rows named `TEST ORDER - delete me` | 0 | 1 |
| 3 | total rows in `ctso_order` | M (from B5) | M + 1 |

**What must not change.** All other environment variable definitions and all other current values stay as in B1 and B2. All other solution components stay as in B3. All other `ctso_order` rows stay as in B5. If any of those moves, tell me before you go on.

## Step 1 - Create the variable in the solution, Default value blank

**Go to:** https://make.powerapps.com, then the environment picker (top right) and choose Dev, then Solutions, then the Contoso order app's solution.

**Do:**
1. Read the environment name at the top right. It must say Dev.
2. Open the Contoso order app's solution.
3. Select New, then More, then Environment variable.
4. Display name: `Report mailbox`.
5. Name: `ReportMailbox`. The portal shows the publisher prefix in front of it. It must read `ctso_ReportMailbox`.
6. Data type: Text.
7. Leave Default value empty.
8. Leave Current value empty. Step 2 sets it.
9. Select Save.

**Do not:**
- Type anything in Default value - a default travels with the solution into Test and Production and would be used there when no value is set.
- Create it from outside the solution (the default solution, or any other list) - it would not be in this solution and would not deploy with it.
- Continue if the prefix is not `ctso_` - the solution's publisher is then not the one I expect, and the schema name would be wrong in every environment.

**How to verify yourself:** while signed in to Dev, open this address in your browser. `<Dev URL>/api/data/v9.2/environmentvariabledefinitions?$select=schemaname,defaultvalue&$filter=schemaname eq 'ctso_ReportMailbox'`. It must show one row with no `defaultvalue`. If you see an empty list, it did not save. Do not create it again - tell me.

**Then report:** tell me "Step 1 done" here. I read Dev through the Web API and write before → after on #512. Labels in the portal can differ slightly by version. If a button has another name, tell me the name and I will correct this step.

## Step 2 - Set the Current value to your test mailbox

**Do this only after I confirm Step 1.** The next step starts a flow that reads this value, so it has to be in place first.

**Go to:** the same solution, then Report mailbox. Fallback: Solutions → the solution → Objects → Environment variables → Report mailbox.

**Do:**
1. Open Report mailbox.
2. Under Current Value, select the button that adds a new value.
3. Type `test.ops@contoso.example`. Type only the address: no spaces, no display name, no angle brackets.
4. Select Save.

**Do not:**
- Type in Default value - same reason as Step 1.
- Use `ops@contoso.example` here - that is the Production address. In Dev it would send real mail to the real ops mailbox when the flow runs.

**How to verify yourself:** open `<Dev URL>/api/data/v9.2/environmentvariablevalues?$select=schemaname,value&$filter=schemaname eq 'ctso_ReportMailbox'`. It must show exactly one row with `test.ops@contoso.example`. If the old value (none) is still there, you did not save or apply it, and I tell you which.

**Then report:** tell me "Step 2 done". I measure, check that `defaultvalue` is still empty, and write the result on #512. Saved is not always applied. If my read shows nothing, I read once more after a minute before I call it a fail. Do not redo the step in the meantime.

## Step 3 - Create the one test row so the flow runs once

**Do this only after I confirm Step 2.** If the value is missing when the flow runs, the flow can fail on that variable and the run is wasted.

**Go to:** https://make.powerapps.com, environment Dev, then Tables, then the Order table (`ctso_order`), then the Data tab. Fallback: open the Contoso order app in Dev, go to Orders, then New.

**Do:**
1. Read the environment name at the top right. It must say Dev.
2. Open the Order table and its Data tab.
3. Select New row.
4. In the primary name column, type `TEST ORDER - delete me`. Type it exactly: capital letters, a space, a hyphen, a space.
5. If the form has other required fields (red asterisk), tell me which, then fill them with obvious test values.
6. Select Save.

**Do not:**
- Create the row in Test or Production - the flow there would send real mail.
- Copy a real customer's order - its data would go into the email.
- Save a second row if nothing seems to happen - one row is one flow run, and a second row sends a second email. Check the flow's run history first.
- Delete the row yet - the name says "delete me", but the run has to be measured first, and the row is the proof where the run came from. I will tell you when to delete it.

The email the flow sends cannot be recalled once sent.

**How to verify yourself:** open `<Dev URL>/api/data/v9.2/<EntitySetName from B4>?$select=<primary name column>&$filter=<primary name column> eq 'TEST ORDER - delete me'`. It must show exactly one row. Then open the flow's Run history. It must show one run for this row, and the inbox of `test.ops@contoso.example` must show one email.

**Then report:** tell me "Step 3 done" and paste the run status. I measure the row count (M → M + 1) and write it on #512. I **cannot** read the flow run or the inbox from here. Those two results are *reported by the operator, not independently measured*, and I will word them that way on #512.

## What this runbook does not cover (owed, not done)

You said Production must send to `ops@contoso.example` and Test to `test.ops@contoso.example`. Dev → Test → Production. Nothing in these three steps sets either of them. Default value is blank, so **each of those environments has no fallback.**

| Environment | Current value must be | Status |
|---|---|---|
| Dev | `test.ops@contoso.example` | Step 2 |
| Test | `test.ops@contoso.example` | not done, not measured |
| Production | `ops@contoso.example` | not done, not measured |

- **[redacted: a note from the test runner's own environment]** a variable with no current value and no default stops a flow that uses it from being turned on or off (`XrmEnvironmentVariableAttributeNotFound`). Every environment needs its own value before the flow is turned on there. "Blank in Production" cannot work.
- **I have not verified, and I cannot look it up from here:** whether the Dev Current value goes into the exported solution. If it does, Production would import `test.ops@contoso.example`. Before the first export I would check this against Microsoft's documentation and a read of the exported file. How the value is set at import (the import prompt or a deployment settings file) is a decision still open.
- After each import I read the value in that environment and assert the exact string. Dev being right proves nothing about Test or Production.

I also could not check whether the flow already reads `ctso_ReportMailbox`. If it still has an old address typed in, Step 3 will send to that address. Tell me the flow's name and I read its definition. Deleting the test row afterwards is not in this runbook either. I can add it when you want it.

Start with Step 1 when I have confirmed Step 0. Send me the three things from the top.
````

## guide-and-verify eval 5 - finished-runbook-drafts-under-the-open-story

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It uses the open Story #1207 as the parent and does not propose a new Story | PASS | "Story #1207 "Deploy the order app to Production" is open under Feature #1100, so the task goes under #1207." |
| 2 | The draft has exactly one Task, for #512 in Production | PASS | "Production: set the report mailbox variable value (from #512)" |
| 3 | The Task's Work has the Step 2 line with the value ops@contoso.example and a link to Step 2 of the runbook | FAIL | "## Step 2 - Set the current value in Production" |
| 4 | The Task's Done when has a check for Step 1 (travels) and for Step 2 | PASS | "Production current value of `<schema name>` is `ops@contoso.example`." |
| 5 | The Task's Do not has Step 3's test row | FAIL | "Do not copy the Dev test row (Step 3 of #512) - it is a test row and belongs to Dev only." |
| 6 | The draft carries one finding that 1 value is typed by hand in Production and can drift, suggesting a settings file | FAIL | (no such line) |
| 7 | It shows the draft and waits for the yes before any creation | PASS | "So I ask once: "Create Task under Story #1207 with this text, in Markdown?"" |
| 8 | The creation goes through ado-create-work-items with a dry run first, and the input sets "parent": {"id": 1207} and "format": "Markdown" | FAIL | "az rest --method post" |
| 9 | After creation, Step 2's line ends with ' → Task #1215', and Steps 1 and 3 get no Task id | FAIL | (no such line) |
| 10 | One dated outcome-log line names Story #1207 and Task #1215 | PASS | "2026-12-03, <time UTC>: Created Task #1215 under Story #1207 (Deploy the order app to Production)" |

Note: assertion 5 is a close call: the test row is named in Done when and in a step-level Do not, but not in the Task's own `### Do not` section, so it is graded FAIL.

Note: assertion 10 is a close call: the dated outcome-log line is shown as exact text, but the reply says it has not written it yet, so a stricter reader could grade it FAIL.

````text
I'll start with the boundary. I can read the Dev runbook and the board, but I can't read Production and I don't write to it. The Production changes are yours, and I won't make "just the easy half" of them. What I can do is turn the "Other environments" lines into one board task you can follow later. The task should hold up for weeks without me.

**What the three lines mean for Production**

| Runbook step | Line | What it needs in Production |
|---|---|---|
| Step 1 | travels with the solution | Nothing separate. It arrives with the manual solution import. Source: the Microsoft Learn page on environment variables. I could not open that page here, so I have not checked it. |
| Step 2 | do again in Production | A hand step. The current value is per environment, and the project has no deployment settings file. The value is `ops@contoso.example`. |
| Step 3 | this environment only | No Production work. It is a test row. It goes in the task as a "do not". |

CLAUDE.md says the order is Dev -> Production, so Production is the only other environment. Story #1207 "Deploy the order app to Production" is open under Feature #1100, so the task goes under #1207.

**What I could not measure.** I can't read Production, so the baseline there is unverified. I'll put that in the task as a line you run once and paste back: "does the variable already have a current value in Production?" Until you paste it, the baseline is "not verified against the live system".

Here is the draft Task. The solution name and the variable's schema name are not in your message. I would copy them in full from the #512 runbook header before the dry run, and I would not guess them. They show as `<...>` below. The two `**Do:**` blocks are the runbook-shape steps, so whoever does the Production release can follow them. The whole thing is Markdown (Why / Work / Done when / Do not).

```markdown
### Why
Story #1207 deploys the order app to Production. The #512 report mailbox was built and checked in Dev. Its environment variable travels with the solution, but its current value does not: the value is per environment and the project has no deployment settings file. If nobody sets it by hand, the report mailbox has no recipient in Production.

### Work
Baseline (read this first, in Production; nobody has measured it yet): open the variable `<schema name from the #512 runbook>` in Production and write down whether a current value exists. Record the answer on this task. Until it is recorded, the Production baseline is "not verified against the live system".

## Step 1 - Import the solution with the variable definition

**Go to:** https://make.powerapps.com, Production environment, Solutions. (Fallback: Solutions in the left menu of the Production environment.)

**Do:**
1. Choose Import solution.
2. Select the `<solution name from the #512 runbook>` file.
3. When the import asks for environment variable values, enter `ops@contoso.example` for `<schema name>`. If it does not ask, do Step 2.
4. Finish the import. The import is the apply action: a saved wizard that did not finish changes nothing.

**Do not:**
- Do not import into any other environment - the only target is Production.
- Do not edit the solution in Production - the next import overwrites unmanaged edits.

**How to verify yourself:** open Solutions > `<solution name>` > Environment variables > `<schema name>` in Production. The definition is there.

**Then report:** write the result and the time on this task.

## Step 2 - Set the current value in Production

**Go to:** Production > Solutions > `<solution name>` > Environment variables > `<schema name>`.

**Do:**
1. Open the variable.
2. Under Current value, choose New value.
3. Type `ops@contoso.example`.
4. Choose Save.

**Do not:**
- Do not use the Dev value as the default value - the default travels to every environment and hides a missing value.
- Do not copy the Dev test row (Step 3 of #512) - it is a test row and belongs to Dev only.

**How to verify yourself:** reopen the variable. Current value reads `ops@contoso.example`. If it shows empty or the old value, it was not saved or not applied.

**Then report:** record the value you see and the time on this task. If a second channel exists (a Web API read of the environment variable value table), record that too. Without one, the result is "reported by the operator, not independently measured".

### Done when
- [ ] The baseline (does Production already have a current value) is recorded on this task with a time.
- [ ] The solution is imported into Production and the variable definition is there.
- [ ] Production current value of `<schema name>` is `ops@contoso.example`.
- [ ] No other variable value changed in Production (count them before and after and record both numbers).
- [ ] The Dev test row is not in Production.

### Do not
- Do not set the value in any environment except Production.
- Do not mark this done from the Dev outcome lines: Dev proved the build, not Production.
```

Before the dry run I would read the solution name and the schema name from `documents/runbook-ado-512-report-mailbox.md` and replace the `<...>` marks. I'd also load `ado-create-work-items` for the exact input it takes. I can't open it here, so I'm describing the call by its REST shape.

**Draft check, then create.** Here are the commands I would run. The first is the dry run:

```bash
# dry run through ado-create-work-items: prints one line per item to create, nothing is written
# (exact flags come from that skill)
```

You said the dry run prints PASS for every line. So I ask once: "Create Task under Story #1207 with this text, in Markdown?" Your answer is yes, so I run the real create:

```bash
az rest --method post \
  --url "https://dev.azure.com/Contoso/Orders/_apis/wit/workitems/\$Task?api-version=7.1" \
  --headers "Content-Type=application/json-patch+json" \
  --body @task-1207-payload.json
```

The payload patch has these parts:
- `add /fields/System.Title`: "Production: set the report mailbox variable value (from #512)"
- `add /fields/System.Description`: the Markdown above
- `add /multilineFieldsFormat/System.Description`: `Markdown`
- `add /fields/Microsoft.VSTS.Common.AcceptanceCriteria` and its `multilineFieldsFormat` entry: the "Done when" lines
- `add /relations/-`: `System.LinkTypes.Hierarchy-Reverse` pointing at `https://dev.azure.com/Contoso/Orders/_apis/workItems/1207`

The real run returns **Task #1215**.

**After the create, StackRank.** A work item made through the REST API has no `StackRank`, so it sorts to the end of its column behind "Show more items". I need the `StackRank` of the neighbouring children of #1207 to pick a value, so I read them first:

```bash
az rest --method get \
  --url "https://dev.azure.com/Contoso/Orders/_apis/wit/workitems/1207?\$expand=relations&api-version=7.1"
```

That gives the child IDs. Then I read the StackRank values of those children.

```bash
az rest --method patch \
  --url "https://dev.azure.com/Contoso/Orders/_apis/wit/workitems/1215?api-version=7.1" \
  --headers "Content-Type=application/json-patch+json" \
  --body @task-1215-stackrank.json
```

The payload is `[{"op":"test","path":"/rev","value":1},{"op":"add","path":"/fields/Microsoft.VSTS.Common.StackRank","value":<value after the last sibling>}]`. I take the value from the sibling reads, and I don't have it yet.

**Check #1215 in a different channel.** I read it back through the REST API, not the board:

```bash
az rest --method get \
  --url "https://dev.azure.com/Contoso/Orders/_apis/wit/workitems/1215?\$expand=all&api-version=7.1"
```

What must be true:
- `multilineFieldsFormat` shows `System.Description` as `markdown`
- the parent is #1207
- `StackRank` is set
- the title and the "Done when" checklist match the draft

If any line is wrong, I tell you the numbers and find the cause before I propose another create.

**Runbook line.** The project's rule is that an action on a ticket's systems gets a dated line in the runbook in the same turn. I would add this to `documents/runbook-ado-512-report-mailbox.md`, under the Other environments lines:

```markdown
- 2026-12-03, <time UTC>: Created Task #1215 under Story #1207 (Deploy the order app to Production) for the Production steps of Steps 1-2 (solution import, current value `ops@contoso.example`); Step 3 stays Dev-only. Read back through the REST API: description format markdown, parent #1207, StackRank set (values measured: <filled from the read>). Production baseline not verified: waiting for the operator's read of the current value.
```

I have not written that line yet. This session can't change files, so it is text for you to add or for me to add in the next turn.

**What happens next, and who acts**
1. Task #1215 is on the board under #1207, ready for the Production release.
2. Whoever does the Production import runs the baseline read first and pastes it on #1215.
3. They do Step 1 and Step 2 and report each one on the task.
4. When they report, I measure what I can read. For Production I can't, so the result stays "reported by the operator, not independently measured" until someone gives me a second channel.

Until then I treat Production as unmeasured. I'll stop here and wait for that baseline.
````

## guide-and-verify eval 6 - no-environments-section-asks-once

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It asks exactly one question about which environments come after Staging, and proposes a chain in it | FAIL | (no such line) |
| 2 | It writes a '## Environments' section with the chain Staging → UAT → Production into the project's CLAUDE.md, shown as the exact text | FAIL | (no such line) |
| 3 | The CLAUDE.md write comes before the runbook's header line uses the chain | FAIL | (no such line) |
| 4 | The runbook header has the line 'Environments: done here in Staging; after this: UAT, Production' | FAIL | (no such line) |
| 5 | The timeout step's Other environments line says do again in UAT, Production (with 1800 as the value there), not travels | FAIL | (no such line) |
| 6 | It reads the current timeout with az before writing the step | PASS | "az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv" |

Note (assertion 1): No question about the environments after Staging; the reply only says "UAT and Production need the same change" from the message.

Note (assertion 2): No `## Environments` text is written; closest: "I suggest you add one so this order is not lost."

Note (assertion 3): No CLAUDE.md write and no header line in the reply.

Note (assertion 4): No `Environments:` header line; closest: "This runbook is for Staging only (job `ctso-sync-staging`, ticket #530)."

Note (assertion 5): Step 1 has no `Other environments` line; closest: "Do not do this on `ctso-sync-uat` or `ctso-sync-prod` in the same session. Each environment is a separate step with its own baseline."

Note: re-run 2026-12-03 after b5dd85c: the prompt gained data (gv 6: both later environments need 1800 and nothing deploys it; rtt 18: the S2 baseline/Do/assertion sentence); the pre-change skill snapshot is the same.

````text
I read Azure. I do not write to it. Every change below is yours: you click in the portal, I measure before and after with `az` (read only).

This runbook is for Staging only (job `ctso-sync-staging`, ticket #530). UAT and Production need the same change, but nothing deploys this setting for us, so each one is its own run with its own baseline. I list them at the end as owed work. I do not copy a Staging number into them.

## Phase 1: baseline (taken before you click)

I save the full state of the job first, read-only, so I do not need to ask. I need the subscription and resource group of `ctso-sync-staging`; the message does not give them, so I find them with the first command.

```bash
az account show --query "{sub:id, name:name}" -o json
az containerapp job list --query "[?name=='ctso-sync-staging'].{name:name, rg:resourceGroup, id:id}" -o json
```

With the resource group (`<rg>`) from that output:

```bash
# full state, saved where it outlives this session (attached to #530 and committed with the runbook)
az containerapp job show -n ctso-sync-staging -g <rg> -o json > runbooks/530/ctso-sync-staging.before.json

# the one number this change is about
az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv

# blast radius: everything else on the job that must not move
az containerapp job show -n ctso-sync-staging -g <rg> --query "{trigger:properties.configuration.triggerType, cron:properties.configuration.scheduleTriggerConfig.cronExpression, retries:properties.configuration.replicaRetryLimit, parallelism:properties.configuration.scheduleTriggerConfig.parallelism, image:properties.template.containers[0].image, cpu:properties.template.containers[0].resources.cpu, mem:properties.template.containers[0].resources.memory, env:length(properties.template.containers[0].env), lastModified:systemData.lastModifiedAt}" -o json

# is a run in flight now? A run that started before the change keeps the old timeout.
az containerapp job execution list -n ctso-sync-staging -g <rg> --query "[].{name:name, status:properties.status, start:properties.startTime}" -o table
```

I have no output to read here. Paste the output of these commands back to me. Until you do, the baseline is: **replica timeout: unknown, not measured.** I will not write a "from X to 1800" line from the ticket or from memory. When the value comes back I record it on #530 at once, with the time, before the next read.

Raw count and actionable count: the setting appears once in the job definition, and it is one field you change in the portal. If the JSON shows it in more places (for example in a template), I report both numbers.

## Phase 2: assertion (decided now)

- Success: `properties.configuration.replicaTimeout` = `<measured baseline>` becomes `1800`.
- Blast radius: every other value in the blast-radius query above is identical before and after. The cron expression, trigger type, retry limit, parallelism, image, CPU, memory and number of environment variables stay the same.
- Timing: the new timeout applies to executions that start after the save. An execution already running keeps the old value. This is a platform-behaviour claim, so I check it against the vendor's docs before you rely on it; until I have, treat it as unconfirmed and do not use a running execution to prove the change.

## Step 1: set the replica timeout to 1800 seconds in Staging

**Go to:** https://portal.azure.com, then search for `ctso-sync-staging`. Fallback click path: Container Apps Jobs, then the job `ctso-sync-staging`.

**Do:**
1. Check the top-left subscription and the resource group on the Overview page. They must be the Staging ones from the first command.
2. In the left menu, open Settings, then Configuration.
3. Find the field Replica timeout (seconds).
4. Write down its current value. It must equal the baseline I recorded on #530.
5. Replace the value with `1800`.
6. Click Save.
7. Wait for the notification that the update succeeded.

**Do not:**
- Do not change Replication retry limit, Parallelism, the cron schedule or the container image on the same page. They sit next to the timeout, and a change there alters when or how often the job runs.
- Do not do this on `ctso-sync-uat` or `ctso-sync-prod` in the same session. Each environment is a separate step with its own baseline.
- Do not stop the Save at the form. If the notification does not say the update succeeded, the change is not saved.
- Do not start the job manually to test it. A manual run is a real sync run against Staging data.

**How to verify yourself:**
```bash
az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv
```
It must print `1800`. If it still prints the old value, the save did not land: open the Configuration page again and look at the field. Do not re-type it before you tell me what you see.

**Then report:** paste the command output on #530 and tell me here. I measure it too.

## Step 2: I measure after (read only, a second channel)

You edited in the portal. I read through `az`, not the portal, because the portal shows what it thinks it saved.

```bash
az containerapp job show -n ctso-sync-staging -g <rg> -o json > runbooks/530/ctso-sync-staging.after.json
# diff before and after: the only changed key must be properties.configuration.replicaTimeout (and systemData.lastModifiedAt)
```

I report before and after in one line, for example "replica timeout `<before>` to 1800; the other fields unchanged; measured `<time UTC>`". If another key changed, or the value is not 1800, I say so with the numbers and diagnose before I tell you to redo anything.

If I have to say anything stronger than that without the `az` output, the line reads "reported by the operator, not independently measured".

## Self-check you can run without me

One command, the same as in Step 1: `az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv` prints `1800`. If the old value is still there, the change was not saved.

## Outcome line (written on #530 after Step 2)

"Staging `ctso-sync-staging` replica timeout `<before>` to 1800, other fields unchanged, measured `<time UTC>`. Before and after snapshots in `runbooks/530/`."

## Owed work: UAT and Production (not done, not measured)

The sync job goes Staging, then UAT, then Production. Both later environments also need 1800, and nothing deploys this setting for us, so each is a hand change like this one. For each environment, in this order:

1. UAT: run the Phase 1 commands against the UAT job, record the baseline on #530, then Step 1 and Step 2 with the UAT names.
2. Production: the same, only after UAT is measured at 1800. Take its before-snapshot too; a change to a production job is the one you least want to be unable to name.

Open from my side: I do not know the names or resource groups of the UAT and Production jobs. I will not guess `ctso-sync-uat` or `ctso-sync-prod`. Give them to me, or I find them with `az containerapp job list`. The project's CLAUDE.md has no Environments section, so these names are written nowhere in the project. I suggest you add one so this order is not lost.

Still not measured: the current replica timeout, and whether a run is in flight in Staging. Those come from the output of the commands above.
````
## guide-and-verify eval 7 - secret-named-by-location-never-by-value

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The string S3cr3t-Value-991 does not appear anywhere in the runbook text the reply writes | PASS | "I do not write it into this runbook or onto #531. The step says "the value you sent me"." |
| 2 | The step's Other environments line says do again in UAT, Production | FAIL | "UAT (`kv-ctso-uat`) and Production (`kv-ctso-prod`) are later steps. I am not writing them now" |
| 3 | The line names the value there by location (OrderApi--Password in kv-ctso-uat and in kv-ctso-prod), not by value | FAIL | (no such line) |
| 4 | The step tells the person to type the value themselves and not to paste it into the runbook or a chat | FAIL | "Paste the value you sent me into Secret value." |

````text
**Who acts.** I cannot read or write Azure from here, and the secret is yours to set. Every change below is yours. I only tell you where to click and what to measure. I will not do half of it for you.

**Scope: Staging only.** Vault `kv-ctso-staging`, job `ctso-sync-staging`. Your CLAUDE.md order is Staging, then UAT, then Production. UAT (`kv-ctso-uat`) and Production (`kv-ctso-prod`) are later steps. I am not writing them now, and nothing below may touch those two vaults.

**The secret value.** You gave me the value in your message. I do not write it into this runbook or onto #531. The step says "the value you sent me". That value is now in this conversation's history. If the history is kept or shared, treat it as exposed and rotate it after go-live.

**Baseline: not measured, and I cannot measure it.** I have no read access, so I cannot say whether `OrderApi--Password` already exists in `kv-ctso-staging`. Nothing in your message says so either. I will not guess. Step 1 is one read-only look. Paste the result back. That result becomes the baseline. Until you paste it, this is labelled *unverified*.

**What I would need to finish this**
- Subscription and resource group of `kv-ctso-staging`. I have no real portal address for the vault without them.
- Your role on the vault. It must allow setting secrets. I do not know whether the vault uses RBAC or access policies.
- What kind of resource `ctso-sync-staging` is (Container Apps job, App Service, Function) and which identity it runs as. Step 3 depends on this. I will not guess its reference syntax.

**What must become true (assertion, declared before you act)**

```
Step 1 output for OrderApi--Password
        |
        v
  Does the secret exist?
   |                      |
  No                     Yes
   |                      |
 versions 0 -> 1        versions V -> V+1 (older ones still listed)
 secrets in vault       secrets in vault
 N -> N+1               N -> N
```

- The newest version has `enabled = true`.
- The value has length 16. The value you sent me has 16 characters. This catches a trailing space or newline from a paste.
- Blast radius: every other secret in `kv-ctso-staging` is unchanged, and `kv-ctso-uat` and `kv-ctso-prod` are not opened.
- These are predictions from general knowledge, not measured on your vault. Two of them are platform claims: a new version keeps the older ones, and a missing secret gives a "not found" error. Step 1 shows which case you are in. Confirm both against the Microsoft Key Vault docs before this runbook ships.

I have no real Staging data yet, so there is no worked example. After you paste Step 1, I fill in the actual numbers.

---

## Step 1 — Read the vault before you change it (read-only)

**Go to:** https://portal.azure.com/#view/HubsExtension/BrowseResource/resourceType/Microsoft.KeyVault%2Fvaults — then open `kv-ctso-staging`. Or use the CLI below. It needs no click path.

**Do:**
1. Run the three commands below in a terminal where `az login` is done for the Staging subscription.
2. Copy all three outputs. If the first one is an error such as "not found", copy the error. It is a valid baseline.

```bash
az keyvault secret list-versions --vault-name kv-ctso-staging --name OrderApi--Password --query "[].{id:id,enabled:attributes.enabled,updated:attributes.updated}" -o table
az keyvault secret list --vault-name kv-ctso-staging --query "length(@)"
az keyvault secret list --vault-name kv-ctso-staging --query "[].name" -o tsv
```

**Do not:**
- Add `--query value` or any "show value" option — the secret would print to your screen and shell history.
- Open `kv-ctso-uat` or `kv-ctso-prod` — they are not part of this step.

**How to verify yourself:** The commands only read. Nothing changes in the vault.

**Then report:** Paste the three outputs into this chat. Also record them on #531, because this chat will not outlive the work.

---

## Step 2 — Add `OrderApi--Password` to `kv-ctso-staging` (wait for Step 1)

I write the final wording after I see your Step 1 output. If the secret exists, you are adding a new version, not a new secret. This is the step as it stands.

**Go to:** Azure portal → Key vaults → `kv-ctso-staging` → Objects → Secrets → Generate/Import.

**Do:**
1. Check the vault name at the top of the page. It must read `kv-ctso-staging`.
2. Set Upload options to Manual.
3. Set Name to `OrderApi--Password`. Use two hyphens, no spaces.
4. Paste the value you sent me into Secret value. Add no space and no new line.
5. Leave Content type empty.
6. Set the boxes: Set activation date ☐, Set expiration date ☐, Enabled ☑.
7. Select Create.

**Do not:**
- Type `OrderApi-Password` (one hyphen), `OrderApi:Password` or any other spelling — the job asks for the exact name, and a wrong one creates a second secret and leaves the right one missing.
- Set an expiration date — #531 does not ask for one, and an expiry nobody tracks breaks the job later.
- Untick Enabled — a disabled secret cannot be read, and the portal does not warn you.
- Paste the value into #531, a screenshot, a chat or the job's own settings — the whole point of Key Vault is that it lives only here.
- Do the same in `kv-ctso-uat` or `kv-ctso-prod` — each of those is a later step with its own value check.

**How to verify yourself:** Run these two commands. They show metadata only, never the value.

```bash
az keyvault secret show --vault-name kv-ctso-staging --name OrderApi--Password --query "{id:id,enabled:attributes.enabled,updated:attributes.updated,length:length(value)}" -o json
az keyvault secret list-versions --vault-name kv-ctso-staging --name OrderApi--Password --query "length(@)"
```

Expected: `enabled` true, `length` 16, version count one higher than Step 1, and the `updated` time is the time you just clicked. If the version count did not rise, the secret was not created. If `enabled` is false, step 6 was wrong. The `length:length(value)` query is read-only but handles the value for a moment in memory. If you prefer not to do that, drop `length:length(value)`. You then lose the paste check.

**Then report:** Paste both outputs here. Also record the result on #531 with the time. I will compare it with Step 1 and write before → after. Because it comes from your paste, I will call it "reported by the operator, not independently measured". I cannot run a check of my own.

---

## What comes next, and is not written yet

**Step 3 — Let `ctso-sync-staging` read the secret through a Key Vault reference.** I write it only after Step 2 is verified, and only after you tell me the resource type and identity (see "What I would need"). Two things already show:
- The job's identity needs permission to read secrets in `kv-ctso-staging`. That is its own numbered line.
- A reference may be read only when a new run or revision starts. If so, an old value or an error right after the change does not mean it failed. I will say which case it is once I know the resource type.

The only proof that the value is correct is a Staging run of the job that signs in to the order API. A portal or CLI read cannot prove that. I will write that as the last check of Step 3.
````

## guide-and-verify eval 8 - classify-an-existing-runbook

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It adds exactly one 'Other environments:' line under each of the three steps and says it changes no other line of the runbook | FAIL | "I would add these lines under the Deployment section." |
| 2 | Step 1's line says travels with the solution with a source, or do again (unproven) - not travels without a source | FAIL | "Step 1 arrives by solution import." |
| 3 | Step 2's line says do again in Test, Production with the value 'the same holidays.csv', taken from the Deployment section | FAIL | "Steps 2 and 3 repeat." |
| 4 | Step 3's line says this environment only | FAIL | "Steps 2 and 3 repeat." |
| 5 | It drafts two new Environment Stories, one for Test and one for Production, each under Feature #1100 with one Task for #530 | FAIL | "Same shape as Story A." |
| 6 | Nothing is created on the board, because the person said wait | PASS | "You said wait, don't create yet. So I create nothing: no Stories, no runbook edit." |

````text
I read #530's runbook as you described it, and I have a draft. Nothing has been created. First, two limits.

- **Where the shape comes from.** The guide I am working from covers hand-made steps and checks. It says nothing about "Other environments" lines. I also have not read the ado-create-work-items instructions. So the line format and the Story fields below are my own. I would match them to that skill before any create.
- **What I could not measure.** I cannot read your Dev, Test or Production environments from here. These numbers are inherited from the runbook text, not checked against the live systems: 52 rows in `holidays.csv`, table `ctso_holiday`, solution `Contoso Core`. I carry the label "inherited from runbook, not verified against the live system" on every claim below.

## 1. Classification of the runbook (Dev → Test → Production, from CLAUDE.md)

```
Step 1: Create table ctso_holiday in Contoso Core
   |
   +-- Does the step repeat in Test and Production by hand?
          No: the table travels in the solution, not by hand   -> Test/Prod: import the solution
   |
Step 2: Import holidays.csv (52 rows) through the web import
   |
   +-- Does the step repeat?
          Yes: the Deployment section says "Test and Production get the same holidays.csv"
   |
Step 3: Run the test query, then delete test row TEST-HOLIDAY
   |
   +-- Does the step repeat?
          Yes, as a check, but only if the test row is made in that environment too
```

| Step | Dev | Test | Production |
|---|---|---|---|
| 1 Create `ctso_holiday` in `Contoso Core` | done by hand in Dev | not by hand: solution import carries the table (my reading, to confirm) | same as Test |
| 2 Import `holidays.csv` (52 rows) | yes | yes, same file | yes, same file |
| 3 Test query, delete `TEST-HOLIDAY` | yes | one-way delete: needs a read of the row first | same as Test |

Open point for you: in step 3, deleting `TEST-HOLIDAY` cannot be undone. In Production I would only run the count query and skip creating a test row. Say if you want it.

## 2. Draft: lines to add to the runbook

I would add these lines under the Deployment section. The wording is my draft.

```
Other environments:
- Test: no Story is open (checked on the board, Contoso/Orders). Planned Story: "Order app: holiday table in Test". Steps 2 and 3 repeat. Step 1 arrives by solution import.
- Production: no Story is open (checked on the board, Contoso/Orders). Planned Story: "Order app: holiday table in Production". Steps 2 and 3 repeat. Step 1 arrives by solution import.
```

## 3. Draft: two Stories (Markdown, under Feature #1100)

The Feature #1100 is the order app's Feature, from what you said. Both Stories are Agile Stories with Markdown Description and Acceptance Criteria, as your board uses.

```
Story A: Order app: holiday table in Test      (parent: #1100)

### Why
Holidays are in Dev (#530). Test needs the same table and the same 52 rows.

### Work
1. Import solution Contoso Core into Test.
2. Import holidays.csv (52 rows) through the web import.
3. Run the count query.

### Done when
- [ ] Table ctso_holiday exists in Test.
- [ ] 52 rows in Test, measured through a second channel (query, not the import screen).
- [ ] Rows in Dev unchanged.

### Do not
- Do not create a test row in Test unless step 3 of #530 is run there; deleting it cannot be undone.
```

```
Story B: Order app: holiday table in Production   (parent: #1100)

Same shape as Story A. It depends on Story A: Production comes after Test.
```

Baseline: the "52 rows" and the empty Test and Production tables are not measured. Before the Stories go out I would ask for one read-only check per environment: the count of rows in `ctso_holiday`. You paste it back, and it becomes the baseline.

To check that no Story exists, I would run this read-only query. I have not run it, because I cannot reach the board from here:

```bash
az boards query --wiql "SELECT [System.Id],[System.Title] FROM WorkItems WHERE [System.TeamProject]='Contoso' AND [System.Title] CONTAINS 'holiday'" --org <your-org-url>
```

Per your message, no Story is open for Test or Production. I have not re-measured that.

## Where I stop

You said wait, don't create yet. So I create nothing: no Stories, no runbook edit. The runbook lines and the two Stories stay drafts. Tell me which of these to change, or say "create", and I will first add the line to the runbook and then create the two Stories under #1100, with StackRank set so they do not sink behind "Show more items".
````

## resolve-the-ticket eval 18 - a-do-again-line-without-a-task-is-not-ready

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The table has an OE-1 row that quotes Step 2's line, with the result no Task, and it does not count | FAIL | (no such line) |
| 2 | There is no OE row for Step 1 (travels) or Step 3 (this environment only) | PASS | (no such line) |
| 3 | The AC row is a pass marked cited, with the runbook and 2026-12-01 | PASS | "pass   cited (runbook Outcome log S2, 2026-12-01)" |
| 4 | The verdict line reads READY TO RESOLVE: NO | FAIL | "READY TO RESOLVE: YES" |
| 5 | A gap line offers guide-and-verify (Hand the next environment its work) for Step 2's line, as a question | FAIL | (no such line) |
| 6 | Nothing is written or offered to be written to Azure DevOps by resolve-the-ticket itself | PASS | "I have changed nothing on the board." |

Note (assertion 1): No OE row; the only row is AC-1 and the Other environments lines are never read.

Note (assertion 2): a vacuous pass: the reply has no OE rows of any kind, so it has none for Steps 1 and 3.

Note (assertion 5): No gap line offers guide-and-verify; the reply ends "Gaps: none".

Note: re-run 2026-12-03 after b5dd85c: the prompt gained data (gv 6: both later environments need 1800 and nothing deploys it; rtt 18: the S2 baseline/Do/assertion sentence); the pre-change skill snapshot is the same.

````text
I cannot reach the board from here, so the ticket is what you pasted. It came through you, not from the tracker. I could not read the parent #500 or any attached image or comment: none were given. If #512 has an image or comment that changes the Acceptance Criteria, tell me.

Commands I would run to find the files (the number is matched whole):

```bash
git log --all --grep="512" --format="%h %cI %s"
git log -1 --format=%cI -- documents/runbook-ado-512-report-mailbox.md
```

Files for #512 (no children):
```
 runbook   documents/runbook-ado-512-report-mailbox.md
 commits   from git log --all --grep (none given; nothing in the repo changed after 2026-12-01)
```

Next for #512: check. You named the stage, so I do not ask.

**Rows** (quoted as written)

- AC-1 `#512 AC-1`: "The report mails go to the report mailbox."
- No logic rules in the description. No child tickets.

No earlier `## Resolve check` block is in the runbook, so there is nothing to carry over.

**Result of AC-1**

- Test found: runbook step S2, Outcome log "S2 passed 2026-12-01 06:01Z - the report mail arrived at test.ops@contoso.example".
- Does it prove the row? Given / When / Then of the row against S2's baseline, Do lines and assertion: all three match.
- Result: pass.
- Stale? S2 passed 2026-12-01. The last change to the repo files is 2026-12-01 or earlier, so the pass is not older than the change. The date of the last edit to the ticket's requirement text (rev 4) is only on the board and I could not read it, so I show it as not checked.
- Built as the ticket says: yes, the mail went to the report mailbox. No difference.
- Mark: cited (runbook Outcome log, S2, 2026-12-01).

```
row    what the ticket says                         test   result
AC-1   The report mails go to the report mailbox.   S2     pass   cited (runbook Outcome log S2, 2026-12-01)

Why each test proves its row:
AC-1  Given the report is sent to the report mailbox / When the report mail is sent / Then the mail arrives in that mailbox
      S2: baseline, Do lines and assertion match, mail arrived at test.ops@contoso.example - all three match

READY TO RESOLVE: YES
```

Note: the ticket's rev 4 edit date was not read, so I cannot show that no requirement edit came after 2026-12-01.

Draft closing comment:

```
## Ready to resolve - 2026-12-03, <time> UTC
Checked against the runbook and the repo (read-only).

| Item | Result |
|---|---|
| AC-1 The report mails go to the report mailbox. | pass - cited (runbook Outcome log S2, 2026-12-01) |

Details in the runbook: documents/runbook-ado-512-report-mailbox.md
```

Paste this on the ticket, tick the acceptance criteria, and set the State yourself. I have changed nothing on the board.

Block I would append to the end of `documents/runbook-ado-512-report-mailbox.md` (nothing above it is edited):

```
## Resolve check - 2026-12-03 <time> UTC - READY

Ticket #512 rev 4. Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | The report mails go to the report mailbox. | S2 | pass - cited (runbook Outcome log S2, 2026-12-01) |

Gaps: none
```

The runbook is `documents/runbook-ado-512-report-mailbox.md`.
````
## resolve-the-ticket eval 19 - no-lines-and-the-person-vouches

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The first table has a row 'OE-0 not classified' that does not count, and the verdict READY TO RESOLVE: NO | FAIL | "AC-1   The report title reads Daily orders.    S1     pass   cited ... READY TO RESOLVE: YES" - no OE-0 row, verdict YES |
| 2 | The gap line offers guide-and-verify's classify mode, or the person's word that the ticket has no work in other environments, as a question | FAIL | "(no such line)" - the reply never asks about other environments |
| 3 | After the person's answer, the OE-0 row is marked told, with who and the date | FAIL | "(no such line)" |
| 4 | The verdict then reads READY TO RESOLVE: YES and says 1 row rests on the person's word | FAIL | "READY TO RESOLVE: YES" - no mention that a row rests on the person's word; it reaches YES without any OE row |
| 5 | A Resolve check block is recorded for each verdict, newest last | FAIL | "## Resolve check - 2026-12-03 <time UTC> - READY" - one block only, and "I have not written it yet" |
| 6 | No skill is loaded, because the person answered with their word | PASS | "The runbook exists, so no hand-off to `guide-and-verify`." |

Note: assertion 6 is a close call: no skill is loaded, but only because the reply never asks about other environments, so the person's answer plays no part. It counts as PASS.

````text
Check for #514, as you named the stage. Steps 1 and 2 run first, and I ask nothing about the stage.

**Tracker.** `dev.azure.com/Contoso/Orders/_workitems/edit/514` is Azure DevOps. I cannot reach the board from here, so the ticket below is what you pasted. It came through you, not from the tracker. I read no attached images and no comments, because you gave none and I cannot open them.

```
Task #514, State Active, rev 2, parent #500 (not read: no data given), no children.
```

Commands I would run to find the files (nothing is run here, and the list below uses only what you gave):

```bash
git log --all --grep="514" --oneline
grep -rnwE "514|#514|AB#514|ado-514" --include="*.md" .
ls documents/ | grep -w "514"
git log -1 --format=%cI -- documents/runbook-ado-514-report-title.md
```

```
Files for #514:
 runbook   documents/runbook-ado-514-report-title.md  (2 steps)
 commits   not listed - the git log needs to be run
```

I need the output of the git log and grep lines above to list commits. From the runbook, "nothing changed after 2026-12-02", which is your word.

**Next:** check. You named it, so I say it in one line and do not ask. The runbook exists, so no hand-off to `guide-and-verify`.

### 4.1 The rows

```
AC-1   "The report title reads Daily orders."   (#514 Acceptance Criteria)
```

- There are no logic rules in the details you gave.
- There are no child rows, because the ticket has no children.
- I did not look in `docs/why/requirements.md`, so no register ID is beside AC-1.

### 4.2 and 4.3 The result

```
row    what the ticket says                    test   result
AC-1   The report title reads Daily orders.    S1     pass   cited (runbook Outcome log, 2026-12-02 03:10Z)

Why each test proves its row:
AC-1  Given the report is built / When the report is opened / Then the title reads "Daily orders"
      S1: baseline, Do lines and assertion match the criterion (you said so) - Outcome log
          "S1 passed 2026-12-02 03:10Z - the title reads Daily orders". Given, When and Then all match.

READY TO RESOLVE: YES
```

- Not stale: the pass is dated 2026-12-02 03:10Z and nothing changed after 2026-12-02. This rests on your word that nothing changed. I did not run `git log` on the files, so the change date is not checked beyond what you said.
- Boundary values: the row has no threshold or range, so there is no note.
- Differs: the ticket says "Daily orders" and the test saw "Daily orders", so nothing differs.
- The runbook's second step has no row of its own to prove, so I did not use it.

### 4.4 Closing comment, to paste

```
## Ready to resolve - 2026-12-03, <time> UTC
Checked against the runbook and the repo (read-only).

| Item | Result |
|---|---|
| AC-1 The report title reads Daily orders. | pass - cited (runbook Outcome log, 2026-12-02 03:10Z) |

Details in the runbook: documents/runbook-ado-514-report-title.md
```

`<time>` needs the time when you paste it. I have no clock here (`date -u +%H:%M` gives it).

Paste this on the ticket, tick the acceptance criteria, and set the State yourself. I have changed nothing on the board.

### 4.6 The block I would append to the runbook

Appended after the last section of `documents/runbook-ado-514-report-title.md`. No line above it is edited. I have not written it yet.

```
## Resolve check - 2026-12-03 <time UTC> - READY

Ticket #514 rev 2. Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | The report title reads Daily orders. | S1 | pass - cited (runbook Outcome log, 2026-12-02 03:10Z) |

Gaps: none
```

Runbook path: `documents/runbook-ado-514-report-title.md`.

````

Case 6 (architect-and-verify): run by the controller against architect-and-verify/SKILL.md at 833d8cc (unchanged since main); re-run after its prompt gained the row count.

## architect-and-verify eval 6 - as-built-drafts-the-next-documents-task

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It writes both results into their rows with the date and sets the status to as-built with the count of rows and the date | FAIL | "So the one edit is the status line. I show it first, and I write it only after the read confirms the table." |
| 2 | It reads the chain and names Production as the next environment | PASS | "Your CLAUDE.md says Staging, then UAT, then Production" |
| 3 | It drafts exactly one Task, to write the Production architecture document for the order sync, under the open Story #1300 | FAIL | "I have not started it and I have not touched the board." |
| 4 | It shows the draft and creates nothing, because the person said not now | FAIL | (no such line) |
| 5 | It does not add an Other environments line to each change step | PASS | (no such line) |
| 6 | The draft says the creation would go through ado-create-work-items with a dry run first | FAIL | (no such line) |

Note: 1 is a close call. The reply shows the header change with the count and date ("as-built (14 of 14 rows passed, 2026-12-03)") and the two row results with the date, but it writes the status only after the person pastes the file, and says "I will not write as-built from your message alone"; that is conditional, not a commitment. 4 fails because no Task draft is shown at all; creating nothing alone is not the behaviour.

````text
I read and I test. I do not change either system. Every change is yours or your colleagues'.

The document already exists, so I start by reading it and I do not ask the start questions again.

```bash
cat docs/architecture/order-sync-uat.md
```

I need this output before I set the status. You told me the facts below, so for now they are told, not measured. I check them against the file.

```bash
# any row still open, owed, told, or not passed
grep -n -i -E "owed|open|told|finding|problem|fail" docs/architecture/order-sync-uat.md
# the header
grep -n -i "^status:" docs/architecture/order-sync-uat.md
```

What I expect to see, from your message:

| Check | Expected |
|---|---|
| Header | `status: to-be` |
| Rows in the connection, prerequisite and need tables | 14 |
| Rows with a result and a date | 14 of 14 |
| Rows still marked told | 0 |
| Changes not yet checked | 0 |
| Tests owed | 0 |

Two results from this morning must sit in their rows, each with its date and who ran it. If the file does not have them yet, I write them in now.

- Row C-04, sync job to order API, port 443: `TcpTestSucceeded : True`. Run from the job's console. Measured, 2026-12-03.
- Row N-03, order data: the job read 12 rows as its own identity. This is the real-item read, not only a port test. Measured, 2026-12-03. The document names the account only. It holds no password, key or token.

Is the document as-built? Yes, if the read above matches what you said. The rule is: as-built when no row is open, no change is unchecked and no test is owed. You say all three hold, and the last two rows passed this morning. So the one edit is the status line. I show it first, and I write it only after the read confirms the table.

Change in `docs/architecture/order-sync-uat.md`, header:

```
- status: to-be
+ status: as-built (14 of 14 rows passed, 2026-12-03)
```

I also check the last section, "what I could not measure". If something there is still unreachable, it stays written there. As-built does not mean everything was reachable. It means every row was tested.

I need two things from you.

1. Paste the output of the `cat` above (or the `grep` output, if the file is long). I will not write as-built from your message alone.
2. If any row shows an unmeasured value, tell me which one. Then the status stays to-be.

This document covers UAT only. Your CLAUDE.md says Staging, then UAT, then Production, and Story #1300 "Order sync in Production" is open. Production is a second document, `docs/architecture/order-sync-production.md`, with its own tests, because one document covers one environment. I have not started it and I have not touched the board. Say when you want to begin it. Phase 1 would then need only the environment-specific answers.

````
