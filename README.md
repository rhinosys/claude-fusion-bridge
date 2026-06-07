# claude-fusion-bridge

A tiny Fusion 360 Add-In + CLI that lets an LLM (or any external tool) drive
Fusion 360 by dropping Python scripts into a folder.

- **Works on Fusion 360 Personal license** — uses only the standard scripting API.
- No HTTP server, no auth, no telemetry, no network.
- The Add-In watches a folder; the CLI drops a script in and reads back stdout/stderr.

> **Why?** I built this because the official Fusion 360 MCP plugin moved
> behind a paid tier, breaking my Claude-driven workflow. This bridge gives
> Claude (or any agent) the same loop back, with about 250 lines of Python.

## Quick start

```bash
git clone https://github.com/YOURNAME/claude-fusion-bridge.git
cd claude-fusion-bridge
bash install.sh
```

Then in Fusion 360:

1. **Utilities → Add-Ins → Scripts and Add-Ins** (Shift+S)
2. Open the **Add-Ins** tab
3. Find **ClaudeBridge** → tick **Run on Startup** → click **Run**

A popup confirms the queue folder is being watched. That's it.

Test it:

```bash
echo 'print(root.name)' | claude-fusion -
```

You should see your active document's name printed back within ~1 second.

## How it works

```
your shell / agent       your Mac filesystem         Fusion 360
       │                          │                        │
       │  claude-fusion script.py │                        │
       ├──────────────────────► <bridge>/queue/cli_xxx.py  │
       │                          │                        │
       │                          │   AddIn polls (0.5s)   │
       │                          ├──────────────────────► │
       │                          │                        │ exec(code)
       │                          │                        │ with adsk/app/ui/
       │                          │                        │ design/root in scope
       │                          │                        │
       │                          │   stdout / stderr      │
       │                          │ ◄──────────────────────┤
       │                          │   <bridge>/logs/cli_xxx.json
       │  print result            │                        │
       │ ◄────────────────────────┤                        │
```

The Add-In is just a polling loop on a background thread that fires a Fusion
custom event when a new `.py` file appears. The custom event handler runs on
Fusion's main thread, where the API is safe to use, `exec()`s the script, and
writes a JSON log with stdout, stderr, and a return value.

## Script API

Each submitted script runs with these names already in scope. **No imports
needed.**

| name      | description                                  |
|-----------|----------------------------------------------|
| `adsk`    | The Autodesk Fusion API module               |
| `app`     | `adsk.core.Application.get()`                |
| `ui`      | `app.userInterface`                          |
| `design` | The active Fusion `Design` (or `None`)        |
| `root`    | `design.rootComponent`                       |

Set `__result__` to any JSON-serializable value to return data:

```python
# Get rid of a stale construction plane and report success
for cp in root.constructionPlanes:
    if cp.name == 'CP_TempTrim':
        cp.deleteMe()
        break
__result__ = {"deleted": True}
```

## CLI reference

```
claude-fusion <script.py>           Run a file, print stdout/stderr.
cat script.py | claude-fusion -     Run from stdin.
claude-fusion --no-wait script.py   Submit and return immediately.
claude-fusion --timeout 300 …       Default wait is 120 seconds.
claude-fusion --name myedit …       Custom id for the log file.
claude-fusion --bridge-root PATH …  Override the bridge folder.
```

Exit codes:

| code | meaning                          |
|------|----------------------------------|
| 0    | Script ran successfully          |
| 1    | Script raised an exception       |
| 2    | Timeout, bad input, or bad log   |

## Folder layout

After install, on your Mac:

```
~/Documents/.../FusionBridge/   (configurable in ClaudeBridge.py)
├── queue/    scripts waiting to be run
├── done/     scripts that already ran (archive)
└── logs/     one JSON log per script
```

And:

```
~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/ClaudeBridge/
├── ClaudeBridge.py
└── ClaudeBridge.manifest

~/.local/bin/claude-fusion
```

## Configuring the watched folder

By default the Add-In watches:

```
~/Documents/Claude/Projects/RAck Blade Turing PI2/FusionBridge/
```

To change it, edit the `BRIDGE_ROOT` constant near the top of `ClaudeBridge.py`
(both the installed copy and the source), then restart the Add-In from Fusion.

The CLI uses the same default, overridable with `--bridge-root`.

## Updating the Add-In

After editing `ClaudeBridge.py` in this repo, run `bash install.sh` again to
copy it into Fusion's Add-Ins folder, then in Fusion: **Stop** the Add-In and
**Run** it again.

## Troubleshooting

**`timeout: no log after 120s`**
The Add-In isn't running. Open Fusion → Scripts and Add-Ins → Add-Ins tab and
make sure `ClaudeBridge` shows as Running.

**`name 'adsk' is not defined`**
Don't wrap your code in `def run(context): …`. Just write top-level statements.
The bridge already provides the imports and a scope.

**`Stop` on the Add-In never returns**
Switch to Fusion's Text Commands panel (Cmd-Alt-C) and check for errors. The
Add-In is intentionally short and shouldn't hang, but if a previous script
left a long-running event handler in place, that can stall.

**The `done/` folder grows forever**
Yes — it's an archive. Clean it out whenever you want, the Add-In doesn't read from it.

## Security

The Add-In `exec()`s **any** `.py` file dropped into the queue folder. Treat
that folder like a shell entry point. Don't let untrusted processes write to
it.

## License

MIT — see [LICENSE](LICENSE).

## Acknowledgements

Built to keep [Claude Code](https://claude.ai/code) usable with Fusion 360
Personal license. If you find a bug or want to extend the script API surface,
open a PR.
