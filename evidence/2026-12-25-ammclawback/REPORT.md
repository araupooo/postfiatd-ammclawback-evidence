# Postfiatd AMMClawback evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, misc `src/xrpld/app/misc/`.
AMMClawback.cpp/.h, AMMWithdraw.cpp/.h and Transactor.h
are transactor-detail files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttAMM_CLAWBACK` is transaction type 31,
delegatable, gated on `featureAMMClawback`, marked
`mayDeleteAcct | overrideFreeze`, with `sfHolder`,
`sfAsset`, and `sfAsset2` required and `sfAmount`
optional (`include/xrpl/protocol/detail/transactions.macro:421-430`).
The class derives from `Transactor`, uses a `Normal`
consequences factory, and declares `getFlagsMask`,
`preflight`, `preclaim`, and `doApply`, with private
`applyGuts` and `equalWithdrawMatchingOneAmount`
(`AMMClawback.h:27-46,50-75`).
[FAKTA] The gate runs before the transactor's own
preflight: `invokePreflight` returns `temDISABLED` when
the transaction type's feature is not enabled, then when
`checkExtraFeatures` fails, then flag-mask preflight, then
`T::preflight` (`Transactor.h:412-431`).
[FAKTA] AMMClawback declares no `checkExtraFeatures`
override (`AMMClawback.h:27-46`), so the base
implementation returning `true` applies
(`Transactor.h:375-379`); the macro feature gate is the
only feature check at this stage.
[ANALISIS] `featureAMMClawback` is declared supported,
default-yes (`include/xrpl/protocol/detail/features.macro:62`);
that declaration alone does not establish enablement on
any live network. A second, apply-time amendment,
`fixAMMClawbackRounding` (supported, default-no,
`features.macro:44`), changes LP-token verification and
rounding in apply (A4, A5), not admission.
[FAKTA] The one specific flag is `tfClawTwoAssets`
(0x00000001); `getFlagsMask` returns `tfAMMClawbackMask`,
the complement of `tfUniversal | tfClawTwoAssets`
(`AMMClawback.cpp:36-40`;
`include/xrpl/protocol/TxFlags.h:262-263`). Any other
non-universal flag bit fails flag-mask preflight with
`temINVALID_FLAG` before `AMMClawback::preflight` runs
(`Transactor.h:425-428`).
[FAKTA] Field numbers: `sfAmount` AMOUNT field 1,
`sfAsset` ISSUE field 3, `sfAsset2` ISSUE field 4,
`sfHolder` ACCOUNT field 11
(`include/xrpl/protocol/detail/sfields.macro:252,334,368-369`).
[ANALISIS] `sfAccount` is the issuer throughout: preflight
binds it to the asset's issuer (A2) and apply credits
clawed amounts back to it (A4), while `sfHolder` is the
LP-token holder whose pool share is withdrawn. The
optional `sfAmount` selects a partial, amount-denominated
clawback; its absence selects clawing the holder's whole
LP position (A4).

## A2. Preflight: holder, asset, flag, amount

[FAKTA] Checks run in source order (`AMMClawback.cpp:42-90`).
Issuer equal to holder returns `temMALFORMED`
(`AMMClawback.cpp:45-53`). An XRP `sfAsset` returns
`temMALFORMED` (`AMMClawback.cpp:55-60`): only an issued
asset can be clawed. `tfClawTwoAssets` set while the two
assets' issuers differ returns `temINVALID_FLAG`
(`AMMClawback.cpp:62-70`); the flag is meaningful only
when one issuer issued both pool assets.
[FAKTA] `sfAsset`'s issuer differing from `sfAccount`
returns `temMALFORMED` (`AMMClawback.cpp:72-77`), so the
submitter must be the issuer of the first asset. Note the
ordering: the two-assets flag check (line 64) precedes
this issuer binding (line 72).
[FAKTA] A present `sfAmount` whose issue (currency or
issuer) differs from `sfAsset` returns `temBAD_AMOUNT`
(`AMMClawback.cpp:79-84`), and a present amount that is
zero or negative returns `temBAD_AMOUNT`
(`AMMClawback.cpp:86-87`). Otherwise preflight returns
`tesSUCCESS` (`AMMClawback.cpp:89`).
[ANALISIS] Preflight does not check that `sfAsset2` is
issued by anyone in particular, that the pair names a
real pool, or that the holder holds LP tokens; those are
preclaim/apply matters (A3, A4). Without
`tfClawTwoAssets`, `sfAsset2` may be XRP or another
issuer's asset: it only identifies the pool.

## A3. Preclaim: accounts, pool, clawback permission

[FAKTA] Checks run in source order (`AMMClawback.cpp:92-120`).
A missing issuer account returns retryable `terNO_ACCOUNT`
(`AMMClawback.cpp:96-99`), as does a missing holder
account (`AMMClawback.cpp:101-102`). No ltAMM object for
the (`sfAsset`, `sfAsset2`) pair returns retryable
`terNO_AMM` (`AMMClawback.cpp:104-109`; code comment
"AMM doesn't exist for the asset pair",
`include/xrpl/protocol/TER.h:227`).
[FAKTA] Permission: if the issuer account lacks
`lsfAllowTrustLineClawback` (0x80000000,
`include/xrpl/protocol/LedgerFormats.h:150-151`) or has
`lsfNoFreeze` (0x00200000, `LedgerFormats.h:132`) set,
preclaim returns `tecNO_PERMISSION`
(`AMMClawback.cpp:111-117`; code 139, `TER.h:305`).
Otherwise it returns `tesSUCCESS` (`AMMClawback.cpp:119`).
[ANALISIS] Both conditions are read from the issuer's
current account flags, so an issuer that never enabled
trust-line clawback, or that permanently renounced
freezing via NoFreeze, cannot claw pool shares at all.
Preclaim checks neither the holder's LP balance nor any
freeze state of the holder or pool; a zero LP balance is
only caught in apply (A4).

## A4. Apply: sandbox, LP balance, withdrawal, credit

[FAKTA] `doApply` works in a `Sandbox` and applies it to
the raw view only when `applyGuts` returns `tesSUCCESS`,
so a failed clawback discards its partial writes,
including any withdrawal or credit already made inside
the sandbox (`AMMClawback.cpp:122-132`).
[FAKTA] A missing ltAMM object or missing AMM
pseudo-account in apply is `tecINTERNAL`
(`AMMClawback.cpp:142-150`; code 144, `TER.h:310`).
[FAKTA] Under `fixAMMClawbackRounding`, the holder's LP
balance is read first: zero returns `tecAMM_BALANCE`
(code 163, `TER.h:329`), and
`verifyAndAdjustLPTokenBalance` failure is returned
unchanged (`AMMClawback.cpp:152-164`; declaration
`src/xrpld/app/misc/AMMUtils.h:132`). The comment states
this read sits inside the amendment gate to avoid
inconsistent error behavior (`AMMClawback.cpp:154-155`).
[FAKTA] Pool balances come from `ammHolds` with
`FreezeHandling::fhIGNORE_FREEZE`; its error is returned
unchanged (`AMMClawback.cpp:166-176`). The holder's LP
balance is then read again (or first, without the fix)
and zero returns `tecAMM_BALANCE`
(`AMMClawback.cpp:183-185`).
[ANALISIS] Error ordering therefore depends on the fix:
with it, zero LP balance and LP-balance verification
errors precede `ammHolds` errors; without it, an
`ammHolds` error precedes the zero-LP check.
[FAKTA] No `sfAmount`: the holder's entire LP position
is withdrawn via `AMMWithdraw::equalWithdrawTokens`
with LP tokens to withdraw equal to LP tokens held,
trading fee 0, freeze ignored, `WithdrawAll::Yes`
(`AMMClawback.cpp:187-206`; signature
`AMMWithdraw.h:110-125`). With `sfAmount`, withdrawal is
denominated in the first asset via
`equalWithdrawMatchingOneAmount` (A5,
`AMMClawback.cpp:207-219`). A withdrawal error is
returned unchanged (`AMMClawback.cpp:220-221`).
[FAKTA] `deleteAMMAccountIfEmpty` then runs on the new
LP-token balance; its failure is returned unchanged
(`AMMClawback.cpp:222-225`; signature `AMMWithdraw.h:160-166`).
At zero LP balance it deletes the AMM account, treating
`tecINCOMPLETE` as update-balance rather than failure,
and otherwise writes `sfLPTokenBalance`
(`AMMWithdraw.cpp:722-748`).
[FAKTA] The withdrawn first-asset amount is credited
from holder to issuer with `rippleCredit(..., true, ...)`
(checking enabled); its error is returned unchanged
(`AMMClawback.cpp:232-234`). A missing second-asset
withdrawal amount after that credit is `tecINTERNAL`
(`AMMClawback.cpp:240-241`), still inside the sandbox.
[FAKTA] Only with `tfClawTwoAssets` is the second
withdrawn amount also credited holder to issuer, and
that credit's result is the transaction result; without
the flag the result is `tesSUCCESS` and the second asset
stays with the holder (`AMMClawback.cpp:243-247`).
[ANALISIS] The clawback is thus a forced proportional
withdrawal of the holder's pool share followed by a
transfer of the issuer's own asset(s) back to the
issuer: the paired asset reaches the holder unless the
same issuer issued both assets and set the flag. Freeze
state does not block the withdrawal (`fhIGNORE_FREEZE`
at every call above, consistent with the format's
`overrideFreeze` mark, A1), and an emptied pool is
deleted in the same transaction (`mayDeleteAcct`, A1).

## A5. Amount-denominated withdrawal and rounding

[FAKTA] `equalWithdrawMatchingOneAmount` computes
`frac = amount / amountBalance` and the proportional
second-asset and LP-token amounts
(`AMMClawback.cpp:262-267`). If the LP tokens needed
exceed the holder's LP balance, it falls back to
withdrawing the holder's whole position exactly as the
no-amount path does (`AMMClawback.cpp:269-287`); an
amount demanding exactly the holder's LP balance does
not take this fallback (strict `>`).
[FAKTA] Under `fixAMMClawbackRounding`, LP tokens are
rounded via `getRoundedLPTokens(..., IsDeposit::No)`;
zero rounded tokens return `tecAMM_INVALID_TOKENS`
(code 165, `TER.h:331`), the fraction is re-derived from
the rounded tokens via `adjustFracByTokens`, both asset
amounts are rounded via `getRoundedAsset`, and
`AMMWithdraw::withdraw` runs with `WithdrawAll::No`,
fee 0, freeze ignored (`AMMClawback.cpp:289-317`;
declarations `src/xrpld/app/misc/AMMHelpers.h:678,720,777`).
[FAKTA] Without the fix, `withdraw` receives the exact
requested amount, the proportional second amount, and
the proportional LP tokens, also `WithdrawAll::No`, fee
0, freeze ignored (`AMMClawback.cpp:319-340`).
[ANALISIS] An over-large `sfAmount` is therefore not an
error: it claws everything the holder has. A partial
claw always withdraws both assets proportionally; the
flag in A4 only decides whether the second asset is
then taken from the holder or left with them.

## A6. Result codes and negative cases

[FAKTA] Malformed-class (gate/preflight): `temDISABLED`
(feature gate), `temINVALID_FLAG` (non-universal,
non-`tfClawTwoAssets` flag bit; or `tfClawTwoAssets` with
two different issuers), `temMALFORMED` (issuer = holder,
XRP first asset, asset issuer mismatch),
`temBAD_AMOUNT` (amount issue mismatch, zero or negative
amount) (A1, A2; declarations at `TER.h:87,89,111`).
[FAKTA] Retryable (preclaim): `terNO_ACCOUNT` (missing
issuer or holder), `terNO_AMM` (no pool for the pair)
(`TER.h:217,227`). Claim-class: `tecNO_PERMISSION`
(139), `tecINTERNAL` (144), `tecAMM_BALANCE` (163),
`tecAMM_INVALID_TOKENS` (165)
(`TER.h:305,310,329,331`), plus passthrough results from
`verifyAndAdjustLPTokenBalance`, `ammHolds`, the
withdrawal helpers, `deleteAMMAccountIfEmpty`, and both
`rippleCredit` calls.
[ANALISIS] Negative-case summary: feature off, stray
flag bit, issuer clawing itself, XRP as the clawed
asset, two-assets flag across issuers, clawing another
issuer's asset, mismatched or non-positive amount,
missing accounts, nonexistent pool, clawback not enabled
or NoFreeze set, zero LP balance, and rounding to zero
LP tokens all fail before any sandbox write is committed
(A1-A5). The notable non-errors are an over-large amount
(claws all, A5) and a frozen holder or pool (freeze
ignored, A4).

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd,
  `equalWithdrawTokens`/`withdraw` internals,
  `ammHolds`/`ammLPHolds` balance derivation,
  `verifyAndAdjustLPTokenBalance`, `rippleCredit`
  trust-line arithmetic, or AMM account deletion, and
  does not observe a ledger.
- Proportional amounts are modelled with exact rational
  arithmetic; Number/STAmount rounding is modelled only
  as whole-LP-token rounding under
  `fixAMMClawbackRounding`, not the real
  `getRoundedLPTokens`/`getRoundedAsset` exponent rules.
- Amendment enablement (`featureAMMClawback`,
  `fixAMMClawbackRounding`) on any live network is not
  established; both branches are documented from source.
- Delegation permission semantics for a delegatable
  AMMClawback are cited at format level only, not
  modelled. The `mayDeleteAcct | overrideFreeze`
  consequence marks are likewise cited, not executed.
- AMMCreate/Deposit/Withdraw/Vote/Bid/Delete, trust-line
  clawback outside a pool, and invariant checkers over
  AMM state are out of scope.
