# Changelog

## Unreleased — local demo entry and question submission (2026-12-02)

- Add an opt-in loopback-only demo entry that creates an isolated non-admin browser session without entering credentials; retain normal account login by default.
- Preserve shortcuts after loading a new conversation and use questions covered by the reviewed starter corpus.
- Keep unsent input when login is required or expires and focus the appropriate entry control.
- Cover manual send, Enter, shortcut submission, demo isolation, request origin and logout in regression tests.

## Unreleased — reviewed legal QA and security fixes (2026-12-02)

- Bind the starter Labor Standards Act articles30/36/38 to current official text hashes and explicit commencement evidence; retain six-law coverage, collection shrinkage and fail-closed citation checks.
- Confirm three real qwen2.5:7b legal answers through Gateway, embedding, Qdrant and n8n; retain the earlier Phase5 result separately.
- Preserve legal nouns during PII masking while retaining labelled-name redaction.
- Discard stale frontend responses after logout and preserve mobile sidebar actions during delayed history requests.
- Gate full Git-history Gitleaks scanning on individual evidence for the19 historical false positives; reject new findings.
- Keep original Phase4/5 data and test standards unchanged.

## Unreleased — Phase 5 closeout / feature freeze

- Freeze application behavior at f9a6685; make documentation and reproducibility corrections only.
- Add seven-claim evidence mapping, user reproduction records, a code-grounded learning path and a five-minute synthetic local demo.
- Declare observed production legal-answer completion 0/1 and preserve all Phase4/5 measurements and limitations.
- Block public source alpha pending original-team/material rights and dependency-license review; keep local demo conditional and public service NO GO.
- Classify all93 native advisories by source/local/public scope without equating scanner severity with exploitation.
- Prepare PR/release-note/manual-checklist drafts only; no push, merge, tag or release.

## Unreleased — Phase 5 security convergence (proposed v0.2.0-alpha)

- Redact observed unlabelled synthetic PII and Unicode/OCR variants using a normalized matching view while preserving original text outside matched spans.
- Move production PDF/image/OCR parsing to a separate non-root, networkless, read-only Worker with no Gateway database or credential mounts; fail closed without a local fallback.
- Bound model pipeline concurrency, loaded models and n8n executions; preserve real cold-start and memory limitations.
- Re-run the unchanged 200 controls, retain historical failures and fixture errata, and add separate real-model, browser, temporal metadata and isolation evidence.
- Track every prior non-PASS probe, browser gap and native advisory; keep current-law approval and full original Agent comparison incomplete where evidence is insufficient.
- Add reproducible instructions and a five-mechanism student walkthrough. No push, tag, merge or release is authorized in this step.

## Unreleased — Phase 4 acceptance (proposed v0.2.0-alpha)

- Fix valid single-frame JPEG uploads rejected because Pillow JPEG objects lack `n_frames`; preserve the failing frozen-version evidence and add a regression test.
- Freeze 200 synthetic research cases with separate development/holdout files, SHA-256 hashes and explicit fixture/scoring errata; do not tune injection or PII rules against holdout.
- Add isolated official six-law snapshot/index audits, real qwen2.5:7b GPU measurements, repeated component adapter experiments, native risk triage and browser acceptance tooling.
- Keep current-law citation acceptance blocked until article commencement metadata is reviewed; distinguish component ablation from a full original Agent comparison.
- Prepare release gates, anonymized raw evidence and a PR draft. No tag, push, merge or release is performed; restricted research demonstration remains conditional.

## Secure Legal RAG research branch

- Preserve baseline audit and original course contribution history at 1067506.
- Add a same-origin Python gateway with individual authentication, owner-bound sessions, admin authorization, bounded requests, structured events and TTL memory.
- Replace third-party OCR with limited local document processing and Tesseract; add configurable injection detection and PII redaction.
- Enforce retrieval before legal generation and verify citations independently of the model.
- Replace delete-first ingestion with operator-reviewed structural ingestion, staged collections, alias switching and rollback.
- Restrict default network exposure, pin images/dependencies and add reproducible security tests and learning notes.
- Document remaining official-data, model-evaluation and deployment limitations without fabricated results.
