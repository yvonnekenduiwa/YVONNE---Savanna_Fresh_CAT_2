# First-Time Setup - Savanna Fresh Cold-Chain Monitoring

This guide takes you from a copied project folder to a running dashboard.
No IDE is required: everything runs from Windows PowerShell (VS Code is
optional and only useful if you want to read or edit the code).

## 1. What you need

| Prerequisite | Why | How to get it |
|---|---|---|
| Windows 10/11 | target platform | - |
| Python 3.10+ (3.12 is the verified baseline) | runs the producer, consumer and dashboard | `winget install Python.Python.3.12` |
| JDK 17+ | runs the Kafka broker | `winget install EclipseAdoptium.Temurin.17.JDK` |
| Internet (first setup only) | downloads Python packages and Kafka | - |
| ~1 GB disk space | Kafka + Python packages | - |

VS Code is **not** required. If you want it: `winget install Microsoft.VisualStudioCode`.

## 2. Copy the project

Copy the whole project folder anywhere you like, for example
`D:\Projects\SavannaFresh` or `E:\University\SavannaFresh`. Everything the
application manages (database, Kafka data, logs, reports) lives inside that
folder and is located relative to it - no source editing is needed after a move.

## 3. Run setup (once)

**Easiest:** double-click **`SETUP_SAVANNA_FRESH.bat`** in the project folder.
The launcher runs PowerShell with `-ExecutionPolicy Bypass`, so it works even
when Windows blocks scripts (the default on many PCs) and you never have to
change a system setting.

Or, from PowerShell in the project folder:

```powershell
scripts\setup.ps1
```

If PowerShell blocks scripts, allow them for the current window only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

(or once for your user: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)

The setup script:

1. finds a Python installation and creates `.venv` (or recreates it if it
   came from another computer);
2. installs the pinned packages from `requirements.txt`;
3. checks Java;
4. downloads Apache Kafka into `vendor/` if it is missing;
5. creates `.env` from `.env.example` if no `.env` exists (**it never
   overwrites an existing `.env`**);
6. initialises the SQLite database (existing data is preserved).

> **Long project paths (CAT 2 copy).** Windows limits most tools to paths of
> 260 characters. Streamlit ships deeply nested template files, so if the
> project folder is nested deeply (as in this CAT 2 copy), step 2 can fail with
> an `OSError: ... No such file or directory` even though nothing is wrong with
> the packages. In that case run:
>
> ```powershell
> scripts\setup_venv_uv.ps1
> ```
>
> It creates the same `.venv` and installs the same `requirements.txt` using
> `uv`, an installer that supports long paths - no Windows registry change is
> needed. On a shorter path, `scripts\setup.ps1` works normally.

## 4. Configure `.env`

Open `.env` and fill in at least:

```
AT_USERNAME=sandbox
AT_API_KEY=your-api-key
AT_RECIPIENT_PHONE=+2547...   # optional: leave empty to use the labelled simulation
```

The API key is never printed by the application, and `.env` is excluded from Git
(together with `Africa's _Talking-Sandbox._api_details.txt`).

**Supplying credentials on another computer:**

1. Copy `.env.example` to `.env` (never copy a real `.env` into shared material).
2. Paste your own Africa's Talking sandbox username and API key.
3. Leave `AT_RECIPIENT_PHONE` empty to run the clearly-labelled local
   simulation, or set an authorised number to call the sandbox.
4. `.env.example` contains placeholders only - it is safe to share.

Do **not** share `.env`, the credential note, or project archives that contain
them. If a secret has ever been shared, rotate it in the Africa's Talking
console.

## 5. Start

Double-click **`START_SAVANNA_FRESH.bat`** or run:

```powershell
scripts\start_system.ps1
```

This starts the Kafka broker, the stream consumer, the IoT producer and the
dashboard. Open <http://localhost:8501> in your browser.

## 6. Stop

Double-click **`STOP_SAVANNA_FRESH.bat`** or run:

```powershell
scripts\stop_system.ps1
```

Only processes this project started are stopped (verified by PID and command line).

## 7. Useful commands

| Command | Purpose |
|---|---|
| `scripts\run_tests.ps1` | run the automated test suite |
| `scripts\run_recovery_test.ps1` | demonstrate consumer offset recovery |
| `scripts\run_latency_test.ps1` | measure end-to-end latency (system must be running) |
| `scripts\test_sms.ps1` | send one test SMS (sandbox or simulation) |
| `scripts\test_sms.ps1 -args '--probe-credentials'` | verify the API key without sending |
| `scripts\reset_demo_data.ps1` | **destructive**: wipe demo data (asks nothing - you confirm by running it) |

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `running scripts is disabled on this system` | use the `.bat` launchers (`SETUP_SAVANNA_FRESH.bat`, `START_SAVANNA_FRESH.bat`, `STOP_SAVANNA_FRESH.bat`) - they bypass the policy automatically |
| `python.exe` cannot be accessed | that is the Windows Store stub - install real Python (see table above) |
| `NoBrokersAvailable` | Kafka isn't running - `scripts\start_broker.ps1`, check `logs\kafka.err.log` |
| `.venv is invalid` message | run `scripts\setup.ps1` again; it recreates the environment |
| Port 9092/8501 in use | stop the other instance (`scripts\stop_system.ps1`) or change the port |
| Dashboard empty | the producer may not be running - check System health page |
| Scripts blocked | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `OSError: [Errno 2] No such file or directory` during `pip install` | the project path is too long for pip - run `scripts\setup_venv_uv.ps1` instead |
| `[broker] ... shutdown FAILED` | the JVM ignored the stop; `scripts\stop_broker.ps1` now detects this and stops only the verified Kafka process - check port 9092 afterwards |
