# Google Colab Plugin for Google Antigravity

A lightweight, credit-conscious plugin for **Google Antigravity** (App 2.0, CLI, and IDE) that adds a `/google-colab` slash-command skill and wires up official Google Colab tooling:

- **Live Browser Notebooks (`colab-mcp`)** via [`googlecolab/colab-mcp`](https://github.com/googlecolab/colab-mcp) -- connects Antigravity directly to an active Google Colab tab in your browser over a local WebSocket proxy.
- **Headless Remote Runtimes (`colab` CLI)** via [`googlecolab/google-colab-cli`](https://github.com/googlecolab/google-colab-cli) -- provisions and controls CPU, GPU (`T4`, `L4`, `G4`, `H100`, `A100`), and TPU (`v5e1`, `v6e1`) runtimes from the terminal (`colab new`, `exec`, `run`, `ssh`, `upload`, `download`, `sessions`, `usage`, `stop`).
- **Google Drive `.ipynb` Management (`gdrive`)** -- works seamlessly alongside Antigravity's official Google Drive plugin to search, upload, download, and update Colab notebooks (`application/vnd.google.colaboratory`).
- **Zero-Credit Preflight Script** (`scripts/colab_preflight.py`) -- checks installed binaries, cached OS keyring / ADC credentials, and local session metadata in under a second without blocking on interactive prompts or allocating a VM.

---

## Repository Layout

```text
antigravity-google-colab/
├── plugin.json                              # Antigravity plugin manifest
├── mcp_config.json                          # Portable uvx stdio config for colab-mcp
├── README.md                                # Documentation & setup guide
├── LICENSE                                  # Apache-2.0 license
├── assets/
│   └── logo.svg                             # 128x128 light/dark-safe plugin icon
└── skills/
    └── google-colab/
        ├── SKILL.md                         # /google-colab skill instructions & guardrails
        └── scripts/
            └── colab_preflight.py           # Read-only preflight check script
```

---

## Prerequisites

1. **Google Antigravity** (Antigravity 2.0 App, `agy` CLI, or Antigravity IDE).
2. **[`uv`](https://docs.astral.sh/uv/getting-started/installation/)** (provides both `uv` and `uvx`, used to launch `colab-mcp` with Python 3.13 automatically and install `google-colab-cli`):
   - **Windows (PowerShell):**
     ```powershell
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```
   - **macOS / Linux:**
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh
     ```
3. **Official Google Colab CLI** (for headless remote runtimes, script runs, and `colab usage` checks):
   ```bash
   uv tool install google-colab-cli
   ```
   Verify installation:
   ```bash
   colab version
   ```
4. *(Optional)* **Pre-install `colab-mcp`** if you want instant startup without `uvx` resolving from cache:
   ```bash
   uv tool install --python 3.13 git+https://github.com/googlecolab/colab-mcp
   ```
5. *(Optional)* **Google Drive plugin (`gdrive`)** from the Antigravity Marketplace if you want to search, upload, and update `.ipynb` notebooks directly in Google Drive.

---

## Installation

### Option 1: Install directly from GitHub with `agy` CLI (Recommended)

```bash
agy plugin install https://github.com/keanuuuoo/antigravity-google-colab
```

Verify installation:

```bash
agy plugin list
```

### Option 2: Manual Installation (Antigravity 2.0 App / IDE / CLI)

Clone this repository directly into your global Antigravity plugins folder:

- **Windows (PowerShell):**
  ```powershell
  git clone https://github.com/keanuuuoo/antigravity-google-colab.git "$env:USERPROFILE\.gemini\config\plugins\google-colab"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/keanuuuoo/antigravity-google-colab.git ~/.gemini/config/plugins/google-colab
  ```

For workspace-only installation, clone into `<your-project>/.agents/plugins/google-colab` instead.

> **Tip:** After installing manually while Antigravity 2.0 App is already open, open **Customizations > Installed** (or start a new chat) to verify **Google Colab** is enabled and its `google-colab_colab-mcp` MCP server shows as ready.

---

## Usage

### Invoke via Slash Command (`/`)

Type `/google-colab` (or start typing `/colab`) in the Antigravity chat input:

```text
/google-colab Connect to my open Colab browser notebook and inspect cell outputs
```

```text
/google-colab Check my active Colab sessions and compute unit balance without creating a VM
```

```text
/google-colab Run train_small.py on a T4 GPU, download outputs/metrics.json, and stop the VM
```

```text
/google-colab Upload analysis.ipynb to Google Drive as a Colab notebook
```

### Three Built-in Execution Modes

| Mode | Powered By | Best For | Auth Required |
| --- | --- | --- | --- |
| **Path A: Live Browser Notebook** | `colab-mcp` MCP server | Interactive cell editing and execution inside a Colab browser tab | Existing browser Google sign-in |
| **Path B: Headless Remote Runtime** | `colab` CLI (`google-colab-cli`) | Running local `.py`/`.ipynb` files, shell commands, GPU/TPU batch jobs | One-time OAuth2 copy-paste login (cached in OS keyring) or `gcloud` ADC |
| **Path C: Drive `.ipynb` Files** | Antigravity `gdrive` plugin | Searching, downloading, uploading, and updating `.ipynb` files in Drive | Antigravity Google Drive plugin sign-in |

---

## First-Time Authentication

### 1. Browser Mode (`colab-mcp`)
No separate CLI login is needed. When the agent calls `open_colab_browser_connection`, your browser opens a Colab page (`https://colab.research.google.com/notebooks/empty.ipynb#mcpProxyToken=...`) using your existing Google browser session and bridges it back to Antigravity over localhost WebSocket.

### 2. Headless CLI Mode (`colab`)
The default auth strategy is `--auth=oauth2`, which caches your token in the OS keyring (Windows Credential Manager, macOS Keychain, or Linux SecretService):

```bash
colab sessions
```

On first run, `colab` prints a Google authorization URL. Open it in your browser, approve access, and paste the authorization code back into the terminal.

Alternatively, if you prefer Google Cloud Application Default Credentials (`--auth=adc`):

```bash
gcloud auth application-default login \
  --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
```

> **Note:** Do not confuse `colab auth` with CLI sign-in. `colab auth` injects GCP credentials *inside* a running VM kernel (e.g., for BigQuery/GCS); CLI sign-in happens automatically on your first `colab sessions` call or via `gcloud` ADC above.

---

## Credit & Compute-Unit Guardrails

The `/google-colab` skill is designed to avoid burning Colab compute units or Antigravity context tokens unnecessarily:

- **Preflight first:** Runs `python scripts/colab_preflight.py --live` before taking action to check installed binaries and cached credentials without hanging on OAuth or allocating a VM.
- **CPU by default:** Never passes `--gpu` or `--tpu` unless you explicitly ask for an accelerator.
- **Reuses active runtimes:** Checks `colab sessions` before `colab new` so duplicate billable VMs are not created.
- **Prevents the A100 fallback trap:** Strictly validates `--gpu` (`T4`, `L4`, `G4`, `H100`, `A100`) and `--tpu` (`v5e1`, `v6e1`), because unrecognized GPU strings silently fall back to `A100` in `google-colab-cli`.
- **Automatic cleanup:** Prefers ephemeral `colab run` (which tears down the VM even if the script fails) and explicitly calls `colab stop -s <name>` after `colab new` sessions.

---

## Development & Validation

Run Antigravity's built-in strict plugin validator on a local checkout:

```bash
agy plugin validate --strict .
```

Run the read-only preflight script directly:

```bash
python skills/google-colab/scripts/colab_preflight.py --live
```

---

## Troubleshooting

- **`/google-colab` does not appear in the `/` menu:** Start a new conversation (or in Antigravity CLI run `/skills reload`) and confirm `agy plugin list` shows `google-colab (enabled)`.
- **`google-colab_colab-mcp` fails to start:** Verify `uvx --version` works on your system `PATH` and that `uvx --quiet --python 3.13 git+https://github.com/googlecolab/colab-mcp --help` runs cleanly. If your network blocks GitHub downloads at runtime, pre-install with `uv tool install --python 3.13 git+https://github.com/googlecolab/colab-mcp` and set `"command": "colab-mcp"` with `"args": []` in `mcp_config.json`.
- **Dynamic browser tools do not refresh after connecting:** `colab-mcp` relies on MCP `notifications/tools/list_changed`. If your client does not hot-reload dynamically added tools mid-session, the skill automatically falls back to `colab` CLI (Path B) or `gdrive` (Path C).
- **Windows `colab` CLI note:** `google-colab-cli >= 0.8.0` runs natively on Windows (including Windows Credential Manager and OpenSSH `colab ssh` support). Always run `colab_preflight.py` first if unsure whether credentials are cached.

---

## Credits & Upstream Projects

This plugin packages and integrates official open-source Google Colab tooling for Google Antigravity:

- [`googlecolab/colab-mcp`](https://github.com/googlecolab/colab-mcp) (Apache-2.0)
- [`googlecolab/google-colab-cli`](https://github.com/googlecolab/google-colab-cli) (Apache-2.0)

## License

Copyright 2026 [keanuuuoo](https://github.com/keanuuuoo). Licensed under the [Apache License 2.0](LICENSE).

Reuse, modification, and redistribution are permitted provided that the copyright notice and [NOTICE](NOTICE) attribution are preserved in all copies and derivative works.
