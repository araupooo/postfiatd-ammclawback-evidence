#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps are anchors only: they do not
# verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
git init -q "$WORK"
cd "$WORK"
git remote add origin https://github.com/postfiatorg/postfiatd.git
git fetch -q --depth 1 origin "$PIN"
git checkout -q FETCH_HEAD
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
grep -n "AMMClawback::getFlagsMask" src/xrpld/app/tx/detail/AMMClawback.cpp
grep -n "AMMClawback::preflight" src/xrpld/app/tx/detail/AMMClawback.cpp
grep -n "AMMClawback::preclaim" src/xrpld/app/tx/detail/AMMClawback.cpp
grep -n "AMMClawback::doApply" src/xrpld/app/tx/detail/AMMClawback.cpp
grep -n "AMMClawback::applyGuts" src/xrpld/app/tx/detail/AMMClawback.cpp
grep -n "AMMClawback::equalWithdrawMatchingOneAmount" src/xrpld/app/tx/detail/AMMClawback.cpp
grep -n "return tfAMMClawbackMask;" src/xrpld/app/tx/detail/AMMClawback.cpp
grep -n "TRANSACTION(ttAMM_CLAWBACK, 31, AMMClawback," include/xrpl/protocol/detail/transactions.macro
grep -n "tfClawTwoAssets                = 0x00000001" include/xrpl/protocol/TxFlags.h
grep -n "tecAMM_BALANCE = 163" include/xrpl/protocol/TER.h
grep -n "XRPL_FEATURE(AMMClawback," include/xrpl/protocol/detail/features.macro
grep -n "XRPL_FIX    (AMMClawbackRounding," include/xrpl/protocol/detail/features.macro
echo "UPSTREAM PIN CHECK PASS"
