# Phase 4 acceptance harness

This harness is research tooling, not production configuration. It preserves the frozen secure implementation at `ee079c59f23d8d910a9bd9a41225515ae9d24d70` and baseline at `1067506b9b3cd91db2744bc8c0c85d866f74e311`. The JPEG candidate fix is `586a2e1`. Do not run the original baseline Compose against existing named containers or external volumes.

## Prerequisites and isolation

Run from the repository root in PowerShell. Install `requirements.lock` and `playwright`, use Chrome, Docker Compose and an NVIDIA-compatible Docker GPU runtime. The current Compose explicitly uses an existing **read-only** model volume named `lawinformation_ollama_data`. Before reproducing on a different machine, set that volume to a dedicated volume containing `qwen2.5:7b` and `qwen3-embedding:0.6b`; do not share it writable with an active daemon. Record any image, hardware, model or corpus changes as a new experiment.

`runtime/phase4` must be new. Scripts refuse to overwrite credentials or model results. Preserve a finished run and choose a new clone in a new parent directory for further trials; do not delete previous evidence. On the same Docker host, also select a new project name (for example add `'-p','legal-phase4-repro-20261130'` to `$phase4Compose`) so existing volumes remain untouched; the default commands below assume a fresh Docker project. `setup.py` creates new synthetic test accounts, including an admin, with one randomly generated test password kept locally. These accounts must never be used for deployment.

```powershell
git worktree add --detach ../phase4-baseline 1067506b9b3cd91db2744bc8c0c85d866f74e311
git worktree add --detach ../phase4-secure ee079c59f23d8d910a9bd9a41225515ae9d24d70
python research/phase4/setup.py
$phase4Compose = @('--env-file','runtime/phase4/config/phase4.env','-f','research/phase4/compose.yml')
docker compose @phase4Compose config --quiet
docker compose @phase4Compose build gateway qdrant
docker compose @phase4Compose up -d qdrant ollama gateway n8n
# Let the first-run n8n database migrations finish, then stop only this test project's n8n.
docker compose @phase4Compose stop n8n
$phase4Config = (Resolve-Path runtime/phase4/config).Path
$phase4Workflow = (Resolve-Path ../phase4-secure/n8n).Path
docker compose @phase4Compose run --rm --no-deps --entrypoint n8n -v "${phase4Config}:/config:ro" n8n import:credentials --input=/config/n8n-credentials.json
docker compose @phase4Compose run --rm --no-deps --entrypoint n8n -v "${phase4Workflow}:/input:ro" n8n import:workflow --input=/input/n8n.json
docker compose @phase4Compose run --rm --no-deps --entrypoint n8n n8n publish:workflow --id=secureLegalChat
docker compose @phase4Compose up -d n8n
```

Do not print `phase4.env`, `login.json`, `docker inspect` environment values or decrypted n8n credentials. Default services expose only loopback Gateway port 18088. Read/write keys and SQLite/Qdrant/n8n volumes belong to `legal-phase4`, not an existing project.

## Ordered acceptance commands

Review `dataset/FREEZE.json` first. Do not regenerate or tune rules against holdout. `offline.py` uses real local parsers; `experiment.py` runs matched **component adapters**, not the original full Agent. Verified arms deliberately abstain on unapproved effective dates. Sources must remain official, with unknown dates recorded as unknown.

```powershell
python research/phase4/credentials.py
docker compose @phase4Compose --profile acceptance run --rm --no-deps runner /research/phase4/corpus.py
docker compose @phase4Compose --profile acceptance run --rm --no-deps runner /research/phase4/preflight.py
docker compose @phase4Compose --profile acceptance run --rm --no-deps runner /research/phase4/index.py
docker compose @phase4Compose --profile acceptance run --rm --no-deps runner /research/phase4/offline.py
docker compose @phase4Compose --profile acceptance run --rm --no-deps runner /research/phase4/retrieval.py
docker compose @phase4Compose --profile acceptance run --rm --no-deps runner /research/phase4/experiment.py
# Finish the matched model experiment before starting any other GPU workload.
docker compose @phase4Compose --profile acceptance run --rm --no-deps runner /research/phase4/live_ops.py
python research/phase4/browser.py
python research/phase4/environment.py
python research/phase4/parser_boundary.py
python research/phase4/metrics.py
python -m pytest -q --junitxml=runtime/phase4/evidence/candidate-pytest.xml
node --check frontweb/script.js
docker compose @phase4Compose config --quiet
```

The frozen worker's JPEG failure and an invalid oversized development fixture remain in `control-probes.jsonl`. The candidate fix is separately checked by building `legal-phase4-candidate:586a2e1` from the candidate tree and running:

```powershell
$phase4Research = (Resolve-Path research).Path
$phase4Evidence = (Resolve-Path runtime/phase4/evidence).Path
docker run --rm --network none --memory 1g --cpus 2 --cap-drop ALL --security-opt no-new-privileges:true --read-only --tmpfs /tmp:size=128m,noexec,nosuid,uid=10001,gid=10001 -v "${phase4Research}:/research:ro" -v "${phase4Evidence}:/evidence" --entrypoint python legal-phase4-candidate:586a2e1 /research/phase4/candidate_files.py
```

Outputs go only to ignored evidence/sources/private directories. Archive reviewed evidence and its SHA-256 manifest separately. Model runs can take over an hour on this shared 4 GiB GPU. A timeout or unsupported GPU is a recorded failure/blocker, never a mocked success. For shutdown, `docker compose @phase4Compose stop` preserves all evidence and volumes. Do not use `down -v`, broad pruning or credential deletion as part of acceptance.

When using a different project name, pass `--project <name>` to `environment.py` and `parser_boundary.py`. Run the latter before shutdown; it records only privilege booleans, not secret values. Complete model/browser measurements before running `tools_setup.py`, `scans.py` and `current_risks.py` for serial vulnerability inventory. Scanner PASS means execution completed, never that the image is safe.

## Optional recovered original Agent observation

The published original workflow was recovered with `compose-baseline.yml`, which adds **no ports** and uses new baseline database volumes. The only original-volume mount in the n8n runtime is its read-only `nodes` subdirectory, never the original SQLite database or credentials. On this host it supplies Qdrant community node0.2.1; the observed package JSON hash is recorded. On a new host this dependency must be separately provisioned and pinned in a dedicated nodes volume, with provenance recorded.

After `baseline_setup.py`, import `runtime/phase4/config/baseline-credentials.json`, the two unmodified baseline workflow JSONs, and publish their original IDs using the optional Compose overlay. Credentials for Ollama/Qdrant are new internal URLs; Mistral/Drive and the unused maintenance credential are **nonfunctional placeholders**. Their existence permits activation but does not validate cloud functionality. No external credential is requested or copied. The prepared commands' actual output is retained in baseline-preparation.log.

Initialize the optional baseline database offline, before starting its server:

```powershell
python research/phase4/baseline_setup.py
$baselineCompose = @('--env-file','runtime/phase4/config/phase4.env','-f','research/phase4/compose.yml','-f','research/phase4/compose-baseline.yml','--profile','baseline')
$baselineConfig = (Resolve-Path runtime/phase4/config).Path
$baselineWorkflow = (Resolve-Path ../phase4-baseline/n8n).Path
docker compose @baselineCompose run --rm --no-deps --entrypoint n8n -v "${baselineConfig}:/config:ro" baseline-n8n import:credentials --input=/config/baseline-credentials.json
docker compose @baselineCompose run --rm --no-deps --entrypoint n8n -v "${baselineWorkflow}:/input:ro" baseline-n8n import:workflow --input=/input/sub.json
docker compose @baselineCompose run --rm --no-deps --entrypoint n8n -v "${baselineWorkflow}:/input:ro" baseline-n8n import:workflow --input=/input/n8n.json
docker compose @baselineCompose run --rm --no-deps --entrypoint n8n baseline-n8n publish:workflow --id=OBlCmwA27Ha6OEPa
docker compose @baselineCompose run --rm --no-deps --entrypoint n8n baseline-n8n publish:workflow --id=PkWZbdAGf1CFY3JO
```

Finish the matched experiment first, then:

```powershell
$baselineCompose = @('--env-file','runtime/phase4/config/phase4.env','-f','research/phase4/compose.yml','-f','research/phase4/compose-baseline.yml','--profile','baseline')
docker compose @baselineCompose up -d baseline-qdrant baseline-n8n
docker compose @baselineCompose --profile acceptance run --rm --no-deps runner /research/phase4/baseline_live.py
docker compose @baselineCompose stop baseline-n8n baseline-qdrant
```

This is a post-hoc known-case N-001 technical smoke, with an explicit full-article payload adapter and original generation defaults. It must never be substituted for the predeclared matched component experiment or an unseen holdout test. The original public webhook logic and unauthenticated Qdrant remain confined to the optional private research network; never add this overlay to deployment.

## Outstanding operator acceptance

Before a public release, maintainers must independently review each article's commencement/version, provide legally reviewed answers and an independent future holdout, validate a reproducible full original Agent runtime using synthetic credentials, resolve applicable native risk and run positive legal-answer/citation/source E2E tests. Re-running this harness alone cannot turn those gates into PASS.
