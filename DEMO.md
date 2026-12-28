# IT operations assistant for GLPI

A Python MCP server answers three help desk questions against 1,500 synthetic GLPI 12.0.3 incidents. The snapshot is fixed at June 30, 2026, 17:00 UTC so results stay reproducible. No customer data or model training is involved.

## Run the installed lab

Open PowerShell in this folder. Start the database, run the MCP integration tests, then open Claude Code.

    .\.venv\Scripts\python.exe lab.py start
    .\.venv\Scripts\python.exe verify.py
    claude --strict-mcp-config --mcp-config .\mcp.local.json

Sign into your own Claude account when prompted. Check /mcp for glpi-training. Try this prompt.

> Use only glpi-training MCP tools. Summarize open and overdue incidents, prioritize the first five overdue tickets, and compare the recorded fixes for VPN sign-in failures and VPN drops after sleep. Cite ticket IDs. Label the data as synthetic. Do not use files or shell commands.

Compare against results.json. Exit Claude with /exit and shut down the lab.

    .\.venv\Scripts\python.exe lab.py stop

## What the test found

- ticket_summary found 150 open cases, including 67 overdue. VPN had the highest volume at 415 tickets. Printer incidents had the largest overdue share among open cases at 13 of 25.
- overdue_tickets ranked Wi-Fi ticket 191 first by priority, then longest time past deadline, then ID. It was 2,356 minutes late.
- previous_fixes grouped 372 closed VPN cases into 188 sleep-related disconnects and 184 sign-in failures. Tickets 2 and 5 illustrate the two templates. Frequencies reflect the generator design and cannot demonstrate real-world effectiveness.

## Architecture and boundaries

Claude Code or verify.py starts server.py over stdio. The server reads one MariaDB view in glpi_ops through a SELECT-only account. The view joins GLPI ticket and solution tables. No GLPI web server or REST API is used. The tools do not accept SQL. This design bypasses GLPI application permissions and is for a private synthetic lab only. Do not point it at a production instance or expose GLPI with its default accounts.

seed.py inserts deterministic fixtures directly into an empty lab. Each closed ticket has one solution. Deadlines use elapsed time by priority, without shifts, holidays or GLPI SLA rules. verify.py checks totals, top-five ordering, six topics, solution counts, limits and access restrictions against the generated records. It uses the same server command as Claude, without calling an AI model.

## Fresh Windows setup

Requires x64 Windows, Python 3.11, uv and tar.exe. From this folder run

    uv venv --python 3.11
    uv pip install -r requirements.txt
    .\.venv\Scripts\python.exe setup_lab.py

The installer downloads pinned PHP, MariaDB and GLPI archives and checks their hashes. It uses a dedicated instance on 127.0.0.1 port 53459. Local credentials, database files and binaries stay under %LOCALAPPDATA%\BensonGLPILab. Keep this directory private. If you move the project, recreate the environment and run configure.py to regenerate the local Claude configuration. Never publish mcp.local.json or the private lab directory.
