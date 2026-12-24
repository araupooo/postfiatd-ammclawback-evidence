#!/usr/bin/env python3
"""Synthetic offline model of AMMClawback branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger. Amounts use exact rational arithmetic;
fixAMMClawbackRounding is modelled as whole-LP-token rounding only."""
import hashlib, json, math, sys
from fractions import Fraction

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# transactions.macro:421-430
TX_TYPE = 31
TX_FIELDS = {"sfHolder": "required", "sfAsset": "required",
             "sfAsset2": "required", "sfAmount": "optional"}
TF_CLAW_TWO_ASSETS = 0x00000001  # TxFlags.h:262
TF_UNIVERSAL = 0x80000000  # stand-in bit for mask arithmetic only
TF_AMMCLAWBACK_MASK = ~(TF_UNIVERSAL | TF_CLAW_TWO_ASSETS)  # TxFlags.h:263
LSF_NO_FREEZE = 0x00200000  # LedgerFormats.h:132
LSF_ALLOW_TRUSTLINE_CLAWBACK = 0x80000000  # LedgerFormats.h:150-151

ISSUER = "issuerA"
HOLDER = "holderB"
ASSET = ("USD", ISSUER)       # (currency, issuer)
ASSET2 = ("EUR", "issuerC")   # different issuer by default
ASSET2_SAME = ("EUR", ISSUER)

def preflight(feature=True, flags=0, account=ISSUER, holder=HOLDER,
              asset=ASSET, asset2=ASSET2, amount=None):
    # Gate first: Transactor.h:412-431 (tx feature, base
    # checkExtraFeatures=true Transactor.h:375-379, flag mask),
    # then AMMClawback::preflight (AMMClawback.cpp:42-90).
    # amount is None or (value, issue).
    if not feature:
        return "temDISABLED"
    if flags & TF_AMMCLAWBACK_MASK:
        return "temINVALID_FLAG"
    if account == holder:  # AMMClawback.cpp:45-53
        return "temMALFORMED"
    if asset[0] == "XRP":  # AMMClawback.cpp:55-60 (isXRP)
        return "temMALFORMED"
    if flags & TF_CLAW_TWO_ASSETS and asset[1] != asset2[1]:
        return "temINVALID_FLAG"  # AMMClawback.cpp:62-70
    if asset[1] != account:  # AMMClawback.cpp:72-77
        return "temMALFORMED"
    if amount is not None and amount[1] != asset:
        return "temBAD_AMOUNT"  # AMMClawback.cpp:79-84
    if amount is not None and amount[0] <= 0:
        return "temBAD_AMOUNT"  # AMMClawback.cpp:86-87
    return "tesSUCCESS"

def preclaim(issuer_exists=True, holder_exists=True, amm_exists=True,
             issuer_flags=LSF_ALLOW_TRUSTLINE_CLAWBACK):
    # AMMClawback.cpp:92-120, source order.
    if not issuer_exists:
        return "terNO_ACCOUNT"
    if not holder_exists:
        return "terNO_ACCOUNT"
    if not amm_exists:
        return "terNO_AMM"
    if (not issuer_flags & LSF_ALLOW_TRUSTLINE_CLAWBACK
            or issuer_flags & LSF_NO_FREEZE):
        return "tecNO_PERMISSION"
    return "tesSUCCESS"

def _withdraw_all(bal1, bal2, lpt_total, hold):
    # equalWithdrawTokens proportional share, WithdrawAll::Yes,
    # tfee 0, freeze ignored (AMMClawback.cpp:187-206).
    frac = Fraction(hold, lpt_total)
    return {"result": "tesSUCCESS", "new_lp": lpt_total - hold,
            "amount1": bal1 * frac, "amount2": bal2 * frac,
            "lp_withdrawn": hold, "withdraw_all": True}

def _matching(amount, bal1, bal2, lpt_total, hold, rounding_fix):
    # equalWithdrawMatchingOneAmount (AMMClawback.cpp:250-340).
    frac = Fraction(amount, bal1)
    lp_needed = lpt_total * frac
    if lp_needed > hold:  # strict >, AMMClawback.cpp:269-287
        return _withdraw_all(bal1, bal2, lpt_total, hold)
    if rounding_fix:  # AMMClawback.cpp:289-317
        tokens_adj = math.floor(lp_needed)  # whole-token stand-in
        if tokens_adj == 0:
            return {"result": "tecAMM_INVALID_TOKENS"}
        frac = Fraction(tokens_adj, lpt_total)  # adjustFracByTokens
        return {"result": "tesSUCCESS", "new_lp": lpt_total - tokens_adj,
                "amount1": bal1 * frac, "amount2": bal2 * frac,
                "lp_withdrawn": tokens_adj, "withdraw_all": False}
    return {"result": "tesSUCCESS", "new_lp": lpt_total - lp_needed,
            "amount1": Fraction(amount), "amount2": bal2 * frac,
            "lp_withdrawn": lp_needed, "withdraw_all": False}

def do_apply(amm_exists=True, amm_account_exists=True, rounding_fix=False,
             lp_balance=50, verify_error=None, amm_holds_error=None,
             amount=None, bal1=1000, bal2=400, lpt_total=200,
             withdraw_error=None, delete_error=None, credit1_error=None,
             credit2_error=None, flags=0, amount2_missing=False):
    # applyGuts (AMMClawback.cpp:134-248) inside Sandbox
    # (AMMClawback.cpp:122-132): sandbox applied only on tesSUCCESS.
    out = {"result": None, "sandbox_applied": False, "deleted": False,
           "credited1": Fraction(0), "credited2": Fraction(0),
           "holder_keeps2": Fraction(0), "new_lp": None,
           "withdraw_all": None}
    def fail(code):
        out["result"] = code
        return out
    if not amm_exists or not amm_account_exists:
        return fail("tecINTERNAL")  # AMMClawback.cpp:142-150
    if rounding_fix:  # AMMClawback.cpp:152-164
        if lp_balance == 0:
            return fail("tecAMM_BALANCE")
        if verify_error:
            return fail(verify_error)
    if amm_holds_error:  # AMMClawback.cpp:166-176
        return fail(amm_holds_error)
    if lp_balance == 0:  # AMMClawback.cpp:183-185
        return fail("tecAMM_BALANCE")
    if amount is None:
        w = _withdraw_all(bal1, bal2, lpt_total, lp_balance)
    else:
        w = _matching(amount, bal1, bal2, lpt_total, lp_balance,
                      rounding_fix)
    if withdraw_error:  # passthrough, AMMClawback.cpp:220-221
        return fail(withdraw_error)
    if w["result"] != "tesSUCCESS":
        return fail(w["result"])
    out["new_lp"] = w["new_lp"]
    out["withdraw_all"] = w["withdraw_all"]
    if delete_error:  # AMMClawback.cpp:222-225
        return fail(delete_error)
    out["deleted"] = w["new_lp"] == 0  # AMMWithdraw.cpp:722-748
    if credit1_error:  # AMMClawback.cpp:232-234
        return fail(credit1_error)
    out["credited1"] = w["amount1"]
    if amount2_missing:  # AMMClawback.cpp:240-241
        return fail("tecINTERNAL")
    if flags & TF_CLAW_TWO_ASSETS:  # AMMClawback.cpp:243-245
        if credit2_error:
            return fail(credit2_error)
        out["credited2"] = w["amount2"]
    else:
        out["holder_keeps2"] = w["amount2"]  # AMMClawback.cpp:247
    out["result"] = "tesSUCCESS"
    out["sandbox_applied"] = True
    return out

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco

# A1 format / flags / gate
@case("tx_format_type31_delegatable_required_optional")
def _(): return TX_TYPE == 31 and TX_FIELDS["sfAmount"] == "optional" and TX_FIELDS["sfHolder"] == "required"
@case("flags_claw_two_assets_value_and_mask")
def _(): return TF_CLAW_TWO_ASSETS == 1 and not (TF_CLAW_TWO_ASSETS & TF_AMMCLAWBACK_MASK) and not (TF_UNIVERSAL & TF_AMMCLAWBACK_MASK) and (0x2 & TF_AMMCLAWBACK_MASK)
@case("feature_ammclawback_off_disabled")
def _(): return preflight(feature=False) == "temDISABLED"
@case("no_check_extra_features_default_true")
def _(): return preflight(account=HOLDER) == "temMALFORMED"  # reaches own preflight
@case("flag_outside_mask_invalid")
def _(): return preflight(flags=0x00000002) == "temINVALID_FLAG"
@case("universal_flag_allowed")
def _(): return preflight(flags=TF_UNIVERSAL) == "tesSUCCESS"
@case("claw_two_flag_allowed_by_mask")
def _(): return preflight(flags=TF_CLAW_TWO_ASSETS, asset2=ASSET2_SAME) == "tesSUCCESS"
# A2 preflight
@case("preflight_issuer_equals_holder_malformed")
def _(): return preflight(holder=ISSUER) == "temMALFORMED"
@case("preflight_xrp_asset_malformed")
def _(): return preflight(asset=("XRP", ISSUER)) == "temMALFORMED"
@case("preflight_claw_two_diff_issuers_invalid_flag")
def _(): return preflight(flags=TF_CLAW_TWO_ASSETS) == "temINVALID_FLAG"
@case("preflight_claw_two_same_issuer_ok")
def _(): return preflight(flags=TF_CLAW_TWO_ASSETS, asset2=("GBP", ISSUER), amount=(10, ASSET)) == "tesSUCCESS"
@case("preflight_asset_issuer_mismatch_malformed")
def _(): return preflight(asset=("USD", "other")) == "temMALFORMED"
@case("preflight_amount_currency_mismatch_bad_amount")
def _(): return preflight(amount=(10, ("EUR", ISSUER))) == "temBAD_AMOUNT"
@case("preflight_amount_issuer_mismatch_bad_amount")
def _(): return preflight(amount=(10, ("USD", "other"))) == "temBAD_AMOUNT"
@case("preflight_amount_zero_bad_amount")
def _(): return preflight(amount=(0, ASSET)) == "temBAD_AMOUNT"
@case("preflight_amount_negative_bad_amount")
def _(): return preflight(amount=(-5, ASSET)) == "temBAD_AMOUNT"
@case("preflight_no_amount_ok")
def _(): return preflight(amount=None) == "tesSUCCESS"
@case("preflight_positive_amount_ok")
def _(): return preflight(amount=(Fraction(1, 1000), ASSET)) == "tesSUCCESS"
@case("preflight_order_claw_two_before_issuer_binding")
def _(): return preflight(flags=TF_CLAW_TWO_ASSETS, asset=("USD", "other")) == "temINVALID_FLAG"
@case("preflight_order_issuer_binding_before_amount")
def _(): return preflight(asset=("USD", "other"), amount=(0, ASSET)) == "temMALFORMED"
# A3 preclaim
@case("preclaim_issuer_missing_no_account")
def _(): return preclaim(issuer_exists=False) == "terNO_ACCOUNT"
@case("preclaim_holder_missing_no_account")
def _(): return preclaim(holder_exists=False) == "terNO_ACCOUNT"
@case("preclaim_no_amm_no_amm")
def _(): return preclaim(amm_exists=False) == "terNO_AMM"
@case("preclaim_no_allow_clawback_no_permission")
def _(): return preclaim(issuer_flags=0) == "tecNO_PERMISSION"
@case("preclaim_no_freeze_no_permission")
def _(): return preclaim(issuer_flags=LSF_ALLOW_TRUSTLINE_CLAWBACK | LSF_NO_FREEZE) == "tecNO_PERMISSION"
@case("preclaim_no_freeze_alone_no_permission")
def _(): return preclaim(issuer_flags=LSF_NO_FREEZE) == "tecNO_PERMISSION"
@case("preclaim_allow_without_nofreeze_ok")
def _(): return preclaim() == "tesSUCCESS"
@case("preclaim_order_amm_before_permission")
def _(): return preclaim(amm_exists=False, issuer_flags=0) == "terNO_AMM"
# A4 apply
@case("apply_missing_amm_internal")
def _(): return do_apply(amm_exists=False)["result"] == "tecINTERNAL"
@case("apply_missing_amm_account_internal")
def _(): d = do_apply(amm_account_exists=False); return d["result"] == "tecINTERNAL" and not d["sandbox_applied"]
@case("apply_rounding_zero_lp_balance")
def _(): return do_apply(rounding_fix=True, lp_balance=0)["result"] == "tecAMM_BALANCE"
@case("apply_rounding_verify_adjust_error_passthrough")
def _(): return do_apply(rounding_fix=True, verify_error="tecAMM_INVALID_TOKENS")["result"] == "tecAMM_INVALID_TOKENS"
@case("apply_no_rounding_amm_holds_error_before_zero_lp")
def _(): return do_apply(lp_balance=0, amm_holds_error="tecAMM_BALANCE")["result"] == "tecAMM_BALANCE" and do_apply(rounding_fix=True, lp_balance=0, amm_holds_error="tecINTERNAL")["result"] == "tecAMM_BALANCE"
@case("apply_zero_lp_balance_no_rounding")
def _(): return do_apply(lp_balance=0)["result"] == "tecAMM_BALANCE"
@case("apply_withdraw_all_no_amount")
def _(): d = do_apply(); return d["result"] == "tesSUCCESS" and d["withdraw_all"] and d["credited1"] == 250 and d["holder_keeps2"] == 100 and d["credited2"] == 0 and d["new_lp"] == 150
@case("apply_withdraw_all_claw_two_assets")
def _(): d = do_apply(flags=TF_CLAW_TWO_ASSETS); return d["credited1"] == 250 and d["credited2"] == 100 and d["holder_keeps2"] == 0
# A5 amount-denominated
@case("apply_matching_amount_partial")
def _(): d = do_apply(amount=100); return d["result"] == "tesSUCCESS" and not d["withdraw_all"] and d["credited1"] == 100 and d["holder_keeps2"] == 40 and d["new_lp"] == 180
@case("apply_matching_amount_exceeds_lp_claws_all")
def _(): d = do_apply(amount=900); return d["withdraw_all"] and d["credited1"] == 250 and d["new_lp"] == 150
@case("apply_matching_amount_exact_lp_boundary")
def _(): d = do_apply(amount=250); return not d["withdraw_all"] and d["credited1"] == 250 and d["new_lp"] == 150
@case("apply_rounding_adjusts_tokens_and_amounts")
def _(): d = do_apply(amount=103, rounding_fix=True); return d["result"] == "tesSUCCESS" and d["new_lp"] == 180 and d["credited1"] == 100 and d["holder_keeps2"] == 40
@case("apply_rounding_zero_tokens_invalid")
def _(): d = do_apply(amount=1, rounding_fix=True); return d["result"] == "tecAMM_INVALID_TOKENS" and not d["sandbox_applied"]
@case("apply_withdraw_error_passthrough_sandbox_discarded")
def _(): d = do_apply(withdraw_error="tecAMM_BALANCE"); return d["result"] == "tecAMM_BALANCE" and not d["sandbox_applied"] and d["credited1"] == 0
@case("apply_delete_empty_error_passthrough")
def _(): d = do_apply(delete_error="tecINCOMPLETE"); return d["result"] == "tecINCOMPLETE" and not d["sandbox_applied"]
@case("apply_delete_when_lp_exhausted")
def _(): d = do_apply(lp_balance=200); return d["result"] == "tesSUCCESS" and d["new_lp"] == 0 and d["deleted"] and d["credited1"] == 1000
@case("apply_credit1_error_passthrough_discarded")
def _(): d = do_apply(credit1_error="tecPATH_DRY"); return d["result"] == "tecPATH_DRY" and not d["sandbox_applied"]
@case("apply_credit2_error_claw_two_discarded")
def _(): d = do_apply(flags=TF_CLAW_TWO_ASSETS, credit2_error="tecPATH_DRY"); return d["result"] == "tecPATH_DRY" and not d["sandbox_applied"]
@case("apply_missing_amount2_withdraw_internal_discarded")
def _(): d = do_apply(amount2_missing=True); return d["result"] == "tecINTERNAL" and not d["sandbox_applied"]
@case("apply_success_sandbox_applied")
def _(): d = do_apply(amount=100, flags=TF_CLAW_TWO_ASSETS); return d["result"] == "tesSUCCESS" and d["sandbox_applied"] and d["credited2"] == 40 and not d["deleted"]

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
