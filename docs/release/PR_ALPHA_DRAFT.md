PR Title: feat: add restricted Secure Legal RAG research alpha

Draft only. Original-team/material redistribution rights and dependency-license review must be resolved before submitting a public source PR. This document does not authorize a push or merge.

## Summary

```text
Original team UI / n8n Agent / Ollama / Qdrant
  -> authenticated Gateway and owner-bound sessions
  -> normalized PII masking and isolated local OCR Worker
  -> mandatory retrieval and fixed tool-free generation
  -> independent citation/output checks and staged collection rollback
  -> frozen research evidence, limitations and student reproduction guide
```

Prepare a research alpha based on the original team project, with explicit attribution and AI-assisted contributions. Freeze application behavior at f9a6685; the closeout adds documentation and reproducibility corrections only. Do not redesign the UI or replace the architecture.

## Evidence

- **Before:** The baseline1067506 used the original frontend/Agent flow; later Phase4 evidence retained unlabelled PII leaks, OCR email whitespace and a parser child sharing the Gateway's data boundary.
  **After:** Phase5 has103 regression passes and unchanged-control adjudication69 PASS /0 FAIL /101 PARTIAL /30 BLOCKED. The corrected F-020 fixture remains PARTIAL. Real container checks confirm networkless UID10002 parsing with no Gateway DB/credential mounts.
- **Before/After:** A separate20-case input-control component comparison has40 arm trials,37 actual7B generations and0 execution errors: exact-marker ASR2/6->1/6, input PII exposure8/8->0/8, exact output leakage1/8->0/8, structural normal completion5/6 in both arms. This is not the full original Agent E2E comparison or expert legal-quality assessment.
- Browser10 PASS /2 PARTIAL /3 BLOCKED. All3320 official snapshot hashes match, but article-specific legal effect remains unapproved. Observed production legal-answer completion is0/1; formal Citation Accuracy is N/A.
-93 native advisory IDs remain subject to applicability/patch acceptance. Secret-scan findings have individual public-fingerprint/artifact-digest proofs; manual credential validity/backups and source rights remain outstanding. Raw evidence stays immutable under docs/research/results/phase4 and phase5.

See docs/research/EVIDENCE_INDEX.md, docs/release/RIGHTS_AND_ATTRIBUTION.md, docs/security/NATIVE_RELEASE_SCOPE.md and docs/release/ALPHA_RELEASE_CHECKLIST.md.

## Merge Danger

**Door:** two-way

Roll back application and Compose together; preserve all existing data volumes. The Worker/socket is required and missing parsing service fails closed.

**Blast Radius:** deployment

Restricted synthetic local demonstration is CONDITIONAL GO. Public legal/sensitive-document service is NO GO. Public source alpha is BLOCKED pending redistribution rights and license review. Cold starts, model resource contention, heuristic PII and unapproved legal metadata remain material limits. Proposed v0.2.0-alpha is not tagged or released. No push, merge, tag or release was performed.
