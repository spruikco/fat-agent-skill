---
name: fat-appstore
description: Run FAT App Store, the pre-submission audit for iOS and Android apps. Reads open App Review and Play messages, scans the project for every rejection we have had, and lists the live console checks.
argument-hint: "[project path]"
allowed-tools:
  - Bash
  - Read
  - Glob
  - Grep
  - Edit
  - AskUserQuestion
---

# /fat-appstore: get approved first time

1. Load `${CLAUDE_PLUGIN_ROOT}/skills/fat-appstore/SKILL.md` and the rejection log
   `${CLAUDE_PLUGIN_ROOT}/references/appstore/rejections.md`.
2. Target: `$ARGUMENTS` if it is a path, otherwise the current project. If no iOS or
   Android project is found, ask for the app's folder.
3. Read the open App Review and Play Policy status messages first (skill section 1) when
   the browser is available; otherwise ask the user whether any are open.
4. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/appstore_preflight.py" <path>`.
5. Fix blockers in the code where you can, re-run until clean, then work through the live
   checks and the iPad walk-through.
6. Any new rejection becomes a rule or a check before the fix ships (skill section 5).

If a FAT audit exists for the project (`.fat-work/`), the scan's `punchlist` entries go on
the punch list under module `appstore`. No em dashes in the report.
