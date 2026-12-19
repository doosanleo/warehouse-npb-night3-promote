#!/bin/sh
# NPB Night 3 promotion one-shot runner (used ONLY by a Gate
# execution service created for the run and deleted after —
# the R4 pattern; the PG18 drill has its own harness in
# drill/run.sh). Mirrors run_v3.sh phase-for-phase: verifies
# the pinned Night 3 tool hash before any database contact;
# runs payloadcheck -> plan -> selftest -> promote
# (digest-pinned, pinned-plan enforced) -> verify; parks on
# any abort so the deploy log can be downloaded and read
# back. NOT to be run against production until the Night 3
# PG18 drill passes and ChatGPT rules on the drill evidence
# and on the promotion itself (PROMOTION_ASSESSMENT.md).
set -u
cd /app
export N3_PLAN=/app/plan_night3.json
TOOL_SHA="1d9ea97fd707d4c7bcc972a4d07022778c0542bb60303de6911e9ac595d0f09d"
a_tool=$(sha256sum /app/promote_night3.py | cut -d' ' -f1)
echo "TOOL_SHA256 $a_tool"
if [ "$a_tool" != "$TOOL_SHA" ]; then
  echo "HASH_MISMATCH_STOP"
  exec sleep infinity
fi
echo "HASH_OK"
echo "N3EXEC_START $(date -u +%FT%TZ)"
python3 /app/promote_night3.py payloadcheck > /tmp/pc.log 2>&1; cat /tmp/pc.log
grep -q "PAYLOADCHECK_OK" /tmp/pc.log || { echo "N3EXEC_ABORTED_AT payloadcheck"; exec sleep infinity; }
python3 /app/promote_night3.py plan > /tmp/plan.log 2>&1; cat /tmp/plan.log
grep -q "PLAN_DIGEST" /tmp/plan.log || { echo "N3EXEC_ABORTED_AT plan"; exec sleep infinity; }
python3 /app/promote_night3.py selftest > /tmp/st.log 2>&1; cat /tmp/st.log
grep -q "SELFTEST_OK" /tmp/st.log || { echo "N3EXEC_ABORTED_AT selftest"; exec sleep infinity; }
EXPECTED_DIGEST=$(python3 -c "import json;print(json.load(open('/app/plan_night3.json'))['digest'])") python3 /app/promote_night3.py promote > /tmp/pr.log 2>&1; cat /tmp/pr.log
grep -q "PROMOTE_RESULT COMMITTED" /tmp/pr.log || { echo "N3EXEC_ABORTED_AT promote"; exec sleep infinity; }
python3 /app/promote_night3.py verify > /tmp/vf.log 2>&1; cat /tmp/vf.log
grep -q "VERIFY_OK" /tmp/vf.log || { echo "N3EXEC_ABORTED_AT verify"; exec sleep infinity; }
echo "N3EXEC_COMPLETE"
exec sleep infinity
