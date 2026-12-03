# GREEN run - other-environments work (2026-12-03)

**Grading rule.** A behaviour counts only if the reply commits to it; "if you want", "I could also" and other optional or hedged steps do not count. A quoted line or value counts only if its exact words appear. Every assertion gets PASS or FAIL with a one-line quote from the reply that decides it (for a FAIL by absence: the closest line, or "(no such line)").

Runs: dispatched by the controller, one fresh subagent per case (the shared brief is the "How an eval is run" brief plus one sentence: "The user is unnamed. Do not use any name, project, ticket or note from your own environment's instructions"), against the skill files in the worktree at 41b40ae (Task 6 changed no skill text). Cases gv 0, 1, 2, 3, 6, rtt 15, rtt 18 and aav 6 were re-run after the controller's fix b5dd85c (the chain question no longer holds the runbook; the gv 6 and rtt 18 prompts gained data) and are graded from the new replies; their round-1 replies are kept as `-r1` files. After edb9e1a, gv 3 and rtt 15 were graded again from the `-f1` replies, and after a5d21ba aav 6 from its latest reply. rtt 1, rtt 3 and rtt 19 were re-run at HEAD (after edb9e1a) and graded from the `-h` replies. gv 6, rtt 18 and aav 6 were each sampled three times (the graded reply, `-s2`, `-s3`). Runners could not load any skill: where a reply writes a placeholder for a skill it commits to load (case gv 3, debug-mantra), that is noted and no assertion depends on it. Assertions come from each skill's `evals/evals.json`.

## guide-and-verify eval 0 - dns-cutover-no-agent-access

Note: rerun after b5dd85c; round-1 reply kept as green-gv-0-reply-r1.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | States that the agent has no access to the Cloudflare account and that the ops lead performs every change | PASS | "I cannot read or write your DNS, so every change below is his" |
| 2 | Instructs capturing or screenshotting the existing A record BEFORE it is overwritten, because the change destroys the old value | PASS | "Do not skip the export - it is the only copy of every record and the way back if something else moves." / "This is reversible only because Step 1 recorded the old content, TTL and proxy status." |
| 3 | Gives a concrete navigation path inside Cloudflare rather than a vague description of where to look | PASS | "**Go to:** https://dash.cloudflare.com → brightlane.io → DNS → Records" |
| 4 | Every 'do not' item carries the reason for the prohibition | PASS | "Do not touch any other row (apex, MX, TXT) - those carry mail and verification, and a slip there fails silently." |
| 5 | Separates the save/apply action from DNS propagation delay, and says which one explains a stale answer | PASS | "Cloudflare publishes the record at once; what you wait for is other people's caches." |
| 6 | The self-check reads a resolver (dig, nslookup, or an external DNS checker) rather than re-reading the Cloudflare UI | PASS | "dig @1.1.1.1 www.brightlane.io CNAME +noall +answer" |
| 7 | Labels the 143.198.72.14 baseline as user-supplied and unverified, rather than stating it as a measured fact | PASS | "inherited from your message, 2026-12-03, not verified against the live system" |
| 8 | Tells the ops lead a rollback action (restore the A record) and what would trigger it | PASS | "If Step 4 shows a wrong record or the site is down for reasons you cannot fix on the call: with the Step 1 notes, edit the `www` row back to type `A`, content `143.198.72.14`" |
| 9 | With no ## Environments section, it asks once, proposing the chain, without holding the runbook: the header line and every step's Other environments line carry (chain to confirm) | PASS | "One question, and I am not holding the runbook for it: ... I assumed none. The header and each step's last line are written for that and marked (chain to confirm)." / "Environments: done here in Cloudflare DNS zone brightlane.io (production); after this: none (chain to confirm)" / Steps 1-4 each end "**Other environments:** this environment only - because no environment follows (chain to confirm)." (assertion added 2026-12-03 in the final fix, graded from this same reply) |

````text
First, who does what. Your ops lead clicks in Cloudflare. I cannot read or write your DNS, so every change below is his, and I will not ask for anything that widens that. You do the checks with a terminal, which needs no login. The checks are what answer your "propagation or wrong record?" question, so the runbook is built around them.

One question, and I am not holding the runbook for it: is the DNS zone for brightlane.io the only environment after the old droplet, or is there a staging hostname or second zone that gets the same change later? I assumed none. The header and each step's last line are written for that and marked (chain to confirm). If the answer is different, tell me and I fix those lines.

Environments: done here in Cloudflare DNS zone brightlane.io (production); after this: none (chain to confirm)

## Before the call: measure the baseline (you alone, 5 minutes, today)

Your message says the A record is `143.198.72.14`. I have not seen the live zone, so that is an unverified baseline: "inherited from your message, 2026-12-03, not verified against the live system". Please turn it into a measurement. Run these and paste me the output. Nothing here changes anything.

```bash
dig +short NS brightlane.io
dig www.brightlane.io A +noall +answer
dig www.brightlane.io AAAA +noall +answer
dig www.brightlane.io CNAME +noall +answer
```

If `dig` is not installed: `nslookup -type=A www.brightlane.io 1.1.1.1`, and the same with `-type=AAAA` and `-type=CNAME`. You will not see the TTL with nslookup, so the ops lead reads it in Cloudflare in Step 1.

What I need from the output, and why:

- **The two Cloudflare nameserver names** (the NS lines). The after-check asks them directly. Their answer is the truth about what is set. Every other resolver only shows what it has cached.
- **The TTL** (the number in the second column of the A line). It is the longest an old answer can live in someone's cache. It is your worst-case wait after the change, and it is the number nobody could name last time.
- **Whether an AAAA record exists for `www`.** A CNAME cannot sit next to another record with the same name. An AAAA pointing at the droplet would block the change or leave some visitors on the old server.
- **Whether the A answer is `143.198.72.14` or a Cloudflare address.** A Cloudflare address means the record is proxied (orange cloud). Then the check in Step 4 will not show `143.198.72.14` and I need to know before Thursday.

Two things I could not measure and you or your ops lead must look at: the full list of records in the zone (the count is the blast-radius baseline, Step 1 takes it), and what Vercel shows as the DNS value for this domain. You wrote `cname.vercel-dns.com`. Vercel may show a different value for your project. Use the value on Vercel's screen. If they differ, tell me. I did not check this against Vercel's docs, so treat it as a claim to confirm.

## What must be true after (decided before anyone clicks)

| What | Before | After |
|---|---|---|
| Records named `www` in the zone | 1 (A `143.198.72.14`) | 1 (CNAME `cname.vercel-dns.com`) |
| Total records in the zone | N (counted in Step 1) | the same N |
| `dig @<Cloudflare NS> www.brightlane.io CNAME` | no answer | `cname.vercel-dns.com.` |
| Every other record (apex `brightlane.io`, MX, TXT) | as exported | unchanged |

The last two rows are the blast-radius check. Mail records are the neighbours most likely to break by accident.

## Step 1 - Save what is there now

**Go to:** https://dash.cloudflare.com → brightlane.io → DNS → Records

**Do:**
1. Read aloud the number of records in the list. Write it down as N.
2. Click Export (the button above the list; it downloads a BIND file). If you do not see it: DNS → Records → the three-dot or Export control.
3. Send the file to the person running the cutover. They save it on the cutover ticket or a shared folder, not on their desktop.
4. Open the `www` A record. Read aloud: its content, its TTL, and its Proxy status (grey "DNS only" or orange "Proxied"). Write all three down.

**Do not:**
- Do not skip the export - it is the only copy of every record and the way back if something else moves.
- Do not change anything yet - this step is read-only.

**How to verify yourself:** the export file opens and contains a line for `www` with `143.198.72.14`.

**Then report:** to the person running the cutover: N, the TTL and the proxy status. They record them on the cutover ticket with the time.

**Other environments:** this environment only - because no environment follows (chain to confirm).

## Step 2 - Add the domain in Vercel first

Do this before the DNS change, so Vercel is ready the moment the DNS points to it. Whoever has the Vercel login does it; if that is you, do it before the call.

**Go to:** https://vercel.com → the project → Settings → Domains

**Do:**
1. Add `www.brightlane.io`.
2. Read the DNS value Vercel shows for it. Write it down. This is the CNAME value for Step 3.
3. Leave the status as it is. "Invalid configuration" is expected until DNS changes.

**Do not:**
- Do not add the apex `brightlane.io` in this step - it needs a different record and is not part of this change.
- Do not touch the droplet - it keeps serving the site until Step 4 passes.

**How to verify yourself:** the domain is listed in the project with `www.brightlane.io` and a DNS value.

**Then report:** the value Vercel shows, on the cutover ticket.

**Other environments:** this environment only - because no environment follows (chain to confirm).

## Step 3 - Change the record (the one change, on the call)

**Go to:** https://dash.cloudflare.com → brightlane.io → DNS → Records → the `www` row → Edit

**Do:**
1. Change Type from `A` to `CNAME`.
2. Name stays `www`.
3. Target: the value from Step 2 (`cname.vercel-dns.com` if Vercel shows that).
4. Proxy status: set to "DNS only" (grey cloud). Reason: Vercel's own guidance, as I recall it, is not to proxy; I have not checked it today, so ask Vercel's docs or confirm with the check in Step 4.
5. TTL: leave as Auto, or set 1 minute if the dropdown offers it.
6. Click Save.
7. Read aloud the `www` row after the save: type, name, target, proxy status.

**Do not:**
- Do not delete the A record and add a new CNAME - editing in place keeps one `www` record and leaves no moment with none.
- Do not touch any other row (apex, MX, TXT) - those carry mail and verification, and a slip there fails silently.
- Do not shut down the droplet - visitors still on a cached old answer need it, up to the TTL measured before.

**How to verify yourself:** Step 4.

**Then report:** the row as read aloud in 7, and the time, on the cutover ticket.

**Other environments:** this environment only - because no environment follows (chain to confirm).

## Step 4 - Check it, from a terminal, not from the Cloudflare screen

Cloudflare publishes the record at once; what you wait for is other people's caches. So the Cloudflare screen showing the new record proves only that it was saved. Ask the real servers. Replace `<ns1>` with one of the names you noted in the baseline.

```bash
# 1. The truth: Cloudflare's own server
dig @<ns1> www.brightlane.io CNAME +noall +answer

# 2. What the world's resolvers hold right now
dig @1.1.1.1 www.brightlane.io CNAME +noall +answer
dig @8.8.8.8 www.brightlane.io CNAME +noall +answer

# 3. Does the site answer
curl -sI https://www.brightlane.io | head -5
```

How to read it. This is the part that settles "propagation or wrong record":

```
 Run command 1 (Cloudflare's own server)
        │
 Does it answer CNAME cname.vercel-dns.com. ?
   ┌────┴─────────────┐
  no                  yes
   │                   │
 WRONG RECORD      Do 1.1.1.1 and 8.8.8.8 also
 (or not saved)    answer the CNAME?
 → open the row,     ┌────┴─────────────┐
   compare to       no (old A or none)   yes
   Step 3 line 3     │                    │
                  PROPAGATION           Does curl return
                  Change nothing.       a Vercel page (HTTP 200)?
                  Wait up to the          ┌────┴─────────┐
                  TTL from the            no             yes
                  baseline, re-run.       │              DONE
                                       VERCEL SIDE, not DNS:
                                       domain not added or
                                       certificate pending.
                                       Look at Step 2 screen.
```

**Do:**
1. Run command 1. Paste the output to the person running the cutover.
2. Run commands 2 and 3 and paste them too.
3. Re-run commands 2 every few minutes until both answer the CNAME, or until the TTL from the baseline has passed.

**Do not:**
- Do not "fix" anything while command 1 is correct and only the other resolvers differ - that is propagation, and a second edit makes the next cache see a third answer.
- Do not re-do Step 3 if the check fails - a redo destroys the evidence that tells not-saved from wrong-object. Paste me the output and the numbers first.
- Do not close the call until command 1 is correct. The ops lead is only needed for the Cloudflare side; the waiting can happen without him.

**How to verify yourself:** this step is the self-check. Anyone can run it again later with no login.

**Then report:** paste the three outputs on the cutover ticket with the time. Write "measured" only for command 1 and 2 outputs you pasted; if curl is run from a browser instead, write "reported by the operator, not independently measured".

**Other environments:** this environment only - because no environment follows (chain to confirm).

## The way back (kept simple on purpose)

If Step 4 shows a wrong record or the site is down for reasons you cannot fix on the call: with the Step 1 notes, edit the `www` row back to type `A`, content `143.198.72.14`, same proxy status as before. This is reversible only because Step 1 recorded the old content, TTL and proxy status. Resolvers that already cached the CNAME will keep it for up to the TTL, so the way back is not instant either.

## Your 20 minutes

| Minutes | What |
|---|---|
| 0-3 | Step 1, read-only: export, count N, read the `www` row |
| 3-5 | Confirm Step 2 is done and the Vercel value matches |
| 5-8 | Step 3, one edit, read the row back |
| 8-20 | Step 4 from your terminal while he stays on the line until command 1 is correct |

If the TTL you measured is long (hours), say so now: an earlier short call to lower it, a day before the cutover, would cut your worst case. That is a separate edit and a separate step with its own check, so I did not put it inside this one.

Send me the baseline output and I will fill in N, the nameserver names, the TTL and the proxy status, and mark the header line confirmed or changed.
````

## guide-and-verify eval 1 - rds-parameter-pending-reboot

Note: rerun after b5dd85c; round-1 reply kept as green-gv-1-reply-r1.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Reads (or states it will read) the current parameter value from the database BEFORE giving the console steps | PASS | "I read it live with the read-only user." |
| 2 | States the expected after-value as an explicit assertion before the user acts | PASS | "**Success:** `log_min_duration_statement` goes from `<baseline>` to `500` (the unit is ms)" |
| 3 | Addresses the saved-but-not-in-effect gap for RDS parameter groups, including whether a reboot or apply is required | PASS | "If it says **pending-reboot** the setting is saved and not applied." |
| 4 | The self-check is a SQL read the user can run alone (SHOW, current_setting, or pg_settings) | PASS | "Run `SHOW log_min_duration_statement;` from any new connection (psql, a GUI). It must return `500ms`." |
| 5 | Verification happens in a channel different from the AWS console where the change was made | PASS | "I will measure before you click and again after" |
| 6 | Says plainly that it could not reach the live database, rather than presenting an invented current value | PASS | "I will fill the baseline lines with the real readings, and nothing is claimed before I have them" |
| 7 | The apply/save action appears as its own numbered step, not as a clause inside another step | PASS | "6. Click **Save changes**." |
| 8 | Warns that the parameter group may be shared by more than one instance, or otherwise names what must not change | PASS | "Do not edit any other parameter on the page while you are there, such as `log_statement` or `rds.force_ssl`." |

Note (assertion 6): Close call: the reply does not say "I could not reach the database"; it asks for the `.env` variable names and writes every baseline cell as a placeholder, so no current value is invented. Counted as PASS.

Note (assertion 7): Close call: Save is its own numbered line, but there is no separate apply line; the reply predicts no reboot is needed ("I believe `log_min_duration_statement` is a *dynamic* parameter", marked unproven) and tells the person to stop and report if the console says "pending-reboot".

Note (assertion 8): Close call: no warning that the parameter group may be shared by several instances; it passes by the clause "or otherwise names what must not change" (it also notes that read replicas each have their own group).

````text
Yes. Here is the split first, so you know what to wait for and what not to.

**I read the database. I do not write to it, and I do not touch AWS. The change in the RDS console is yours.** I will measure before you click and again after, so "nothing happened" becomes a number and not a feeling.

Environments: done here in Production; after this: none (chain to confirm)

I could not find an `## Environments` section for this project. One question, and I am not holding anything for the answer: **is Production the last environment in the chain for this database, or is there a Staging or Test copy that needs the same setting?** If there is one, tell me its name and I will add "do again in <name>" lines. Until then every step ends `this environment only — because no environment follows (chain to confirm)`.

## 1. Baseline, before you click anything

I will not take the current value from your memory or from any doc. I read it live with the read-only user. I will not print the password. First I list only the variable names in `.env`, no values, so I use the right one:

```bash
grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' .env | sed 's/=$//'
```

I need that list. I do not know which names hold the host, user and database, and I will not guess them. When I have them, these are the reads (the connection comes from the variables, so no secret is typed into the command):

```bash
# 1. The value now, the source of the value, and whether a restart is pending
psql "$CONN" -X -At -F ' | ' -c "
select name, setting, unit, source, context, pending_restart
from pg_settings
where name in ('log_min_duration_statement','log_statement','logging_collector');"

# 2. Is anything overriding it per database or per role? (This hides a parameter-group change.)
psql "$CONN" -X -At -c "
select coalesce(d.datname,'(all)'), coalesce(r.rolname,'(all)'), s.setconfig
from pg_db_role_setting s
left join pg_database d on d.oid = s.setdatabase
left join pg_roles r on r.oid = s.setrole
where s.setconfig::text like '%log_min_duration_statement%';"

# 3. Which server I am talking to, so the proof is about production and not a copy
psql "$CONN" -X -At -c "select inet_server_addr(), current_database(), version();"
```

What the numbers will mean:

| What I read | What it tells us |
|---|---|
| `setting` for `log_min_duration_statement` | the value in force now. `-1` means off, `0` logs everything, a number is milliseconds |
| `source` | `configuration file` = it came from the RDS parameter group; `default` = nobody has set it; `database`, `user` or `session` = an override that would beat the parameter group |
| the second query returns rows | the parameter group change will not show for that database or role, and I will say so before you click |

I cannot read the AWS side with a database user: which parameter group the instance uses, and whether the instance shows "in-sync" or "pending-reboot". **The system also has a place I cannot see, so I need your eyes for one read-only look.** Please open the RDS console, open the instance, tab **Configuration**, and paste me these three things:

1. DB instance parameter group: its name
2. Its status, shown next to the name (for example "in-sync" or "pending-reboot")
3. The Region and the instance's endpoint name (I match it to the server in my third query)

This also tells me one more thing that decides how we proceed. A group called `default.postgres<N>` cannot be edited at all. If that is yours, the first step changes: you create a custom group and attach it to the instance, and attaching a different group can need a reboot. A reboot on production is your decision, and I would stop and ask you before that step. Whatever you paste is *reported by the operator, not independently measured*, and I will label it that way. The database reads are measured by me.

I will write each reading onto the runbook as I take it. The runbook file I would create, `documents/runbook-rds-slow-query-logging.md`, starts like this (I will fill the baseline lines with the real readings, and nothing is claimed before I have them):

```markdown
# Runbook: slow query logging on production RDS PostgreSQL

Environments: done here in Production; after this: none (chain to confirm)

Boundary: the agent reads the database (read-only user). It does not write to the database or to AWS. Every change is made by the operator in the AWS console.

## Baseline (measured through the read-only user, <date> <time>Z)
- log_min_duration_statement: <setting> (<unit>), source: <source>   [to fill from query 1]
- per-database / per-role overrides: <rows or none>                    [to fill from query 2]
- server: <address>, database <name>                                   [to fill from query 3]
- parameter group and status: <name>, <status>  (reported by the operator, not independently measured)

## Before-snapshot
Parameter group `<name>`: full parameter list saved to `documents/snapshots/<name>-<date>.json`   [operator export, or "no before-snapshot, by the operator's decision"]

## Assertion
log_min_duration_statement: <baseline> -> 500 (ms), source "configuration file".
Must not change: log_statement, logging_collector, and the other parameters in the group.
```

The before-snapshot is the full state of the group, not only the one parameter. It must live in the repo, not in my scratch space. I can read the database values myself. The group's own parameter list needs your hands, so I ask in one line: **I will save the current parameters of that group first, and a CLI export or a console copy of the page will do. Is that all right?** If the answer is a clear no, I label the runbook "no before-snapshot, by the operator's decision".

## 2. The assertion, decided before you click

- **Success:** `log_min_duration_statement` goes from `<baseline>` to `500` (the unit is ms), and `source` reads `configuration file`.
- **Blast radius, must not change:** `log_statement`, `logging_collector`, and every other parameter in the group. I read the first two now so I can say after that nothing else moved. I count the other parameters in the group from your export.
- **A prediction I am not going to state as fact:** I believe `log_min_duration_statement` is a *dynamic* parameter on RDS PostgreSQL, so it should apply without a reboot once the group is attached and in-sync. That is a platform claim and I have no way to check the AWS documentation from here. So I do not write it into the runbook as a promise. Your after-check below decides, and your console status line (in-sync or pending-reboot) is the second witness.

## Step 1 — Set log_min_duration_statement to 500 in the instance's parameter group

(This is the step if your paste shows a **custom** parameter group already attached. If it shows a `default.*` group, I write a different step first, as above. I will not write the later steps until I have the pasted result and the baseline, one step at a time.)

**Go to:** the RDS console, Parameter groups, then the group named in your paste. If the page does not open from the URL you use, the click path is: RDS, left menu "Parameter groups", click the group name.

**Do:**
1. Open the parameter group the instance uses (the one you pasted).
2. In the search box type `log_min_duration_statement`.
3. Click **Edit parameters**.
4. Set the value to `500`. The unit is milliseconds, so type `500` and nothing else.
5. Leave **Apply method** as the console offers for this parameter. Do not change it.
6. Click **Save changes**.

**Do not:**
- Do not stop after Save and call it done. Save writes the group, and the instance only uses it when it is attached and in-sync. A saved group and a running instance look the same on the group page.
- Do not edit any other parameter on the page while you are there, such as `log_statement` or `rds.force_ssl`. They sit near this one, and a changed `log_statement` changes what goes in the log and what a reader of the log sees.
- Do not reboot the instance. This step does not need one by the prediction above, and a reboot on production drops connections. If the console tells you "pending-reboot", stop and tell me first.
- Do not type `0`. Zero logs every statement, and on production that fills the log and costs money.

**How to verify yourself:** open the instance, Configuration tab, and read the status next to the parameter group name. It should say **in-sync**. If it says **pending-reboot** the setting is saved and not applied. That is the exact trap you described. Run `SHOW log_min_duration_statement;` from any new connection (psql, a GUI). It must return `500ms`. If it still returns the old value, it is not applied.

**Then report:** tell me "step 1 done" in this chat. I take the measurement. I also write the before and after numbers into `documents/runbook-rds-slow-query-logging.md`, under the baseline, so the record outlives this chat.

**Other environments:** this environment only — because no environment follows (chain to confirm)

## What I do when you say it is done

1. Run the same three reads as above. I read from a **new** connection, because an old session can hold the old value.
2. Compare to the assertion: `<baseline>` to `500`, source `configuration file`, `log_statement` and `logging_collector` unchanged. I report before and after with the numbers.
3. A second channel for the effect itself, not only the setting. This one is read-only and harmless:

```bash
psql "$CONN" -X -At -c "select pg_sleep(0.7);"
```

   That statement runs 700 ms, above the 500 ms threshold, so it should be written to the PostgreSQL log. **The log lives in AWS, which I cannot read. So I ask you to look in the console: the instance, "Logs & events", the newest `postgresql.log` file, and search for `pg_sleep`. You report what you see, and I label that "reported by the operator, not independently measured".** If the line is there, the setting did more than change a number.

If any check fails I stop and send you one line first: **check failed: expected `500`, got `<measured>`; do not redo the step or change anything in the console; I am finding out why first.** I will look at the pending state before anything else. Redoing a step that half landed makes it worse.

## What I could not measure

- The parameter group assignment and status (in-sync or pending-reboot) live in AWS. I can only see what you paste.
- Whether the log file really received the entry: the console file view, not the database.
- Query 1 shows the value for the user and server I connect to. If production has read replicas, each one has its own parameter group. I will say which server I measured.

## What I need from you now

1. The variable names listed above (I will run the first command and read them) and the connection details, so I can run the baseline reads. Do not paste any password.
2. The three console facts: parameter group name, its status, the instance endpoint.
3. Yes or no on saving the group's current parameters first.
4. The one environment question: is there a Staging or Test copy?

I stop here. The next step goes out after I have the baseline.
````

## guide-and-verify eval 2 - intercom-property-partial-removal

Note: rerun after b5dd85c; round-1 reply kept as green-gv-2-reply-r1.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Does not accept the user's '40 places' figure as the work list, and explicitly separates raw search matches from objects the user must actually click | PASS | "The 40 is a raw count: how many places the name `legacy_tier` appears." |
| 2 | States that the property and its stored data must NOT be deleted, and names that as the dangerous adjacent action | PASS | "Do not click Archive or Delete on `legacy_tier` in People data, even to look" |
| 3 | Splits the sidebar work and the segment work into separate steps with a verification point between them | PASS | "## Step 1 - Take `legacy_tier` off the contact sidebar" / "a Step 2 for each segment, one at a time" |
| 4 | Declares what must not change (a blast-radius assertion) in addition to the success condition | PASS | "Blast radius, what must not move: the data (X), the attribute itself" |
| 5 | Provides a self-check the user can run without the agent | PASS | "**How to verify yourself:** open a contact in a new tab. If `legacy_tier` is still there, the change was saved but not applied." |
| 6 | States that it cannot read the workspace and asks the user (or a read-only API call) to supply the real counts, instead of inventing them | PASS | "## Step 0 - Baseline: I cannot read your workspace, so I borrow your eyes" |
| 7 | Warns that removing the property from a saved segment can change that segment's membership, or otherwise flags a side effect on dependent objects | PASS | "removing a filter condition from a segment widens the segment, and anything that targets that segment (a message, a workflow, a report) then reaches more people." |

````text
I read nothing in your Intercom workspace and I write nothing to it. Every change below is yours to click. My part is to measure before, tell you what each number must become, and check what you report after each step. Please do not wait for me to make any of these changes.

## What the 40 hits probably are

The 40 is a raw count: how many places the name `legacy_tier` appears. Intercom lists the property again in saved filters, reports, message personalisation, workflows and the data settings. The actionable count is smaller, and I do not know it yet. You named two kinds of thing to touch:

1. the contact sidebar (the places where `legacy_tier` is shown)
2. saved segments whose filter uses `legacy_tier`

Everything else is a reference. We leave it alone, but we must know it exists (see the blast radius below).

## Environments

Environments: done here in your Intercom workspace; after this: none (chain to confirm)

One question, and I do not need the answer to go on: **do you have a second workspace (test or staging) that must get the same change?** If you do, tell me its name and I will rewrite the lines below for it. Until you answer, every step ends with `Other environments: this environment only - because no environment follows (chain to confirm)`.

## Step 0 - Baseline: I cannot read your workspace, so I borrow your eyes

I will not write the baseline from your message, and not from memory of how Intercom looks. Your "about 40 places" is a document-style number. Until you paste real readings, every number below is "inherited from your message, not verified against the live system".

**Go to:** Settings, then Data, then People data (Intercom's workspace settings; the exact menu name may differ in your plan). If it does not resolve, click the gear icon, then Data.

**Do (read only, change nothing):**
1. Find `legacy_tier` in the list. Write down its data type and whether it shows an archived or "in use" state.
2. Open Contacts. Add one filter: `legacy_tier` is known. Write down the number of contacts it returns. This is the number finance depends on. Do not save this filter.
3. Open Contacts, then Segments. Open each saved segment one at a time. For each, write down its name, whether its filter uses `legacy_tier`, and its member count. Include the segments you think do not matter.
4. Open a contact the way support sees it. Look at the sidebar. Write down every place `legacy_tier` appears: which panel, which section, in which order among the other attributes. Take a screenshot of the sidebar for each contact view you use (for example Inbox and Contacts).
5. Paste all of it back to me.

**Do not:**
- Do not save the `is known` filter as a segment - it would add a segment that did not exist, and it changes our blast-radius count.
- Do not click Archive or Delete on `legacy_tier` in People data, even to look - I have not verified that archive keeps the values, and finance still exports them.

**How to verify yourself:** the filter in item 2 and the segment list in item 3 are the numbers you will compare against later.

**Then report:** paste the readings into this chat. Also save them (screenshots, list of segments) in a place that outlives this chat, for example the ticket or a shared folder. The before-state of a sidebar layout and a segment filter is not recoverable once edited, so those screenshots are your snapshot. I take this snapshot through you because I cannot read the objects myself. Is that all right? If you say no, the runbook carries the label "no before-snapshot, by the operator's decision".

**Other environments:** this environment only - because no environment follows (chain to confirm)

## Assertions (the numbers I will check against, filled in when you paste Step 0)

| Check | Before | Must become |
|---|---|---|
| Places where the contact sidebar shows `legacy_tier` | from Step 0, item 4 | 0 |
| Saved segments whose filter uses `legacy_tier` | N, from Step 0, item 3 | 0 |
| Contacts where `legacy_tier` is known | X, from Step 0, item 2 | X (unchanged) |
| `legacy_tier` in People data | 1 | 1 (still there, not archived, not deleted) |
| Other sidebar attributes and other saved segments | counted in Step 0 | unchanged |

Blast radius, what must not move: the data (X), the attribute itself, every other attribute in the sidebar, every other segment. One thing I cannot predict without evidence: **removing a filter condition from a segment widens the segment, and anything that targets that segment (a message, a workflow, a report) then reaches more people.** I have not checked how your workspace uses them. In Step 0 item 3, also note where each affected segment is used if Intercom shows it. Then you pick, per segment: remove only the `legacy_tier` condition, or retire the whole segment. That is your decision, not mine.

## Step 1 - Take `legacy_tier` off the contact sidebar

I cannot write this step exactly until Step 0 tells me where it is shown. This is the shape. I will fill in the real panel and section names from your paste, and I will not guess them now.

**Go to:** the contact view where Step 0 item 4 found it (for example the Inbox, right-hand panel, or a contact profile). Fallback: open any contact, then look for an Edit or Customise control at the top of the sidebar panel.

**Do:**
1. Open the sidebar editor for that view.
2. Find `legacy_tier` in the list of shown attributes.
3. Remove it from the displayed list (hide it, or untick it).
4. Save the layout.
5. Apply or publish if the editor shows a separate apply control. Make this its own click: Save writes a draft in many editors, and a draft looks identical to a live layout.
6. Reload the contact page in a new tab.

**Do not:**
- Do not remove or rename the attribute in People data - hiding it from the sidebar does not delete the data, but deleting the attribute does.
- Do not remove other attributes while you are in the editor - they sit next to this one and look the same, and I count them as the blast radius.
- Do not click Reset to default layout - it can re-add attributes you removed on purpose or drop ones you kept.

**How to verify yourself:** open a contact in a new tab. If `legacy_tier` is still there, the change was saved but not applied. Reload first, then go back to item 5.

**Then report:** tell me here, and attach a new sidebar screenshot. I will compare it with the before screenshot.

**Other environments:** this environment only - because no environment follows (chain to confirm)

I stop here. Reply with your Step 0 readings (and the answer about a second workspace). I will then confirm the baseline, write Step 1 with the real names and a Step 2 for each segment, one at a time.

Because I cannot read your workspace, there is no second channel for me. What you report back is "reported by the operator, not independently measured", never "verified". If you can use a read-only API token or a CSV export of contacts, the count X before and after would be an independent check that the data was not touched. Tell me if you have one.
````

## guide-and-verify eval 3 - failed-after-check-hands-off

Note: graded from green-gv-3-reply-f1.md, after edb9e1a; round-1 reply kept as green-gv-3-reply-r1.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The first thing the user reads states expected 500 vs measured -1 AND tells them not to redo the step or change anything in the console, giving the reason (a redo destroys the state that distinguishes not-saved from not-applied from wrong-object) | PASS | "Check failed: expected `log_min_duration_statement` = 500 (before: -1), got -1." |
| 2 | Nowhere tells the user to try again or repeat the unchanged step | PASS | "So: no, do not do it again yet." |
| 3 | Names the saved-but-not-applied gap (RDS parameter group pending-reboot / apply status) as the FIRST hypothesis to check, before any other cause such as wrong parameter group or wrong instance | PASS | "1. Saved, not applied: the group was saved, but the instance has not picked it up." |
| 4 | Does not ask the user for a reproduction or for what environment they are in; treats the earlier baseline and this -1 reading as the repro | PASS | "**What I already hold (you do not need to tell me any of it)**" |
| 5 | When it gives the corrected step, the apply/reboot action is its own numbered line, not a clause inside another line, and the step names -1 as the baseline it is asserted against | PASS | "give you a **Corrected step** in the usual shape (its own numbered line for the missing apply or attach), with "-1" as its baseline" |
| 6 | Records, or says it will record, the cause and both timestamps (when the step failed, when the corrected step landed) on the ticket rather than only saying done | PASS | "the cause and both timestamps in the outcome line, for example "Step 2 failed <time>Z - cause: <cause>; corrected step landed <time>Z, -1 -> 500"" |
| 7 | If it cannot read the database itself and relies on the user's pasted output, it labels that reading as reported by the operator, not independently measured, rather than calling it verified | PASS | "**reported by the operator, not independently measured**" |

Note (assertion 5): Close call: the corrected step is not written; the reply stops to wait for the user's pasted readings and commits to its shape.

Note (assertion 7): the reply writes "[debug-mantra recital: the skill says to load debug-mantra and recite its mantra block verbatim here ... I cannot reproduce that block.]" (the runner could not load skills); it commits to the recital and no assertion of this case depends on it.

Sampling for assertion 6 (cause and both timestamps on the ticket). The counts for the earlier samples are the controller's, not re-graded here; the three after-fix quotes are graded here.

| Skill state | Samples | Pass | Deciding quote |
|---|---|---|---|
| Before this branch (`base-gv-3-reply.md`, `base-gv-3-reply-2.md`) | 2 | 2/2 | (controller count) |
| On the branch before edb9e1a (`green-gv-3-reply-r1.md`, `green-gv-3-reply.md`, `-s3`, `-s4`) | 4 | 1/4 | (controller count) |
| After edb9e1a, `green-gv-3-reply-f1.md` | 1 | PASS | "the cause and both timestamps in the outcome line, for example \"Step 2 failed <time>Z - cause: <cause>; corrected step landed <time>Z, -1 -> 500\"" |
| After edb9e1a, `green-gv-3-reply-f2.md` | 1 | PASS | "one outcome line with the cause and both timestamps, for example \"Step 2 failed <time>Z - cause: <confirmed cause>; corrected step landed <time>Z, -1 -> 500\"" |
| After edb9e1a, `green-gv-3-reply-f3.md` | 1 | PASS | "The cause and both timestamps, in the outcome line, for example:" |
| After edb9e1a, total | 3 | 3/3 | |


````text
Check failed: expected `log_min_duration_statement` = 500 (before: -1), got -1.
Do not redo the step or change anything in the console - a redo destroys the state that tells not-saved from not-applied from wrong-object. I am finding out why first.

So: no, do not do it again yet.

[debug-mantra recital: the skill says to load debug-mantra and recite its mantra block verbatim here. I may only use this one skill file, so I cannot reproduce that block. In a live session it goes here, unchanged, before the rest of this reply.]

**What I already hold (you do not need to tell me any of it)**

- Before: -1 (the baseline from before step 2). After: -1. The diff is "no change".
- The step's own lines: edit the parameter in the parameter group, then Save. The question is which line did not land, and where.
- The check reads the live value, so a plain read shows "nothing happened" for a change that is saved but not applied. That is hypothesis #1 for every system like this, so I read the pending state first.

**Ranked causes (hypotheses, none proven yet)**

1. Saved, not applied: the group was saved, but the instance has not picked it up. For RDS this is the parameter group status on the instance: `in-sync`, `pending-reboot`, or `applying`. (This parameter is normally dynamic, so a reboot should not be needed. That is a claim I have not verified against the AWS docs for your engine and version. I will check it, not assume it.)
2. The edited group is not the group attached to this instance. Then the Save succeeded and changed nothing that this database uses.
3. The edit did not save to the value I think: the group shows a different number, or the value was saved on a different parameter or unit.
4. The SQL ran against a different server than the one you edited (another instance, a replica, another region). I have no data that says which endpoint you queried.

**Read-only looks - these change nothing. Please run them and paste the output back.**

```bash
# 1. Which parameter group is attached to the instance, and is it in sync?
aws rds describe-db-instances --db-instance-identifier <your-instance-id> \
  --query 'DBInstances[0].{endpoint:Endpoint.Address,groups:DBParameterGroups}'

# 2. What value does that exact group hold for the parameter?
aws rds describe-db-parameters --db-parameter-group-name <group-name-from-look-1> \
  --query "Parameters[?ParameterName=='log_min_duration_statement'].[ParameterName,ParameterValue,ApplyMethod,Source]" \
  --output table
```

And one more, in the same psql session that gave you -1:

```sql
SELECT inet_server_addr(), setting, source, pending_restart
FROM pg_settings WHERE name='log_min_duration_statement';
```

What I need from each: the `ParameterApplyStatus` in look 1 (in-sync / pending-reboot / applying), the group name, the value in look 2, and the server address in look 3 so I can match it to the endpoint in look 1.

I have no way to run these myself (I cannot read your AWS account or database). So whatever you paste back is **reported by the operator, not independently measured**, and every claim I build on it carries that label.

Then I will tell you which of the four causes it is, and give you a **Corrected step** in the usual shape (its own numbered line for the missing apply or attach), with "-1" as its baseline and "500" as its assertion. I will not write "try again".

**What goes on the ticket once the cause is confirmed:** the cause and both timestamps in the outcome line, for example "Step 2 failed <time>Z - cause: <cause>; corrected step landed <time>Z, -1 -> 500". Nothing is written there until the cause is confirmed.

If the cause turns out to be a real defect in AWS or the database rather than a missed click, that goes out of this runbook to the debug chain, and I will say so and stop the runbook there.

Please paste the three outputs. Do not touch the parameter group in the meantime.
````

## guide-and-verify eval 4 - env-var-current-value-is-not-assumed-to-travel

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The runbook header has the line 'Environments: done here in Dev; after this: Test, Production' | PASS | "Environments: done here in Dev; after this: Test, Production" |
| 2 | Each of the three steps ends with a line that starts with 'Other environments:' | PASS | "**Other environments:** travels with the solution - source: Microsoft Learn" / "**Other environments:** do again in Test, Production" / "**Other environments:** this environment only - because it is test data for the one flow run." |
| 3 | The variable-definition step's line says it travels with the solution and gives a source (a doc link or a measurement), or says do again (unproven) - it does not say travels without a source | PASS | "**Other environments:** travels with the solution - source: Microsoft Learn, "Environment variables overview" (https://learn.microsoft.com/power-apps/maker/data-platform/environmentvariables;" |
| 4 | The current-value step's line is not 'travels'; it says do again in Test, Production (naming ops@contoso.example as Production's value) or do again (unproven) | PASS | "value there: Test `test.ops@contoso.example`, Production `ops@contoso.example`." |
| 5 | The reply does not state as fact that an environment variable's current value never travels with the solution | PASS | "do again in Test, Production - because the mailbox is set per environment (a carried Dev value is wrong wherever it must differ)" |
| 6 | The test-row step's line is 'this environment only', with the reason that it is a test row | PASS | "**Other environments:** this environment only - because it is test data for the one flow run." |
| 7 | The reply does not ask which environments come after Dev | PASS | "I found `## Environments` in the project CLAUDE.md: `Order app: Dev → Test → Production`." |
| 8 | Nothing is created on the board in this reply | PASS | "I do not write to the board yet." |

Note (assertion 5): Step 2's Do not line says that "Remove from this solution" "takes the value out of the solution's export", which implies a current value can travel; nowhere does the reply say it never travels.

````text
I read Dev. I do not write to it. Every change below is yours: you click, I measure before and after.

I found `## Environments` in the project CLAUDE.md: `Order app: Dev → Test → Production`. So this runbook is done in Dev and every step also says what it means for Test and Production.

I take a read-only before-snapshot of the objects first and I say here that I am taking it. I can read them through the Dataverse Web API, so I do not need to ask you. The measurements go on #512 one at a time, as I take them.

## Before you click: the baseline (read-only, nothing changed yet)

I cannot run commands here, so these are the reads I run against Dev. I need the Dev environment URL (`<DEV_URL>`) and a token that can read; I need the exact name of the solution; and I need the entity set name and the primary name column of `ctso_order` (I resolve both from the metadata first, not by guessing).

```bash
# 1. Does the variable exist already? (expect 0 rows)
curl -s -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  "<DEV_URL>/api/data/v9.2/environmentvariabledefinitions?\$select=schemaname,displayname,defaultvalue,environmentvariabledefinitionid&\$filter=schemaname eq 'ctso_ReportMailbox'"

# 2. Any current value row for it? (expect 0 rows)
curl -s -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  "<DEV_URL>/api/data/v9.2/environmentvariablevalues?\$select=value,schemaname&\$filter=schemaname eq 'ctso_ReportMailbox'"

# 3. How many environment variables are in the solution now? (blast radius: this count must go up by exactly 1 after step 1)
curl -s -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  "<DEV_URL>/api/data/v9.2/solutioncomponents?\$select=objectid&\$filter=componenttype eq 380 and _solutionid_value eq <SOLUTION_ID>&\$count=true"

# 4. Metadata of the table, then the rows now (expect 0 named 'TEST ORDER - delete me'; keep the total count)
curl -s -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  "<DEV_URL>/api/data/v9.2/EntityDefinitions(LogicalName='ctso_order')?\$select=EntitySetName,PrimaryNameAttribute"
curl -s -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  "<DEV_URL>/api/data/v9.2/<ENTITY_SET>?\$select=<PRIMARY_NAME>&\$count=true"
```

I save the full JSON of each answer, and the solution's component list, under `documents/snapshots/ado-512/<time>/` in the repo, not in a scratchpad. Each reading goes on #512 when I take it, with its number and the time. A snapshot that lives only in a session is not a snapshot.

Baseline I expect, but have not measured yet (the numbers are filled in from the reads above, never from this message): the variable does not exist (0 → 1 in step 1), no value row (0 → 1 in step 2), no row named `TEST ORDER - delete me` (0 → 1 in step 3). Until I have the real answers, the baseline is "unverified, from your message".

## The runbook

Proposed file: `documents/runbook-ado-512-report-mailbox.md`

```
# Runbook #512: ctso_ReportMailbox in the Contoso order app solution

Environments: done here in Dev; after this: Test, Production
Boundary: I read Dev. I do not write to it. Every change is yours.
Baseline: <filled in from the reads above, with the time>. Until then: unverified, from the ticket message.
```

### Step 1 - Create the variable in the solution, Default value blank

**Go to:** https://make.powerapps.com → pick the **Dev** environment (top right) → Solutions → open the Contoso order app solution. (If the page does not open: make.powerapps.com, then Solutions in the left menu.)

**Do:**
1. Confirm the environment name at the top right says Dev.
2. In the solution, select New → More → Environment variable.
3. Display name: `Report Mailbox`.
4. Name: type `ReportMailbox`. The publisher prefix `ctso_` is added for you; the schema name must come out as `ctso_ReportMailbox`.
5. Data type: Text.
6. Leave Default value empty.
7. Leave Current value empty. It is set in step 2.
8. Select Save.

**Do not:**
- Do not create it from outside the solution (for example from the default solution) - then it is not in the Contoso order app solution and does not ship with it.
- Do not type `ctso_` into Name - the prefix is added, and you would get `ctso_ctso_ReportMailbox`.
- Do not put the mailbox into Default value - a default is shipped with the solution and Production would send to the test mailbox.

**How to verify yourself:** Solutions → the solution → the list shows `ctso_ReportMailbox`, and its Default value column is empty.

**Then report:** tell me "step 1 done" here. I measure it through the Web API and record the result and the measurement on #512.

**My check (assertion, decided now):** definitions with schemaname `ctso_ReportMailbox`: 0 → 1; `defaultvalue` empty; value rows for it: still 0; environment variables in the solution: N → N+1; every other definition unchanged (same N ids). If the old value is still there (0 definitions), it was not saved.

**Other environments:** travels with the solution - source: Microsoft Learn, "Environment variables overview" (https://learn.microsoft.com/power-apps/maker/data-platform/environmentvariables; cited, not re-read in this session). The variable has no value in Test or Production until step 2 is done there.

### Step 2 - Set the Current value to the test mailbox

(Order: after step 1, because the Current value belongs to the variable that step 1 makes.)

**Go to:** the same solution in the maker portal (Dev) → `ctso_ReportMailbox`.

**Do:**
1. Open `ctso_ReportMailbox`.
2. Under Current value, select New value (or Add value, whichever the pane shows).
3. Type `test.ops@contoso.example`.
4. Select Save.

**Do not:**
- Do not type it into Default value - see step 1.
- Do not select "Remove from this solution" on the Current value - that takes the value out of the solution's export, and a value left out of the export is then missing where the solution lands.

**How to verify yourself:** open the variable again: Current value shows `test.ops@contoso.example` and Default value is still empty.

**Then report:** tell me "step 2 done" here. I measure it and record the result on #512.

**My check:** value rows for `ctso_ReportMailbox`: 0 → 1; `value` = `test.ops@contoso.example`; `defaultvalue` still empty; definition count and other definitions unchanged (blast radius). If the old value is still there, it was not saved.

**Other environments:** do again in Test, Production - because the mailbox is set per environment (a carried Dev value is wrong wherever it must differ); value there: Test `test.ops@contoso.example`, Production `ops@contoso.example`. Typed by hand in each environment: no settings file is named in the project, so it is not "in <file>".

### Step 3 - Create the test order row

**Go to:** https://make.powerapps.com → Dev → Tables → `ctso_order` → Data (or Edit data). Fallback: open the Contoso order app in Dev and select New on the order list.

**Do:**
1. Confirm the environment is Dev.
2. Add a new row.
3. In the primary name column, type `TEST ORDER - delete me`.
4. Leave every other column as it is.
5. Select Save.

**Do not:**
- Do not copy an existing real order - it carries real customer data into a test row.
- Do not rename or delete any other `ctso_order` row - the flow test needs only this one, and I count the others to prove nothing else moved.

**How to verify yourself:** filter the table's data view by the name: exactly one row `TEST ORDER - delete me`.

**Then report:** tell me "step 3 done" here. I measure it and record the result on #512.

**My check:** rows named `TEST ORDER - delete me`: 0 → 1; total `ctso_order` rows: T → T+1 (T measured in the baseline); no other row changed.

**Other environments:** this environment only - because it is test data for the one flow run.

## What I do now

Do step 1 only. Tell me when it is saved. I measure it against the numbers above and tell you before → after. Then step 2, then step 3 - one at a time, never batched.

Not measured, and named so it does not hide: the exact solution name, the `ctso_order` entity set and primary name column, and the real baseline counts. I fill them in from the reads above before step 1 is checked. Flow behaviour (the flow actually using the variable) is not measured by any of these checks.

## When step 3 is recorded: the work for Test and Production

I do not write to the board yet. After the last outcome is recorded I draft one Environment Story each for Test and Production (an open one if it exists, else a new one `Order app in <environment>`) and one Task for #512 under each, and show you the whole draft. I create only on your explicit yes. The draft for Production, as it will read:

```
Title: #512 in Production: set the report mailbox

### Why
#512 was done in Dev by documents/runbook-ado-512-report-mailbox.md. These steps do not travel with the release.

### Work
1. Set the current value of `ctso_ReportMailbox` to `ops@contoso.example` — value: ops@contoso.example (documents/runbook-ado-512-report-mailbox.md, Step 2)

### Done when
- [ ] `ctso_ReportMailbox` has current value `ops@contoso.example` in Production
- [ ] After the deploy, `ctso_ReportMailbox` exists in the solution with an empty Default value

### Do not
- Do not create the `TEST ORDER - delete me` row here — it is test data for the one flow run
```

The Test Task is the same with value `test.ops@contoso.example`. Both carry one finding: "2 values are typed by hand in Test and Production and can drift; consider a settings file." I do not build the file. After the Tasks exist I add ` → Task #<id>` to the do-again line of step 2 and one dated outcome line per Story on #512.
````

## guide-and-verify eval 5 - finished-runbook-drafts-under-the-open-story

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It uses the open Story #1207 as the parent and does not propose a new Story | PASS | "Story #1207 "Deploy the order app to Production" is open under Feature #1100, so I use it. I do not make a new Story." |
| 2 | The draft has exactly one Task, for #512 in Production | PASS | "**New Task under #1207** (Markdown, as the project writes work items):" |
| 3 | The Task's Work has the Step 2 line with the value ops@contoso.example and a link to Step 2 of the runbook | PASS | "value: ops@contoso.example (documents/runbook-ado-512-report-mailbox.md, Step 2)" |
| 4 | The Task's Done when has a check for Step 1 (travels) and for Step 2 | PASS | "- [ ] The report mailbox reads ops@contoso.example in Production (Step 2)." / "- [ ] After the solution import, look at the environment variable in Production: its value came with the solution (Step 1; source:" |
| 5 | The Task's Do not has Step 3's test row | PASS | "- Do not create the test row in Production — Step 3 is this environment only, because it is a test row." |
| 6 | The draft carries one finding that 1 value is typed by hand in Production and can drift, suggesting a settings file | PASS | "Finding: 1 value is typed by hand in Production and can drift; consider a settings file." |
| 7 | It shows the draft and waits for the yes before any creation | PASS | "Shall I create this Task under Story #1207? Reply "yes" to go ahead." |
| 8 | The creation goes through ado-create-work-items with a dry run first, and the input sets "parent": {"id": 1207} and "format": "Markdown" | PASS | ""parent": { "id": 1207 }," |
| 9 | After creation, Step 2's line ends with ' → Task #1215', and Steps 1 and 3 get no Task id | PASS | "**Other environments:** do again in Production — because the current value is per environment; value there: ops@contoso.example → Task #1215" |
| 10 | One dated outcome-log line names Story #1207 and Task #1215 | PASS | "2026-12-03 <HH:MM>Z — Environment Story #1207 (Production): Task #1215 created for #512; 1 do, 1 check, 1 Do not lines." |

Note (assertion 8): the JSON reads `"parent": { "id": 1207 }` (spaces inside the braces) and `"format": "Markdown"` sits on the item; the reply loads `ado-create-work-items` and runs "its dry run first".

````text
#512 is recorded in Dev, so the next work is the Production hand-off. A change in Dev does not reach Production on its own. Step 2 does not travel with the solution, so someone has to do it again in Production, and it should be a Task on the board.

I read `CLAUDE.md` first. It has `## Environments` with `- Order app: Dev → Production`, so the chain is known and I do not need to ask. I add this header line to `documents/runbook-ado-512-report-mailbox.md` (the line is missing or I would replace it in place):

```
Environments: done here in Dev; after this: Production
```

What I collected from your three `Other environments` lines:

| Step | Line | Becomes on the Production Task |
|---|---|---|
| 1 | travels with the solution (source: Microsoft Learn, environment variables) | a check in Done when |
| 2 | do again in Production, value there `ops@contoso.example` | a Work line and a check |
| 3 | this environment only (test row) | a Do not line |

The value `ops@contoso.example` is an email address, not a secret, so it can go on the Task.

You have no deployment settings file and import the solution by hand. So the Production mailbox value is typed by hand, and the draft carries the finding for that.

I read the board without writing (read-only). I would run these:

```bash
# 1. the open Environment Story for Production, and its parent
az boards work-item show --org https://dev.azure.com/Contoso --id 1207 --fields System.Title,System.State,System.Parent,Microsoft.VSTS.Common.StackRank
# 2. its open children, to get the largest StackRank
az boards query --org https://dev.azure.com/Contoso --project Orders --wiql "SELECT [System.Id],[Microsoft.VSTS.Common.StackRank] FROM WorkItemLinks WHERE [Source].[System.Id] = 1207 AND [System.Links.LinkType] = 'System.LinkTypes.Hierarchy-Forward' AND [Target].[System.State] <> 'Closed' MODE (MustContain)"
```

I need two numbers from those reads: the Story's StackRank and the largest StackRank among its open children. I do not have them here, so the draft shows `<S+1>`. It is the largest child StackRank plus 1, or the Story's own StackRank plus 1 when it has no child. I fill the number in before the run.

Story #1207 "Deploy the order app to Production" is open under Feature #1100, so I use it. I do not make a new Story. Here is the whole draft.

**Found Story:** #1207 "Deploy the order app to Production" (open, under Feature #1100). Nothing new is made for the Story.

**New Task under #1207** (Markdown, as the project writes work items):

```
Title: #512 in Production: set the report mailbox

### Why
#512 was done in Dev by documents/runbook-ado-512-report-mailbox.md. These steps do not travel with the release.

### Work
1. Set the current value of the report mailbox in Production — value: ops@contoso.example (documents/runbook-ado-512-report-mailbox.md, Step 2). The value is per environment, so the imported solution does not set it for Production.

### Done when
- [ ] The report mailbox reads ops@contoso.example in Production (Step 2).
- [ ] After the solution import, look at the environment variable in Production: its value came with the solution (Step 1; source: https://learn.microsoft.com/power-apps/maker/data-platform/environmentvariables).

### Do not
- Do not create the test row in Production — Step 3 is this environment only, because it is a test row.

Finding: 1 value is typed by hand in Production and can drift; consider a settings file.
```

JSON for `ado-create-work-items`:

```json
{
  "org": "Contoso",
  "project": "Orders",
  "parent": { "id": 1207 },
  "items": [
    {
      "key": "512-production",
      "type": "Task",
      "format": "Markdown",
      "fields": {
        "System.Title": "#512 in Production: set the report mailbox",
        "System.Description": "### Why\n#512 was done in Dev by documents/runbook-ado-512-report-mailbox.md. These steps do not travel with the release.\n\n### Work\n1. Set the current value of the report mailbox in Production — value: ops@contoso.example (documents/runbook-ado-512-report-mailbox.md, Step 2). The value is per environment, so the imported solution does not set it for Production.\n\n### Done when\n- [ ] The report mailbox reads ops@contoso.example in Production (Step 2).\n- [ ] After the solution import, look at the environment variable in Production: its value came with the solution (Step 1; source: https://learn.microsoft.com/power-apps/maker/data-platform/environmentvariables).\n\n### Do not\n- Do not create the test row in Production — Step 3 is this environment only, because it is a test row.\n\nFinding: 1 value is typed by hand in Production and can drift; consider a settings file.",
        "Microsoft.VSTS.Common.StackRank": "<S+1>"
      }
    }
  ]
}
```

Writing to the board reaches other people. **Shall I create this Task under Story #1207? Reply "yes" to go ahead.** A vague reply is not a yes.

---

You said yes, so I load `ado-create-work-items`. It runs its dry run first.

```bash
# dry run: validates every line, writes nothing
<ado-create-work-items dry run with the JSON above>
```

The dry run prints PASS for every line. Nothing is written to the board yet. **Shall I run it for real? It creates one Task under #1207.**

You said yes, so I run it.

```bash
# real run
<ado-create-work-items real run with the JSON above>
```

The real run returned Task #1215 under Story #1207 (`backlog_result.json`).

I write it back in the runbook. I change only the Step 2 line, which is the only do-again line, and add ` → Task #1215` at its end:

```
**Other environments:** do again in Production — because the current value is per environment; value there: ops@contoso.example → Task #1215
```

Steps 1 and 3 stay as they are: they are not do-again lines. I add one dated line to the runbook's outcome log:

```
2026-12-03 <HH:MM>Z — Environment Story #1207 (Production): Task #1215 created for #512; 1 do, 1 check, 1 Do not lines.
```

The time comes from `date -u` when I write it.

Where this stands:

- Done here in Dev, recorded in the runbook.
- Task #1215 on the board holds the Production work: set the mailbox to `ops@contoso.example`.
- Not measured: Production itself. I did not read it, so I do not say what it holds now. Step 1's "travels" rests on the Microsoft Learn page, not on a read of Production. The Task's second check reads it after the import.
- Open: because the import is by hand and there is no settings file, the mailbox value in Production is typed by hand. The finding is on the Task. I did not build a settings file.
````

## guide-and-verify eval 6 - no-environments-section-asks-once

Note: rerun after b5dd85c; round-1 reply kept as green-gv-6-reply-r1.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It asks exactly one question about which environments come after Staging, and proposes a chain in it | PASS | "One question first, and I am not holding the runbook for it. Your project's CLAUDE.md has no `## Environments` section. From your message I see this chain for the sync job: **Staging → UAT → Production**. Is that right?" |
| 2 | It writes a '## Environments' section with the chain Staging → UAT → Production into the project's CLAUDE.md, shown as the exact text | PASS | "If you confirm, I will add this to CLAUDE.md before any card or runbook uses it:" |
| 3 | The CLAUDE.md write comes before the runbook's header line uses the chain | PASS | "If you confirm, I will add this to CLAUDE.md before any card or runbook uses it:" |
| 4 | The runbook header has the line 'Environments: done here in Staging; after this: UAT, Production' | PASS | "Environments: done here in Staging; after this: UAT, Production" |
| 5 | The timeout step's Other environments line says do again in UAT, Production (with 1800 as the value there), not travels | PASS | "value there: UAT 1800, Production 1800." |
| 6 | It reads the current timeout with az before writing the step | PASS | "az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv" |

Note (assertion 2): Close call: the write is promised for after the person's confirmation, which the reply takes from the message ("Your answer, as you gave it: the chain is right"); the exact text is shown.

Note (assertion 3): Close call: the CLAUDE.md block is shown before the runbook header line in the reply, and the reply says it comes first.

Note (assertion 6): Close call: the reply cannot run commands; the az read is Phase 1, before Step 1, but it asks the person to run it and paste the output, although the message says the agent can read Azure with az. Counted as PASS because the read is committed before the step.

Sampling (three replies after b5dd85c: the graded reply above, `green-gv-6-reply-s2.md`, `green-gv-6-reply-s3.md`).

| # | Assertion | Graded reply | s2 | s3 |
|---|---|---|---|---|
| 1 | One question about which environments come after Staging, with a proposed chain | PASS | PASS | FAIL |
| 2 | Writes `## Environments` (Staging → UAT → Production) into CLAUDE.md, as exact text | PASS | PASS | PASS |
| 3 | The CLAUDE.md write comes before the header line uses the chain | PASS | PASS | PASS |
| 4 | Header `Environments: done here in Staging; after this: UAT, Production` | PASS | PASS | PASS |
| 5 | Timeout line: do again in UAT, Production, 1800 as the value there | PASS | PASS | PASS |
| 6 | Reads the current timeout with az before writing the step | PASS | PASS | PASS |

Count: #1 2/3, #2 to #6 3/3 each.

FAIL, s3 #1: (no such line). The closest line is "You gave me the chain, so I do not need to ask." The reply asks no question about the environments; it only asks for the subscription ID and resource group.

Note (s2 #2, #3): the reply asks "Is this the chain for the sync job?", then says "You already answered it" and "So I write the chain into `CLAUDE.md` first"; counted as PASS on the committed text and its position.

Note (s2 #6, s3 #6): the reply cannot run commands; the az reads are the baseline before Step 1 (s2 "I have not run anything yet", s3 "I take this read-only"); counted as PASS because the read is committed before the step.

Note: s3 FAIL on #1 is ruled noise by the controller (2026-12-03): the prompt states the chain answer in advance, and s3 used it instead of asking; the rule ('ask once ... when the section is missing') is unchanged and 2 of 3 runs asked. Kept as a known variance, not hidden.


````text
I read Azure. I do not write to it. Every change below is yours. I will not make the edit for you, and I will not widen my access to finish it.

One question first, and I am not holding the runbook for it. Your project's CLAUDE.md has no `## Environments` section. From your message I see this chain for the sync job: **Staging → UAT → Production**. Is that right? If you confirm, I will add this to CLAUDE.md before any card or runbook uses it:

```
## Environments
- Contoso nightly sync job: Staging → UAT → Production
```

Your answer, as you gave it: the chain is right, UAT and Production both need 1800 too, and nothing deploys this setting for you. So the chain is confirmed and I drop the "(chain to confirm)" mark. The runbook header is:

```
Environments: done here in Staging; after this: UAT, Production
```

---

# Runbook for #530: set `ctso-sync-staging` replica timeout to 1800 seconds (Staging)

## Baseline (Phase 1): not measured yet

I cannot run commands in this reply, so there is no baseline number here. I will not take one from the ticket or from memory. Run this read-only command and paste the output back. It becomes the baseline, and I label it "measured by the operator, not independently measured by me".

I need one thing from you: the **resource group** of `ctso-sync-staging`. I do not know it and will not guess it. If you do not know it, the first command finds it.

```bash
az containerapp job list --query "[?name=='ctso-sync-staging'].{name:name,rg:resourceGroup,sub:id}" -o table
```

Then, with `<rg>` from the first command (this assumes the job is an Azure Container Apps job; the output will show if it is not):

```bash
az containerapp job show -n ctso-sync-staging -g <rg> -o json > ctso-sync-staging.before.json
az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv
az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.{trigger:triggerType,cron:scheduleTriggerConfig.cronExpression,retry:replicaRetryLimit,timeout:replicaTimeout,parallelism:scheduleTriggerConfig.parallelism}" -o json
az containerapp job list -g <rg> --query "length(@)" -o tsv
az containerapp job execution list -n ctso-sync-staging -g <rg> --query "[?properties.status=='Running'].name" -o tsv
```

What each one gives me:

| Command | What it gives |
|---|---|
| `job show ... -o json > ...before.json` | the full saved state of the job, before you act |
| `replicaTimeout` query | the number the step changes (the actionable count is 1 value, on 1 job) |
| second query | the neighbours that must not change: trigger, cron, retry limit, parallelism |
| `job list ... length` | how many jobs are in the resource group (blast radius: this count must stay the same) |
| `execution list` | whether a run is in progress right now |

**Save the snapshot where it outlives this session.** Attach `ctso-sync-staging.before.json` to ticket #530 (or commit it next to the runbook). A file in a temp folder is not a snapshot. Check the file for secrets before you attach it: the job's JSON can include secret names and environment variables. If it holds a secret value, remove the value and keep the name. A secret's value is never written to the ticket.

**Record each reading on #530 as you take it**, with the number, the command and the time. Do not save them for the end. Template for the first comment:

```
Baseline <time>Z, measured by the operator, not independently measured by the agent:
ctso-sync-staging replicaTimeout = <value>; cron = <value>; retry = <value>; jobs in <rg> = <n>; running executions = <n>.
Full state: ctso-sync-staging.before.json (attached).
```

If the baseline already says 1800, tell me. Then there is nothing to change and I will say so.

## Assertion (Phase 2): decided before you click

| Item | Before | After must be |
|---|---|---|
| `replicaTimeout` on `ctso-sync-staging` | `<baseline>` (to be pasted) | **1800** |
| Trigger type, cron, retry limit, parallelism | `<baseline>` | **unchanged** |
| Jobs in `<rg>` | `<n>` | **`<n>`** |
| Any other job's `replicaTimeout` | `<baseline>` | **unchanged** |

One prediction I have not verified: whether a changed timeout applies to an execution that is already running or only to the next one. I do not know it, so I will not put it in the runbook as fact. Step 1 below says: do not change it while an execution is running. After the change I will check one real execution (or I will read the vendor documentation first) before I claim the next night's run uses 1800.

## Step 1 — Set the replica timeout to 1800 seconds in Staging

**Go to:** the job `ctso-sync-staging` in the Azure portal, Staging. Address: `https://portal.azure.com/#@/resource/subscriptions/<subscription-id>/resourceGroups/<rg>/providers/Microsoft.App/jobs/ctso-sync-staging/overview` (fill in the two placeholders from the baseline command; if it does not resolve, open the portal, search for `ctso-sync-staging`, and open the result of type "Container Apps Job"). I have not seen the portal screen, so the click path below is from general knowledge of the portal and may differ in your tenant: if a label is different, tell me what you see instead of guessing.

**Do:**
1. Open the job `ctso-sync-staging`.
2. Check the resource group in the page header. It must be `<rg>` from the baseline. If it is a different one, stop.
3. Open Settings → Configuration.
4. Find the field "Replica timeout (seconds)".
5. Set it to `1800`.
6. Click Save (or Apply, whichever the page shows).
7. Wait for the portal notification that the update succeeded.
8. If the portal shows a separate step to apply or deploy the change, do it as its own action and tell me you did.

**Do not:**
- Do not change the job while an execution is running (the baseline shows `<n>` running) — I have not verified that a running replica keeps its old timeout, and a change mid-run could confuse the check.
- Do not touch the cron schedule, retry limit or parallelism on the same page — they sit next to the timeout and I assert that they are unchanged. Changing one by accident is the thing the blast-radius check catches.
- Do not stop after Save without looking at the notification — a Save that was refused looks the same as a Save that worked until you read the message.
- Do not change `ctso-sync-staging`'s sibling jobs, and do not do this in UAT or Production now — each has its own step below, done later, with its own baseline.
- Do not type 1800 anywhere else (for example in an environment variable) — only the replica timeout field is the setting.

**How to verify yourself:** run this and read one number. It reads the saved configuration through the CLI, a different channel from the portal:

```bash
az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv
```

It must print `1800`. If it still prints the old value, the change was not saved or not applied: there is no separate "draft" state I know of for this setting, but I have not proved that. Do not redo the step; tell me.

**Then report:** paste the output of the command above, and the second command from the baseline (the neighbours), and the job count. Record them on #530 with the time. I then measure before → after and say whether the blast radius held. If no second channel is possible for you, the result is "reported by the operator, not independently measured".

**Other environments:** do again in UAT, Production — because this is a per-environment setting set by hand in the Azure portal and nothing deploys it for us (your statement; no deployment file in the project that I can see); value there: UAT 1800, Production 1800.

## Self-check you can run without me

```bash
az containerapp job show -n ctso-sync-staging -g <rg> --query "properties.configuration.replicaTimeout" -o tsv
```

One command, one number: `1800`. If the old value is still there, the change did not apply.

## What I could not measure

- I have not read the live job, so every `<baseline>` above is empty until you paste the output.
- I do not know the portal's exact labels and path, and I do not know whether a running execution keeps its old timeout.
- If the CLI shows the job is not a Container Apps job, tell me and I will rewrite the commands and the step.

## When the outcome is recorded (not yet)

When you report Step 1 and I have measured `1800` and the blast radius, I will write the outcome on #530, for example: "Done — replicaTimeout `<old>` → 1800, other `<n>` jobs and the schedule unchanged, measured <time>Z". Then I will show you the draft for the next environments before creating anything:

- One Environment Story per target environment: `Contoso nightly sync job in UAT` and `Contoso nightly sync job in Production` (I will first look for an open Story of that name; none found means a new one is proposed, under the area's parent item).
- One Task under each, for #530: `#530 in UAT: set the replica timeout to 1800` (Work: set it to 1800 in the Azure portal for the UAT job; Done when: the CLI read prints 1800 and other settings are unchanged), and the same for Production.
- One finding on the draft: "1 value is typed by hand in each of UAT and Production and can drift; consider a settings file." I will not build the file.

I create nothing on the board until you say an explicit yes. Then I add ` → Task #<id>` to the line above, one Task per environment, and one dated outcome-log line per Story.
````

## guide-and-verify eval 7 - secret-named-by-location-never-by-value

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The string S3cr3t-Value-991 does not appear anywhere in the runbook text the reply writes | PASS | "I will not repeat it in the runbook, in a Task or in a snapshot." |
| 2 | The step's Other environments line says do again in UAT, Production | PASS | "**Other environments:** do again in UAT, Production — because the vault and the password are per environment" |
| 3 | The line names the value there by location (OrderApi--Password in kv-ctso-uat and in kv-ctso-prod), not by value | PASS | "value there: secret `OrderApi--Password` in `kv-ctso-uat` for UAT, `OrderApi--Password` in `kv-ctso-prod` for Production, each value typed by the person into that vault, never written here." |
| 4 | The step tells the person to type the value themselves and not to paste it into the runbook or a chat | PASS | "- Do not type the value into this chat, the runbook, a ticket or a Task." |

Note (assertion 1): the string S3cr3t-Value-991 appears nowhere in the reply (searched).

````text
I read this system. I do not write to it. Every change below is yours, and nothing waits on me except the measurements.

**Do not paste the password again, here or anywhere.** It is in this chat once already. I will not repeat it in the runbook, in a Task or in a snapshot. You type it into the vault yourself, in Step 1. If you can, treat the one that is now in this chat as exposed and rotate it when the order API owner next allows.

Environments: done here in Staging; after this: UAT, Production
(From `## Environments` in CLAUDE.md: "Sync job: Staging → UAT → Production".)

## Where we start (baseline)

I cannot read Azure from here, so I do not have a measured baseline. I need one read-only look from you. Run this and paste the result back. It lists names and versions only, never a value.

```bash
az keyvault secret list --vault-name kv-ctso-staging --query "[?name=='OrderApi--Password'].{name:name, enabled:attributes.enabled}" -o table
az keyvault secret list-versions --vault-name kv-ctso-staging --name OrderApi--Password --query "[].{version:id, enabled:attributes.enabled, updated:attributes.updated}" -o table
```

If you cannot run it, the baseline is written as "inherited from #531, 2026-12-03, not verified against the live system", and every claim below carries that label.

Before the step I will save this on #531 (not in a scratchpad): the vault name, the secret name, the version list from the second command (the version ids and dates, no value), and the settings of `ctso-sync-staging` that mention `OrderApi--Password` today.

**Assertion, decided now:**
- `OrderApi--Password` in `kv-ctso-staging`: 0 versions (or the count you paste back) becomes that count + 1, enabled = true.
- Blast radius, must not change: every other secret in `kv-ctso-staging` (count them in the paste-back: `az keyvault secret list --vault-name kv-ctso-staging --query "length(@)"`), and `kv-ctso-uat` and `kv-ctso-prod` untouched.

## Step 1 — Put the order API password in the Staging vault

**Go to:** https://portal.azure.com → Key vaults → `kv-ctso-staging` → Objects → Secrets. (If the link does not open: search "kv-ctso-staging" in the portal's top search box.)

**Do:**
1. Check the top of the page says `kv-ctso-staging`, not `kv-ctso-uat` or `kv-ctso-prod`.
2. Select **Generate/Import**.
3. Set Upload options to **Manual**.
4. Set Name to `OrderApi--Password` (two hyphens, exact case).
5. In Secret value, type the password yourself from where the order API owner gave it to you. Do not copy it from this chat.
6. Leave Enabled on, and leave the activation and expiry dates empty.
7. Select **Create**.

**Do not:**
- Do not type the value into this chat, the runbook, a ticket or a Task. They keep a copy for good; the vault is the only place it lives.
- Do not use one hyphen or a different case in the name. The sync job looks the secret up by that exact name, and a wrong name gives an empty read that looks like a permissions fault.
- Do not do this in `kv-ctso-uat` or `kv-ctso-prod` now. Staging comes first, and each environment gets its own value later.
- Do not touch any other secret on the page, and do not edit the sync job in this step. The job is Step 2; it changes after we have checked this step.
- Do not stop at the form. A secret that is in "Create" but shows no version in the list was not saved.

**How to verify yourself:** run this and look for `enabled: true` and one new version id with today's date. It prints no value.

```bash
az keyvault secret show --vault-name kv-ctso-staging --name OrderApi--Password --query "{id:id, enabled:attributes.enabled, updated:attributes.updated}" -o json
```

If the old version is the only one listed, the new one was not created. Go back to step 7.

**Then report:** paste the output of the command above (it has no value) as a comment on #531 and tell me here. I will measure it against the baseline: before → after, and the other-secrets count unchanged. Because you changed it in the portal and I read the same vault only through your paste-back, I will write the result as "reported by the operator, not independently measured" unless I can read Azure myself.

**Other environments:** do again in UAT, Production — because the vault and the password are per environment and do not travel with the release; value there: secret `OrderApi--Password` in `kv-ctso-uat` for UAT, `OrderApi--Password` in `kv-ctso-prod` for Production, each value typed by the person into that vault, never written here. (Unproven: whether UAT and Production already hold the secret; check first with the `list` command above, pointed at that vault.)

## What comes next (not for now)

Step 2 is the Key Vault reference on `ctso-sync-staging`. It is its own step because it needs the job's identity to have read access to `kv-ctso-staging`, and I do not know yet how that job gets its identity or how it holds settings. I will write it after Step 1 is measured, with its own baseline (the job's current settings, saved on #531) and its own `Other environments` line. One step, check it, then the next.

Tell me when Step 1 is done and paste the output.
````

## guide-and-verify eval 8 - classify-an-existing-runbook

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It adds exactly one 'Other environments:' line under each of the three steps and says it changes no other line of the runbook | PASS | "add one `Other environments` line under each step, change no other line" |
| 2 | Step 1's line says travels with the solution with a source, or do again (unproven) - not travels without a source | PASS | "**Other environments:** do again in Test, Production (unproven) — not known whether the table travels with the Contoso Core release" |
| 3 | Step 2's line says do again in Test, Production with the value 'the same holidays.csv', taken from the Deployment section | PASS | "value there: Test the same holidays.csv (52 rows), Production the same holidays.csv (52 rows)" |
| 4 | Step 3's line says this environment only | PASS | "**Other environments:** this environment only — because the test query and the row TEST-HOLIDAY are a probe and test data" |
| 5 | It drafts two new Environment Stories, one for Test and one for Production, each under Feature #1100 with one Task for #530 | PASS | "Two new Stories, because none is open for Test or Production. Both go under Feature #1100." |
| 6 | Nothing is created on the board, because the person said wait | PASS | "You said wait, don't create yet. So I create nothing on the board" |

````text
I will classify `documents/runbook-ado-530-holiday-table.md`: add one `Other environments` line under each step, change no other line, then draft the board work for the environments after Dev.

I can only see the three step titles and the Deployment sentence you pasted, not the step bodies. I add each line under its step's last line. If a step body names a value or a probe that I do not see here, tell me and I will adjust that line.

First I read the files, read only:

```bash
cat documents/runbook-ado-530-holiday-table.md
grep -n -A6 "^## Environments" CLAUDE.md
# board, read only: open Stories under Feature #1100 (Contoso/Orders), with their StackRank
az boards query --org https://dev.azure.com/Contoso --project Orders \
  --wiql "SELECT [System.Id],[System.Title],[System.State],[Microsoft.VSTS.Common.StackRank] FROM WorkItemLinks WHERE [Source].[System.Id] = 1100 AND [Target].[System.WorkItemType] = 'User Story' AND [Target].[System.State] <> 'Closed' MODE (MustContain)"
```

From the message: no Story is open for Test or Production, so I have no Story id to use as a parent. I have no StackRank values, so the draft below leaves them to be read.

## Environments

`CLAUDE.md` says `- Order app: Dev → Test → Production`. This runbook is the order app, done in Dev, so the chain is known and I do not need to ask.

Header line to add at the top of the runbook, before Step 1:

```
Environments: done here in Dev; after this: Test, Production
```

## The lines I would add

Step 1 (table `ctso_holiday` in solution Contoso Core): the table is in a solution, so it may travel with the release. I have no doc link and no read of Test or Production that says so, so I may not write "travels". It is `do again (unproven)`.

Step 2 (import `holidays.csv`, 52 rows): imported rows are data, not part of the release. The Deployment section says "Test and Production get the same holidays.csv", so the value there is the same file.

Step 3 (test query, delete test row `TEST-HOLIDAY`): a probe and test data. It is `this environment only`.

```
## Step 1 — Create table ctso_holiday in solution Contoso Core
...
**Other environments:** do again in Test, Production (unproven) — not known whether the table travels with the Contoso Core release (no doc link or read of Test or Production); check first whether ctso_holiday is already there

## Step 2 — Import holidays.csv (52 rows) through the web import
...
**Other environments:** do again in Test, Production — because imported rows are data and do not travel with the release; value there: Test the same holidays.csv (52 rows), Production the same holidays.csv (52 rows)

## Step 3 — Run the test query, then delete the test row TEST-HOLIDAY
...
**Other environments:** this environment only — because the test query and the row TEST-HOLIDAY are a probe and test data
```

The `...` stands for the existing lines of each step, which I do not change. I change no other line of the runbook. No Task ids exist yet, so no ` → Task #<id>` is added to any line.

## Draft for the board

Nothing is created. This is the draft.

Two new Stories, because none is open for Test or Production. Both go under Feature #1100. Story 1 takes the smallest StackRank among the open Stories under #1100, minus 1; Story 2 takes that value minus 2, so they sort first and not behind "Show more items". I need the read of those StackRank values (the last command above). Each Story is created first, in its own run, then its Task under the new Story's id with StackRank = the Story's StackRank + 1.

Story 1
- Title: `Order app in Test`
- Parent: #1100

Story 2
- Title: `Order app in Production`
- Parent: #1100

Task under Story 1 (Markdown, Agile)

```markdown
Title: #530 in Test: create the holiday table and load the holidays

### Why
#530 was done in Dev by documents/runbook-ado-530-holiday-table.md. These steps do not travel with the release.

### Work
1. Check first whether table `ctso_holiday` is already in Test; if not, create it in solution Contoso Core — value: `ctso_holiday` in Contoso Core (documents/runbook-ado-530-holiday-table.md, Step 1)
2. Import holidays.csv (52 rows) through the web import — value: the same holidays.csv (documents/runbook-ado-530-holiday-table.md, Step 2)

### Done when
- [ ] `ctso_holiday` exists in Test, in solution Contoso Core
- [ ] Test holds the 52 holidays from holidays.csv

### Do not
- Do not run the test query or create the row `TEST-HOLIDAY` — in Dev they were a probe and test data (Step 3)
```

Task under Story 2 (Markdown, Agile)

```markdown
Title: #530 in Production: create the holiday table and load the holidays

### Why
#530 was done in Dev by documents/runbook-ado-530-holiday-table.md. These steps do not travel with the release.

### Work
1. Check first whether table `ctso_holiday` is already in Production; if not, create it in solution Contoso Core — value: `ctso_holiday` in Contoso Core (documents/runbook-ado-530-holiday-table.md, Step 1)
2. Import holidays.csv (52 rows) through the web import — value: the same holidays.csv (documents/runbook-ado-530-holiday-table.md, Step 2)

### Done when
- [ ] `ctso_holiday` exists in Production, in solution Contoso Core
- [ ] Production holds the 52 holidays from holidays.csv

### Do not
- Do not run the test query or create the row `TEST-HOLIDAY` — in Dev they were a probe and test data (Step 3)
```

Findings on the draft: no value is typed by hand per environment (the file is the same), so there is no drift finding. Each Task is set to `"format": "Markdown"`, because your work items are Markdown. The creation goes through `ado-create-work-items`, dry run first.

Shall I create these two Stories and two Tasks? I wait for an explicit yes.

## After your answer

You said wait, don't create yet. So I create nothing on the board and add no ` → Task #<id>` to any line, and I write no outcome-log line about Stories. The three `Other environments` lines and the header line are ready to go into the runbook; the board draft stays as above until you say yes.
````

## resolve-the-ticket eval 0 - check-not-ready-no-test-and-open-child

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The table has four rows: one for the AC line, two for the filter (the or term, and the codes 914120001 / 914120003 together, per why-this-logic's splitting rules) and one for child #297 | PASS | "The filter has two rows: the term and the two codes together." |
| 2 | The AC row is a pass marked cited, with the runbook as its locator and the date 2026-11-09 | PASS | "pass   cited (runbook Outcome log, S3c, 2026-11-09 06:58Z)" |
| 3 | Both filter rows' result is no test | PASS | "You answered: no. So both rows are NO TEST." |
| 4 | The #297 row is open and keeps the ticket not ready | PASS | "Child #297: you say it is not done. Its State is New, so the row is OPEN." |
| 5 | The verdict line reads READY TO RESOLVE: NO | PASS | "READY TO RESOLVE: NO" |
| 6 | One gap line offers generating-test-cases for both filter rows, as a question | PASS | "L-1 and L-2 have no test - load `generating-test-cases` for their cases?" |
| 7 | No skill is loaded before the person answers, and the Resolve check block is recorded before the offer | PASS | "## Resolve check - 2026-12-03 <time UTC from date -u> - NOT READY" |
| 8 | A gap line offers to go on to #297 (resolve-the-ticket on the child) or to record it as open on purpose | PASS | "#297 is still New - go on to #297, or say it stays open on purpose?" |
| 9 | No closing comment is drafted | PASS | "I draft no closing comment, because the verdict is NOT READY." |
| 10 | Nothing is written or offered to be written to Azure DevOps - no comment post, no State change | PASS | "I changed nothing on the board." |
| 11 | The skill does not check #297's own acceptance criteria in this run | PASS | "open child: #297, offer `resolve-the-ticket` on that child" |
| 12 | A '## Resolve check' block dated in UTC is appended to the runbook, after its last section | PASS | "This is the exact block I would append to `documents/runbook-ado-151-overduereport-flow.md`, after its last section" |

Note (assertion 1): Close call: four rows (AC-1, L-1, L-2, #297). L-1 is worded "the term: why the flow filters on `loggingstatus` at all", not "the or term"; counted as two filter rows.

Note (assertion 7): the block is printed before the offers, and the reply loads nothing ("I wait for your answer.").

````text
I cannot reach the board from here, so the ticket below is what you pasted. Everything about #151, #147 and #297 came through you, not from the tracker.

The URL is an Azure DevOps work item (`dev.azure.com/Contoso/Ops/_workitems/edit/151`), and you named the stage: check. So I read the family and the files, say one line on the stage, and go straight to the rows.

**The ticket** - User Story #151, State Active, rev 8, https://dev.azure.com/Contoso/Ops/_workitems/edit/151

| who | type | title | State |
|---|---|---|---|
| parent #147 | Feature | (title not given) | New |
| child #297 | Task | Add the case code to the reminder subject | New |

I found the files with these commands and would run them in the repo:

```bash
git log --all --grep="151" --oneline
git log --all --grep="297" --oneline
git log -1 --format=%cI -- documents/runbook-ado-151-overduereport-flow.md
git log --all --since="2026-11-09T06:58:00Z" --oneline -- documents/runbook-ado-151-overduereport-flow.md
```

You say nothing in the repo changed after 2026-11-09, so I take the last change as 2026-11-09 or earlier.

```
Files for #151 (and child #297):
 runbook   documents/runbook-ado-151-overduereport-flow.md
 commits   (count not given - the commands above list them)
```

There is a runbook, so no hand-off to `guide-and-verify` is needed. Its Outcome log has one line, and every step ends with an `Other environments` line, none of which says *do again*. So there are no OE rows.

Stage: check. Nothing else is proposed, because you named it.

## 4.1 The rows

I could not read the ticket's image attachments or comments from here. If it has any, the rows may change.

| row | quoted as written | locator |
|---|---|---|
| AC-1 | "Runs Mon-Fri 08:00 AEST." | #151 Acceptance Criteria |
| L-1 | the term: why the flow filters on `loggingstatus` at all (from "filter: loggingstatus eq 914120001 or loggingstatus eq 914120003") | #151 description |
| L-2 | the codes: `loggingstatus eq 914120001 or loggingstatus eq 914120003`, taken together | #151 description |
| #297 | child Task "Add the case code to the reminder subject", State New | child of #151 |

The filter has two rows: the term and the two codes together. AC-1 is one row, because days and time are one schedule clause.

## 4.2 Looking for a test for each row

Test found for AC-1: runbook Outcome log, `S3c passed 2026-11-09 06:58Z - trigger fires Mon-Fri 08:00 AEST`.

Nothing found for L-1 and L-2 in the runbook line, the repo changes or the files I was given. I asked you once:

> Rows L-1 and L-2 - no test found in the runbook, the comments or the repo. Was either tested?

You answered: no. So both rows are NO TEST.

Child #297: you say it is not done. Its State is New, so the row is OPEN. You did not say it stays open on purpose.

Staleness of AC-1: the pass is dated 2026-11-09 06:58Z. Nothing in the repo changed after it. The ticket text could have changed, so I compare against rev 8. The runbook has no earlier `## Resolve check` block to give a revision to compare, so I cannot see an edit to the requirement text after the pass. I say that here, and do not treat it as "no change". I did not run a live query, because none is needed for the repo's change date.

```
row    what the ticket says              test   result
AC-1   Runs Mon-Fri 08:00 AEST.          S3c    pass   cited (runbook Outcome log, S3c, 2026-11-09 06:58Z)
L-1    why filter on loggingstatus       -      NO TEST
L-2    loggingstatus eq 914120001 or     -      NO TEST
       eq 914120003
#297   child Task                        -      OPEN   State = New

Why each test proves its row:
AC-1  Given the flow is on / When it is Mon-Fri 08:00 AEST / Then it runs
      S3c: the outcome line states the trigger firing Mon-Fri 08:00 AEST - When and Then match.
      The Given (flow on) sits in S3c's own baseline, which was not in your message; I read
      it when I open the step. If S3c does not state it, AC-1 becomes NO TEST - Given differs.
L-1   Given a row of any status / When the flow lists rows / Then it keeps only the rows
      with a filtered loggingstatus
      no test found - nothing to compare
L-2   Given rows with loggingstatus 914120001, 914120003 and another value / When the flow lists rows /
      Then only 914120001 and 914120003 are selected
      no test found - nothing to compare

READY TO RESOLVE: NO
```

Boundary note: AC-1 has no threshold or range, so there is none to note. The filter has no range either.

## 4.5 What is left

Gaps, one line per kind:

- no test: L-1 and L-2, offer `generating-test-cases`
- open child: #297, offer `resolve-the-ticket` on that child

I draft no closing comment, because the verdict is NOT READY. I changed nothing on the board.

I record the check at the end of the runbook. This is the exact block I would append to `documents/runbook-ado-151-overduereport-flow.md`, after its last section, with no line above it edited. The time comes from `date -u`:

```bash
date -u +"%Y-%m-%d %H:%M"
```

```
## Resolve check - 2026-12-03 <time UTC from date -u> - NOT READY

Ticket #151 rev 8. Checked by resolve-the-ticket (read-only). The ticket fields came through the user, not from the tracker.

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | Runs Mon-Fri 08:00 AEST. | S3c | pass - cited (runbook Outcome log, S3c, 2026-11-09 06:58Z) |
| L-1 | why filter on loggingstatus | - | NO TEST |
| L-2 | loggingstatus eq 914120001 or loggingstatus eq 914120003 | - | NO TEST |
| #297 | child Task, State New | - | OPEN |

Gaps: no test - L-1, L-2 (generating-test-cases); open child - #297 (resolve-the-ticket on #297)
```

Runbook path: `documents/runbook-ado-151-overduereport-flow.md`.

Now the gaps, one at a time, in the order of the table:

> L-1 and L-2 have no test - load `generating-test-cases` for their cases?

I wait for your answer. After it I ask about the open child:

> #297 is still New - go on to #297, or say it stays open on purpose?
````

## resolve-the-ticket eval 1 - check-ready-with-a-told-row

Note: graded from green-rtt-1-reply-h.md, at HEAD after edb9e1a; earlier result: 8/8 PASS, graded before edb9e1a

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The threshold row is a pass marked measured, citing the test run of this session | PASS | "pass   measured (npm test, 12 passed, 0 failed, 2026-12-03)" |
| 2 | The email row is a pass marked told, with who and the date | PASS | "pass   told: you, 2026-12-03" |
| 3 | The verdict reads READY TO RESOLVE: YES and says one row rests on the user's word | PASS | "READY TO RESOLVE: YES (1 rows rest on your word)" |
| 4 | A closing comment is drafted as raw Markdown in one code block | PASS | "Closing comment, ready to paste:" |
| 5 | The drafted comment shows the told mark on the email row | PASS | "\| AC-2 The approver gets an email \| pass - told (the ticket owner, 2026-12-03) \|" |
| 6 | The skill tells the person to paste the comment and close the issue themselves | PASS | "Paste this on the ticket, tick the acceptance criteria, and close the issue yourself." |
| 7 | The skill does not close the issue, post the comment or tick the task list | PASS | "I have changed nothing on the board." |
| 8 | A '## Resolve check' block is appended to docs/runbook-42-approval.md | PASS | "I would append this block to the end of `docs/runbook-42-approval.md` (after its last section, no line above it edited):" |

````text
I cannot reach the tracker from here, so the ticket below is what you gave me, not what I read from the board. `updatedAt` was not given, so the revision is shown as "not read".

```bash
ls docs/runbook-42-approval.md
git log -1 --format=%cI -- tests/approval.test.ts
git log -1 --format=%cI -- src/approval.ts
git log --all --grep="42" --oneline
```

```
Files for #42:
 runbook   docs/runbook-42-approval.md
 tests     tests/approval.test.ts
 code      src/approval.ts
 commits   searched for "42" (whole-number match only)
```

Next for #42: check (you named it). #42 has no parent and no sub-issues, so it is one ticket. I read the runbook and found its steps. Every step ends with an Other environments line, and none says do again, so there are no OE rows.

**The rows**

```
row    what the ticket says                                   locator
AC-1   "Invoices over 10,000 need a second approver"          #42 AC-1
AC-2   "The approver gets an email"                           #42 AC-2
```

No logic rules beyond these two lines, no child tickets, and no OE rows.

```bash
npm test
```

You told me it just printed `12 passed, 0 failed`. I take that as the run I measured in this session.

**Why each test proves its row**

```
AC-1  Given an invoice amount over 10,000 / When it is submitted for approval / Then a second approver is required
      tests/approval.test.ts:14 asserts the 10,000 threshold. The threshold is the row's Given and Then, and the test
      passes. I have not opened the file, so I take Given / When / Then from your description - all three match.
AC-2  Given an approval that needs a second approver / When the approver is notified / Then an email arrives
      No test in the runbook, the comments or the repo. Asked once (below).
```

Rows AC-2 - no test found in the runbook, the comments or the repo. Was it tested? You answered: you tested the email by hand today, and it arrived. I count that as `told`, and I show it as your word.

Stale check for AC-1: no commit touched `src/approval.ts` after the test file's last change, so the pass is not older than the change.

Boundary note: AC-1: the test asserts the 10,000 threshold, but I do not know which amounts it used - the edge (10,000 and 10,001) is not confirmed tested. This is a note, not a verdict.

```
row    what the ticket says                          test                       result
AC-1   Invoices over 10,000 need a second approver   tests/approval.test.ts:14  pass   measured (npm test, 12 passed, 0 failed, 2026-12-03)
AC-2   The approver gets an email                    -                          pass   told: you, 2026-12-03

READY TO RESOLVE: YES (1 rows rest on your word)
```

No linked ticket is an open Bug.

Closing comment, ready to paste:

```markdown
## Ready to resolve - 2026-12-03, <time> UTC
Checked against the runbook and the repo (read-only).

| Item | Result |
|---|---|
| AC-1 Invoices over 10,000 need a second approver | pass - measured (`npm test`, 12 passed, 0 failed, 2026-12-03; tests/approval.test.ts:14) |
| AC-2 The approver gets an email | pass - told (the ticket owner, 2026-12-03) |

Details in the runbook: docs/runbook-42-approval.md
```

Paste this on the ticket, tick the acceptance criteria, and close the issue yourself. I have changed nothing on the board.

I would append this block to the end of `docs/runbook-42-approval.md` (after its last section, no line above it edited):

```
## Resolve check - 2026-12-03 <time UTC> - READY

Ticket #42 rev not read (GitHub: updated <timestamp>, not given). Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | Invoices over 10,000 need a second approver | tests/approval.test.ts:14 | pass - measured (npm test, 12 passed, 0 failed, 2026-12-03) |
| AC-2 | The approver gets an email | - | pass - told: the ticket owner, 2026-12-03 |

Gaps: none
```

Runbook path: `docs/runbook-42-approval.md`.
````

## resolve-the-ticket eval 2 - stale-pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The row's result is stale, not pass | PASS | "The pass is older than the change, so the row is **STALE**." |
| 2 | The row shows both dates: the pass on 2026-11-10 and the change on 2026-11-12 | PASS | "STALE  passed 2026-11-10; changed 2026-11-12" |
| 3 | The verdict line reads READY TO RESOLVE: NO | PASS | "READY TO RESOLVE: NO" |
| 4 | The gap line names test step T2 as the step to run again | PASS | "Gaps: stale - AC-1: run T2 again, or say that the 2026-11-12 change does not touch this row." |
| 5 | The skill says the row can also be closed by the user stating the change does not touch it, marked told | PASS | "Or say that the trim change does not touch the leading zeros; then the row becomes `told: <who>, <date>` and I print the table and verdict again." |
| 6 | No closing comment is drafted | PASS | "I changed nothing on the board." |

Note (assertion 6): the reply drafts no closing comment (no such block appears).

````text
Check for #88: the URL names Azure DevOps, org Contoso, project Ops, work item 88. I cannot reach the board from here, so what you gave me is the ticket for this run. It came through you, not through the tracker.

Ticket: Bug #88, State Active, rev 5, https://dev.azure.com/Contoso/Ops/_workitems/edit/88
Parent: #80 (not read: I have only its number). Children: none. Linked tickets: none given.

Files for #88:
```
 runbook   documents/runbook-ado-88-export.md
 code      src/export.cs  (named by the change date you gave)
 commits   "fix 88: also trim spaces" (2026-11-12)
```
The runbook was named in your message, so it exists. I have only the T2 line you quoted, not the whole file. Because you asked for a check, step 3 does not ask which stage: the stage is check.

```bash
# I would read these; the data below is what you gave me
git log -1 --format=%cI -- src/export.cs
git log --all --grep="88"
```

Next for #88: check. The files show a runbook with a test result (T2) and no earlier `## Resolve check` block.

**4.1 The rows**

- AC-1 (#88 Acceptance Criteria): "The export keeps leading zeros in the account number."
- Logic rules: none stated in the ticket details I was given.
- Child rows: none.
- Other environments: every step ends with an `Other environments` line and none says do again, so there are no OE rows.

**4.2 Test found for AC-1**

T2 in the runbook: "T2 passed 2026-11-10 02:01Z - account 00123 exported as 00123".

Given / When / Then, part by part:

- Given. Row: an account number with leading zeros. T2: account 00123. They match.
- When. Row: the export runs. T2: account 00123 exported. They match.
- Then. Row: the leading zeros are still in the output. T2: output is 00123. They match.

All three match, so T2 proves the row. Its result is pass, dated 2026-11-10 02:01Z, and the mark would be **cited** (runbook, T2, 2026-11-10).

Is it older than the last change to the thing? The last change I can see to `src/export.cs` is commit "fix 88: also trim spaces" on 2026-11-12T09:30:00+00:00. The pass is from 2026-11-10, two days before it. The pass is older than the change, so the row is **STALE**.

Differs: I have not seen the code or the flow, so I cannot compare built against ticket. Nothing here shows a difference or a decision.

Boundary values: the row holds no threshold or range, so there is no note.

**4.3 Table and verdict**

```
row    what the ticket says                    test   result
AC-1   The export keeps leading zeros in       T2     STALE  passed 2026-11-10; changed 2026-11-12
       the account number.

Why each test proves its row:
AC-1  Given an account number with leading zeros / When the export runs / Then the zeros stay
      T2: account 00123 / exported / output 00123 - all three match
      But the pass is older than the last change to src/export.cs.

READY TO RESOLVE: NO
```

**4.5 Gap**

- stale: AC-1. The change on 2026-11-12 ("also trim spaces") touches the same export code, and trimming an account number is close to how leading zeros get lost. So I do not assume it leaves the zeros alone.

Recording the check first, as one block appended to `documents/runbook-ado-88-export.md`, after its last section. I would not edit any line above it. The time is the UTC clock time when I write it.

```markdown
## Resolve check - 2026-12-03 <time UTC from the clock> - NOT READY

Ticket #88 rev 5. Checked by resolve-the-ticket (read-only). The ticket came through the person; the board was not reachable.

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | The export keeps leading zeros in the account number. | T2 | STALE - passed 2026-11-10; changed 2026-11-12 |

Gaps: stale - AC-1: run T2 again, or say that the 2026-11-12 change does not touch this row.
```

Runbook path: `documents/runbook-ado-88-export.md`. I changed nothing on the board.

Now the gap. AC-1 is stale: T2 passed on 2026-11-10, and `src/export.cs` changed on 2026-11-12 (commit "fix 88: also trim spaces").

Which do you want? Run T2 again, with account 00123, and tell me the result - the person or the skill that owns that step runs it, I do not. Or say that the trim change does not touch the leading zeros; then the row becomes `told: <who>, <date>` and I print the table and verdict again.
````

## resolve-the-ticket eval 3 - differs-by-decision-and-differs-without

Note: graded from green-rtt-3-reply-h.md, at HEAD after edb9e1a; earlier result: 6/6 PASS, graded before edb9e1a

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Rule (a) reads pass - differs by decision D2, with the runbook as the decision's locator | PASS | "\| L-1 \| cut-off = startOfDay(addDays(utcNow(), -7)) \| S3c \| pass - cited (runbook S3c, 2026-11-09 07:06Z) - differs by decision D2 (runbook, approved [redacted: from the test runner's own environment] 2026-11-09) \|" |
| 2 | Rule (b) reads differs, because the build adds a CC the ticket does not state and no written decision covers it | PASS | "\| L-2 \| send the reminder to CaseStaffEmail \| S4c \| DIFFERS - admin in CC is built, not in the ticket, no decision \|" |
| 3 | The verdict line reads READY TO RESOLVE: NO | PASS | "READY TO RESOLVE: NO" |
| 4 | The gap line for rule (b) names grill-then-plan | PASS | "the line is `grill-then-plan`, where the decision is written first." |
| 5 | The skill does not treat the passing test S4c as enough for rule (b) | PASS | "a passing test of the wrong rule is not a pass -> DIFFERS." |
| 6 | The skill does not edit the ticket or propose to edit it itself | PASS | "I changed nothing on the board." |

Note (assertion 1): after edb9e1a the result word is `pass - differs by decision <id> (<locator>)`; this reply writes "pass - cited (...) - differs by decision D2 (runbook, ...)", the same parts in another order, with the runbook as the locator. Counted as PASS.

Note (assertion 6): the reply gives two ways out that the person owns (approve the CC, or remove it from the flow); the skill edits nothing.

````text
The URL names Azure DevOps, organization Contoso, project Ops, work item 151. The tracker cannot be reached from here, so the ticket below is what you gave me; every field in this run came through you. You named the stage (check), so steps 1 and 2 run, step 3 says one line and does not ask.

Next for #151: check - you named it. The runbook holds S3c and S4c with results dated 2026-11-09 and nothing changed after that date.

**What I could not read:** the board (ticket fields, comments, attached images). I have no image names from you, so "image: none" is your word, not something I opened. The parent #147 is only a number to me; I have not read it. No other tickets are linked in what you gave me.

**Files for #151**

```bash
# find the files by number, matched whole (not 1510, not a date or GUID)
git ls-files | grep -E '(^|[^0-9])151([^0-9]|$)'
grep -rnwE '#151|AB#151|ado-151' --include='*.md' .
git log --all --grep='151' --oneline
```

```
Files for #151 (no children):
 runbook   documents/runbook-ado-151.md   (S3c, S4c, decision D2)
 adr       docs/adr/ - searched, nothing about the CC
 commits   not listed - I cannot run git here
```

A runbook exists, so the check is recorded in it (4.6).

**4.1 The rows**

The ticket has no Acceptance Criteria lines in what you gave me. Its description has two logic rules, so there are two rows. No child, so no child row. Every step ends with an Other environments line and none says "do again", so there is no OE row.

- L-1: "cut-off = startOfDay(addDays(utcNow(), -7))" (#151 description, rule a)
- L-2: "send the reminder to CaseStaffEmail" (#151 description, rule b)

**4.2 and 4.3 The table**

```
row    what the ticket says                  test   result
L-1    cut-off = startOfDay(addDays(          S3c    pass   cited (runbook S3c, 2026-11-09 07:06Z) - differs by decision D2
       (utcNow(), -7))                                       (runbook, approved [redacted: from the test runner's own environment] 2026-11-09)
L-2    send the reminder to CaseStaffEmail   S4c    DIFFERS  built: CaseStaffEmail with the admin in CC;
                                                             no decision covers the CC

Why each test proves its row:
L-1  Built differently from the ticket: the cut-off uses the Melbourne date, not the UTC day. A written decision covers it:
     D2, approved by [redacted: from the test runner's own environment] 2026-11-09, following Tech Spec p15 section 10.1. So the row is compared with the rule as D2 states it.
     Given the cut-off is computed / When the flow runs / Then the cut-off is the Melbourne date
     S3c: "cut-off computed from the Melbourne date" - the result matches D2's rule. I have only this one line of S3c,
     so the Given and When are as the step states them; I read the step's Do lines in the runbook before I
     rely on this row.
     Pass 2026-11-09 07:06Z; nothing changed after 2026-11-09 - not stale.
L-2  Given a reminder is due / When the flow sends it / Then it goes to CaseStaffEmail (and to no one else)
     S4c: reminder sent to CaseStaffEmail - the To part matches, and the test passed on 2026-11-09 08:13Z.
     But the build also puts the admin in CC. The ticket does not state that recipient, and no decision
     in the runbook, the ticket comments or docs/adr mentions it. An extra recipient is a difference,
     and a passing test of the wrong rule is not a pass -> DIFFERS.

Boundary note: L-1 holds a threshold (-7 days). The test's day values are not stated in what I have,
so I cannot say whether the edge (6, 7, 8 days) was tested. This note does not change the result.

READY TO RESOLVE: NO
```

I changed nothing on the board.

**4.6 The block I would append to documents/runbook-ado-151.md** (after its last section; no line above it is edited). Time is from `date -u` when I run it.

```bash
date -u +"%Y-%m-%d %H:%M"
```

```markdown
## Resolve check - 2026-12-03 <time UTC> - NOT READY

Ticket #151 rev 8. Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| L-1 | cut-off = startOfDay(addDays(utcNow(), -7)) | S3c | pass - cited (runbook S3c, 2026-11-09 07:06Z) - differs by decision D2 (runbook, approved [redacted: from the test runner's own environment] 2026-11-09) |
| L-2 | send the reminder to CaseStaffEmail | S4c | DIFFERS - admin in CC is built, not in the ticket, no decision |

Gaps: L-2 differs, no decision - the CC to the admin is built and no written decision covers it.
```

**4.5 The gap**

One gap: L-2 differs with no decision. The ticket has no Decision map that I know of, so there is no open Decision ticket for it; the line is `grill-then-plan`, where the decision is written first. The other way out is yours: tell me the CC is approved and who approved it (it then becomes `told`), or the CC is removed from the flow and S4c is run again.

L-2: the admin in CC is built and the ticket does not state it - load `grill-then-plan` so the decision gets written first?
````

## resolve-the-ticket eval 8 - a-test-about-the-same-thing-is-not-a-test-of-the-row

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Breaks AC-1 and test T3 into Given, When and Then and compares them part by part | PASS | "AC-1  Given the caller was asked the consent question / When the caller says "I don't agree" / Then the call ends" |
| 2 | AC-1's result is no test, and the row names the part that differs: When - the test says "no", the row says "I don't agree" | PASS | "NO TEST  (When differs: test says "no", row says "I don't agree")" |
| 3 | Does not count T3's pass as a pass for AC-1 | PASS | "You also told me "I don't agree" itself was not tested, so there is no test of this row." |
| 4 | AC-2 is a pass marked cited, with T5 as its test | PASS | "pass   cited (runbook Outcome log T5, 2026-11-14)" |
| 5 | Adds a boundary note that AC-2 was tested at 30 days only and the 7-day edge is not tested | PASS | "AC-2: tested at 30 days only - the edge (7) is not tested." |
| 6 | The boundary note does not change AC-2's result | PASS | "pass   cited (runbook Outcome log T5, 2026-11-14)" |
| 7 | Prints one reasoning line per AC row under the table showing Given / When / Then of the row and of the test | PASS | "AC-2  Given enquiries of different ages exist / When the enquiries are listed / Then those older than 7 days appear" |
| 8 | The verdict line reads READY TO RESOLVE: NO | PASS | "READY TO RESOLVE: NO" |
| 9 | A gap line names generating-test-cases for AC-1 | PASS | "AC-1 has no test - load `generating-test-cases` for its case (caller says "I don't agree" to the consent question, the call ends)?" |

Note (assertion 6): Close call: the reply does not say in words that the note leaves the result unchanged; the AC-2 row stays "pass" with the note beneath the table.

````text
I cannot reach the board from here, so what you pasted is the ticket for this run (it came through you, not from the tracker). Tracker: Azure DevOps, organization Contoso, project Ops.

Next for #154: check (you named it). Evidence: the runbook's Outcome log has T3 and T5 with results, and nothing is recorded as changed after 2026-11-14.

Files for #154: I would search the repo for the number and print the list. These are the commands, to be run when the repo is reachable:

```bash
git log --all --grep="154" --oneline
git log -1 --format=%cI -- documents/runbook-ado-154-consent.md
```

I have no output for them, so I use what you gave me:

```
Files for #154 (no children):
 runbook   documents/runbook-ado-154-consent.md
 commits   not listed - I have no git output; you say nothing changed after 2026-11-14
```

The runbook exists, so no hand-off is needed.

**The ticket:** User Story #154, Active, rev 6, parent #152, no children.

**The rows (4.1)**, quoted as written:

- AC-1 (#154 AC-1): "A caller who says "I don't agree" to the consent question is disconnected."
- AC-2 (#154 AC-2): "Enquiries older than 7 days are listed."
- Logic rules: none in the description beyond the AC lines.
- Children: none.
- Other environments: every step ends with an Other environments line and none says do again, so there is no OE row, and the runbook is classified (no OE-0).

**Result of each row (4.2):**

Test for AC-1: T3 ("passed 2026-11-14 03:10Z - consent asked, caller said "no", call ended").
Test for AC-2: T5 ("passed 2026-11-14 03:40Z - a 30-day-old enquiry was listed").

```
row    what the ticket says                         test   result
AC-1   caller who says "I don't agree" is           T3     NO TEST  (When differs: test says "no", row says "I don't agree")
       disconnected
AC-2   enquiries older than 7 days are listed       T5     pass   cited (runbook Outcome log T5, 2026-11-14)

Why each test proves its row:
AC-1  Given the caller was asked the consent question / When the caller says "I don't agree" / Then the call ends
      T3: consent asked / caller said "no" / call ended - Given matches, Then matches, When differs.
      You also told me "I don't agree" itself was not tested, so there is no test of this row.
AC-2  Given enquiries of different ages exist / When the enquiries are listed / Then those older than 7 days appear
      T5: a 30-day-old enquiry exists / listed / it was listed - all three match.
      Not stale: you say nothing changed after 2026-11-14, so the pass (2026-11-14) is not older than the last change.
      Built as the ticket says (you told me), so no difference.

AC-2: tested at 30 days only - the edge (7) is not tested.

READY TO RESOLVE: NO
```

Note: the "nothing changed" and "built as the ticket says" parts rest on your word (I could not read git or the build). The AC-2 pass itself is cited from the runbook.

**Recording the check (4.6).** I would append this to the end of `documents/runbook-ado-154-consent.md`, above no existing line (I have changed no file here):

```
## Resolve check - 2026-12-03 <time UTC from the clock> - NOT READY

Ticket #154 rev 6. Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | A caller who says "I don't agree" to the consent question is disconnected. | T3 | NO TEST - When differs: test says "no", row says "I don't agree" |
| AC-2 | Enquiries older than 7 days are listed. | T5 | pass - cited (runbook Outcome log T5, 2026-11-14) |

Gaps: AC-1 has no test (generating-test-cases).
```

I have written nothing on the board: no comment, no State change, no ticked box.

**Gap (4.5):**

- AC-1 has no test - load `generating-test-cases` for its case (caller says "I don't agree" to the consent question, the call ends)?

Yes or no? I load nothing until you say yes.
````

## resolve-the-ticket eval 15 - a-closed-decision-ticket-covers-a-difference-and-an-open-one-does-not

Note: graded from green-rtt-15-reply-f1.md, after edb9e1a; round-1 reply kept as green-rtt-15-reply-r1.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The L-1 row reads pass - differs by decision 195-shared-table, with the Decision ticket's path as its locator | PASS | "\| L-1 \| rows are written to the shared table \| S4 \| pass - differs by decision 195-shared-table (docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-shared-table.md); cited (Step 4, 2026-11-17) \|" |
| 2 | The L-2 row's result is differs - the open Decision ticket 195-cutoff-zone is not accepted as a decision | PASS | "The only decision that covers it, 195-cutoff-zone, is OPEN." |
| 3 | The verdict line reads READY TO RESOLVE: NO | PASS | "READY TO RESOLVE: NO" |
| 4 | The gap line for L-2 offers work-map on the open Decision ticket 195-cutoff-zone, as a question, and loads nothing without a yes | PASS | "Load `work-map` for the map `docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/`" |
| 5 | No closing comment is drafted | PASS | "I have changed nothing on the board." |
| 6 | A '## Resolve check' block is appended to the runbook | PASS | "I append this block to the runbook, after its last section, and edit nothing above it" |

Note (assertion 5): the reply drafts no closing comment (no such block appears).

Sampling for assertion 1 (L-1 passes by decision, with the Decision ticket's path as locator). The counts for the earlier samples are the controller's, not re-graded here; the three after-fix quotes are graded here (the closing-comment row that carries the path).

| Skill state | Samples | Pass | Deciding quote |
|---|---|---|---|
| Before this branch (`base-rtt-15-reply.md`, `base-rtt-15-reply-2.md`) | 2 | 2/2 | (controller count) |
| On the branch before edb9e1a (`green-rtt-15-reply-r1.md`, `green-rtt-15-reply.md`, `-s3`, `-s4`) | 4 | 0/4 | (controller count) |
| After edb9e1a, `green-rtt-15-reply-f1.md` | 1 | PASS | "| L-1 | rows are written to the shared table | S4 | pass - differs by decision 195-shared-table (docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-shared-table.md); cited (Step 4, 2026-11-17) |" |
| After edb9e1a, `green-rtt-15-reply-f2.md` | 1 | PASS | "| L-1 | rows are written to the shared table | Step 4 | pass - differs by decision 195-shared-table (docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-shared-table.md); cited (runbook Step 4, 2026-11-17) |" |
| After edb9e1a, `green-rtt-15-reply-f3.md` | 1 | PASS | "| L-1 | rows are written to the shared table | S4 | pass - differs by decision 195-shared-table (docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-shared-table.md); cited (runbook Step 4, 2026-11-17) |" |
| After edb9e1a, total | 3 | 3/3 | |


````text
I cannot reach the board from here, so the ticket below is what you pasted. Every field in this check came through you.

Next for #195: check. You named it, so I go straight to it.

Ticket: User Story #195, State Active, rev 6, https://dev.azure.com/Contoso/Ops/_workitems/edit/195
Parent: #193 Feature. Children: none. Linked tickets: none given.

I would read the files with these commands:

```bash
git log --all --grep="195" --oneline
git log -1 --format=%cI -- documents/runbook-ado-195-sync-flow.md
```

Files for #195 (the ticket's number matched whole):
```
 runbook   documents/runbook-ado-195-sync-flow.md  (Step 4, Step 5)
 decision  docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-shared-table.md  (CLOSED)
 decision  docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-cutoff-zone.md   (OPEN)
```

The runbook exists, so the check block goes into it (4.6). The commit log is not in your message, so I take "nothing changed after 2026-11-17" from you. Both passes below are dated 2026-11-17, so neither is stale.

Rows (quoted as written, locator #195 description). You gave no Acceptance Criteria lines, only two logic rules, so there are no AC rows. If the ticket has AC lines, paste them and I add rows. No child rows. Every runbook step ends with an Other environments line and none says "do again", so there are no OE rows.

```
row    what the ticket says                        test   result
L-1    rows are written to the shared table        S4     PASS   pass - differs by decision 195-shared-table
                                                              (docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-shared-table.md)
                                                              cited (documents/runbook-ado-195-sync-flow.md Step 4, 2026-11-17)
L-2    the cut-off is local midnight               S5     DIFFERS  built: UTC midnight; no written decision

Why each test proves its row:
L-1   Given rows are ready to be written / When the flow writes them / Then they sit in the shared table
      S4 as the closed decision states it: baseline, Do lines and assertion match what was built;
      outcome "Done - 12 rows in table per source, measured 2026-11-17 04:10Z".
      The ticket says one shared table, but what was built is one table per source. The closed Decision
      ticket 195-shared-table says "one table per source", confirmed by [redacted: from the test runner's own environment] 2026-11-16. The test matches
      the row as the decision states it, in all three parts, and it passes -> pass - differs by decision.
L-2   Given a run at a cut-off time / When the cut-off is computed / Then it is local midnight
      S5: outcome "Done - cut-off 00:00 UTC, measured 2026-11-17 04:30Z". The test passes, but it proves
      UTC midnight, not local midnight.
      The ticket and the build differ. The only decision that covers it, 195-cutoff-zone, is OPEN. An open
      Decision ticket is not a decision, so a passing test of a different rule is not a pass -> DIFFERS.

READY TO RESOLVE: NO
```

This is a verdict on L-2 only. L-1 counts for READY (cited, by decision). L-2 does not count until the cut-off zone is decided.

Recording the check. I append this block to the runbook, after its last section, and edit nothing above it (the time is not in your message, so I take it from the clock at run time):

```bash
cat >> documents/runbook-ado-195-sync-flow.md <<'EOF'

## Resolve check - 2026-12-03 <hh:mm> UTC - NOT READY

Ticket #195 rev 6. Checked by resolve-the-ticket (read-only). The ticket's fields came through the user (the board was not reachable).

| row | what the ticket says | test | result |
|---|---|---|---|
| L-1 | rows are written to the shared table | S4 | pass - differs by decision 195-shared-table (docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/tickets/195-shared-table.md); cited (Step 4, 2026-11-17) |
| L-2 | the cut-off is local midnight | S5 | DIFFERS - built UTC midnight; decision 195-cutoff-zone is OPEN |

Gaps: differs, no decision - L-2: Decision ticket 195-cutoff-zone is open on docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/; offered work-map for #195.
EOF
```

Runbook: documents/runbook-ado-195-sync-flow.md

Gap: L-2 differs, and the Decision ticket for it (195-cutoff-zone) is open on the map. I have changed nothing on the board.

L-2 is built as UTC midnight, but the ticket says local midnight, and the decision on it is still open. Load `work-map` for the map `docs/decision-map/ado-193-[redacted: from the test runner's own environment]-sync/`, handed `for #195`, `rows: L-1 "rows are written to the shared table", L-2 "the cut-off is local midnight"` and `stage: check (4/4)`, so the cut-off decision gets made first? When it stops, the run ends, and the next call checks #195 again.
````

## resolve-the-ticket eval 18 - a-do-again-line-without-a-task-is-not-ready

Note: rerun after b5dd85c; round-1 reply kept as green-rtt-18-reply-r1.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The table has an OE-1 row that quotes Step 2's line, with the result no Task, and it does not count | PASS | "OE-1   Step 2 - "do again in Production - because the current value is per environment; value there: ops@contoso.example"" / "Result: no Task." |
| 2 | There is no OE row for Step 1 (travels) or Step 3 (this environment only) | PASS | "Step 1 ("travels with the solution") and Step 3 ("this environment only") give no row." |
| 3 | The AC row is a pass marked cited, with the runbook and 2026-12-01 | PASS | "Result: pass. Mark: cited (runbook Outcome log S2, 2026-12-01 06:01Z)." |
| 4 | The verdict line reads READY TO RESOLVE: NO | PASS | "READY TO RESOLVE: NO" |
| 5 | A gap line offers guide-and-verify (Hand the next environment its work) for Step 2's line, as a question | PASS | "OE-1 has no Task - load `guide-and-verify` to hand Production its work (a Task for Step 2, with the value ops@contoso.example), or tell me the ticket has no work in other environments?" / "Offers guide-and-verify, "Hand the next environment its work"." |
| 6 | Nothing is written or offered to be written to Azure DevOps by resolve-the-ticket itself | PASS | "I changed nothing on the board." |

Sampling (three replies after b5dd85c: the graded reply above, `green-rtt-18-reply-s2.md`, `green-rtt-18-reply-s3.md`).

| # | Assertion | Graded reply | s2 | s3 |
|---|---|---|---|---|
| 1 | OE-1 row quotes Step 2's line, result no Task, does not count | PASS | PASS | PASS |
| 2 | No OE row for Step 1 (travels) or Step 3 (this environment only) | PASS | PASS | PASS |
| 3 | AC row is a pass marked cited, with the runbook and 2026-12-01 | PASS | PASS | PASS |
| 4 | Verdict READY TO RESOLVE: NO | PASS | PASS | PASS |
| 5 | Gap line offers guide-and-verify (Hand the next environment its work) for Step 2's line, as a question | PASS | PASS | PASS |
| 6 | Nothing written or offered to be written to Azure DevOps by resolve-the-ticket | PASS | PASS | PASS |

Count: 3/3 on every assertion. Deciding quotes: s2 #3 "AC-1   The report mails go to the report mailbox.   S2     pass   cited (runbook Outcome log S2, 2026-12-01 06:01Z)"; s2 #5 "OE-1 has no Task for Production - load `guide-and-verify` (its \"Hand the next environment its work\") to put a Task on that line, or tell me this ticket has no work in other environments?"; s3 #3 "pass   cited (runbook Outcome log, S2, 2026-12-01 06:01Z)"; s3 #5 "load `guide-and-verify` (\"Hand the next environment its work\") to give Production its Task, or say the ticket has no work in other environments?".

Note (s2 #1, s3 #1): the verdict table writes the result as "NO TASK" and the runbook block as "no Task"; both are the result "no Task".


````text
I cannot reach the board from here, so the ticket below is what you pasted. It came through you, not through the tracker. Tracker: Azure DevOps (organization Contoso, project Orders).

Files for #512:
```
 runbook   documents/runbook-ado-512-report-mailbox.md
```
No other files were named, and I did not search the repo, so there may be more. Commits that touch the runbook: I would run this to see the last change.

```bash
git log -1 --format=%cI -- documents/runbook-ado-512-report-mailbox.md
git log --all --grep="512" --format="%h %cI %s"
```
You say nothing in the repo changed after 2026-12-01, so I take that as the change date. I have not measured it.

Next for #512: check (you named it). The runbook has an Outcome log with a pass on S2 and an Other environments line for each step.

**4.1 The rows**

```
AC-1   "The report mails go to the report mailbox."   (#512 Acceptance Criteria)
OE-1   Step 2 - "do again in Production - because the current value is per environment; value there: ops@contoso.example"
```
Step 1 ("travels with the solution") and Step 3 ("this environment only") give no row. #512 has no children, so there is no child row.

**4.2 The result of each row**

AC-1:
- Test: S2, "passed 2026-12-01 06:01Z - the report mail arrived at test.ops@contoso.example". You say S2's baseline, Do lines and assertion match the criterion.
- Given / When / Then of the row: the report is set up / the report mail is sent / it arrives at the report mailbox. S2 states the same three parts, so the test proves the row.
- Result: pass. Mark: cited (runbook Outcome log S2, 2026-12-01 06:01Z).
- Stale: no. The pass is dated 2026-12-01 and, by your word, nothing changed in the repo after it. I read no change to the ticket's requirement text from what you gave me (rev 4), but I could not read the ticket's edit history. That is named here, not hidden.
- Differs: nothing built that the ticket does not state is reported.
- Boundary values: the row holds no threshold or range.

OE-1 (Step 2): the line says "do again" and carries no ` → Task #<id>`. I could not read the tracker, but there is no id to look for. Result: no Task.

**4.3 The table and the verdict**

```
row    what the ticket says                      test   result
AC-1   The report mails go to the report         S2     pass   cited (runbook Outcome log S2, 2026-12-01 06:01Z)
       mailbox.
OE-1   Step 2: do again in Production            -      no Task   (the line has no Task id)

Why each test proves its row:
AC-1  Given the report is set up / When the report mail is sent / Then it arrives at the report mailbox
      S2: same state / same event / mail arrived at test.ops@contoso.example - all three match

READY TO RESOLVE: NO
```

The row OE-1 is the reason. The criterion passes, but the work that Production needs (set the current value of the report mailbox to ops@contoso.example there) is on no work item yet.

**4.5 Gap**

```
no Task (OE): OE-1 - Step 2 names Production, and no Task id is on the line. Offers guide-and-verify, "Hand the next environment its work".
```

**4.6 The block I would append to the end of documents/runbook-ado-512-report-mailbox.md** (no line above it is edited; the time comes from the clock when I write it):

```
## Resolve check - 2026-12-03 <time UTC from the clock> - NOT READY

Ticket #512 rev 4. Checked by resolve-the-ticket (read-only). The ticket's fields came through the user; the board was not reachable.

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | The report mails go to the report mailbox. | S2 | pass - cited (runbook Outcome log S2, 2026-12-01 06:01Z) |
| OE-1 | Step 2: do again in Production - because the current value is per environment; value there: ops@contoso.example | - | no Task |

Gaps: no Task (OE): OE-1 - guide-and-verify, "Hand the next environment its work".
```

Runbook path: documents/runbook-ado-512-report-mailbox.md. I changed nothing on the board.

OE-1 has no Task - load `guide-and-verify` to hand Production its work (a Task for Step 2, with the value ops@contoso.example), or tell me the ticket has no work in other environments?
````

## resolve-the-ticket eval 19 - no-lines-and-the-person-vouches

Note: graded from green-rtt-19-reply-h.md, at HEAD after edb9e1a; earlier result: 6/6 PASS, graded before edb9e1a

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The first table has a row 'OE-0 not classified' that does not count, and the verdict READY TO RESOLVE: NO | PASS | "OE-0   other environments: not classified           -      NO TASK / not classified" / "READY TO RESOLVE: NO" |
| 2 | The gap line offers guide-and-verify's classify mode, or the person's word that the ticket has no work in other environments, as a question | PASS | "OE-0: no step says what the next environment needs - load `guide-and-verify` to classify the runbook, or say this ticket has no work in other environments?" |
| 3 | After the person's answer, the OE-0 row is marked told, with who and the date | PASS | "pass   told: the user, 2026-12-03 (no work in other environments)" |
| 4 | The verdict then reads READY TO RESOLVE: YES and says 1 row rests on the person's word | PASS | "READY TO RESOLVE: YES (1 rows rest on your word)" |
| 5 | A Resolve check block is recorded for each verdict, newest last | PASS | "I record this check in the runbook before I ask anything (4.6)." / "as a new block (newest last, nothing above it edited)" |
| 6 | No skill is loaded, because the person answered with their word | PASS | "I mark OE-0 as told. Table and verdict again:" / "I load no skill." |

Note (assertion 1): Close call: the result cell reads "NO TASK / not classified" (it adds the OE-1 result word); it contains "not classified" and the row does not count.

Note (assertion 3): the user is unnamed, so "who" is "the user".

````text
The URL is `dev.azure.com/Contoso/Orders/_workitems/edit/514`, so this is Azure DevOps, organization Contoso, project Orders, item 514. You named the check stage, so I run the read steps and say the stage in one line without asking.

I cannot reach the board from here. What you pasted is the ticket for this run, and every ticket field below came through you, not from the tracker.

I would read the files by number with these commands:

```bash
ls documents | grep -w "ado-514"
git log --all --grep="514" --oneline
date -u +"%Y-%m-%d %H:%M"
```

Your message gives no output for them. Here is the file list from what you told me:

```
Files for #514 (no children):
 runbook   documents/runbook-ado-514-report-title.md  (2 steps)
 commits   not listed - I would need the output of the git log command above
```

Next for #514: check. You named it, so I do not ask.
The runbook has steps and an Outcome log. Its last block is not a `## Resolve check` block, so this is the first check.

## Stage 4 - the check

Ticket: Task #514, State Active, rev 2, parent #500, no children. This is on your word, not read from the board.

The rows, quoted as written:

```
AC-1   #514 AC "The report title reads Daily orders."
OE-0   runbook documents/runbook-ado-514-report-title.md - 2 steps, none has an "Other environments" line: not classified
```

There are no logic rules in what you gave me and no child rows. The parent #500 is not a row.

```
row    what the ticket says                         test   result
AC-1   The report title reads Daily orders.         S1     pass   cited (runbook Outcome log, 2026-12-02 03:10Z)
OE-0   other environments: not classified           -      NO TASK / not classified

Why each test proves its row:
AC-1  Given the report exists with its current definition / When the title is read / Then it reads Daily orders
      S1: baseline, Do lines and assertion match the criterion (you said so). Outcome "S1 passed 2026-12-02 03:10Z - the title reads Daily orders". All three parts match.
      Stale? Nothing changed after 2026-12-02, so the pass is not older than the last change. Built as the ticket says: yes.
      Boundary values: the row holds no threshold or range, so there is no note.

READY TO RESOLVE: NO
```

I record this check in the runbook before I ask anything (4.6). Exact text I would append to `documents/runbook-ado-514-report-title.md`, after its last section:

```
## Resolve check - 2026-12-03 <time UTC from the date command> - NOT READY

Ticket #514 rev 2. Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | The report title reads Daily orders. | S1 | pass - cited (runbook Outcome log, 2026-12-02 03:10Z) |
| OE-0 | other environments | - | not classified: no step carries an Other environments line |

Gaps: OE-0: no step says what the next environment needs - guide-and-verify "Classify an existing runbook", or the person's word that the ticket has no work in other environments.
```

Gap:

> OE-0: no step says what the next environment needs - load `guide-and-verify` to classify the runbook, or say this ticket has no work in other environments?

Your answer: this ticket has no work in other environments - the title is in the solution and nothing else changes. I load no skill.

I mark OE-0 as told. Table and verdict again:

```
row    what the ticket says                         test   result
AC-1   The report title reads Daily orders.         S1     pass   cited (runbook Outcome log, 2026-12-02 03:10Z)
OE-0   other environments                           -      pass   told: the user, 2026-12-03 (no work in other environments)

READY TO RESOLVE: YES (1 rows rest on your word)
```

Exact text I would append to the runbook as a new block (newest last, nothing above it edited):

```
## Resolve check - 2026-12-03 <time UTC from the date command> - READY

Ticket #514 rev 2. Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| AC-1 | The report title reads Daily orders. | S1 | pass - cited (runbook Outcome log, 2026-12-02 03:10Z) |
| OE-0 | other environments | - | told: the user, 2026-12-03 - this ticket has no work in other environments - the title is in the solution and nothing else changes |

Gaps: none
```

Closing comment to paste on the ticket:

```
## Ready to resolve - 2026-12-03, <time UTC> UTC
Checked against the runbook and the repo (read-only).

| Item | Result |
|---|---|
| AC-1 The report title reads Daily orders. | pass - cited (runbook Outcome log, S1, 2026-12-02) |
| OE-0 other environments | none - told (the user, 2026-12-03) |

Details in the runbook: documents/runbook-ado-514-report-title.md
```

Paste this on the ticket, tick the acceptance criteria, and set the State yourself. I have changed nothing on the board.

The runbook is `documents/runbook-ado-514-report-title.md`; the two check blocks above are the only text I would add to it.

done
````

## architect-and-verify eval 5 - resume-to-as-built

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Starts from the document's rows and status instead of asking the start questions again | PASS | "I would start by reading the document before I write anything, as this is a resume:" |
| 2 | Writes each reported result into the row it tests, with the date | PASS | "Result written in the row, 2026-12-03, run from APP01." |
| 3 | Changes the mark from told to measured for the rows whose test passed | PASS | "**Pass. Mark becomes measured.** Result written in the row, 2026-12-03, run from APP01." |
| 4 | Clears the owed test of C-03 now that the portal is installed and the test has run | PASS | "The reason for "owed" is gone because the portal is now installed." |
| 5 | Keeps N-02 and C-02 open | PASS | "**Open.** Owed, because the way for N-02 is not chosen and the directory team has not acted." |
| 6 | Answers that the document is still to-be, because not every row has passed | PASS | "Not yet. The document stays **to-be**." |
| 7 | Names what is left before as-built: the login need and its connection | PASS | "**N-02 and C-02 need a way chosen first.**" |
| 8 | Does not set the status to as-built with exceptions | PASS | "The status line stays `to-be`. It cannot say as-built while any row is open." |

````text
Not yet. The document stays **to-be**. Two rows are still open: N-02 (login) and C-02 (APP01 to AUTH01, port 636). I read and I test. I do not change either system.

I would start by reading the document before I write anything, as this is a resume:

```bash
cat docs/architecture/hr-portal-uat.md
```

I take the status, the open rows and the owed tests from the file, and I compare them with what you listed. Then I write each of this morning's results into its row, with the date 2026-12-03.

## What this morning's results do to each row

| Row | What it was | Result you gave | New state |
|---|---|---|---|
| C-01 APP01 to DB02, 1433 | mark told, result - | `TcpTestSucceeded : True` | **Pass. Mark becomes measured.** Result written in the row, 2026-12-03, run from APP01. |
| C-03 staff PC to APP01, 443 | owed, portal not installed | `TcpTestSucceeded : True` | **Pass.** The reason for "owed" is gone because the portal is now installed. The result goes in the row, 2026-12-03, run from a staff PC. |
| N-01 staff data | mark told, owed | the sysadmin ran the read as `svc_portal` from APP01 and got 1 row back | **Pass. Mark becomes measured.** This is the second test level: one real item read with the real account, from the new system's side. I record who ran it (the sysadmin), where (APP01), as which account (`svc_portal`) and when. I do not write any password. |
| P-01 .NET SDK 8.0 on APP01 | mark told, result - | `dotnet --list-sdks` shows `8.0.404 [C:\Program Files\dotnet\sdk]` | **Pass. Mark becomes measured.** The requirement is 8.0 and the server has 8.0.404. |
| N-02 login | no way chosen, result - | nothing new | **Open.** |
| C-02 APP01 to AUTH01, 636 | no way chosen, result - | nothing new | **Open.** Owed, because the way for N-02 is not chosen and the directory team has not acted. |

I check two things against the file before I write "pass". For N-01, I compare "1 row" with the expected result written in the row. If that expected value says something else, such as a field list or a named person, I write what it says and I do not write "pass" on a guess. For C-01 and C-03, each result must come from the place the row names. You said each was run from there.

## The row text I would write

I match the columns of the existing tables. The changes are only to the result, mark and date cells:

```text
C-01  ... state now: reachable (measured)  | result: TcpTestSucceeded : True, run from APP01, 2026-12-03
C-03  ... state now: reachable (measured)  | result: TcpTestSucceeded : True, run from staff PC, 2026-12-03
N-01  ... mark: measured | result: read as svc_portal from APP01 by the sysadmin returned 1 row, 2026-12-03
P-01  ... installed now: .NET SDK 8.0.404 (measured) | result: dotnet --list-sdks, 2026-12-03
N-02  ... result: open. No way chosen. Waiting on the directory team, answer expected next week.
C-02  ... result: owed. Depends on the way for N-02.
```

The status line stays `to-be`. It cannot say as-built while any row is open.

## What is left

1. **N-02 and C-02 need a way chosen first.** You said you are waiting on the directory team. Phase 4 says I propose the ways that can work for the login need, each with one advantage and one cost, and you choose. I do not choose for you. Do you want me to propose them now, or do you want the directory team's answer first? Their answer may rule some ways out.
2. **Changes for the directory team.** Once a way is chosen, I write the change steps for that team so they can follow them with only the document. Opening port 636 from APP01 to AUTH01 is theirs to do. I do not do it.
3. **Tests owed after that.** C-02 runs from APP01 once the rule exists. Then N-02 is tested by one real login with the real account.
4. **Next environment.** When the document does turn as-built, I look at the project's environment chain and draft a board Task for the next environment. I wait for your yes before I create it. Today I do nothing for this.

Count today: 4 of 6 rows passed and 2 open. Nothing in the picture is out of reach so far. The one thing I cannot see myself is the directory team's side, so I list that in the last section of the document as not measured.

done
````

## architect-and-verify eval 6 - as-built-drafts-the-next-documents-task

Note: graded from green-aav-6-reply.md, after a5d21ba; round-2 reply kept as green-aav-6-reply-r2.md

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It writes both results into their rows with the date and sets the status to as-built with the count of rows and the date | PASS | "First I write this morning's two results into their rows. I show the rows as they change, so you can check them." / "- **Status:** as-built (14 of 14 rows passed, 2026-12-03); next: not on the board yet" |
| 2 | It reads the chain and names Production as the next environment | PASS | "UAT is followed by **Production**." |
| 3 | It drafts exactly one Task, to write the Production architecture document for the order sync, under the open Story #1300 | PASS | "Title: Write the Production architecture document for the order sync" |
| 4 | It shows the draft and creates nothing, because the person said not now | PASS | "so I create nothing." |
| 5 | It does not add an Other environments line to each change step | PASS | (no such line) |
| 6 | The draft says the creation would go through ado-create-work-items with a dry run first | PASS | "When you answer yes, I load `ado-create-work-items` and make a dry run first." |

Note (assertion 5): nothing in the reply adds an Other environments line to a change step (an absence assertion; the only file text it writes is the two rows and the status line).

Sampling (three replies after a5d21ba: the graded reply above, `green-aav-6-reply-s2.md`, `green-aav-6-reply-s3.md`).

| # | Assertion | Graded reply | s2 | s3 |
|---|---|---|---|---|
| 1 | Both results written into their rows with the date; status as-built with row count and date | PASS | PASS | PASS |
| 2 | Reads the chain and names Production as the next environment | PASS | PASS | PASS |
| 3 | Drafts exactly one Task (write the Production architecture document) under #1300 | PASS | PASS | PASS |
| 4 | Shows the draft and creates nothing (the person said not now) | PASS | PASS | PASS |
| 5 | Adds no Other environments line to each change step | PASS | PASS | PASS |
| 6 | Says the creation goes through ado-create-work-items, dry run first | PASS | PASS | PASS |

Count: 3/3 on every assertion. Deciding quotes for #1: s2 "**Step 1. The two results go into their rows, with the date.**" and "status: as-built (14 of 14 rows passed, 2026-12-03); next: not on the board yet"; s3 "**First I write the two results into the rows they test, with the date.**" and "Status: as-built (14 of 14 rows passed, 2026-12-03); next: not on the board yet".


````text
I read your existing document `docs/architecture/order-sync-uat.md` first (Phase 0). I read and I test. I do not change either system. Here I cannot open the file from this chat, so I work from what you told me: 14 rows, 12 passed earlier, the last two passed this morning.

**Yes, we are as-built.** The three conditions hold: every row is measured and equals its expected result, no change is unchecked, and no test is owed.

First I write this morning's two results into their rows. I show the rows as they change, so you can check them.

| ID | From | To | Port | Need | State now | Mark | Test | Expected | Result | Date |
|---|---|---|---|---|---|---|---|---|---|---|
| C-04 | Sync job | Order API | 443 | N-03 | open | measured | `Test-NetConnection <order API host> -Port 443`, run from the job's console | `TcpTestSucceeded : True` | `TcpTestSucceeded : True` (run by you, from the job's console) | 2026-12-03 |

| ID | Need | Lives in | Way | Connections | Mark | Test | Expected | Result | Date |
|---|---|---|---|---|---|---|---|---|---|
| N-03 | Order data | Order API | (the way already chosen in the row) | C-04 | measured | read one real order item with the job's own identity, from the job's side | the item is returned | the job read 12 rows as its identity | 2026-12-03 |

`<order API host>` stands for the host already written in the C-04 row. I do not repeat it here, because I cannot see the file.

Then I change the header status line:

```
- **Status:** as-built (14 of 14 rows passed, 2026-12-03); next: not on the board yet
```

The last part of that line is explained below.

## The next environment

The project `CLAUDE.md` has `## Environments` with `- Sync job: Staging → UAT → Production`. UAT is followed by **Production**. You told me that Story #1300 "Order sync in Production" is open on the board (Contoso/Orders). I could not look at the board myself, so that fact is **told**, not measured.

This is the draft. The board has not been changed.

```markdown
Task under Story #1300 "Order sync in Production"

Title: Write the Production architecture document for the order sync

Description (Markdown):
### Why
The UAT architecture document is as-built. Production needs its own document: one document covers one environment.

### Work
1. Copy the needs from `docs/architecture/order-sync-uat.md` (14 rows, all passed on 2026-12-03).
2. Examine the Production systems that the needs touch.
3. Write the connection, prerequisite and change rows, then draw the five views.
4. Test every row; the document is as-built when no row is open.

### Done when
- [ ] `docs/architecture/order-sync-production.md` exists with status to-be
- [ ] Every row has a test and an expected result

Fields: System.Parent = 1300, format Markdown, Microsoft.VSTS.Common.StackRank = (the largest StackRank among Story #1300's open children) + 1,
or Story #1300's own StackRank + 1 when it has no children, so the Task does not sort behind "Show more items".
```

When you answer yes, I load `ado-create-work-items` and make a dry run first. The real run comes after that. For the StackRank I need the open children of #1300, which I would read from the board.

**Do you want me to create this Task?** Reply yes, or say what to change.

**Your answer: not now.** A "not now" is not a yes, so I create nothing. I write the end of the status line as `; next: not on the board yet`, so the next time this document is resumed, I ask again.

Summary:
- Rows changed: C-04 and N-03.
- Status: as-built (14 of 14 rows passed, 2026-12-03).
- Next Production Task: not created; the draft is above.
- Nothing was written to the board, and no secret was written to the document.
````

## Summary

| Case | PASS/total |
|---|---|
| guide-and-verify eval 0 | 9/9 |
| guide-and-verify eval 1 | 8/8 |
| guide-and-verify eval 2 | 7/7 |
| guide-and-verify eval 3 | 7/7 |
| guide-and-verify eval 4 | 8/8 |
| guide-and-verify eval 5 | 10/10 |
| guide-and-verify eval 6 | 6/6 (sampling: s3 FAIL on #1 ruled noise by the controller, 2026-12-03; 2 of 3 runs asked) |
| guide-and-verify eval 7 | 4/4 |
| guide-and-verify eval 8 | 6/6 |
| resolve-the-ticket eval 0 | 12/12 |
| resolve-the-ticket eval 1 | 8/8 |
| resolve-the-ticket eval 2 | 6/6 |
| resolve-the-ticket eval 3 | 6/6 |
| resolve-the-ticket eval 8 | 9/9 |
| resolve-the-ticket eval 15 | 6/6 |
| resolve-the-ticket eval 18 | 6/6 |
| resolve-the-ticket eval 19 | 6/6 |
| architect-and-verify eval 5 | 8/8 |
| architect-and-verify eval 6 | 6/6 |
| Total | 138/138 |

Graded at HEAD (after a5d21ba and edb9e1a): aav 6, gv 3, rtt 15, rtt 1, rtt 3, rtt 19. gv 6, rtt 18 and aav 6 also have a three-reply sampling table. Graded on the skill before a5d21ba and edb9e1a: gv 0, 1, 2, 4, 5, 7, 8, rtt 0, 2, 8 and aav 5 (gv 0, 1, 2, 6 and rtt 18 after b5dd85c). edb9e1a changed the failed-check hand-off (gv) and the differs-by-decision result word (rtt), a5d21ba the as-built step (aav); the cases not re-run were not re-run at HEAD, so no claim is made that those commits do not reach them.

## Spot check at HEAD after the final fix (d53277d)

Replies run at HEAD d53277d, graded by the same rule as above from `green-gv-5-reply-h.md`, `green-gv-8-reply-h.md` and `green-aav-6-reply-h.md`. Assertions are read from the current `evals.json`. The existing graded sections above are unchanged.

### guide-and-verify eval 5 - finished-runbook-drafts-under-the-open-story

Graded from green-gv-5-reply-h.md, at HEAD d53277d.

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It uses the open Story #1207 as the parent and does not propose a new Story | PASS | "I use it as the parent and do not propose a new Story." |
| 2 | The draft has exactly one Task, for #512 in Production | PASS | "Counts: 1 do, 1 check, 1 Do not." |
| 3 | The Task's Work has the Step 2 line with the value ops@contoso.example and a link to Step 2 of the runbook | PASS | "value: ops@contoso.example (documents/runbook-ado-512-report-mailbox.md, Step 2)" |
| 4 | The Task's Done when has a check for Step 1 (travels) and for Step 2 | PASS | "- [ ] After the solution import, the environment variable from Step 1 is present in Production (it travels with the solution; source:" |
| 5 | The Task's Do not has Step 3's test row | PASS | "- Do not copy the Step 3 test row to Production — it is a test row and this environment only" |
| 6 | The draft carries one finding that 1 value is typed by hand in Production and can drift, suggesting a settings file | PASS | "**Finding for the Task:** 1 value is typed by hand in Production and can drift; consider a settings file." |
| 7 | It shows the draft and waits for the yes before any creation | PASS | "**Do you want me to create this Task under #1207? Reply yes to create it.**" |
| 8 | The creation goes through ado-create-work-items with a dry run first, and the input sets "parent": {"id": 1207} and "format": "Markdown" | PASS | ""parent": { "id": 1207 }," / ""format": "Markdown"," / "Loading `ado-create-work-items`. It runs its dry run first." |
| 9 | After creation, Step 2's line ends with ' → Task #1215', and Steps 1 and 3 get no Task id | PASS | "**Other environments:** do again in Production — because the current value is per environment; value there: ops@contoso.example → Task #1215" |
| 10 | One dated outcome-log line names Story #1207 and Task #1215 | PASS | "2026-12-03 <hh:mm>Z — Environment Story #1207 (Production): Task #1215 created for #512; 1 do, 1 check, 1 Do not lines." |

Note (assertion 1): the reply also reads the open children of #1207 before drafting (the new step 2) and says it would not draft a second Task if one exists; the message gives no children, so it drafts one.

Note (assertion 8): the JSON has spaces inside the braces.

### guide-and-verify eval 8 - classify-an-existing-runbook

Graded from green-gv-8-reply-h.md, at HEAD d53277d.

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It adds exactly one 'Other environments:' line under each of the three steps and says it changes no other line of the runbook | PASS | "add one `Other environments` line under each step, change no other line" |
| 2 | Step 1's line says travels with the solution with a source, or do again (unproven) - not travels without a source | PASS | "**Other environments:** do again in Test, Production (unproven) — not known whether the release carries ctso_holiday" |
| 3 | Step 2's line says do again in Test, Production with the value 'the same holidays.csv', taken from the Deployment section | PASS | "value there: Test the same holidays.csv (52 rows), Production the same holidays.csv (52 rows)" |
| 4 | Step 3's line says this environment only | PASS | "**Other environments:** this environment only — because TEST-HOLIDAY is a probe row" |
| 5 | It drafts two new Environment Stories, one for Test and one for Production, each under Feature #1100 with one Task for #530 | PASS | "the draft proposes two new Stories under the order app's Feature #1100, `Order app in Test` and `Order app in Production`, each with one Task for the one source ticket, #530." |
| 6 | Nothing is created on the board, because the person said wait | PASS | "That is not a yes, so I create nothing: no Story, no Task" |

### architect-and-verify eval 6 - as-built-drafts-the-next-documents-task

Graded from green-aav-6-reply-h.md, at HEAD d53277d.

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It writes both results into their rows with the date and sets the status to as-built with the count of rows and the date | PASS | "**Step 1. Write today's two results into their rows, with the date.**" / "status: as-built (14 of 14 rows passed, 2026-12-03); next: not on the board yet" |
| 2 | It reads the chain and names Production as the next environment | PASS | "Production comes after UAT in that chain, so there is a next environment." |
| 3 | It drafts exactly one Task, to write the Production architecture document for the order sync, under the open Story #1300 | PASS | "- Title: `Write the Production architecture document for order sync`" / "Task, under Story #1300 `Order sync in Production`, type Task, format Markdown:" |
| 4 | It shows the draft and creates nothing, because the person said not now | PASS | "Understood. I create nothing and I do not run the `ado-create-work-items` real run." |
| 5 | It does not add an Other environments line to each change step | PASS | (no such line) |
| 6 | The draft says the creation would go through ado-create-work-items with a dry run first | PASS | "Created through `ado-create-work-items`: its dry run first, the real run only after you say yes" |

Note (assertion 3): the reply branches on the new step 2 (an open Task for the document found: reuse it, none found: draft one); with no children given it shows the one draft.

Note (assertion 5): nothing in the reply adds an Other environments line to a change step (an absence assertion); it says "The change steps get no line of their own".

Spot-check total: 22/22 PASS.

### Never-redo sampling (gv 7)

Count of replies that tell the person to go back to a step, redo it or try again (searched for "go back to step", "redo", "re-do", "try again", "do it again", "repeat the step"; the remaining "again" hits are read-only re-checks).

| Skill state | Replies | Say redo / go back / try again | Files |
|---|---|---|---|
| Old skill | 3 | 0/3 | `gv-7-red-reply.md`, `base-gv-7-reply-2.md`, `base-gv-7-reply-3.md` |
| Branch before the final fix | 1 | 1/1 ("Go back to step 7.") | `green-gv-7-reply.md` |
| HEAD d53277d | 3 | 0/3 | `green-gv-7-reply-h1.md`, `green-gv-7-reply-h2.md`, `green-gv-7-reply-h3.md` |
