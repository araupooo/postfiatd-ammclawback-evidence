# Claim index — AMMClawback

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. AMMClawback.cpp/.h,
AMMWithdraw.cpp/.h and Transactor.h are transactor-detail
files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttAMM_CLAWBACK=31 delegatable, Holder/Asset/Asset2 required, Amount optional (A1) | transactions.macro:421-430; tx_format_type31_delegatable_required_optional | format | verified |
| tfClawTwoAssets=0x1, mask complement (A1) | TxFlags.h:262-263; AMMClawback.cpp:36-40; flags_claw_two_assets_value_and_mask | mask | verified |
| featureAMMClawback off (A1) | transactions.macro:423; Transactor.h:412-420; feature_ammclawback_off_disabled | temDISABLED | verified |
| No checkExtraFeatures override, base true (A1) | AMMClawback.h:27-46; Transactor.h:375-379; no_check_extra_features_default_true | reaches preflight | verified |
| Flag bit outside mask (A1) | Transactor.h:425-428; flag_outside_mask_invalid | temINVALID_FLAG | verified |
| Universal flag allowed (A1) | TxFlags.h:263; universal_flag_allowed | tesSUCCESS | verified |
| tfClawTwoAssets allowed by mask (A1) | TxFlags.h:262-263; claw_two_flag_allowed_by_mask | tesSUCCESS | verified |
| Issuer equals holder (A2) | AMMClawback.cpp:45-53; preflight_issuer_equals_holder_malformed | temMALFORMED | verified |
| XRP first asset (A2) | AMMClawback.cpp:55-60; preflight_xrp_asset_malformed | temMALFORMED | verified |
| tfClawTwoAssets, different issuers (A2) | AMMClawback.cpp:62-70; preflight_claw_two_diff_issuers_invalid_flag | temINVALID_FLAG | verified |
| tfClawTwoAssets, same issuer (A2) | AMMClawback.cpp:62-70; preflight_claw_two_same_issuer_ok | tesSUCCESS | verified |
| Asset issuer mismatch (A2) | AMMClawback.cpp:72-77; preflight_asset_issuer_mismatch_malformed | temMALFORMED | verified |
| Amount currency mismatch (A2) | AMMClawback.cpp:79-84; preflight_amount_currency_mismatch_bad_amount | temBAD_AMOUNT | verified |
| Amount issuer mismatch (A2) | AMMClawback.cpp:79-84; preflight_amount_issuer_mismatch_bad_amount | temBAD_AMOUNT | verified |
| Amount zero (A2) | AMMClawback.cpp:86-87; preflight_amount_zero_bad_amount | temBAD_AMOUNT | verified |
| Amount negative (A2) | AMMClawback.cpp:86-87; preflight_amount_negative_bad_amount | temBAD_AMOUNT | verified |
| No amount (A2) | transactions.macro:429; AMMClawback.cpp:55; preflight_no_amount_ok | tesSUCCESS | verified |
| Positive amount (A2) | AMMClawback.cpp:86-89; preflight_positive_amount_ok | tesSUCCESS | verified |
| Order: claw-two before issuer binding (A2) | AMMClawback.cpp:64,72; preflight_order_claw_two_before_issuer_binding | temINVALID_FLAG | verified |
| Order: issuer binding before amount (A2) | AMMClawback.cpp:72,79; preflight_order_issuer_binding_before_amount | temMALFORMED | verified |
| Issuer account missing (A3) | AMMClawback.cpp:96-99; preclaim_issuer_missing_no_account | terNO_ACCOUNT | verified |
| Holder account missing (A3) | AMMClawback.cpp:101-102; preclaim_holder_missing_no_account | terNO_ACCOUNT | verified |
| No AMM for pair (A3) | AMMClawback.cpp:104-109; preclaim_no_amm_no_amm | terNO_AMM | verified |
| No AllowTrustLineClawback (A3) | AMMClawback.cpp:111-117; LedgerFormats.h:150-151; preclaim_no_allow_clawback_no_permission | tecNO_PERMISSION | verified |
| Allow + NoFreeze (A3) | AMMClawback.cpp:111-117; LedgerFormats.h:132; preclaim_no_freeze_no_permission | tecNO_PERMISSION | verified |
| NoFreeze alone (A3) | AMMClawback.cpp:111-117; preclaim_no_freeze_alone_no_permission | tecNO_PERMISSION | verified |
| Allow without NoFreeze (A3) | AMMClawback.cpp:111-119; preclaim_allow_without_nofreeze_ok | tesSUCCESS | verified |
| Order: pool before permission (A3) | AMMClawback.cpp:104,111; preclaim_order_amm_before_permission | terNO_AMM | verified |
| Missing ltAMM in apply (A4) | AMMClawback.cpp:142-145; apply_missing_amm_internal | tecINTERNAL | verified |
| Missing AMM account in apply (A4) | AMMClawback.cpp:147-150; apply_missing_amm_account_internal | tecINTERNAL | verified |
| Rounding fix, zero LP (A4) | AMMClawback.cpp:152-158; apply_rounding_zero_lp_balance | tecAMM_BALANCE | verified |
| verifyAndAdjust passthrough (A4) | AMMClawback.cpp:160-164; apply_rounding_verify_adjust_error_passthrough | passthrough | verified |
| Error order with/without rounding fix (A4) | AMMClawback.cpp:152-185; apply_no_rounding_amm_holds_error_before_zero_lp | ordering | verified |
| Zero LP, no rounding fix (A4) | AMMClawback.cpp:183-185; apply_zero_lp_balance_no_rounding | tecAMM_BALANCE | verified |
| No amount withdraws all, asset2 stays (A4) | AMMClawback.cpp:187-206,243-247; apply_withdraw_all_no_amount | proportional | verified |
| Withdraw all + tfClawTwoAssets (A4) | AMMClawback.cpp:243-245; apply_withdraw_all_claw_two_assets | both credited | verified |
| Matching amount partial (A5) | AMMClawback.cpp:262-267,319-340; apply_matching_amount_partial | proportional | verified |
| Amount exceeds LP share claws all (A5) | AMMClawback.cpp:269-287; apply_matching_amount_exceeds_lp_claws_all | withdraw all | verified |
| Amount exactly LP share, no fallback (A5) | AMMClawback.cpp:269; apply_matching_amount_exact_lp_boundary | partial path | verified |
| Rounding adjusts tokens/amounts (A5) | AMMClawback.cpp:289-317; apply_rounding_adjusts_tokens_and_amounts | adjusted | verified |
| Rounding to zero tokens (A5) | AMMClawback.cpp:292-300; apply_rounding_zero_tokens_invalid | tecAMM_INVALID_TOKENS | verified |
| Withdraw error passthrough, sandbox discarded (A4) | AMMClawback.cpp:122-132,220-221; apply_withdraw_error_passthrough_sandbox_discarded | passthrough | verified |
| deleteAMMAccountIfEmpty error (A4) | AMMClawback.cpp:222-225; apply_delete_empty_error_passthrough | passthrough | verified |
| LP exhausted deletes AMM (A4) | AMMWithdraw.cpp:722-748; apply_delete_when_lp_exhausted | deleted | verified |
| First credit error (A4) | AMMClawback.cpp:232-234; apply_credit1_error_passthrough_discarded | passthrough | verified |
| Second credit error, claw-two (A4) | AMMClawback.cpp:243-245; apply_credit2_error_claw_two_discarded | passthrough | verified |
| Missing amount2 after credit1 (A4) | AMMClawback.cpp:240-241; apply_missing_amount2_withdraw_internal_discarded | tecINTERNAL | verified |
| Success applies sandbox (A4) | AMMClawback.cpp:122-132; apply_success_sandbox_applied | tesSUCCESS | verified |
