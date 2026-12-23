---
on:
  schedule:
    - cron: "17 6 * * 1"
  workflow_dispatch:
permissions:
  contents: read
  pull-requests: read
  copilot-requests: write
engine: copilot
tools:
  bash: true
  github:
    toolsets: [pull_requests]
safe-outputs:
  create-pull-request:
    title-prefix: "[weekly-architecture] "
    draft: true
    max: 1
    allowed-files:
      - "dht_pi/*.py"
      - "tests/*.py"
---

# Weekly architecture review

Review dht_pi/sensor.py, sensors.py, reading.py and __init__.py against README.md
and the native driver contract. Look for duplicated validation, inconsistent
retry logic, unclear boundaries between GPIO access and pure data handling,
and coupling that prevents hardware-free tests. Rank concrete findings by
benefit, evidence, and regression risk. Record a short review in the run output.

List open PRs including drafts. If lookup fails, a [weekly-architecture] PR
is open, or no worthwhile low-risk change exists, report why and stop.
Avoid duplicating other active or previously rejected changes.

Implement only the strongest single behavior-preserving improvement.
Limit the diff to three Python files and 120 changed lines including tests.
Preserve both public APIs, tuple ordering, exceptions, retry semantics,
sensor constants, hardware timing, dependencies and packaging. No unrelated
cleanup. Never access GPIO. Use a fake dht_pi.Raspberry_Pi_Driver in tests.

Add or extend a focused unittest that characterizes existing behavior before
refactoring. Run python3 -m unittest discover -s tests -v before and after,
and python3 -m compileall -q dht_pi tests after. Inspect git diff and check
for unintended files. If tests fail, none run, or hardware is needed to
verify the change, stop without a PR. Otherwise open one draft PR explaining
the evidence, single change, actual test results and hardware limitations.
