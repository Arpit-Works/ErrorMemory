# ErrorMemory

A local workspace for remembering how Python errors and server incidents were resolved.

Choose **Python traceback** or **Incident logs**, paste fictional text or select a UTF-8 `.log` file in incident mode, then click **Preview masking**. Try `ValueError: password=FakeDemo demo@example.invalid 192.0.2.1`. The preview should show `ValueError: password=[PASSWORD] [EMAIL_1] [IP_1]`.

The local server processes input in memory without saving submissions. Raw text remains in the input field until cleared. Pattern matching can miss unfamiliar formats or hide useful context. Use fake data only. Analysis and history are pending.

## Input limits

Tracebacks allow 100 KiB. Incidents allow 2 MiB and 20,000 lines. Each line allows 16 KiB excluding line endings. Oversized, empty, invalid UTF-8 and binary-looking inputs are rejected. Use plain text without ANSI escape codes.

The browser sends pasted text as plain text and selected files as raw bytes with an extension indicator. The filename stays in the browser. The extension is advisory, so the server validates content and size independently. The server preserves line breaks and assigns consistent email and IP labels within each submission. Keep Uvicorn access logs disabled as shown below.

## First run on Windows

Use Python 3.11+ and Node.js with npm. Run these commands in PowerShell from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm.cmd ci --ignore-scripts
npm.cmd run build
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --no-access-log --reload
```

Open [the workspace](http://127.0.0.1:8000/). Stop it with Ctrl+C. On later runs only the Uvicorn command is needed. The application creates an empty SQLite database at `data/errormemory.db` on first startup.

The build compiles Tailwind and copies the React browser bundles and licenses into local static directories. Rebuild after changing Tailwind classes or frontend dependencies. No CDN or separate Node server is required.

## Verification

Build the frontend first, then run the full suite.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use temporary databases. See [project rules](AGENTS.md) and the [challenge log](docs/codex-log.md).
