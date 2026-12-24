# Postfiatd AMMClawback evidence pack

AMMClawback transactor rules at a pinned commit: transaction
format (type 31, delegatable, Holder/Asset/Asset2 required,
Amount optional) and featureAMMClawback gate, the single
tfClawTwoAssets flag and its mask, preflight holder/asset/
flag/amount checks, preclaim account/pool/clawback-permission
checks (AllowTrustLineClawback set, NoFreeze unset), apply
sandbox commit-or-discard, forced proportional withdrawal of
the holder's LP share (whole position without Amount,
amount-denominated with it, over-large amount claws all),
fixAMMClawbackRounding LP verification and rounding, AMM
deletion when LP balance reaches zero, credit of the clawed
asset(s) back to the issuer, and result codes.
Evidence: `evidence/2026-12-25-ammclawback/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
