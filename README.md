# ErrorMemory

A local workspace for remembering how Python errors and server incidents were resolved.

Milestone 1 includes a read-only preview with fictional examples. Choose **Python traceback** or **Incident logs** to switch examples. Pasting, uploads, masking, analysis and history are still pending. Keep real data out of the preview.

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
