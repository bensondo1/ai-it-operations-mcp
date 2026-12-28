# IT operations MCP for Claude Code

Analyze **24,918 anonymized ServiceNow incidents** or query a GLPI help desk through its REST API. The project includes a local lab for testing the same API connector with 1,500 synthetic tickets.

![Claude Code displaying the GLPI REST v2.3 ticket summary from the synthetic lab](docs/glpi-live.png)

*Local API test with simulated tickets. All 150 active tickets had passed their target dates when this screenshot was taken.*

## How it works

```mermaid
flowchart LR
    A[Claude Code] -->|MCP over stdio| B[Python tools]
    B --> C[Historical analysis]
    C --> D[Anonymized ServiceNow export]
    B --> E[Live connector]
    E -->|OAuth 2.0 and GET| F[GLPI REST API v2.3]
    B --> G[Fixed demo]
    G --> H[Read-only MariaDB view]
```

## What the historical data shows

| Reassignments | Incidents | Median hours from opening to closure |
|---|---:|---:|
| None | 13,549 | 121.25 |
| One | 6,238 | 182.72 |
| Two or more | 5,131 | 317.32 |

Incidents with multiple reassignments took longer to close. More complex cases may also require more handoffs. The comparison alone cannot explain the difference.

## Choose a mode

Three independent stdio servers keep historical observations, synthetic examples and live data separate. Run one launch command in PowerShell from this folder. Use /mcp in Claude to check the server name. The launcher uses a session-specific configuration and excludes other configured MCP servers.

| Mode | PowerShell command | Claude server |
|---|---|---|
| Real historical records | .\.venv\Scripts\python.exe launch.py history | servicenow-history |
| Original synthetic GLPI demo | .\.venv\Scripts\python.exe launch.py demo | glpi-training |
| Authorized GLPI API | .\.venv\Scripts\python.exe launch.py live | glpi-live |

## Fresh Windows installation

From the extracted project folder with Python 3.11, uv and Claude Code installed, run

    uv venv --python 3.11
    uv pip install -r requirements.txt
    .\.venv\Scripts\python.exe configure.py
    .\.venv\Scripts\python.exe import_uci.py
    .\.venv\Scripts\python.exe check_modes.py history

Only history needs import_uci.py. Only the demo needs the MariaDB and GLPI installation in [DEMO.md](DEMO.md). If you move this folder, regenerate the local configurations with configure.py. No credentials or binary archives are included.

## Real incident history

Try this in Claude.

> Use only servicenow-history. Compare incidents with zero, one and two or more reassignments. Show counts, median hours to closure, and the share reopened. Explain why differences do not establish causation.

The [UCI Incident management process enriched event log](https://doi.org/10.24432/C57S4H) by C. Amaral, M. Fantinato and S. Peres (2018) is used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). These are anonymized ServiceNow audit events from an IT company. This is an offline export, not a live ServiceNow integration.

import_uci.py checks the source archive hash and counts. It selects the latest update per incident number, breaking timestamp ties by system modification count and then CSV order. It omits individual identities and incident IDs from the derived file, calculates elapsed opening-to-closure minutes, and groups incidents by opening month. The raw archive and derived JSON remain under %LOCALAPPDATA%\BensonGLPILab. No records are imported into a company's system.

The 141,712 events represent 24,918 distinct incidents. All final states are closed. Of these, 11,369 were reassigned and 275 reopened. Median elapsed time from opening to closure was 145.87 hours. This includes waiting and administrative closure time. The dataset lacks narrative fixes, meaningful category names and current deadlines. No SLA compliance or current backlog is inferred. Partial months and uneven coverage limit trend comparisons.

See [verified MCP responses](history-results.json). incident_summary, incident_breakdown and reassignment_analysis accept an optional opening month such as 2016-03.

## Test the live API locally

After completing [the synthetic lab setup](DEMO.md), run the following from PowerShell. No company credentials are required.

    .\.venv\Scripts\python.exe local_live.py

The launcher temporarily enables the high-level API in the private lab, creates a read-only test identity and OAuth client, and starts a loopback server. It checks ticket 2 before opening Claude. The local router permits ticket listings and solution lookup for ticket 2 only.

> Use glpi-live to summarize the visible tickets and list the top five overdue by priority. Check how many solution records ticket 2 has.

Expect 1,500 total, 150 active and 1,350 closed. Live mode compares deadlines against the current clock. The fixed demo uses June 30, 2026. Use /exit for normal cleanup of the temporary account, OAuth client and API process. Keep the console open until cleanup completes. The separate MariaDB process can be stopped with the command in DEMO.md.

## GLPI live mode for a single authorized operator

1. Confirm that your organization approves the Claude environment and the data it will receive. Use a trusted workstation and an approved GLPI installation with the high-level API enabled. Check that the v2.3 Assistance/Ticket endpoint is available.
2. Have the GLPI administrator configure a read-only profile restricted to the intended entities. Obtain a short-lived OAuth bearer token for that user with api scope through the organization's approved OAuth client. See [GLPI OAuth documentation](https://help.glpi-project.org/documentation/modules/configuration/general/api/restful-api-v2). The launcher does not issue or refresh tokens.
3. Run the live command above. Enter the HTTPS base URL including any installation subfolder, without /api.php. Paste the access token at the hidden terminal prompt only. The launcher passes it through the child process environment, including Claude Code. It does not write the value to the JSON configuration. Do not share this session or allow untrusted shell commands to read the environment.
4. The launcher first calls ticket_summary through MCP. Compare counts against the same GLPI identity and ticket scope before relying on reports. If the token expires, exit and relaunch with a fresh token.

> Use glpi-live only. Summarize visible open, solved and closed tickets. List the five most overdue by priority and explain how missing deadlines affect the count.

live.py uses GET requests only. ticket_summary and overdue_tickets scan visible nondeleted tickets, including requests. Status IDs 1-4 count as active. Missing deadlines are reported separately. A passed resolution_date is a deadline comparison, not a contractual SLA determination. The current UTC clock differs from the frozen demo date. ticket_solutions returns solution counts and up to ten IDs for one ticket. It excludes free text. GLPI may send full records to the local connector, but the tools return only selected IDs, counts, priorities and timing. No matching or fallback to demo records occurs.

The connector requires Content-Range for ticket pages, rejects redirects and stops above 10,000 tickets. Each query scans again and concurrent changes can affect results. It is a local pilot, without shared authentication, background synchronization or multi-user hosting.

## Validation

- check_modes.py history exercises all three historical MCP tools, group totals and month filtering.
- verify.py tests the original synthetic demo with its local database running.
- test_live.py checks paging, field minimization, denied requests, redirects, incomplete pages and insecure remote URLs.
- The live MCP client was exercised against GLPI 12.0.3 on loopback using a temporary read-only profile and an OAuth token. It retrieved 1,500 synthetic tickets, 150 active and 1,350 closed, and one solution for ticket 2. No external company instance was involved.
