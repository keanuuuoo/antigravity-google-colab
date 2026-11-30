---
name: google-colab
description: >-
  Work with Google Colab notebooks and remote CPU/GPU/TPU runtimes using the
  `colab-mcp` MCP server (live browser notebooks), the `colab` CLI
  (`google-colab-cli`), and `gdrive` (Drive `.ipynb` files). Use when invoked
  with `/google-colab` or when asked to run Python, notebooks, or GPU/TPU
  workloads in Google Colab.
---

# Google Colab Skill

Operate Google Colab cleanly using already-installed official Google tools while minimizing Antigravity and Colab compute-unit consumption.

## Step 1: Zero-Credit Preflight

Run the read-only preflight script first (never allocates a VM or hangs on OAuth):

```bash
python scripts/colab_preflight.py --live
```

Use `--help` if you need options. Interpret the output to pick the lowest-cost path below.

## Step 2: Choose the Right Path

### Path A -- Live Browser Notebook (`colab-mcp`)
Best for interactive work inside a Colab browser tab using your existing browser Google session (no extra CLI OAuth needed).

1. Check the `google-colab_colab-mcp` MCP server tools in your prompt.
2. Call `open_colab_browser_connection` (via `call_mcp_tool`) to open Colab in the browser and bridge the session over WebSocket.
3. Wait for the user's browser tab to connect, then use the unlocked notebook/runtime tools.
4. **Fallback**: If Antigravity has not refreshed dynamically injected MCP tools after `notifications/tools/list_changed`, use Path B (`colab` CLI) or Path C (`gdrive`).

### Path B -- Headless Remote Runtime (`colab` CLI / `google-colab-cli`)
Best for running local `.py` scripts, `.ipynb` notebooks, or GPU/TPU workloads from the terminal.

- **Authentication (non-blocking)**:
  - Default is `--auth=oauth2` (cached in Windows Credential Manager via `keyring`). Pass `--auth=adc` before the subcommand only if `adc_credentials` is `true`.
  - If `cli_ready_without_prompt` is `false`, **do not** run `colab` synchronously (it waits on `stdin` for an auth code). Instead, run `colab sessions` in the background (`WaitMsBeforeAsync: 2000`), read the authorization URL from the task log, share it with the user, and send their pasted code via `manage_task` (`send_input`).
  - Never confuse `colab auth` (injects VM-side GCP credentials into a running kernel) with CLI login.
- **Session & execution essentials**:
  - Always check `colab sessions` before `colab new` so you reuse an existing VM instead of renting a duplicate.
  - Always name sessions with `-s <name>` (e.g., `colab new -s work`).
  - Kernel state persists across `colab exec -s <name>` calls; default remote working directory is `/content`.
  - One-shot ephemeral jobs: `colab run -s job script.py` provisions, runs, streams stdout cleanly, and automatically tears down the VM (even on error).
  - Notebooks: `colab exec -s <name> -f nb.ipynb` executes cells and saves `<basename>_output.ipynb` locally.
  - Plots: pass `--output-image path.png` to `colab exec` to capture images cleanly.
  - Shell commands: `colab ssh -s <name> -- "cmd"` (or pipe `!cmd` / `%%bash` to `colab exec -s <name>` when SSH is unavailable or busy).
  - Attach browser UI to a CLI session: `colab url -s <name> --open`.
  - Never call interactive `colab repl`, bare `colab ssh`, `colab auth`, or `colab drivemount` from an agent without a human TTY.

### Path C -- Google Drive `.ipynb` Files (`gdrive` skill)
Use the already-installed `gdrive` skill to search, download, upload, or update `.ipynb` notebooks stored in Google Drive:

- Search: `gdrive readonly search --name-contains "notebook" --type ...` or `gdrive readonly recent --max 10`
- Upload as Colab: `gdrive mutate upload local.ipynb --mime-type "application/vnd.google.colaboratory" --parent FOLDER_ID`
- Update existing ID in place: `gdrive mutate update FILE_ID local.ipynb`

## Step 3: Compute Credit & Context Guardrails

- **Default to CPU / existing runtime**: Never pass `--gpu` or `--tpu` unless the user explicitly requests an accelerator.
- **Avoid the A100 fallback trap**: Only pass valid `--gpu` (`T4`, `L4`, `G4`, `H100`, `A100`) or `--tpu` (`v5e1`, `v6e1`) values; invalid values silently fall back to `A100` in `google-colab-cli`.
- **Check balance before heavy runs**: Run `colab usage` before provisioning paid accelerators.
- **Stop VMs promptly**: Always run `colab stop -s <name>` when finished with `colab new`, or use `colab run` for auto-cleanup.
- **Keep context small**: Inspect `colab log -s <name> -n 20` on failure instead of dumping long outputs.
