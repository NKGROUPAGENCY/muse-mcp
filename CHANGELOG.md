# Changelog

## 0.2.0

Adds two layers on top of the core tools and a test suite for them.

- **Media layer** (`muse_mcp/download.py`): `muse_download`, `muse_generate`, `muse_collect`, `muse_job_status`,
  `muse_new_chat`, `muse_usage_log`. Read-only downloads with retries and a disk check, manifest, lossless PNG for
  images, up to 6 reference attachments, one generate job per chat, `MUSE_MAX_JOBS`, usage log.
- **Shot runner** (`muse_mcp/shots.py`): `muse_project_import`, `muse_shot_run`, `muse_shot_recover`,
  `muse_shot_review`, `muse_stage_approve`, `muse_shots_status`. Prompt-file parser, `shots.json` record, approval gates,
  retake rules, recovery of late files, late-file guard (`LATE_FILE_POSSIBLE`), clip measurement.
- 112 added tests (129 in total), including whole-ad load tests against a simulated Muse.
- `muse-mcp doctor` and the other command-line commands now explain a missing cookies file (`auth error`, exit 2) instead of printing a Python traceback.
- Messages from the shot runner say "the user" instead of naming a person.
- Pillow added to the dependencies. `install.sh` now installs from the checkout it lives in.
- GitHub Actions workflow running the tests on Linux, Windows and macOS.

Known issue: a take left `running` by a server restart needs `force=true` to be run again (see `docs/SHOT_RUNNER.md`).

## 0.1.0

Core stdio server: status, threads, send, history, feed and the optional raw route tool.
