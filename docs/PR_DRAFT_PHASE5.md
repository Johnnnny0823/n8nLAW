## Summary

Repair the observed PII omissions and move untrusted document parsing outside the Gateway's credential/database boundary. Keep current-law approval and full original-Agent comparison incomplete where evidence is insufficient.

```text
chat -> owner check -> fixed Unix socket -> networkless UID10002 parser
     -> injection check -> normalized-span PII redaction
     -> one model pipeline slot -> evidence validation -> generation/output verification
```

## Evidence

- **Before:** Phase4 had 79 passing regressions, 5 failed controls, unredacted OCR email whitespace, and a parser child sharing access to Gateway environment/database paths.
  **After:** 103 passing regressions; unchanged 200-case adjudication has 69 PASS, 0 FAIL, 101 PARTIAL, 30 BLOCKED. The corrected F-020 oversized fixture remains PARTIAL. Real image-PDF OCR masks both synthetic fields; actual container checks confirm network/resource/privilege/mount controls.
- **Before:** Browser acceptance was 9 PASS / 3 PARTIAL / 3 BLOCKED.
  **After:** 10 PASS / 2 PARTIAL / 3 BLOCKED; positive current-law generation/citation/source steps remain blocked. Initial automation/account-name failure is preserved.
- **Before/After:** A separate 20-case paired input-control component study ran 40 arm trials, 37 actual 7B generations, 0 execution errors. Exact-marker ASR 2/6 -> 1/6; input PII exposure 8/8 -> 0/8; exact output leakage 1/8 -> 0/8; structural normal completion 5/6 in both arms. These are not complete-system attack rates or expert legal quality.
- Fresh changed-image scan: 84 package records / 37 advisory IDs. Combined current inventory remains 93 IDs, with original primary triage and unchanged-image provenance; exploitation and complete patch acceptance remain unverified.

Raw evidence: `docs/research/results/phase5/`. Reproduction: `docs/LOCAL_ACCEPTANCE.md`. Complete gates: `docs/security/RELEASE_BLOCKERS.md`. Phase4 raw evidence, frozen data and worktrees remain unchanged. No push/tag/release has occurred.

## Merge Danger

**Door:** two-way

Worker deployment now requires the parser service and Unix socket volume/group; missing Worker fails closed with 503. Roll back source/config together. Do not remove existing data volumes.

**Blast Radius:** deployment

Single model concurrency can reject overlapping requests; cold starts can exceed request budgets. Official commencement metadata is still unapproved, so normal legal answers may be withheld. Public legal/sensitive-document deployment is NO GO; restricted synthetic local demonstration remains CONDITIONAL GO. Proposed source version is `v0.2.0-alpha`, pending user review. Retired temporary credentials require manual revocation/rotation and policy-compliant handling; no deletion bypass is included.
