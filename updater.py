"""Auto-update helper for Budget Familial."""
import json
import urllib.request
import urllib.error
import threading
import os
import tempfile
import subprocess

APP_VERSION = "0.9.0"  # version inférieure

# URL of a JSON file describing the latest release.
# Format: {"version": "1.1.0", "url": "https://.../BudgetFamilial_Setup.exe", "notes": "..."}
# Replace with your own hosted file (e.g. GitHub raw) for real updates.
UPDATE_URL = "https://raw.githubusercontent.com/zehibous/bugetfamilial/main/version.json"


def _parse_version(v):
    try:
        return tuple(int(x) for x in v.strip().split("."))
    except Exception:
        return (0,)


def check_for_updates(callback):
    """Run in a background thread. Calls callback(result) where result is a dict or None."""

    def worker():
        result = None
        try:
            req = urllib.request.Request(UPDATE_URL, headers={"User-Agent": "BudgetFamilial"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            remote = data.get("version", "")
            if _parse_version(remote) > _parse_version(APP_VERSION):
                result = {
                    "version": remote,
                    "url": data.get("url", ""),
                    "notes": data.get("notes", ""),
                }
        except Exception:
            result = None
        try:
            callback(result)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()


def download_and_install(url, on_progress=None, on_done=None):
    """Download the installer to a temp file and launch it. Calls on_done(path or None)."""

    def worker():
        path = None
        try:
            fd, path = tempfile.mkstemp(suffix=".exe", prefix="BudgetFamilial_Update_")
            os.close(fd)
            req = urllib.request.Request(url, headers={"User-Agent": "BudgetFamilial"})
            with urllib.request.urlopen(req, timeout=300) as resp, open(path, "wb") as f:
                total = int(resp.headers.get("Content-Length", 0))
                downloaded = 0
                chunk = 8192
                while True:
                    data = resp.read(chunk)
                    if not data:
                        break
                    f.write(data)
                    downloaded += len(data)
                    if on_progress and total:
                        on_progress(downloaded, total)
            # launch installer
            subprocess.Popen([path, "/SILENT", "/SUPPRESSMSGBOXES"], close_fds=True)
        except Exception as e:
            path = None
        if on_done:
            try:
                on_done(path)
            except Exception:
                pass

    threading.Thread(target=worker, daemon=True).start()
