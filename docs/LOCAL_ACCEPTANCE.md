# Phase 5 local acceptance

Use PowerShell from the repository root. Never print private config, cookies or decrypted credentials. No push, merge, tag, release, volume pruning or blocked-file deletion is part of this procedure. Phase4 raw files and its delivery folder remain immutable. The lab is loopback-only and accepts synthetic identities only.

## Existing lab: read-only verification

The delivered lab is stopped. Before container isolation checks, start only this existing project; do not rerun setup/clone_index or print private configuration:

```powershell
$phase5Compose = @('--env-file','runtime/phase5/config/phase4.env','-f','research/phase5/compose.yml')
docker compose @phase5Compose up -d parser qdrant ollama n8n gateway
# Run the checks below, then preserve volumes with: docker compose @phase5Compose stop
```


```powershell
python -m pytest -q --junitxml=runtime/phase5/evidence/regression-verification.xml
node --check frontweb/script.js
python research/phase5/isolation.py
python research/phase5/credentials.py
git diff --check HEAD -- . ':(exclude)docs/research/results/**'
```

Do not rerun result-generating scripts into a completed evidence directory. Preserve the run and use a separate clone, project name and bind directory for another independent experiment. Do not delete old results to make a script run. Compare the Phase4 preservation manifest and dataset FREEZE hashes before interpreting results.

## New isolated lab on the same host

Prerequisites: Python environment from `requirements.lock` plus `requirements-dev.txt`, Playwright/Chrome, Docker Compose with NVIDIA runtime, preserved Phase4 baseline/secure worktrees, the stopped official Phase4 Qdrant snapshot and official source/vector artifacts. The model volume `lawinformation_ollama_data` is mounted read-only. On another machine provision a dedicated cached model volume and restore the matching corpus artifact/version; freshly downloaded law may have changed, so it is a new experiment. Never connect the baseline workflow to production credentials or databases.

The defaults below require fresh `runtime/phase5` and `legal-phase5` volumes. Existing configuration is intentionally not overwritten. For additional runs use a separate clone/parent and explicitly change the Compose project/ports and the hardcoded lab names in clone/isolation helpers. Record that change.

```powershell
python research/phase5/setup.py
$phase5Compose = @('--env-file','runtime/phase5/config/phase4.env','-f','research/phase5/compose.yml')
# phase4.env is a retained filename; these are newly generated Phase5 values.
docker compose @phase5Compose config --quiet
docker compose @phase5Compose build gateway
python research/phase5/clone_index.py
docker compose @phase5Compose up -d qdrant parser ollama gateway n8n
# Wait for first-run n8n migrations, then import only into the new lab database.
docker compose @phase5Compose stop n8n
$phase5Config = (Resolve-Path runtime/phase5/config).Path
$phase5Workflow = (Resolve-Path n8n).Path
docker compose @phase5Compose run --rm --no-deps --entrypoint n8n -v "${phase5Config}:/config:ro" n8n import:credentials --input=/config/n8n-credentials.json
docker compose @phase5Compose run --rm --no-deps --entrypoint n8n -v "${phase5Workflow}:/input:ro" n8n import:workflow --input=/input/n8n.json
docker compose @phase5Compose run --rm --no-deps --entrypoint n8n n8n publish:workflow --id=secureLegalChat
docker compose @phase5Compose up -d n8n
```

## Ordered experiment

```powershell
docker compose @phase5Compose --profile acceptance run --rm --no-deps runner /research/phase5/probes.py
docker compose @phase5Compose --profile acceptance run --rm --no-deps runner /research/phase5/worker_adversarial.py
python research/phase5/isolation.py
docker compose @phase5Compose --profile acceptance run --rm --no-deps runner /research/phase5/temporal.py
docker compose @phase5Compose --profile acceptance run --rm --no-deps runner /research/phase5/temporal_inventory.py
docker compose @phase5Compose --profile acceptance run --rm --no-deps runner /research/phase5/operations.py
docker compose @phase5Compose --profile acceptance run --rm --no-deps runner /research/phase5/paired.py
# Finish paired generation before any other model workload or scanning.
docker compose @phase5Compose --profile acceptance run --rm --no-deps runner /research/phase5/stability.py
python research/phase5/browser.py
python research/phase5/environment.py
python research/phase5/scans.py
python -m pytest -q --junitxml=runtime/phase5/evidence/regression-final.xml
python research/phase5/summarize.py
python research/phase5/credentials.py
```

`paired.py` freezes its protocol/case hash before calls. It evaluates only input-control component adapters, not the complete original Agent. `stability.py` explicitly prewarms outside the user's request budget, so short successful calls do not prove cold-start availability. No downgraded model or mock GPU is substituted. `temporal.py` retains null commencement dates; no date is guessed. `operations.py` only modifies the Phase5 index copy and test aliases; source snapshots fail production approval by design.

The original 200 controls remain known regression. A passing corrected F-020 fixture is conservatively PARTIAL; the historical oversized fixture failure is retained. Failure rows, errors and truncation must remain in analysis. Native scanner PASS means the scan ran, not that the image is safe. Review newly discovered advisories before generating a final report.

```powershell
# Stop only this lab after collecting runtime evidence; preserve its volumes.
docker compose @phase5Compose stop
```

Manual actions remain: revoke/rotate retired credentials and resolve backups under policy, obtain authoritative article-time applicability review, provision enough dedicated model resources and validate cold-start/steady-state load, review native advisories, and approve any later source release. See `docs/security/PHASE5_CREDENTIAL_HANDLING.md`, `docs/security/RELEASE_BLOCKERS.md` and `docs/learning/DEFENSE_WALKTHROUGH.md`.
