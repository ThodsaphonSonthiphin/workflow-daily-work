# The PR picture (ADRs 0414, 0415, 0423)

A **PR picture** shows the reviewer what the PR does and what it changes, before any finding. It
teaches by showing: it asks nothing, and the review never waits on it.

## Drawing rules

- In the chat, inside a fenced block. Unicode box-drawing, top to bottom, **50 columns or less**.
- **Text ends its line.** No border, arrow or label follows text on the same line: a shape opens on
  the left (`┌─`, `│`, `└─`, `├─`) and its words close the line. A label between two shapes goes on
  the arrow's own line after the arrow (`└─▼ calls`). This keeps Thai text from breaking a box,
  since a Thai vowel or tone mark takes no column.
- Every part drawn that the PR touches carries a mark at the start of its text: `[+]` added, `[~]` changed,
  `[-]` removed. Unmarked parts are context.
- Under the picture, one entry per mark: the mark and the part on one line, its `file:line` alone on
  the next line, indented four spaces. A `[-]` part has no line at the head: give its `file:line` on
  the base side and end it with `(base)`.
- Only parts the reviewer needs to follow the change; at most about 12 boxes per picture.

## Which UML

From the kind of change (the marketplace diagram convention, Rule 2):

| What the PR changes | Picture |
|---|---|
| calls or messages between components, services, jobs | sequence |
| classes, types, their fields and operations | class |
| tables, columns, keys | ER |
| an entity's states and transitions | state |
| a condition, a branch, a rule | flowchart |
| a pipeline, a dependency between projects | graph |

A PR that changes two kinds gets two pictures, at most one per kind.

- **Big PR:** in step 4 a graph of its areas and the seams between them; each area's own picture comes with that area's findings in step 6.
- **Re-review:** only what changed since the last reviewed commit.

## Examples

Sequence (who calls whom, in order; a return comes back up with `▲`):

```
┌─ JobHost
└─▼ 1. RunAsync()
┌─ [~] SyncJob.RunAsync
├─▼ 2. TryAcquire(key)
│  ┌─ [+] AdvisoryLock.TryAcquire
│  └─▲ 3. false: another run holds it
└─▼ [~] 4. returns JobResult.Skipped
┌─ JobHost

[~] SyncJob.RunAsync
    Jobs/SyncJob.cs:41
[+] AdvisoryLock.TryAcquire
    Data/AdvisoryLock.cs:12
[~] JobResult.Skipped
    Jobs/JobResult.cs:8
```

Class:

```
┌─ [~] class SyncJob
│  + RunAsync(): JobResult
│  [+] - lock: AdvisoryLock
└─▼ uses
┌─ [+] class AdvisoryLock
│  + TryAcquire(key): bool

[~] class SyncJob
    Jobs/SyncJob.cs:15
[+] SyncJob.lock
    Jobs/SyncJob.cs:18
[+] class AdvisoryLock
    Data/AdvisoryLock.cs:5
```

ER:

```
┌─ [~] table orders
│  PK order_id
│  [+] synced_on  datetime
└─▼ 1 to many
┌─ table order_lines
│  FK order_id

[~] table orders
    Migrations/202612_AddSyncedOn.cs:8
[+] orders.synced_on
    Migrations/202612_AddSyncedOn.cs:10
```

State:

```
┌─ Pending
└─▼ run starts
┌─ Running
├─▼ [+] lock held by another run
│  ┌─ [+] Skipped
└─▼ all orders written
┌─ Succeeded

[+] Running to Skipped
    Jobs/SyncJob.cs:44
[+] Skipped
    Jobs/SyncState.cs:6
```

Flowchart:

```
┌─ [~] order row written?
├─▼ yes
│  ┌─ watermark moves
└─▼ no, wrong data
┌─ [+] data warning; watermark moves

[~] order row written?
    Jobs/OrderWriter.cs:70
[+] data warning; watermark moves
    Jobs/OrderWriter.cs:77
```

Graph:

```
┌─ [~] sync
├─▼ depends on
│  ┌─ [+] data
└─▼ depends on
┌─ server

[~] sync
    sync/sync.csproj:14
[+] data
    data/data.csproj:1
```

When the reviewer asks about a picture, answer from the code with `file:line`, then carry on with the review.
