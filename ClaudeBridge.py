"""
ClaudeBridge - Fusion 360 AddIn
Watches a queue folder for Python scripts and executes them in the Fusion context.
Writes results (stdout/stderr/return) to a log folder so an external CLI can read them.

Config: edit BRIDGE_ROOT below to point to your queue/log/done folder.
        Default: ~/Documents/Claude/Projects/RAck Blade Turing PI2/FusionBridge/

Author: Claude (via cli-replacement for the dead MCP)
"""

import adsk.core
import adsk.fusion
import adsk.cam
import traceback
import os
import json
import time
import threading
import io
import contextlib
from pathlib import Path

# ============================================================
# CONFIG - edit BRIDGE_ROOT if your workspace folder is elsewhere
# ============================================================
BRIDGE_ROOT = Path.home() / "Documents" / "Claude" / "Projects" / "RAck Blade Turing PI2" / "FusionBridge"
POLL_INTERVAL = 0.5  # seconds between polls
# ============================================================

QUEUE_DIR = BRIDGE_ROOT / "queue"
DONE_DIR = BRIDGE_ROOT / "done"
LOGS_DIR = BRIDGE_ROOT / "logs"

# Globals - the AddIn keeps these alive
_app = None
_ui = None
_custom_event = None
_event_handler = None
_polling_thread = None
_polling_active = False
_seen_files = set()
_status_palette = None
EVENT_ID = "ClaudeBridge_RunScript_v1"


class ScriptCustomEventHandler(adsk.core.CustomEventHandler):
    """Receives 'run this script' events on Fusion's main thread."""

    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            data = json.loads(args.additionalInfo)
            script_path = Path(data["script"])
            log_path = Path(data["log"])
            _run_script(script_path, log_path)
        except Exception:
            try:
                _write_error_log(LOGS_DIR / "event_handler_error.json", traceback.format_exc())
            except Exception:
                pass


def _write_error_log(path: Path, msg: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"success": False, "error": msg, "stdout": "", "stderr": msg}, indent=2))


def _run_script(script_path: Path, log_path: Path):
    """Read a .py file, execute it with Fusion API in scope, write the result log."""
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    result = {
        "success": False,
        "script": str(script_path),
        "stdout": "",
        "stderr": "",
        "return_value": None,
        "error": None,
        "started_at": time.time(),
        "finished_at": None,
    }

    try:
        code = script_path.read_text()

        # Scope provides Fusion bits without the user having to import them
        app = adsk.core.Application.get()
        design = adsk.fusion.Design.cast(app.activeProduct)
        scope = {
            "adsk": adsk,
            "app": app,
            "ui": app.userInterface,
            "design": design,
            "root": design.rootComponent if design else None,
            "__name__": "__claudebridge__",
        }

        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            exec(code, scope)

        result["success"] = True
        # Convention: scripts can set scope['__result__'] to a JSON-serializable value
        rv = scope.get("__result__")
        if rv is not None:
            try:
                json.dumps(rv)  # test serializability
                result["return_value"] = rv
            except Exception:
                result["return_value"] = repr(rv)

    except Exception as e:
        result["error"] = str(e)
        stderr_buf.write("\n" + traceback.format_exc())

    finally:
        result["stdout"] = stdout_buf.getvalue()
        result["stderr"] = stderr_buf.getvalue()
        result["finished_at"] = time.time()
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(json.dumps(result, indent=2, default=str))
        except Exception:
            pass
        # Move script to done
        try:
            DONE_DIR.mkdir(parents=True, exist_ok=True)
            target = DONE_DIR / script_path.name
            if target.exists():
                target.unlink()
            script_path.rename(target)
        except Exception:
            pass


def _polling_loop():
    """Background thread: scan queue dir, fire main-thread event for new scripts."""
    global _seen_files
    while _polling_active:
        try:
            QUEUE_DIR.mkdir(parents=True, exist_ok=True)
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            DONE_DIR.mkdir(parents=True, exist_ok=True)

            current = {f.name: f for f in QUEUE_DIR.glob("*.py")}

            # Drop seen entries no longer in queue
            _seen_files &= set(current.keys())

            for name, path in current.items():
                if name in _seen_files:
                    continue
                _seen_files.add(name)
                log_path = LOGS_DIR / (path.stem + ".json")
                payload = json.dumps({"script": str(path), "log": str(log_path)})
                try:
                    _app.fireCustomEvent(EVENT_ID, payload)
                except Exception:
                    pass

        except Exception:
            pass

        time.sleep(POLL_INTERVAL)


def run(context):
    """Called by Fusion when the AddIn is started."""
    global _app, _ui, _custom_event, _event_handler, _polling_thread, _polling_active
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface

        # Ensure dirs
        for d in (QUEUE_DIR, DONE_DIR, LOGS_DIR):
            d.mkdir(parents=True, exist_ok=True)

        # Register custom event so polling thread can hop to main thread
        _custom_event = _app.registerCustomEvent(EVENT_ID)
        _event_handler = ScriptCustomEventHandler()
        _custom_event.add(_event_handler)

        # Start polling thread
        _polling_active = True
        _polling_thread = threading.Thread(target=_polling_loop, daemon=True)
        _polling_thread.start()

        # Brief banner
        _ui.messageBox(
            "ClaudeBridge started.\n\n"
            f"Watching: {QUEUE_DIR}\n"
            f"Logs:     {LOGS_DIR}\n"
            f"Done:     {DONE_DIR}"
        )

    except Exception:
        if _ui:
            _ui.messageBox("ClaudeBridge run() failed:\n" + traceback.format_exc())


def stop(context):
    """Called by Fusion when the AddIn is stopped or Fusion quits."""
    global _polling_active, _custom_event, _event_handler
    try:
        _polling_active = False
        if _custom_event and _event_handler:
            try:
                _custom_event.remove(_event_handler)
            except Exception:
                pass
        if _app:
            try:
                _app.unregisterCustomEvent(EVENT_ID)
            except Exception:
                pass
    except Exception:
        if _ui:
            _ui.messageBox("ClaudeBridge stop() failed:\n" + traceback.format_exc())
