#!/bin/sh
# Night 3 promotion, production gated runner (2026-12-19).
# The plan phase re-derives the plan from the LIVE rows and
# overwrites /app/plan_night3.json with it (the tool's designed
# flow: promote() pins the plan file against its own fresh
# derivation). This runner hard-gates the sequence on the live
# digest verified by the lane at 07:00 PT on 2026-12-19
# (56e0708b...): any change in the staged set, the registry,
# or the baseline since that verification stops the run BEFORE
# the promote phase. The local plan digest (a9559b57...) can
# never equal a live digest: evidence_digest and
# stable_evidence_digest bind the production staging_row_ids
# (see EXECUTION_RUNBOOK.md, digest note).
set -u
cd /app
export N3_PLAN=/app/plan_night3.json
LIVE_DIGEST="56e0708bfc841bb7db4cc0751afbd76528db578e31fea1779e861e99adb360ec"
echo "N3EXEC_START $(date -u +%FT%TZ)"
python3 /app/promote_night3.py payloadcheck > /tmp/pc.log 2>&1; cat /tmp/pc.log
grep -q "PAYLOADCHECK_OK" /tmp/pc.log || { echo "N3EXEC_ABORTED_AT payloadcheck"; exec sleep infinity; }
python3 /app/promote_night3.py plan > /tmp/plan.log 2>&1; cat /tmp/plan.log
grep -q "PLAN_DIGEST $LIVE_DIGEST" /tmp/plan.log || { echo "N3EXEC_ABORTED_AT plan_digest_gate"; exec sleep infinity; }
echo "PLAN_DIGEST_GATE_OK $LIVE_DIGEST"
python3 /app/promote_night3.py selftest > /tmp/st.log 2>&1; cat /tmp/st.log
grep -q "SELFTEST_OK" /tmp/st.log || { echo "N3EXEC_ABORTED_AT selftest"; exec sleep infinity; }
EXPECTED_DIGEST=$LIVE_DIGEST python3 /app/promote_night3.py promote > /tmp/pr.log 2>&1; cat /tmp/pr.log
grep -q "PROMOTE_RESULT COMMITTED" /tmp/pr.log || { echo "N3EXEC_ABORTED_AT promote"; exec sleep infinity; }
python3 /app/promote_night3.py verify > /tmp/vf.log 2>&1; cat /tmp/vf.log
grep -q "VERIFY_OK" /tmp/vf.log || { echo "N3EXEC_ABORTED_AT verify"; exec sleep infinity; }
echo "N3EXEC_COMPLETE"
exec sleep infinity
