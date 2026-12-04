# resolve-the-ticket: a row that says someone has no access is proved only when the test also reads who can obtain the login of every principal that has it

```mermaid
flowchart TD
    Q{a row says "neither X nor Y has SELECT on T"} -->|chosen| A["the Then is 'no path': the test reads the grants
    AND who can obtain the login (password, key, token)
    of every principal that has the access; grants only
    = no test - Then differs: the credential path was not read"]
    Q -->|rejected| B["the grants inside the system are the test:
    a pass while an identity can read the owner's
    password from a vault"]
```

Decided 2026-12-04 by Pon ("ทำ 1-5", reflect item 2). Found on MackayGoodwin/Elevate Task #394: row AC-4 ("neither the MG Elevate API DB role nor any AI/Voice Agent identity has SELECT on ips_raw") passed in two resolve checks on the database grants alone. The next day a question about who uses the server admin login showed that an AI platform identity holds Key Vault Secrets User on the vault that stores the admin's connection string, so it could sign in as the owner. The check had read the direct path only.

Change: `plugins/dev-workflows/skills/resolve-the-ticket/SKILL.md` section 4.2 adds the paragraph "A row that says someone has no access". It refines ADR 0335 (Given / When / Then): for such a row a part the test does not state - the credential path - is a part that differs.
