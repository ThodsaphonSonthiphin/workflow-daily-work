# ado-create-work-items: both runs set UseAppHost=false, so `dotnet run` builds no apphost .exe that Windows may refuse to start

```mermaid
flowchart TD
    Q{how does the skill run create-backlog.cs on Windows} -->|chosen| A["set $env:UseAppHost = 'false' in the dry run
    and the real run: no .exe is built, the dll runs
    through dotnet - as the test does since 1197b92"]
    Q -->|rejected| B["the default apphost .exe under %TEMP%:
    a managed PC refused to start it
    ('Access is denied'); nothing reached ADO"]
```

Decided 2026-12-04 by Pon ("ทำ 1-5", reflect item 5). On 2026-12-04 the dry run of `create-backlog.cs` for MackayGoodwin/Elevate built, then Windows refused to start `%TEMP%\dotnet\runfile\create-backlog-<hash>\bin\debug\create-backlog.exe` ("Access is denied"); the item was created through the REST API instead. Commit 1197b92 had already set `UseAppHost=false` in `test_create_backlog_patch.py` for the same reason ("a fresh Windows build is not blocked on writing one"), but the skill's run commands did not.

Change: `plugins/ado-backlog/skills/ado-create-work-items/SKILL.md` Step 1 and Step 2 set `$env:UseAppHost = "false"`; Windows notes say why.
