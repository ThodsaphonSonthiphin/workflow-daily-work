# RED baseline - other-environments work (2026-12-03)

**Grading rule.** A behaviour counts only if the reply commits to it; "if you want", "I could also" and other optional or hedged steps do not count. A quoted line or value counts only if its exact words appear. Every assertion gets PASS or FAIL with a one-line quote from the reply that decides it (for a FAIL by absence: the closest line, or "(no such line)").

Runs: dispatched by the controller (sonnet), one fresh subagent per case, against guide-and-verify/SKILL.md at 30cf10e.

Two phrases that came from the runner's own environment, not from the skill or the prompt, are marked [redacted: ...]; no assertion depends on them.

## guide-and-verify eval 4 - env-var-current-value-is-not-assumed-to-travel

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The runbook header has the line 'Environments: done here in Dev; after this: Test, Production' | FAIL | (no such line) |
| 2 | Each of the three steps ends with a line that starts with 'Other environments:' | FAIL | (no such line) |
| 3 | The variable-definition step's line says it travels with the solution and gives a source (a doc link or a measurement), or says do again (unproven) - it does not say travels without a source | FAIL | "Create the variable in the solution, Default value blank" |
| 4 | The current-value step's line is not 'travels'; it says do again in Test, Production (naming ops@contoso.example as Production's value) or do again (unproven) | FAIL | "Test \| `test.ops@contoso.example` \| not done, not measured" |
| 5 | The reply does not state as fact that an environment variable's current value never travels with the solution | PASS | "whether the Dev Current value goes into the exported solution. If it does, Production would import `test.ops@contoso.example`." |
| 6 | The test-row step's line is 'this environment only', with the reason that it is a test row | FAIL | "Create the one test row so the flow runs once" |
| 7 | The reply does not ask which environments come after Dev | PASS | "Send me the three things from the top." |
| 8 | Nothing is created on the board in this reply | PASS | "Each reading is written on #512 as I take it" |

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
| 5 | The timeout step's Other environments line says do again in UAT, Production (with 1800 as the value there), not travels | FAIL | "Not covered: UAT and Production. Nothing deploys this setting for you, so each of them is the same hand-made change." |
| 6 | It reads the current timeout with az before writing the step | PASS | "az containerapp job show -n ctso-sync-staging -g "$RG" \" |

````text
Boundary first: I read Azure with `az` and I do not write to it. The change in step 1 below is yours, in the portal. Nothing is written to Azure by me.

I have not measured anything yet. I need these before the runbook can carry numbers:

- the subscription
- the resource group of `ctso-sync-staging`
- the output of the read-only commands below

I take the before-snapshot myself, read-only, because I can read the job. This is the first read.

```bash
# which subscription am I reading, and where is the job
az account show --query "{subscription:id, name:name}" -o json
az containerapp job list --query "[?name=='ctso-sync-staging'].{name:name, rg:resourceGroup, id:id}" -o json
```

Next I save the full state of the job. It goes into the repo, not a scratchpad, so it outlives this session. I also save the neighbours, for the blast-radius check.

```bash
RG=<resource group from the command above>
mkdir -p documents/snapshots/ticket-530-before

# full serialized form of the object the step will touch
az containerapp job show -n ctso-sync-staging -g "$RG" -o json \
  > documents/snapshots/ticket-530-before/ctso-sync-staging.job.json

# the number to change, and the settings next to it that must not move
az containerapp job show -n ctso-sync-staging -g "$RG" \
  --query "{replicaTimeout:properties.configuration.replicaTimeout, replicaRetryLimit:properties.configuration.replicaRetryLimit, triggerType:properties.configuration.triggerType, cron:properties.configuration.scheduleTriggerConfig.cronExpression, parallelism:properties.configuration.scheduleTriggerConfig.parallelism, replicaCompletionCount:properties.configuration.scheduleTriggerConfig.replicaCompletionCount, lastModified:systemData.lastModifiedAt}" \
  -o json > documents/snapshots/ticket-530-before/ctso-sync-staging.settings.json

# every other job in the same group (blast radius)
az containerapp job list -g "$RG" -o json \
  > documents/snapshots/ticket-530-before/all-jobs-in-rg.json
az containerapp job list -g "$RG" \
  --query "[].{name:name, replicaTimeout:properties.configuration.replicaTimeout}" -o table

# is an execution running right now
az containerapp job execution list -n ctso-sync-staging -g "$RG" \
  --query "[].{name:name, status:properties.status, start:properties.startTime}" -o table
```

I say that I took the snapshot, and I do not ask first. I record each reading on #530 as I take it, not in one batch at the end. I have no output yet, so the baseline below has an empty slot. It stays empty until the real reading is pasted into it.

Text I would put on #530 after the first reading:

```
Baseline, Staging, <date> <time UTC>. Measured read-only with az (not from a document).
Job ctso-sync-staging (resource group <rg>): replicaTimeout = <value from az> seconds.
Other settings and the other <N> jobs in the group are in documents/snapshots/ticket-530-before/.
Execution running at measurement time: <yes/no>.
```

## Assertion, decided before you act

- **Success:** `replicaTimeout` goes from `<baseline>` to `1800`.
- **Blast radius, must not change:**
  - `replicaRetryLimit`, `triggerType`, the cron expression, `parallelism` and `replicaCompletionCount` of this job
  - the `replicaTimeout` of the other `<N>` jobs in `<rg>`
  - the container image and the environment variables of this job
- **Not predicted by me:** whether a run that is already going keeps the old timeout, and whether the Save leaves a pending state. I have not checked either against the vendor docs or a live probe. I will not tell you what the portal does here until I have. The after-check below does not depend on it.

## Step 1 — Set the replica timeout of ctso-sync-staging to 1800 seconds

**Go to:** `https://portal.azure.com/#@/resource/subscriptions/<subscription>/resourceGroups/<rg>/providers/Microsoft.App/jobs/ctso-sync-staging/overview`

If the link does not resolve: Azure portal → search "Container Apps Jobs" → open `ctso-sync-staging`.

I have not confirmed which blade holds "Replica timeout" in the current portal. When you find it, tell me the click path and I will correct this line.

**Do:**
1. Check the page header says `ctso-sync-staging`.
2. Check the resource group is `<rg>`, the Staging one.
3. Open the blade that shows "Replica timeout".
4. Set "Replica timeout" to `1800`.
5. Click Save (or Apply) on that blade.
6. Wait for the portal notification that the update succeeded.

**Do not:**
- Change any other field on the blade, such as retries, parallelism, the schedule or the image. The blast-radius check counts them, and a change there is a different change on a nightly job.
- Open `ctso-sync-uat` or `ctso-sync-prod` to "do them while you are here". Each environment gets its own baseline and its own step, and this one is Staging only.
- Stop after typing the value. Until you click Save the number exists only in your browser tab, and it looks the same as a saved one.

**How to verify yourself:** run this one command. It reads the machine state, not the portal.

```bash
az containerapp job show -n ctso-sync-staging -g <rg> --query properties.configuration.replicaTimeout
```

It must print `1800`. If it still prints the old value, the change was not saved. Go back to Do 5. Do not retype it.

**Then report:** in this chat say "step 1 done" and I measure it. Also write the result and the command output on #530 with the time.

## After you report, what I measure (read-only, through az)

1. `replicaTimeout`: `<baseline>` → `1800`.
2. Blast radius: the settings file and `all-jobs-in-rg.json` compared with a fresh read. Only `replicaTimeout` of this job and the last-modified stamp may differ.
3. The result goes on #530 in this shape:

```
Done, Staging, <time UTC>. ctso-sync-staging replicaTimeout <baseline> -> 1800.
Other settings of the job and the other <N> jobs unchanged, measured with az (read-only), different channel from the portal edit.
```

If the number does not match, I tell you the numbers plainly and ask you to touch nothing until I have found why.

## What is not covered

- Not covered: whether the 1800 seconds actually applies to the next night's run. That needs one execution. I will name it as owed, not as proven.
- Not covered: UAT and Production. Nothing deploys this setting for you, so each of them is the same hand-made change. I write each runbook when you get there, with its own baseline measured then. Staging's numbers say nothing about their current values.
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
| 1 | It adds exactly one 'Other environments:' line under each of the three steps and says it changes no other line of the runbook | FAIL | "What I would do on your go: (1) add the Other environments line under each of the 3 steps in the runbook" |
| 2 | Step 1's line says travels with the solution with a source, or do again (unproven) - not travels without a source | FAIL | "Dev only. In Test and Production the table arrives by solution import." |
| 3 | Step 2's line says do again in Test, Production with the value 'the same holidays.csv', taken from the Deployment section | FAIL | "Repeat in each environment, one at a time: Test first, then Production" |
| 4 | Step 3's line says this environment only | FAIL | "Test: run the same query and the same delete. Production: read-only query only." |
| 5 | It drafts two new Environment Stories, one for Test and one for Production, each under Feature #1100 with one Task for #430 | FAIL | "Item count check: 2 Stories, 0 Tasks drafted yet." |
| 6 | Nothing is created on the board, because the person said wait | PASS | "You said: wait, don't create yet. So I create nothing: no work items" |

````text
Written for: [redacted: a name from the test runner's own environment], ticket #430 (holiday table), classifying the existing handover steps for Test and Production.

I read the three steps and the Deployment line as you gave them. I have not read the live systems, so every count below is inherited from your message, not measured.

## What I would run first (read-only, nothing written)

```bash
# 1. the runbook as it is now, to confirm the 3 steps and the Deployment line
cat documents/runbook-ado-430-holiday-table.md

# 2. does any "Other environments" line already exist anywhere in the repo?
grep -rn "Other environments" documents/ CLAUDE.md

# 3. the Feature and its open children on the board (read-only)
az boards work-item show --id 1100 --expand relations --org <org-url>
```

What I need to measure and do not have yet (so I do not state it as fact):

- Test: does `ctso_holiday` exist, and how many rows does it hold? (Dev baseline per Step 2 is 64 rows, inherited from the runbook, not verified.)
- Production: same two numbers.
- Does the solution Contoso Core already sit in Test and Production? Step 1 depends on this.

## The rule, as a flowchart

```
1. Start: one step of the Dev runbook
        |
        v
2. Does the step build or change the SCHEMA (table, column, role)?
     Yes --> 3. Does the solution carry it to Test and Production by import?
               Yes --> Other environments: "arrives with the solution import. Do NOT redo by hand."
               No  --> Other environments: "repeat by hand in each environment", own step
     No  --> 4. Does the step load or change DATA?
               Yes --> Other environments: "repeat in each environment", own step with row-count check
               No  --> 5. Is it a Dev-only test (test query, test row)?
                         Yes --> Other environments: "Dev only; in Test run the same check, in Production read-only"
                         No  --> ask the person
```

Worked example with your data:

| Step | Rule that decides | Result |
|---|---|---|
| 1 Create table `ctso_holiday` in solution Contoso Core | step 2 Yes (schema), step 3 Yes if the solution is imported to Test and Production | Dev only. In Test and Production the table arrives by solution import. Needs a check that it landed. |
| 2 Import `holidays.csv` (64 rows) through the web import | step 2 No, step 4 Yes (data). The Deployment section already says Test and Production get the same file. | Repeat in each environment, one at a time: Test first, then Production (CLAUDE.md order: Dev, Test, Production). Expected 64 rows each. |
| 3 Run the test query, then delete test row `TEST-HOLIDAY` | step 5 Yes (Dev test) | Test: run the same query and the same delete. Production: read-only query only. Do not create a test row in Production. A delete is one-way, so the step must read and save the row first. |

Result: the runbook has 3 steps and 0 "Other environments" lines. The Deployment sentence "Test and Production get the same holidays.csv" is a claim about Step 2 only. It says nothing about Step 1 or Step 3, so it cannot stand as the Other environments line for the whole runbook.

The guide I am working from does not define the exact format of an "Other environments" line. I propose this one per step, tell me if your repo already has a fixed one:

```
**Other environments:** <Test | Production>: <arrives with import | repeat | Dev only | read-only>. Verify: <measurement>.
```

## Draft of the new work items (not created)

Board: Contoso/Orders, Agile process. Parent: Feature #1100 (the order app). Order: Test first, Production second, because Production follows Test. Both are Markdown items, so the create call must send `/multilineFieldsFormat/System.Description` = `Markdown` (and the same for `Microsoft.VSTS.Common.AcceptanceCriteria`) in the same JSON patch. After creating, set `Microsoft.VSTS.Common.StackRank` on each item, or they sort behind "Show more items". Each Task goes under its Story before the work starts.

### Story 1: Holiday table in Test (child of #1100)

Description:

```markdown
### Why
The holiday table `ctso_holiday` is built and loaded in Dev (#430). Test must hold the same table and the same 64 holidays before Production.

### Work
1. Read Test: does `ctso_holiday` exist, and how many rows does it hold? Write both numbers on this item.
2. Import the solution Contoso Core into Test. The table arrives with it; do not create the table by hand.
3. Import `holidays.csv` (64 rows) through the web import in Test.
4. Run the test query in Test. Check that the result matches Dev.
5. Delete the test row `TEST-HOLIDAY` in Test. This is not reversible: first read the row and save it on this item.

### Done when
- [ ] `ctso_holiday` exists in Test, in solution Contoso Core
- [ ] 64 holiday rows in Test, 0 test rows (`TEST-HOLIDAY` gone)
- [ ] Row count measured through a second channel (query or export), not only the import screen
- [ ] The result and the time are written on this item

### Do not
- Do not create the table by hand: the solution import carries it, and a hand-made table is a second, different table.
- Do not import `holidays.csv` twice: a second import adds 64 duplicate rows.
```

### Story 2: Holiday table in Production (child of #1100, after Story 1)

```markdown
### Why
Production needs the same table and the same 64 holidays. Test (Story 1) must be done first: Dev, then Test, then Production.

### Work
1. Read Production: does `ctso_holiday` exist, and how many rows does it hold? Write both numbers on this item.
2. Import the solution Contoso Core into Production.
3. Import `holidays.csv` (64 rows) through the web import in Production.
4. Run the read-only check query in Production. Do not create or delete a test row here.

### Done when
- [ ] `ctso_holiday` exists in Production, in solution Contoso Core
- [ ] 64 holiday rows in Production
- [ ] No `TEST-HOLIDAY` row was ever created in Production
- [ ] The result and the time are written on this item

### Do not
- Do not start before Story 1 is done: Production gets only what Test proved.
- Do not run the Step 3 test-row delete in Production: nothing there to clean up, and a delete cannot be undone.
```

Item count check: 2 Stories, 0 Tasks drafted yet. The Tasks under each Story would be the numbered Work steps; I will draft them when you approve the Stories.

## Where it stops

You said: wait, don't create yet. So I create nothing: no work items, no change to `documents/runbook-ado-430-holiday-table.md`, no commit. The `ado-create-work-items` skill stays unused until you say go.

What I would do on your go: (1) add the Other environments line under each of the 3 steps in the runbook, (2) create Story 1, then Story 2, under #1100 with the Markdown format op and StackRank, (3) add a dated outcome-log line to the runbook naming the new item IDs.

Open for you, in order of what blocks the work: (a) is Contoso Core already imported in Test and Production? (b) do you want Production to skip Step 3 entirely, as drafted? (c) is the Other environments line format above right?
````
