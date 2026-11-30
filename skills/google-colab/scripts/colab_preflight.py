#!/usr/bin/env python3
"""Read-only preflight check for Google Colab tooling in Antigravity.

Inspects local binaries (`colab`, `colab-mcp`, `gdrive`), cached authentication
state (without triggering interactive OAuth prompts), and cached local session
metadata without allocating or touching any billable Colab VM.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any


def _find_binary(name: str, extra_candidates: list[Path]) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for candidate in extra_candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def _run_quick(cmd: list[str], timeout: float = 5.0) -> str | None:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip()
        return out if proc.returncode == 0 else None
    except Exception:
        return None


def _check_colab_keyring_token() -> bool | None:
    """Check whether google-colab-cli has a cached OAuth2 token in the OS keyring."""
    home = Path.home()
    tool_pythons = [
        home / "AppData" / "Roaming" / "uv" / "tools" / "google-colab-cli" / "Scripts" / "python.exe",
        home / ".local" / "share" / "uv" / "tools" / "google-colab-cli" / "bin" / "python",
    ]
    python_exe = next((p for p in tool_pythons if p.is_file()), None)
    if not python_exe:
        return None
    try:
        proc = subprocess.run(
            [
                str(python_exe),
                "-c",
                "import keyring; print('1' if keyring.get_password('google-colab-cli', 'oauth_token') else '0')",
            ],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip() == "1"
    except Exception:
        pass
    return None


def _check_adc() -> bool:
    if os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        if Path(os.environ["GOOGLE_APPLICATION_CREDENTIALS"]).is_file():
            return True
    appdata = os.environ.get("APPDATA")
    candidates = [
        Path.home() / ".config" / "gcloud" / "application_default_credentials.json",
    ]
    if appdata:
        candidates.append(Path(appdata) / "gcloud" / "application_default_credentials.json")
    return any(p.is_file() for p in candidates)


def _read_cached_sessions() -> dict[str, Any]:
    sessions_file = Path.home() / ".config" / "colab-cli" / "sessions.json"
    if not sessions_file.is_file():
        return {"file": str(sessions_file), "exists": False, "sessions": []}
    try:
        raw = json.loads(sessions_file.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            items = raw.get("sessions", raw)
            names = list(items.keys()) if isinstance(items, dict) else []
        else:
            names = []
        return {"file": str(sessions_file), "exists": True, "sessions": names}
    except Exception as exc:
        return {"file": str(sessions_file), "exists": True, "error": str(exc)}


def collect_status(live: bool = False) -> dict[str, Any]:
    home = Path.home()
    local_bin = home / ".local" / "bin"

    colab_bin = _find_binary(
        "colab",
        [local_bin / "colab.exe", local_bin / "colab"],
    )
    colab_mcp_bin = _find_binary(
        "colab-mcp",
        [local_bin / "colab-mcp.exe", local_bin / "colab-mcp"],
    )
    gdrive_bin = _find_binary(
        "gdrive",
        [
            home / ".gemini" / "antigravity" / "bin" / "gdrive.cmd",
            home / ".gemini" / "config" / "plugins" / "gdrive" / "skills" / "gdrive" / "scripts" / "gdrive.cmd",
            home / ".gemini" / "config" / "plugins" / "gdrive" / "skills" / "gdrive" / "scripts" / "gdrive",
        ],
    )

    colab_version = _run_quick([colab_bin, "version"]) if colab_bin else None
    keyring_token = _check_colab_keyring_token()
    legacy_token = (home / ".config" / "colab-cli" / "token.json").is_file()
    adc_present = _check_adc()
    cli_authenticated = bool(keyring_token or legacy_token or adc_present)

    status: dict[str, Any] = {
        "tools": {
            "colab_cli": {"path": colab_bin, "version": colab_version},
            "colab_mcp": {"path": colab_mcp_bin},
            "gdrive": {"path": gdrive_bin},
        },
        "auth": {
            "cli_oauth2_keyring_token": keyring_token,
            "cli_legacy_token_file": legacy_token,
            "adc_credentials": adc_present,
            "cli_ready_without_prompt": cli_authenticated,
        },
        "cached_sessions": _read_cached_sessions(),
    }

    if live:
        if colab_bin and cli_authenticated:
            auth_flag = "--auth=oauth2" if (keyring_token or legacy_token) else "--auth=adc"
            status["live_sessions"] = _run_quick(
                [colab_bin, auth_flag, "sessions"], timeout=10.0
            )
        else:
            status["live_sessions"] = "skipped (colab CLI not authenticated yet; avoids blocking on interactive login)"

    return status


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only preflight check for Google Colab tools (colab-mcp, google-colab-cli, gdrive)."
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Also query `colab sessions` if credentials are already cached.",
    )
    args = parser.parse_args()
    print(json.dumps(collect_status(live=args.live), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
