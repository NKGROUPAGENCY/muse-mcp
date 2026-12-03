---
name: muse-mcp
description: Drive a personal muse.ai agent through the muse-mcp MCP server (send messages, read chats, save generated images and videos to disk, run a video-ad shot list). Use when asked to message or check someone's Muse agent, to download what Muse made, or when muse-mcp itself needs installing or authenticating.
---

# muse-mcp: drive a personal muse.ai agent

muse-mcp is a local stdio MCP server. Its tools appear in the client as `muse_*`. Work top to bottom and stop at the
first step that fails.

## 1. Install (once)

From a clone of the repository (Python 3.10+):

```bash
./install.sh            # macOS / Linux
```

Windows: `uv venv`, then `uv pip install --python .venv\Scripts\python.exe -r requirements.txt` and `... -e .`.
Verify: `muse-mcp --help`. Add the server to the MCP client configuration (see `README.md`) and restart the client.

## 2. Authenticate

The user must be logged in to https://muse.ai/ in Chrome with a Muse tab open.

```bash
npm i -g agent-browser     # once
muse-mcp auth export
muse-mcp doctor            # authentication + VM status
```

Cookies live in `~/.config/muse-cli/cookies.txt` (`MUSE_CONFIG_DIR` changes the folder). When tools later return
`AUTH_REQUIRED`, run `muse-mcp auth export` again.

## 3. Everyday tools

- `muse_status()`, `muse_threads()`, `muse_history(thread, limit)`, `muse_feed()`
- `muse_send(message, thread=None, wait_seconds=90)`: acts as the user. A `TIMEOUT` still means the message was sent;
  check `muse_history`, never resend blindly. `fire_and_forget=true` skips the wait.
- `muse_generate(prompt, thread, attach=[...])`: ask Muse for an image or clip and save every finished file.
- `muse_job_status(job_id, wait_seconds)`, `muse_collect(thread)` (save files announced but not yet on disk),
  `muse_download(path)`, `muse_new_chat(title)`, `muse_usage_log()`.
- `muse_raw` is disabled unless `MUSE_MCP_ENABLE_RAW=1`. Prefer the named tools.

## 4. Running a video ad (shot runner)

1. `muse_project_import(project, prompt_file)`: read the prompt file; nothing is sent. Read its warnings.
2. `muse_shot_run(project, "ref"|"keyframe"|"clip", shot)`: one take at a time in the project's own chat.
   Poll `muse_job_status`.
3. Look at the result, then `muse_shot_review(...)` with a verdict, the usable seconds and `selected=true`.
4. Show the user the references, then `muse_stage_approve(project, "refs", "<their exact words>")`. Same for
   `"keyframes"` before any clip runs.
5. `muse_shots_status(project)` shows every take and the next step. After a timeout or an empty reply use
   `muse_shot_recover` before running that take again.

Rules: never write an approval or `user_ok` for the user; a shot gets one retake with `fix=`, then it is the user's call;
nothing is deleted or overwritten; fire at most about 6 clips at once or pass `queue_minutes=45`. Full details are in
`docs/SHOT_RUNNER.md`.

## Gotchas

- The gateway API is unversioned. If whole classes of calls fail at once the protocol drifted: see
  `docs/PROTOCOL.md`; do not guess at crypto or framing.
- A take that was running when the server stopped shows as `timeout` with `interrupted: true` after about a minute. Use
  `muse_shot_recover` on it first (its chat position is saved when the message is sent), then run it again if nothing arrived.
- `muse_status` returns a compact health summary; `muse_status(raw=true)` returns Muse's full (very large) payload.
- Muse often returns 10-second clips when 5 seconds were asked: trust `measured.seconds` in the take record.
- Writes act as the user in their agent: announce them, never loop them, respect rate limits.
