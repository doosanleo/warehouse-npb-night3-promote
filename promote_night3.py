#!/usr/bin/env python3
"""NPB Night 3 promotion one-shot — batch-specific adaptation
of promote_v3 (npb-n4-promotion/rebuild-v3/promote_v3.py,
sha256 62a3c97910596315a81f9382bff6dcdb868756f2c97872970fd7772991
ecc98c), the transaction-guard promotion tool ChatGPT accepted
on 2026-12-17/18 for batch-specific use. promote_v3.py itself
is byte-untouched; this file is a faithful copy with the
enumerated Night 3 adaptations below. Dataset
npb_canonical_night3_v1, batch night3_2026-11-16: 1,393 staged
rows (1,090 batting + 303 pitching), 40 games
2026-04-28 to 2026-05-10, 393 distinct BIS ids, staged
2026-12-18 by the pinned Night 3 loader (load_night3.py
sha256 4348dc21...) and left in run status 'registered'
(run e9a1ed4e-7442-4d6a-ac5d-8daaeb831855). The governing
specification for this build is
night3-promotion/PROMOTION_ASSESSMENT.md (prepared 2026-12-19
per ChatGPT's Night 3 staging acceptance ruling). THIS TOOL
CARRIES NO PROMOTION AUTHORIZATION: promotion of the Night 3
run is a separate, unapproved decision; the tool exists so the
exact build can be drilled on PG18 before any recommendation
is returned to ChatGPT (assessment drill plan steps 1-4).

WHAT IS PRESERVED FROM v3 (the design ChatGPT accepted): ONE
promotion transaction driven through an interactive psql
session; BEGIN ISOLATION LEVEL SERIALIZABLE with
lock_timeout 30s; table locks in one fixed global order
(TXN_LOCK_TABLES) before the guard; the guard re-derives
everything from the locked rows (run-status equality
'registered', staging count, LEFT-JOIN partner counts with
named MISSING_PARTNER_STOP, accepted-validations total,
reconciliation exact pass shape, promotion-row absence,
per-ID BIS state, evidence digest + BIS set digest recomputed
in SQL); the GAP-C1 fix (competition outcome re-derived from
the locked registry inside the guard); the postcheck binds
only the STABLE evidence digest (fields promotion never
writes); serialization failure or deadlock aborts as
TXN_SERIALIZATION_ABORT and is never retried; fault injection
(N3TOOL_FAULT=postcheck|midway, drill only) and the
env-gated hold hook (N3TOOL_HOLD_FILE, drill only) between
guard and writes; verify() as an independent field-by-field
read-back against staging.

NIGHT 3 ADAPTATIONS (each forced by this batch's shape; the
v3 tool is Night-8-shaped and cannot run this batch
unmodified):

A1. TWO IDENTITY CLASSES, not one. Night 8 was an all-new
    registry (every staged identity a clean proposed-new).
    Night 3 stages against the registry the Night 8 promotion
    created: 264 of its 393 BIS ids are already linked
    ('matched', 1,023 rows, candidate_entity_id recorded by
    the loader) and 129 are proposed_new ('unresolved', 370
    rows, candidate NULL). analyze() accepts exactly these
    two classes and refuses anything else; a matched row's
    candidate must equal the live registry entity for its BIS
    id; a proposed_new row must have no candidate and no
    live link.
A2. FLIP SEMANTICS (PROMOTION_ASSESSMENT.md): only the 370
    proposed_new identity rows transition to
    created_at_promotion (candidate set to the created
    player, evidence merged with the three promotion keys).
    The 1,023 matched rows stay 'matched', untouched: their
    links were consumed as identity evidence at staging, and
    the promotion creates nothing for them. (Note: the
    staging package's INTEGRITY_CHECK.md section 3.2 check 6
    states all 1,393 rows flip; the assessment, the later
    document prepared per the acceptance ruling, states the
    370/1,023 split. This tool implements the assessment;
    the contradiction is recorded as an open item in
    BUILD_RECORD.md for disposition before any production
    step.)
A3. THIN-EVIDENCE BLOCK (the Nov 16 amendment pattern,
    ChatGPT ruling 2026-12-18 item 1, applied to this batch
    by the assessment): the plan derives, from the staged
    identity evidence, the proposed_new identities supported
    by exactly one staged row in exactly one game (34 on this
    batch's evidence — an expectation the derivation
    rechecks, never a value it forces). The block is bound
    into the plan digest, stored in the promotion record,
    compared against the pinned plan file inside promote()
    before the transaction opens (a missing or differing
    block refuses as THIN_EVIDENCE_STOP), and asserted by
    verify() against the stored promotion record.
A4. THE PINNED BIS 23125136 EXCEPTION. The loader staged five
    rows for BIS 23125136 under the unit name form
    (surname-only) while the warehouse player carries the
    fuller form; the NPB source desk disposition
    (BIS_23125136_DISPOSITION.md, sha256 8ba57e537dd2ace2ce
    96193795848741b4adcb4da28a21a53337f40396becc38) pins both
    forms to the same person, and ChatGPT's ruling
    2026-12-18 item 3 approved option (a), a narrowly scoped
    exception. This tool pins the exception as the triple
    (bis id, the two name forms, the disposition sha256):
    an identity_exception evidence block is accepted ONLY on
    that BIS id, ONLY with exactly the pinned name-form pair
    and disposition hash, and any other name disagreement —
    for that id or any other — refuses. The id is in the
    matched set: promotion creates no player for it.
    payloadcheck ships the blocked cases alongside the
    allowed case (workspace rule, 2026-11-24).
A5. ANCHOR LOOKUP BY PREDICATE, not by pinned id. v3 keys on
    the Night 8 anchor's production source_file id. Night 3's
    anchor was registered by the loader package's
    register_source.py one-shot (idempotent, fresh uuid4);
    production's id (0d58b9ee-b730-4a7b-bf94-7bb762f27218) is
    a fact of the staging execution record, not a constant a
    drill database can share. This tool locates the anchor by
    the loader's own L0 predicate (content hash = the issued
    manifest pin, league 'NPB', notes dataset_key, notes
    mapping_spec sha256) and requires exactly one row, in
    load_state() and again in the transaction guard.
A6. NULL PA VIA LOADER FLAG. Night 8's loader wrote no flags;
    v3 pins its two null-PA rows by (game, bis) keys. The
    Night 3 loader flags null-PA rows in the validation
    detail ('null_pa'; exactly 2 on this batch), so a null PA
    is accepted iff the row's validation flags carry
    'null_pa'; the flag counts are bound into the plan and
    re-verified.
A7. DETERMINISTIC IDS under this batch's own keys in the
    shared namespace: players U('n3-player|bis:'+bis), links
    U('n3-link|bis:'+bis), events U('n3-event|'+game_id),
    stats U('n3-bat|'/'n3-pit|'+staging_row_id), promotion
    U('promo|'+DATASET_KEY) as in v3. The 264 matched players
    keep their existing production ids (created by the N4
    promotion under its 'n4-player|bis:' derivation); the
    plan binds those ids from the live registry, never
    re-derives them.
A8. RECONCILIATION PASS SHAPE for this batch: staged /
    validated / accepted 1393, rejected 0, quarantined 0,
    identities_matched 264, identities_ambiguous 0,
    identities_unresolved 129, delta 0, verdict 'pass'
    (v3's guard pinned Night 8's 0/387 shape).
A9. COMPETITION OUTCOME: 'NPB League' already exists in
    production (created by the N4 promotion), so the plan's
    outcome is 'reuse' with the live registry id; the
    preflight and the in-transaction GAP-C1 recheck are
    unchanged in form.
A10. LINEAGE KEYS are the Night 3 loader's identity-evidence
    keys (its evidence carries 'provenance', which Night 8's
    did not); the Q3 merge audit runs over the 370 flipped
    rows only, because the 1,023 matched rows are never
    written.
A11. PINNED PLAN FILE ENFORCEMENT (the Nov 16 pattern):
    promote() loads the pinned plan file (env N3_PLAN),
    requires its stored digest to equal the fresh derivation,
    and compares the thin-evidence block and the exception
    block field-by-field before opening the transaction.

Modes: payloadcheck (offline fixture tests of the fail-closed
checks, including the exception's blocked cases), plan
(derive + write the pinned plan JSON, including the per-ID
BIS states for all 393 ids, the thin-evidence block and the
exception block), selftest (live fail-closed pre-checks),
promote (gate rechecks on fresh state, pinned-plan
enforcement, then ONE SERIALIZABLE transaction: locks,
in-transaction guard, writes, postcheck, commit), verify
(independent field-by-field comparison of all 1,393 trusted
rows against staging through staging lineage, the identity
outcome audit, and the stored thin-evidence assertion).

Runs as an OWNER one-shot (the M5/R4 pattern), never as the
importer login: the importer has no UPDATE and no
trusted-table grants by design. The tool refuses to run as an
importer login. NO reversal mode exists in this tool: a
production reversal is not authorized.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import unicodedata
import uuid

TOOL_VERSION = 'n3-promote-night3 (batch adaptation of promote_v3 62a3c979, 2026-12-19; transaction guard + GAP-C1 + thin-evidence block + pinned BIS exception)'
NS = uuid.UUID('7a1c9e52-3b4d-4f6a-8c5e-2d9b0a1f8e77')
DATASET_KEY = 'npb_canonical_night3_v1'
BATCH_LABEL = 'night3_2026-11-16'
SPEC_NAME, SPEC_VERSION = 'npb_canonical_night3', 'v1'
PIN_SPEC = '6689e6abe49ab08050be262f1443d216379f579ad70d886a96ee08ec2d39107d'
PIN_REPORT = 'd93454ae14d9d4ae605d24ea7b327d238d016a36b697fb3e0cb48bd0d3f76689'
SRC_PROVIDER = 'b0000000-0000-4000-8000-000000000010'   # leo_npb_h2
BIS_PROVIDER = 'b0000000-0000-4000-8000-000000000011'   # npb_bis
# A5: the anchor is located by the loader's L0 predicate, not by
# a pinned id (register_source.py mints a fresh uuid4; the
# production id 0d58b9ee-b730-4a7b-bf94-7bb762f27218 is a fact
# of the staging execution record).
ANCHOR_MANIFEST_SHA = '97273cdcfb41450189fc1e7fbd399ad93894ec5cbda7a019a6e4da521cd41d54'
COMPETITION_NAME = 'NPB League'
APPROVED_BY = ('ChatGPT Night 3 staging acceptance ruling 2026-12-18 '
               '(MUSE DATA RAILWAY CHAT) + PROMOTION_ASSESSMENT.md '
               '2026-12-19; promotion itself NOT yet authorized; '
               'Leo delegation 2026-11-24')
RESTRICTIONS = ('private personal research only; no betting or prediction '
                'use; no prediction publishing; no redistribution until '
                'written rights are established (npb_canonical_night3 v1 spec)')
MARKER_TO_DECISION = {'○': 'W', '●': 'L', 'S': 'S', 'H': 'H', '': 'ND'}
EXPECTED = {'staging_rows': 1393, 'batter_rows': 1090, 'pitcher_rows': 303,
            'games': 40, 'distinct_bis': 393, 'matched_bis': 264,
            'proposed_new_bis': 129, 'matched_rows': 1023,
            'proposed_new_rows': 370, 'starters': 80,
            'total_pa': 2916, 'total_so': 635, 'null_pa_records': 2,
            'thin_evidence': 34,
            'marker_decisions': {'W': 40, 'L': 40, 'S': 17, 'H': 44,
                                 'ND': 162}}
# A4: the pinned BIS 23125136 identity exception (id + the two
# name forms + the disposition hash; nothing else is exempted).
EXCEPTION_BIS_ID = '23125136'
EXCEPTION_UNIT_NAME = '山本'
EXCEPTION_WAREHOUSE_NAME = '山本祐'
EXCEPTION_DISPOSITION_FILE = 'BIS_23125136_DISPOSITION.md'
EXCEPTION_DISPOSITION_SHA = ('8ba57e537dd2ace2ce96193795848741b4adcb4da'
                             '28a21a53337f40396becc38')
EXCEPTION_AUTHORITY = ('NPB source desk disposition '
                       'BIS_23125136_DISPOSITION.md (2026-12-18); '
                       'ChatGPT ruling 2026-12-18 item 3, option (a)')
EXCEPTION_UNIT_ROWS = 5
THIN_CRITERION = ('proposed_new identity supported by exactly '
                  'one staged row in exactly one game '
                  '(PROMOTION_ASSESSMENT.md thin-evidence '
                  'definition, Nov 16 pattern; ChatGPT ruling '
                  '2026-12-18 item 1)')
IMPORTER_LOGINS = {'warehouse_importer_npb', 'warehouse_importer'}
# Q1 (flags ruling 2026-12-12): the ONLY acceptable pre-promotion
# run status. Equality, not a blocklist: staged / validated /
# reconciled are non-terminal but are NOT accepted.
REQUIRED_RUN_STATUS = 'registered'
# Q3: the staging lineage keys the Night 3 loader writes into
# every proposed-new identity row's evidence (load_night3.py
# L3-L5 evidence bundle). A row in the promotion's expected
# update set (the 370 proposed_new rows; the 1,023 matched rows
# are never written) whose evidence lacks any of these keys has
# had its evidence REPLACED rather than merged; the lineage
# audit counts it and stops the run. Known-exception check
# (workspace rule, 2026-11-24): within the expected update set
# every row is a clean proposed-new (analyze() refuses
# anything else), and the loader writes this exact key set for
# every proposed-new row, so the exception set for this check
# is empty.
LINEAGE_KEYS = ('bis_id', 'name_jp', 'game_id', 'record_kind',
                'both_role', 'match_basis', 'flags', 'provenance',
                'verified_against', 'outcome',
                'proposed_new_player', 'basis')
# The three keys the promotion itself merges into evidence.
PROMOTION_EVIDENCE_KEYS = ('promoted_player_id',
                           'promotion_dataset_key', 'promotion_id')
PG = dict(os.environ)
if PG.get('DATABASE_URL'):
    from urllib.parse import urlparse
    u = urlparse(PG['DATABASE_URL'])
    PG.update({'PGHOST': u.hostname or '', 'PGPORT': str(u.port or 5432),
               'PGUSER': u.username or '', 'PGPASSWORD': u.password or '',
               'PGDATABASE': (u.path or '/postgres').lstrip('/')})
PSQL = ['psql', '-X', '-A', '-t', '-v', 'ON_ERROR_STOP=1']
JQ = '$npbjson$'


def U(key):
    return str(uuid.uuid5(NS, key))


def fail(code, msg):
    print('N3TOOL_STOP: ' + msg)
    sys.exit(code)


def q(sql):
    r = subprocess.run(PSQL + ['-c', sql], env=PG, capture_output=True,
                       text=True)
    if r.returncode != 0:
        fail(3, 'query failed: ' + r.stderr.strip()[:300])
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def qtab(sql):
    r = subprocess.run(PSQL + ['-F', '\t', '-c', sql], env=PG,
                       capture_output=True, text=True)
    if r.returncode != 0:
        fail(3, 'query failed: ' + r.stderr.strip()[:300])
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def lit(v):
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def sql_json(obj):
    text = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    if JQ in text:
        fail(2, 'json delimiter collision')
    return JQ + text + JQ + '::jsonb'


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False)


def row_hash(raw):
    return hashlib.sha256(canon(raw).encode('utf-8')).hexdigest()


# ---------------- v2 gate helpers (pure; offline-testable) -------------
def norm_competition_key(name):
    """Normalised registry key for the competition preflight:
    NFKC, casefolded, punctuation dropped, whitespace collapsed.
    'NPB League', 'NPB  League' and 'npb league' share one key;
    a different canonical name or sport under that key is a
    collision, per flags ruling 2026-12-12 flag 1."""
    s = unicodedata.normalize('NFKC', str(name)).casefold()
    s = ''.join(ch if (ch.isalnum() or ch.isspace()) else ' '
                for ch in s)
    return re.sub(r'\s+', ' ', s).strip()


def competition_preflight(competitions, target_name, target_sport):
    """Decides reuse/create for the target competition and
    refuses registry collisions. `competitions` is a list of
    {'competition_id', 'sport_key', 'canonical_name'} covering
    the WHOLE registry. Returns ('reuse', id) or ('create',
    None); raises ValueError naming the collision. Accept only
    an exact (canonical_name, sport_key) match for reuse; any
    other row sharing the normalised key is a different
    competition carrying the same name shape and blocks."""
    tkey = norm_competition_key(target_name)
    exact = [c for c in competitions
             if c['canonical_name'] == target_name
             and c['sport_key'] == target_sport]
    collisions = [c for c in competitions
                  if norm_competition_key(c['canonical_name']) == tkey
                  and not (c['canonical_name'] == target_name
                           and c['sport_key'] == target_sport)]
    if collisions:
        raise ValueError(
            'competition registry collision on normalised key '
            f'{tkey!r}: ' + '; '.join(
                f"{c['canonical_name']!r} (sport {c['sport_key']}, "
                f"id {c['competition_id']})" for c in collisions))
    if len(exact) > 1:
        raise ValueError(f'multiple exact competitions named '
                         f'{target_name!r} for sport {target_sport}')
    if exact:
        return 'reuse', exact[0]['competition_id']
    return 'create', None


def competition_outcome(competitions, target_name, target_sport):
    """The plan-shaped competition outcome for a registry:
    {'id', 'action', 'name'} exactly as derive_plan() records
    it in plan['competition'] (reuse carries the existing id;
    create carries the deterministic id the write phase
    inserts under). Raises ValueError (from
    competition_preflight) on a registry collision."""
    action, cid = competition_preflight(competitions,
                                        target_name,
                                        target_sport)
    if action == 'reuse':
        return {'id': cid, 'action': 'reuse', 'name': target_name}
    return {'id': U('n3-competition|' + target_name),
            'action': 'create', 'name': target_name}


def competition_guard_problem(competitions, plan_competition):
    """GAP-C1 guard-phase recheck (CONDITION1_ANALYSIS.md
    section 5.3): re-derive the competition outcome from a
    registry read taken INSIDE the promotion transaction,
    under the SHARE lock on core.competition, and require it
    to equal the plan exactly (same action; for reuse, the
    same id; for create, the same deterministic id). The
    plan's outcome was decided from load_state()'s pre-lock
    read; a colliding competition, or a renamed or deleted
    reuse target, committed between that read and lock
    acquisition is invisible to every other guard check.
    Returns None on exact equality, else a problem string
    for TXN_COMPETITION_STOP."""
    try:
        outcome = competition_outcome(competitions,
                                      plan_competition['name'],
                                      'baseball')
    except ValueError as e:
        return f'locked registry preflight refused: {e}'
    if outcome != plan_competition:
        return ('locked registry competition outcome ' +
                canon(outcome) + ' != plan competition ' +
                canon(plan_competition))
    return None


def validations_summary(validations):
    """Canonical form of the run's row_validation dispositions
    ({disposition: count}) for the plan and the plan digest."""
    items = sorted(validations.items())
    return {'by_disposition': [[k, v] for k, v in items],
            'total': sum(validations.values()),
            'all_accepted': set(validations) == {'accepted'}}


def reconciliation_summary(reconciliations):
    """Canonical form of the run's reconciliation_report rows
    for the plan and the plan digest."""
    keys = ('staged', 'validated', 'accepted', 'rejected',
            'quarantined', 'matched', 'ambiguous', 'unresolved',
            'delta', 'verdict')
    return [{k: r[k] for k in keys} for r in reconciliations]


def per_id_bis_results(staged_bis_ids, existing_links):
    """Q2: the per-ID lookup of every staged BIS ID against the
    active npb_bis registry map {external_id: entity_id}. One
    result per staged ID, sorted by BIS: 'absent', or 'linked'
    with the existing player id. Known-exception check
    (workspace rule, 2026-11-24): on this batch exactly 264 of
    the 393 staged ids are legitimately 'linked' (the Night 8
    registry) and 129 'absent'; the per-ID EXPECTED state is
    not decided here but by analyze()/derive_plan() against
    the staged identity outcomes, and any live state that
    differs from the staged outcome — a proposed_new id that
    gained a link, a matched id whose link moved or vanished —
    is a conflict named by the gates."""
    return [{'bis': bis,
             'state': 'linked' if bis in existing_links else 'absent',
             'entity_id': existing_links.get(bis)}
            for bis in sorted(set(staged_bis_ids))]


def per_id_digest(results):
    return hashlib.sha256(canon(results).encode('utf-8')).hexdigest()


# ---------------- v3 guard helpers (pure; offline-testable) -------------
# The transaction lock set, in the ONE fixed global acquisition
# order every v3 transaction uses (deadlock avoidance by
# construction: any two v3 transactions request the locks in
# the same order; a lock that cannot be acquired within
# TXN_LOCK_TIMEOUT aborts the promotion, never proceeds).
# SHARE ROW EXCLUSIVE blocks other transactions' INSERT /
# UPDATE / DELETE (ROW EXCLUSIVE) while allowing plain reads;
# SHARE on core.competition blocks registry writes while the
# preflight's whole-registry scan is re-verified in-transaction.
TXN_LOCK_TABLES = (
    ('imports.import_run', 'SHARE ROW EXCLUSIVE'),
    ('imports.staging_row', 'SHARE ROW EXCLUSIVE'),
    ('imports.row_validation', 'SHARE ROW EXCLUSIVE'),
    ('imports.identity_resolution', 'SHARE ROW EXCLUSIVE'),
    ('imports.reconciliation_report', 'SHARE ROW EXCLUSIVE'),
    ('imports.dataset_promotion', 'SHARE ROW EXCLUSIVE'),
    ('core.external_identity', 'SHARE ROW EXCLUSIVE'),
    ('core.competition', 'SHARE'),
)
TXN_LOCK_TIMEOUT = '30s'
MISSING = '<missing>'


def merge_partners(staging, validations, identities):
    """v3 replacement for v2's inner-join row set. `staging` is
    the run's staging rows (dicts with staging_row_id);
    `validations` / `identities` are the partner rows keyed by
    staging_row_id (lists, so duplicates are visible). Returns
    (rows, problems): rows are the staging dicts enriched with
    'validation' / 'identity' partner dicts, in staging order;
    problems names EVERY staging row whose partner count is not
    exactly one ('missing validation partner', 'duplicate
    identity partners x2', ...). A non-empty problems list is a
    hard stop in every mode: the row set is NEVER silently
    reduced the way v2's JOIN could reduce it."""
    def index(partners):
        by_id = {}
        for p in partners:
            by_id.setdefault(p['staging_row_id'], []).append(p)
        return by_id
    v_by = index(validations)
    i_by = index(identities)
    rows, problems = [], []
    for s in staging:
        sid = s['staging_row_id']
        vs = v_by.get(sid, [])
        is_ = i_by.get(sid, [])
        for label, got in (('validation', vs), ('identity', is_)):
            if len(got) == 0:
                problems.append(f'{sid}: missing {label} partner')
            elif len(got) > 1:
                problems.append(f'{sid}: duplicate {label} '
                                f'partners x{len(got)}')
        if len(vs) == 1 and len(is_) == 1:
            row = dict(s)
            row['validation'] = vs[0]
            row['identity'] = is_[0]
            rows.append(row)
    return rows, problems


def _md5_text(text):
    if text is None:
        return MISSING
    return hashlib.md5(text.encode('utf-8')).hexdigest()


def evidence_lines(rows):
    """One canonical line per staged row, in row_index order,
    binding everything the promotion plan depends on in the
    row's evidence: the stored payload hash, the identity
    resolution status, the md5 of the identity evidence text
    exactly as stored, the validation disposition, and the md5
    of the validation detail text exactly as stored. The SQL
    guard recomputes the identical lines in-transaction (see
    sql_evidence_digest) from LEFT JOINs, so a partner that
    disappears changes the digest there even though the Python
    side would already have stopped on merge_partners."""
    lines = []
    for r in sorted(rows, key=lambda r: r['row_index']):
        lines.append('|'.join((
            r['staging_row_id'], r['row_hash_sha256'],
            r.get('resolution_status') or MISSING,
            _md5_text(r.get('evidence_text')),
            r.get('disposition') or MISSING,
            _md5_text(r.get('validation_detail_text')))))
    return lines


def evidence_digest(rows):
    return hashlib.sha256(
        '\n'.join(evidence_lines(rows)).encode('utf-8')).hexdigest()


def bis_set_lines(results):
    """Canonical per-ID lines for the BIS registry state:
    'bis|absent|' or 'bis|linked|<player id>', sorted by BIS
    (per_id_bis_results already sorts). The SQL guard
    recomputes the identical lines in-transaction."""
    return [f"{r['bis']}|{r['state']}|{r['entity_id'] or ''}"
            for r in results]


def bis_set_digest(results):
    return hashlib.sha256(
        '\n'.join(bis_set_lines(results)).encode('utf-8')
    ).hexdigest()


def stable_evidence_lines(rows):
    """One canonical line per staged row for the POSTCHECK
    digest, in row_index order: the staging row id, the stored
    payload hash, an identity-partner PRESENCE marker
    ('<present>' / '<missing>', never the partner's content),
    the validation disposition, and the md5 of the validation
    detail text exactly as stored.

    This digest deliberately EXCLUDES the two identity fields
    the promotion itself transitions on its flipped rows
    (resolution_status -> 'created_at_promotion' and
    evidence -> evidence || promotion merge; on this batch
    the 370 proposed_new rows — the 1,023 matched rows are
    never written, so their exclusion is harmless). The full
    evidence_digest() binds those fields, so it is the right
    baseline for the pre-write GUARD and the wrong baseline
    for the post-write POSTCHECK: drill attempt 1's clean
    promote rolled back at TXN_POSTCHECK_EVIDENCE_STOP on
    exactly the digest change the tool's own identity UPDATEs
    had caused. Everything bound here lives in tables the
    promotion never writes (imports.staging_row,
    imports.row_validation) plus partner existence, so a
    change between guard time and postcheck time is by
    construction an OUTSIDE change (a validation deletion or
    flip, a staging-row change, a partner disappearing).
    Identity integrity AFTER the writes is verified by the
    exact post-write checks instead: the flipped-identity
    count inside the same postcheck DO block, and verify()'s
    per-row BIS linkage check plus the Q3 evidence-merge
    audit (evidence_replaced_rows, post stage). The SQL
    postcheck recomputes the identical lines in-transaction
    (see sql_stable_evidence_digest)."""
    lines = []
    for r in sorted(rows, key=lambda r: r['row_index']):
        present = '<present>' if r.get('resolution_status') \
            is not None else '<missing>'
        lines.append('|'.join((
            r['staging_row_id'], r['row_hash_sha256'], present,
            r.get('disposition') or MISSING,
            _md5_text(r.get('validation_detail_text')))))
    return lines


def stable_evidence_digest(rows):
    return hashlib.sha256(
        '\n'.join(stable_evidence_lines(rows)).encode('utf-8')
    ).hexdigest()


def sql_evidence_digest(run_id):
    """SQL expression (text) computing evidence_digest() inside
    the promotion transaction from the LIVE rows: LEFT JOINs
    from the run's staging set, so missing partners enter the
    digest as '<missing>' instead of dropping the row.
    md5(text) hashes the UTF-8 bytes of the text form, matching
    hashlib.md5 on the strings load_state() reads back."""
    line = ("s.staging_row_id::text || '|' || s.row_hash_sha256 "
            "|| '|' || coalesce(i.resolution_status, '<missing>') "
            "|| '|' || coalesce(md5(i.evidence::text), '<missing>') "
            "|| '|' || coalesce(v.disposition, '<missing>') "
            "|| '|' || coalesce(md5(v.detail::text), '<missing>')")
    return ("encode(sha256(convert_to(string_agg(" + line +
            ", E'\\n' ORDER BY s.row_index), 'UTF8')), 'hex') "
            "FROM imports.staging_row s "
            "LEFT JOIN imports.identity_resolution i ON "
            "i.staging_row_id = s.staging_row_id "
            "LEFT JOIN imports.row_validation v ON "
            "v.staging_row_id = s.staging_row_id "
            "WHERE s.import_run_id = " + lit(run_id) + '::uuid')


def sql_bis_digest(bis_ids):
    """SQL expression computing bis_set_digest() inside the
    transaction for the plan's BIS ids: one line per id via a
    VALUES list LEFT JOINed to the npb_bis registry."""
    vals = ', '.join(f"({lit(b)})" for b in sorted(bis_ids))
    line = ("b.bis || '|' || CASE WHEN e.entity_id IS NULL THEN "
            "'absent' ELSE 'linked' END || '|' || "
            "coalesce(e.entity_id::text, '')")
    return ("encode(sha256(convert_to(string_agg(" + line +
            ", E'\\n' ORDER BY b.bis), 'UTF8')), 'hex') "
            "FROM (VALUES " + vals + ") AS b(bis) "
            "LEFT JOIN core.external_identity e ON "
            "e.provider_id = " + lit(BIS_PROVIDER) + "::uuid AND "
            "e.entity_kind = 'player' AND e.external_id = b.bis")


def sql_stable_evidence_digest(run_id):
    """SQL expression (text) computing stable_evidence_digest()
    inside the promotion transaction from the LIVE rows, for
    the POSTCHECK: LEFT JOINs from the run's staging set, with
    the identity partner entering only as a presence marker
    (CASE WHEN ... IS NULL) and the validation partner by its
    disposition and detail md5. It never reads
    i.resolution_status or i.evidence, the two fields the
    promotion's own identity UPDATEs transition, so the
    postcheck compares like with like: the value equals the
    guard-time stable digest unless an OUTSIDE change landed
    during the transaction."""
    line = ("s.staging_row_id::text || '|' || s.row_hash_sha256 "
            "|| '|' || CASE WHEN i.staging_row_id IS NULL THEN "
            "'<missing>' ELSE '<present>' END "
            "|| '|' || coalesce(v.disposition, '<missing>') "
            "|| '|' || coalesce(md5(v.detail::text), '<missing>')")
    return ("encode(sha256(convert_to(string_agg(" + line +
            ", E'\\n' ORDER BY s.row_index), 'UTF8')), 'hex') "
            "FROM imports.staging_row s "
            "LEFT JOIN imports.identity_resolution i ON "
            "i.staging_row_id = s.staging_row_id "
            "LEFT JOIN imports.row_validation v ON "
            "v.staging_row_id = s.staging_row_id "
            "WHERE s.import_run_id = " + lit(run_id) + '::uuid')


def txn_begin_sql():
    return ('BEGIN ISOLATION LEVEL SERIALIZABLE;',
            f"SET LOCAL lock_timeout = '{TXN_LOCK_TIMEOUT}';")


def txn_lock_sql():
    return tuple(f'LOCK TABLE {tbl} IN {mode} MODE;'
                 for tbl, mode in TXN_LOCK_TABLES)


def sql_competition_registry():
    """The GAP-C1 guard-phase re-read: the WHOLE competition
    registry, taken on the promotion transaction's own
    session AFTER the locks (core.competition is SHARE-locked
    for the whole transaction, so this read is frozen for the
    rest of it). Tab-separated columns — the shape load_state()
    reads via qtab — emitted in SQL so the session's pipe
    output parses identically."""
    return ("SELECT competition_id::text || chr(9) || "
            "sport_key || chr(9) || canonical_name "
            "FROM core.competition "
            "ORDER BY competition_id::text;")


def parse_competition_registry(lines):
    """Parse sql_competition_registry() output lines into the
    {'competition_id', 'sport_key', 'canonical_name'} dicts
    competition_preflight() consumes (load_state()'s shape)."""
    return [dict(zip(('competition_id', 'sport_key',
                      'canonical_name'), ln.split('\t')))
            for ln in lines if ln.strip()]


def build_guard_sql(st, plan):
    """The in-transaction guard: a DO block that raises on any
    evidence change, followed by the two digest SELECTs whose
    results promote() compares in Python before any write.
    Every check reads state as the transaction sees it AFTER
    the locks are held, so it covers changes committed at any
    earlier moment, including after promote()'s Python recheck
    (the v2 ASIM_VAL window)."""
    E = EXPECTED
    guard = (
        "DO $$ DECLARE s text; n int; BEGIN "
        "SELECT status INTO s FROM imports.import_run WHERE "
        f"import_run_id = {lit(st['run_id'])}::uuid; "
        "IF s IS DISTINCT FROM 'registered' THEN RAISE EXCEPTION "
        "'Q1_RUN_STATUS_STOP in-transaction run status %', s; "
        "END IF; "
        "SELECT count(*) INTO n FROM imports.staging_row WHERE "
        f"import_run_id = {lit(st['run_id'])}::uuid; "
        f"IF n <> {E['staging_rows']} THEN RAISE EXCEPTION "
        "'TXN_STAGING_COUNT_STOP in-transaction staging rows "
        "%', n; END IF; "
        "SELECT count(*) INTO n FROM imports.staging_row s "
        "LEFT JOIN imports.row_validation v ON "
        "v.staging_row_id = s.staging_row_id "
        f"WHERE s.import_run_id = {lit(st['run_id'])}::uuid "
        "AND v.staging_row_id IS NULL; "
        "IF n <> 0 THEN RAISE EXCEPTION "
        "'TXN_MISSING_VALIDATION_STOP % staging row(s) without "
        "a validation partner', n; END IF; "
        "SELECT count(*) INTO n FROM imports.staging_row s "
        "LEFT JOIN imports.identity_resolution i ON "
        "i.staging_row_id = s.staging_row_id "
        f"WHERE s.import_run_id = {lit(st['run_id'])}::uuid "
        "AND i.staging_row_id IS NULL; "
        "IF n <> 0 THEN RAISE EXCEPTION "
        "'TXN_MISSING_IDENTITY_STOP % staging row(s) without "
        "an identity partner', n; END IF; "
        "SELECT count(*) INTO n FROM (SELECT s.staging_row_id "
        "FROM imports.staging_row s JOIN imports.row_validation "
        "v ON v.staging_row_id = s.staging_row_id WHERE "
        f"s.import_run_id = {lit(st['run_id'])}::uuid GROUP BY "
        "s.staging_row_id HAVING count(*) <> 1) d; "
        "IF n <> 0 THEN RAISE EXCEPTION "
        "'TXN_PARTNER_COUNT_STOP % staging row(s) without "
        "exactly one validation partner', n; END IF; "
        "SELECT count(*) INTO n FROM (SELECT s.staging_row_id "
        "FROM imports.staging_row s JOIN "
        "imports.identity_resolution i ON i.staging_row_id = "
        "s.staging_row_id WHERE s.import_run_id = "
        f"{lit(st['run_id'])}::uuid GROUP BY s.staging_row_id "
        "HAVING count(*) <> 1) d; "
        "IF n <> 0 THEN RAISE EXCEPTION "
        "'TXN_PARTNER_COUNT_STOP % staging row(s) without "
        "exactly one identity partner', n; END IF; "
        "SELECT count(*) INTO n FROM imports.row_validation v "
        "JOIN imports.staging_row s ON s.staging_row_id = "
        "v.staging_row_id WHERE s.import_run_id = "
        f"{lit(st['run_id'])}::uuid AND v.disposition = "
        "'accepted'; "
        f"IF n <> {E['staging_rows']} THEN RAISE EXCEPTION "
        "'TXN_VALIDATIONS_STOP in-transaction accepted "
        "validations %', n; END IF; "
        "SELECT count(*) INTO n FROM "
        "imports.reconciliation_report WHERE import_run_id = "
        f"{lit(st['run_id'])}::uuid AND verdict = 'pass' AND "
        "unexplained_delta = 0 AND staged_count = "
        f"{E['staging_rows']} AND accepted_count = "
        f"{E['staging_rows']} AND rejected_count = 0 AND "
        "quarantined_count = 0 AND identities_matched = "
        f"{E['matched_bis']} AND identities_ambiguous = 0 AND "
        "identities_unresolved = "
        f"{E['proposed_new_bis']}; "
        "IF n <> 1 THEN RAISE EXCEPTION "
        "'TXN_RECONCILIATION_STOP in-transaction reconciliation "
        "pass shape count %', n; END IF; "
        "SELECT count(*) INTO n FROM imports.dataset_promotion "
        f"WHERE dataset_key = {lit(DATASET_KEY)}; "
        "IF n <> 0 THEN RAISE EXCEPTION "
        "'TXN_DUPLICATE_PROMOTION_STOP promotion row already "
        "exists in-transaction'; END IF; "
        "SELECT count(*) INTO n FROM imports.import_run r "
        "JOIN imports.source_file sf ON sf.source_file_id = "
        "r.source_file_id WHERE r.import_run_id = "
        f"{lit(st['run_id'])}::uuid AND sf.content_hash_sha256 = "
        f"{lit(ANCHOR_MANIFEST_SHA)} AND sf.league = 'NPB' AND "
        "sf.notes->>'dataset_key' = " + lit(DATASET_KEY) +
        " AND sf.notes->'mapping_spec'->>'sha256' = " +
        lit(PIN_SPEC) + "; "
        "IF n <> 1 THEN RAISE EXCEPTION "
        "'TXN_ANCHOR_STOP in-transaction source anchor does not "
        "match the loader L0 predicate'; END IF; "
        "SELECT external_id || ' -> ' || entity_id::text INTO s "
        "FROM core.external_identity WHERE provider_id = "
        f"{lit(BIS_PROVIDER)}::uuid AND entity_kind = 'player' "
        "AND external_id = ANY(ARRAY[" +
        ','.join(lit(p['bis']) for p in plan['players']
                 if p['action'] == 'create') +
        "]::text[]) LIMIT 1; "
        "IF s IS NOT NULL THEN RAISE EXCEPTION "
        "'Q2_BIS_LINK_STOP in-transaction proposed-new npb_bis "
        "link %', s; END IF; "
        "SELECT p.bis || ' -> ' || e.entity_id::text INTO s "
        "FROM (VALUES " +
        ','.join('(' + lit(p['bis']) + ', ' +
                 lit(p['id']) + '::uuid)' for p in plan['players']
                 if p['action'] == 'link_existing') +
        ") AS p(bis, ent) JOIN core.external_identity e ON "
        "e.provider_id = " + lit(BIS_PROVIDER) +
        "::uuid AND e.entity_kind = 'player' AND "
        "e.external_id = p.bis WHERE e.entity_id <> p.ent "
        "LIMIT 1; "
        "IF s IS NOT NULL THEN RAISE EXCEPTION "
        "'Q2_BIS_LINK_STOP in-transaction matched npb_bis link "
        "moved %', s; END IF; "
        "SELECT p.bis INTO s FROM (VALUES " +
        ','.join('(' + lit(p['bis']) + ')' for p in plan['players']
                 if p['action'] == 'link_existing') +
        ") AS p(bis) LEFT JOIN core.external_identity e ON "
        "e.provider_id = " + lit(BIS_PROVIDER) +
        "::uuid AND e.entity_kind = 'player' AND "
        "e.external_id = p.bis WHERE e.entity_id IS NULL "
        "LIMIT 1; "
        "IF s IS NOT NULL THEN RAISE EXCEPTION "
        "'Q2_BIS_LINK_STOP in-transaction matched npb_bis link "
        "missing %', s; END IF; END $$;")
    return (guard,
            'SELECT ' + sql_evidence_digest(st['run_id']) + ';',
            'SELECT ' + sql_bis_digest(
                [p['bis'] for p in plan['players']]) + ';')


def build_postcheck_extra_sql(st, plan):
    """The v3 postcheck additions, appended to v2's postcheck
    DO block inside the same transaction: the validations
    aggregate and the STABLE evidence digest are RE-READ
    before commit (the exact re-read whose absence was the
    ASIM_VAL defect) and compared against the guard-time
    values.

    The digest re-read is the stable digest, NOT the guard's
    full evidence digest. The guard compares the full digest
    (identity status + evidence md5 included) BEFORE any
    write, against the plan. By postcheck time the promotion
    has itself transitioned every identity row (status to
    'created_at_promotion', evidence merged), so the full
    digest differs by construction even on a clean promote:
    drill attempt 1 proved it, rolling its clean promote
    back at TXN_POSTCHECK_EVIDENCE_STOP. The stable digest
    binds only fields the promotion never writes, so its
    postcheck comparison isolates OUTSIDE change (a
    validation deleted or flipped, a staging row altered, a
    partner removed) — the ASIM_VAL case — while the tool's
    own identity transitions (on this batch, the 370 flipped
    rows) are verified by the flipped count in the caller's
    postcheck block and by verify()'s per-row linkage and Q3
    evidence-merge audit."""
    return (
        "SELECT count(*) INTO n FROM imports.row_validation v "
        "JOIN imports.staging_row s ON s.staging_row_id = "
        "v.staging_row_id WHERE s.import_run_id = "
        f"{lit(st['run_id'])}::uuid AND v.disposition = "
        f"'accepted'; IF n <> {EXPECTED['staging_rows']} THEN "
        "RAISE EXCEPTION 'TXN_POSTCHECK_VALIDATIONS_FAIL %', n; "
        "END IF; "
        "SELECT " + sql_stable_evidence_digest(st['run_id']) +
        " INTO s; IF s IS DISTINCT FROM " +
        lit(plan['stable_evidence_digest']) + " THEN RAISE "
        "EXCEPTION 'TXN_POSTCHECK_EVIDENCE_STOP stable evidence "
        "digest changed inside the transaction: %', s; END IF;")


def q1_problems(st, expected=None):
    """Q1 gate over loaded state: returns a list of problems
    (empty = pass). Requires the run status to be EXACTLY
    'registered', tied to the completed passing N3 evidence:
    validations uniformly accepted over the full staged set and
    exactly one reconciliation row in the exact N3 pass shape.
    Used by selftest (D1/D3) and re-run by promote() on fresh
    state at promotion time. `expected` defaults to the pinned
    batch EXPECTED counts (offline fixtures pass their own)."""
    E = expected or EXPECTED
    probs = []
    if st['run_status'] != REQUIRED_RUN_STATUS:
        probs.append(
            f"Q1_RUN_STATUS_STOP run status {st['run_status']!r} "
            f"!= required {REQUIRED_RUN_STATUS!r} (equality gate, "
            f"flags ruling 2026-12-12)")
    if st['validations'] != {'accepted': E['staging_rows']}:
        probs.append(
            f"Q1_EVIDENCE_STOP validations not uniformly accepted "
            f"over {E['staging_rows']} rows: {st['validations']}")
    recs = st['reconciliations']
    if len(recs) != 1:
        probs.append(f'Q1_EVIDENCE_STOP expected exactly 1 '
                     f'reconciliation row, found {len(recs)}')
    else:
        rec = recs[0]
        if rec['verdict'] != 'pass' or rec['delta'] != 0 or \
                rec['staged'] != E['staging_rows'] or \
                rec['accepted'] != E['staging_rows'] or \
                rec['rejected'] != 0 or rec['quarantined'] != 0 or \
                rec['matched'] != E['matched_bis'] or \
                rec['ambiguous'] != 0 or \
                rec['unresolved'] != E['proposed_new_bis']:
            probs.append(f'Q1_EVIDENCE_STOP reconciliation does '
                         f'not match the Night 3 pass shape: {rec}')
    return probs


def evidence_replaced_rows(rows, stage):
    """Q3 lineage audit: returns the staging_row_ids whose
    identity evidence lacks staging lineage keys (evidence
    REPLACED rather than merged). stage='pre' audits the
    pre-promotion state (lineage keys must all be present);
    stage='post' additionally requires the three promotion
    keys the promotion merges in."""
    required = list(LINEAGE_KEYS)
    if stage == 'post':
        required += list(PROMOTION_EVIDENCE_KEYS)
    return [r['staging_row_id'] for r in rows
            if any(k not in r['evidence'] for k in required)]


# ------------- field mapping (spec npb_canonical_night3 v1) -------------
BATM = {'plate_appearances': 'pa', 'at_bats': 'ab', 'runs': 'r',
        'hits': 'h', 'doubles': 'doubles', 'triples': 'triples',
        'home_runs': 'hr', 'rbi': 'rbi', 'walks': 'bb',
        'hit_by_pitch': 'hbp', 'strikeouts': 'so',
        'stolen_bases': 'sb', 'sacrifice_hits': 'sh',
        'sacrifice_flies': 'sf', 'gidp': 'gidp'}
PITM = {'outs_recorded': 'outs', 'batters_faced': 'bf',
        'hits_allowed': 'h', 'runs_allowed': 'r', 'earned_runs': 'er',
        'walks_allowed': 'bb', 'hit_batters': 'hbp', 'strikeouts': 'k',
        'home_runs_allowed': 'hr', 'pitches_thrown': 'pitches'}


def strict_int(v, field, allow_null=False):
    """A staged counting field must be a non-negative int, or None
    only where the spec allows a recorded NULL (batting pa)."""
    if v is None:
        if allow_null:
            return None
        raise ValueError(f'{field}: unexpected NULL')
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f'{field}: not an int: {v!r}')
    if v < 0:
        raise ValueError(f'{field}: negative: {v}')
    return v


def map_batter(raw):
    """Returns the trusted-column dict for one batting record, or
    raises ValueError (the row would be unmappable -> exclusion)."""
    out = {}
    for col, src in BATM.items():
        out[col] = strict_int(raw.get(src), 'batter.' + src,
                              allow_null=(src == 'pa'))
    out['caught_stealing'] = None  # not recorded by this source (spec 3.1)
    return out


def map_pitcher(raw):
    line = raw['line']
    marker = line.get('marker')
    if marker not in MARKER_TO_DECISION:
        raise ValueError(f'pitcher.marker outside closed vocabulary: '
                         f'{marker!r}')
    out = {}
    for col, src in PITM.items():
        out[col] = strict_int(line.get(src), 'pitcher.' + src)
    out['is_starter'] = (raw['line_index'] == 0)
    out['decision'] = MARKER_TO_DECISION[marker]
    return out


def bis_of(row):
    raw = row['raw']
    return raw['bis_id'] if row['row_kind'] == 'batter_game' \
        else raw['line']['bis_id']


def name_of(row):
    raw = row['raw']
    return raw['name_jp'] if row['row_kind'] == 'batter_game' \
        else raw['line']['name_jp']


def game_of(row):
    return row['raw']['game_id']


# ---------------- exclusion analysis (pure; shared by all modes) --------
def exception_block_problem(ev, bis):
    """A4 gate over one identity row's evidence: returns None
    when the row's identity_exception handling is exactly the
    pinned one, else a problem string. The exemption is keyed
    as narrowly as the evidence allows (workspace rule,
    2026-11-24): the block may appear ONLY on BIS
    EXCEPTION_BIS_ID, must carry exactly the pinned name-form
    pair and the pinned disposition hash, and is REQUIRED on
    every row of that BIS id (the loader writes it on all
    five). Any other BIS carrying a block, a malformed block,
    or a missing block on the pinned id is a stop."""
    blk = ev.get('identity_exception')
    if bis != EXCEPTION_BIS_ID:
        if blk is not None:
            return (f'identity_exception block on non-excepted '
                    f'BIS {bis}')
        return None
    if blk is None:
        return (f'BIS {bis} row lacks the pinned '
                f'identity_exception block')
    want = {'bis_id': EXCEPTION_BIS_ID,
            'unit_name_jp': EXCEPTION_UNIT_NAME,
            'warehouse_name_jp': EXCEPTION_WAREHOUSE_NAME,
            'name_forms_preserved': [EXCEPTION_UNIT_NAME,
                                     EXCEPTION_WAREHOUSE_NAME],
            'disposition_file': EXCEPTION_DISPOSITION_FILE,
            'disposition_sha256': EXCEPTION_DISPOSITION_SHA,
            'authority': EXCEPTION_AUTHORITY}
    for k, v in want.items():
        if blk.get(k) != v:
            return (f'BIS {bis} identity_exception field {k} = '
                    f'{blk.get(k)!r} != pinned {v!r}')
    return None


def analyze(rows, existing_links, existing_names):
    """Derives identities, games, mapped stats and the exclusion
    list from staged rows (each row: staging_row_id, row_index,
    row_kind, raw, resolution_status, candidate_entity_id,
    evidence, validation_detail) against the live npb_bis
    registry maps (existing_links: bis -> entity_id;
    existing_names: bis -> canonical_full_name).

    Exclusion policy (assessment): ANY row that cannot be
    mapped exactly once, any identity that is not one of the
    two clean classes below, any per-BIS name inconsistency,
    any marker outside the closed vocabulary, and any domain
    violation lands in `excluded`; a non-empty list stops
    every mode before any write.

    The two clean classes (A1):
    - matched: resolution_status 'matched', evidence outcome
      'matched', proposed_new_player False, candidate_entity_id
      present and equal to the live registry entity for the
      BIS id, and the unit name equal to the warehouse name —
      with the single pinned exception of A4 (BIS
      EXCEPTION_BIS_ID, whose rows must carry the exact pinned
      identity_exception block and whose two name forms are
      the pinned pair);
    - proposed_new: resolution_status 'unresolved', evidence
      outcome 'proposed_new_player', proposed_new_player True,
      candidate_entity_id NULL, no live registry link, and no
      identity_exception block.
    A null batting PA is mappable only when the row's
    validation flags carry 'null_pa' (A6)."""
    identities = {}
    games = {}
    stats = []
    excluded = []
    for row in rows:
        try:
            bis = bis_of(row)
            if not (isinstance(bis, str) and len(bis) == 8):
                raise ValueError(f'BIS id not an 8-char string: {bis!r}')
            name = name_of(row)
            gid = game_of(row)
            parts = gid.split('|')
            if len(parts) != 4 or parts[0] != 'npb':
                raise ValueError(f'game_id shape: {gid!r}')
            raw = row['raw']
            if raw['date'] != parts[1]:
                raise ValueError(f'date/game_id mismatch at {gid}')
            away, home = parts[2].upper(), parts[3].upper()
            vflags = (row.get('validation_detail') or {}).get(
                'flags', [])
            if row['row_kind'] == 'batter_game':
                if raw['team'] not in (away, home) or \
                        raw['opponent'] not in (away, home) or \
                        raw['team'] == raw['opponent']:
                    raise ValueError(f'batter team/opponent vs game_id '
                                     f'at {gid}')
                mapped = map_batter(raw)
                if raw.get('pa') is None and \
                        'null_pa' not in vflags:
                    raise ValueError(f'unflagged NULL pa at {gid} {bis}')
                if raw.get('pa') is not None and \
                        'null_pa' in vflags:
                    raise ValueError(f'null_pa flag on a row with a '
                                     f'PA value at {gid} {bis}')
            elif row['row_kind'] == 'pitcher_game':
                if raw['team'] not in (away, home):
                    raise ValueError(f'pitcher team vs game_id at {gid}')
                mapped = map_pitcher(raw)
            else:
                raise ValueError(f"row_kind {row['row_kind']!r}")
            ev = row['evidence']
            status = row['resolution_status']
            cand = row.get('candidate_entity_id')
            prob = exception_block_problem(ev, bis)
            if prob:
                raise ValueError(prob)
            if status == 'matched':
                if ev.get('outcome') != 'matched' or \
                        ev.get('proposed_new_player') is not False:
                    raise ValueError(
                        f"matched identity with wrong evidence "
                        f"outcome: {ev.get('outcome')!r} proposed="
                        f"{ev.get('proposed_new_player')!r}")
                if bis not in existing_links:
                    raise ValueError(
                        f'matched BIS {bis} has no live npb_bis link')
                if cand != existing_links[bis]:
                    raise ValueError(
                        f'matched BIS {bis} candidate {cand!r} != '
                        f'live registry entity '
                        f'{existing_links[bis]!r}')
                wname = existing_names.get(bis)
                if bis == EXCEPTION_BIS_ID:
                    if name != EXCEPTION_UNIT_NAME or \
                            wname != EXCEPTION_WAREHOUSE_NAME:
                        raise ValueError(
                            f'excepted BIS {bis} name forms are '
                            f'unit {name!r} / warehouse {wname!r}, '
                            f'not the pinned pair')
                elif name != wname:
                    raise ValueError(
                        f'matched BIS {bis} unit name {name!r} != '
                        f'warehouse name {wname!r} (no exception '
                        f'covers this id)')
                iclass, entity = 'matched', existing_links[bis]
            elif status == 'unresolved':
                if ev.get('outcome') != 'proposed_new_player' or \
                        ev.get('proposed_new_player') is not True:
                    raise ValueError(
                        f"proposed-new identity with wrong evidence "
                        f"outcome: status={status!r} outcome="
                        f"{ev.get('outcome')!r} proposed="
                        f"{ev.get('proposed_new_player')!r}")
                if cand is not None:
                    raise ValueError(
                        f'proposed-new BIS {bis} carries candidate '
                        f'{cand!r}')
                if bis in existing_links:
                    raise ValueError(
                        f'proposed-new BIS {bis} already has a live '
                        f'npb_bis link to {existing_links[bis]}')
                iclass, entity = 'proposed_new', None
            else:
                raise ValueError(
                    f'identity status {status!r} is neither of the '
                    f'two clean classes')
            ident = identities.setdefault(
                bis, {'bis': bis, 'names': set(), 'rows': [],
                      'class': iclass, 'entity_id': entity})
            if ident['class'] != iclass or \
                    ident['entity_id'] != entity:
                raise ValueError(
                    f'BIS {bis} carries mixed identity classes')
            ident['names'].add(name)
            ident['rows'].append(row['row_index'])
            games.setdefault(gid, {'game_id': gid, 'date': parts[1],
                                   'away': away, 'home': home})
            stats.append({'staging_row_id': row['staging_row_id'],
                          'row_index': row['row_index'],
                          'kind': row['row_kind'], 'bis': bis,
                          'game_id': gid, 'mapped': mapped})
        except (ValueError, KeyError, TypeError) as e:
            excluded.append({'row_index': row['row_index'],
                             'staging_row_id': row['staging_row_id'],
                             'reason': str(e)})
    for bis, ident in identities.items():
        if len(ident['names']) != 1:
            excluded.append({'bis': bis,
                             'reason': f'per-BIS name inconsistency: '
                                       f'{sorted(ident["names"])}'})
    return identities, games, stats, excluded


def thin_evidence_block(identities, stats, rows_by_index):
    """A3: the thin-evidence designation, DERIVED from the
    staged identity evidence at plan/promotion time (never
    hard-coded): every proposed_new identity whose staged
    support is exactly one row in exactly one game, per the
    assessment's definition (the Nov 16 pattern, ChatGPT
    ruling 2026-12-18 item 1). Queryable shape: the criterion,
    the count, and one entry per identity carrying its BIS
    id, name, team, staged row count, supporting game count
    and game ids. The count (34 on this batch's evidence) is
    an expectation the derivation rechecks against live
    evidence, not a value the tool forces: any evidence change
    moves the derived block, and the pinned-plan comparisons
    in promote() and verify() then fail."""
    games_by_bis = {}
    for s in stats:
        games_by_bis.setdefault(s['bis'], set()).add(s['game_id'])
    entries = []
    for bis in sorted(identities):
        ident = identities[bis]
        if ident['class'] != 'proposed_new':
            continue
        games = sorted(games_by_bis.get(bis, set()))
        if len(ident['rows']) == 1 and len(games) == 1:
            row = rows_by_index[ident['rows'][0]]
            entries.append({
                'identity_key': bis,
                'name': sorted(ident['names'])[0],
                'team': row['raw']['team'],
                'staged_rows': len(ident['rows']),
                'supporting_games': len(games),
                'game_ids': games})
    return {'criterion': THIN_CRITERION, 'count': len(entries),
            'identities': entries}


def identity_exception_block(identities):
    """A4: the plan-level exception block, derived from the
    analyzed identities (analyze() has already enforced the
    pinned shape on every row). None when the excepted BIS id
    is not in the batch."""
    ident = identities.get(EXCEPTION_BIS_ID)
    if ident is None:
        return None
    return {'bis_id': EXCEPTION_BIS_ID,
            'unit_name_jp': EXCEPTION_UNIT_NAME,
            'warehouse_name_jp': EXCEPTION_WAREHOUSE_NAME,
            'name_forms_preserved': [EXCEPTION_UNIT_NAME,
                                     EXCEPTION_WAREHOUSE_NAME],
            'disposition_file': EXCEPTION_DISPOSITION_FILE,
            'disposition_sha256': EXCEPTION_DISPOSITION_SHA,
            'authority': EXCEPTION_AUTHORITY,
            'unit_rows': len(ident['rows']),
            'handling': 'matched to the existing warehouse '
                        'player; promotion creates no player '
                        'for this id; the name disagreement is '
                        'confined to the pinned pair'}


def payloadcheck():
    def ev_new(extra=None):
        ev = {'outcome': 'proposed_new_player',
              'proposed_new_player': True}
        if extra:
            ev.update(extra)
        return ev

    def ev_matched(extra=None):
        ev = {'outcome': 'matched', 'proposed_new_player': False}
        if extra:
            ev.update(extra)
        return ev

    def mk(i, kind, raw, status='unresolved', evidence=None,
           candidate=None, flags=()):
        return {'staging_row_id': f's{i}', 'row_index': i,
                'row_kind': kind, 'raw': raw,
                'resolution_status': status,
                'candidate_entity_id': candidate,
                'evidence': evidence if evidence is not None
                else ev_new(),
                'validation_detail': {'flags': list(flags)}}

    EXC_BLK = {'bis_id': EXCEPTION_BIS_ID,
               'unit_name_jp': EXCEPTION_UNIT_NAME,
               'warehouse_name_jp': EXCEPTION_WAREHOUSE_NAME,
               'name_forms_preserved': [EXCEPTION_UNIT_NAME,
                                        EXCEPTION_WAREHOUSE_NAME],
               'disposition_file': EXCEPTION_DISPOSITION_FILE,
               'disposition_sha256': EXCEPTION_DISPOSITION_SHA,
               'authority': EXCEPTION_AUTHORITY}
    LINKS = {'20000002': 'player-m',
             EXCEPTION_BIS_ID: 'player-yam'}
    NAMES = {'20000002': '既存選手',
             EXCEPTION_BIS_ID: EXCEPTION_WAREHOUSE_NAME}
    bat = {'game_id': 'npb|2026-04-28|fuk|hok', 'date': '2026-04-28',
           'team': 'FUK', 'opponent': 'HOK', 'bis_id': '01205138',
           'name_jp': 'テスト', 'pa': 4, 'ab': 3, 'r': 1, 'h': 1,
           'doubles': 0, 'triples': 0, 'hr': 0, 'rbi': 1, 'bb': 1,
           'hbp': 0, 'so': 1, 'sb': 0, 'sh': 0, 'sf': 0, 'gidp': 0}
    pit = {'game_id': 'npb|2026-04-28|fuk|hok', 'date': '2026-04-28',
           'team': 'FUK', 'line_index': 0,
           'line': {'marker': '○', 'bis_id': '10000001',
                    'name_jp': 'テスト投手', 'pitches': 90, 'bf': 20,
                    'outs': 18, 'h': 3, 'hr': 0, 'bb': 1, 'hbp': 0,
                    'k': 5, 'r': 0, 'er': 0}}
    res = {}
    # T1 allow: clean proposed-new batter (leading-zero BIS) +
    # clean proposed-new pitcher map fully
    _, _, stats, exc = analyze(
        [mk(0, 'batter_game', dict(bat)),
         mk(1, 'pitcher_game', json.loads(json.dumps(pit)))],
        LINKS, NAMES)
    res['T1'] = (exc == [] and len(stats) == 2
                 and stats[1]['mapped']['decision'] == 'W'
                 and stats[1]['mapped']['is_starter'] is True)
    # T2 block: same BIS with two different sourced names
    b2 = dict(bat)
    b2['name_jp'] = '別名'
    _, _, _, exc = analyze([mk(0, 'batter_game', dict(bat)),
                            mk(1, 'batter_game', b2)], LINKS, NAMES)
    res['T2'] = len(exc) == 1
    # T3 block: marker outside the closed vocabulary
    p3 = json.loads(json.dumps(pit))
    p3['line']['marker'] = 'X'
    _, _, _, exc = analyze([mk(0, 'pitcher_game', p3)], LINKS, NAMES)
    res['T3'] = len(exc) == 1
    # T4 A6: NULL pa refused without the loader's null_pa flag,
    # allowed with it, and the flag on a valued row refused
    b4 = dict(bat)
    b4['pa'] = None
    _, _, _, exc = analyze([mk(0, 'batter_game', b4)], LINKS, NAMES)
    res['T4a'] = len(exc) == 1
    _, _, stats, exc = analyze(
        [mk(0, 'batter_game', dict(b4), flags=('null_pa',))],
        LINKS, NAMES)
    res['T4b'] = (exc == []
                  and stats[0]['mapped']['plate_appearances'] is None)
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', dict(bat), flags=('null_pa',))],
        LINKS, NAMES)
    res['T4c'] = len(exc) == 1
    # T5 the two classes, each side refused when malformed
    bm = dict(bat)
    bm['bis_id'] = '20000002'
    bm['name_jp'] = '既存選手'
    idn, _, stats, exc = analyze(
        [mk(0, 'batter_game', bm, status='matched',
            evidence=ev_matched(), candidate='player-m')],
        LINKS, NAMES)
    res['T5a'] = (exc == [] and idn['20000002']['class'] == 'matched'
                  and idn['20000002']['entity_id'] == 'player-m')
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bm, status='matched',
            evidence=ev_matched(), candidate='player-other')],
        LINKS, NAMES)
    res['T5b'] = len(exc) == 1  # candidate != live registry entity
    bm2 = dict(bat)  # bis 01205138: staged matched, no live link
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bm2, status='matched',
            evidence=ev_matched(), candidate='player-z')],
        LINKS, NAMES)
    res['T5c'] = len(exc) == 1
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bm, status='unresolved',
            evidence=ev_new())], LINKS, NAMES)
    res['T5d'] = len(exc) == 1  # proposed-new but already linked
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', dict(bat), candidate='player-z')],
        LINKS, NAMES)
    res['T5e'] = len(exc) == 1  # proposed-new carrying a candidate
    bm3 = dict(bm)
    bm3['name_jp'] = '別人'
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bm3, status='matched',
            evidence=ev_matched(), candidate='player-m')],
        LINKS, NAMES)
    res['T5f'] = len(exc) == 1  # matched name disagreement, no cover
    # T6 block: negative counting value
    b6 = dict(bat)
    b6['so'] = -1
    _, _, _, exc = analyze([mk(0, 'batter_game', b6)], LINKS, NAMES)
    res['T6'] = len(exc) == 1
    # T7 A4 allowed case: the excepted BIS, matched, unit form
    # in the raw row, warehouse form in the registry, the exact
    # pinned exception block in evidence
    bx = dict(bat)
    bx['bis_id'] = EXCEPTION_BIS_ID
    bx['name_jp'] = EXCEPTION_UNIT_NAME
    idn, _, _, exc = analyze(
        [mk(0, 'batter_game', bx, status='matched',
            evidence=ev_matched({'identity_exception':
                                 dict(EXC_BLK)}),
            candidate='player-yam')], LINKS, NAMES)
    res['T7'] = (exc == []
                 and idn[EXCEPTION_BIS_ID]['class'] == 'matched')
    # T8 A4 blocked cases (workspace rule 2026-11-24: blocked
    # cases ship alongside the allowed case)
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bm, status='matched',
            evidence=ev_matched({'identity_exception':
                                 dict(EXC_BLK)}),
            candidate='player-m')], LINKS, NAMES)
    res['T8a'] = len(exc) == 1  # block on a non-excepted BIS
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bx, status='matched',
            evidence=ev_matched(), candidate='player-yam')],
        LINKS, NAMES)
    res['T8b'] = len(exc) == 1  # excepted BIS missing its block
    bad_blk = dict(EXC_BLK)
    bad_blk['disposition_sha256'] = '0' * 64
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bx, status='matched',
            evidence=ev_matched({'identity_exception': bad_blk}),
            candidate='player-yam')], LINKS, NAMES)
    res['T8c'] = len(exc) == 1  # wrong disposition hash
    bad_blk2 = dict(EXC_BLK)
    bad_blk2['name_forms_preserved'] = [EXCEPTION_WAREHOUSE_NAME,
                                        EXCEPTION_UNIT_NAME]
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bx, status='matched',
            evidence=ev_matched({'identity_exception': bad_blk2}),
            candidate='player-yam')], LINKS, NAMES)
    res['T8d'] = len(exc) == 1  # name-form pair not the pinned pair
    bx2 = dict(bx)
    bx2['name_jp'] = EXCEPTION_WAREHOUSE_NAME
    _, _, _, exc = analyze(
        [mk(0, 'batter_game', bx2, status='matched',
            evidence=ev_matched({'identity_exception':
                                 dict(EXC_BLK)}),
            candidate='player-yam')], LINKS, NAMES)
    res['T8e'] = len(exc) == 1  # unit form not the pinned unit form
    # T9 A3: thin-evidence derivation — exactly one staged row
    # in exactly one game, proposed_new only
    rows9 = [mk(0, 'batter_game', dict(bat)),
             mk(1, 'pitcher_game', json.loads(json.dumps(pit))),
             mk(2, 'batter_game', dict(bat, game_id='npb|2026-04-29|fuk|hok',
                                       date='2026-04-29')),
             mk(3, 'batter_game', bm, status='matched',
                evidence=ev_matched(), candidate='player-m')]
    idn9, _, stats9, exc9 = analyze(rows9, LINKS, NAMES)
    by_index9 = {r['row_index']: r for r in rows9}
    thin9 = thin_evidence_block(idn9, stats9, by_index9)
    res['T9'] = (exc9 == [] and thin9['count'] == 1
                 and thin9['identities'][0]['identity_key']
                 == '10000001'
                 and thin9['identities'][0]['staged_rows'] == 1
                 and thin9['identities'][0]['supporting_games'] == 1
                 and thin9['identities'][0]['team'] == 'FUK')
    # T10 Q2: per-ID BIS lookup — states and digest sensitivity
    ids10 = ['10000001', '01205138', '20000002']
    r_abs = per_id_bis_results(ids10, {})
    r_link = per_id_bis_results(ids10, {'01205138': 'player-x'})
    res['T10'] = (all(x['state'] == 'absent' for x in r_abs)
                  and [x for x in r_link if x['state'] == 'linked']
                  == [{'bis': '01205138', 'state': 'linked',
                       'entity_id': 'player-x'}]
                  and per_id_digest(r_abs) != per_id_digest(r_link))
    # T11 Q1: status equality — 'staged' (non-terminal, passed
    # the v1 blocklist) is refused; 'registered' tied to the
    # Night 3 pass shape passes; the Night 8 shape (0 matched)
    # is refused on this batch's expectation
    exp11 = {'staging_rows': 2, 'matched_bis': 1,
             'proposed_new_bis': 1}
    rec_ok = {'staged': 2, 'validated': 2, 'accepted': 2,
              'rejected': 0, 'quarantined': 0, 'matched': 1,
              'ambiguous': 0, 'unresolved': 1, 'delta': 0,
              'verdict': 'pass'}
    st11_ok = {'run_status': 'registered',
               'validations': {'accepted': 2},
               'reconciliations': [rec_ok]}
    st11_bad = dict(st11_ok, run_status='staged')
    rec_n8 = dict(rec_ok, matched=0, unresolved=2)
    st11_n8 = dict(st11_ok, reconciliations=[rec_n8])
    res['T11'] = (q1_problems(st11_ok, exp11) == []
                  and any('Q1_RUN_STATUS_STOP' in p
                          for p in q1_problems(st11_bad, exp11))
                  and q1_problems(st11_n8, exp11) != [])
    # T12 flag 1: competition preflight — exact reuse, clean
    # create, and a normalised-key collision refused
    reg12 = [{'competition_id': 'c1', 'sport_key': 'baseball',
              'canonical_name': 'NPB League'}]
    clash12 = [{'competition_id': 'c2', 'sport_key': 'baseball',
                'canonical_name': 'NPB  League'}]
    try:
        competition_preflight(reg12 + clash12, 'NPB League',
                              'baseball')
        clash_refused = False
    except ValueError:
        clash_refused = True
    res['T12'] = (competition_preflight(reg12, 'NPB League',
                                        'baseball')
                  == ('reuse', 'c1')
                  and competition_preflight([], 'NPB League',
                                            'baseball')
                  == ('create', None)
                  and clash_refused)
    # T13 Q3: evidence lineage audit — a row missing a lineage
    # key counts as replaced; the merged post-promotion shape
    # (lineage + promotion keys) passes the post audit, and a
    # pre-promotion row fails the post audit
    full_ev = {k: True for k in LINEAGE_KEYS}
    row_ok = {'staging_row_id': 's-ok', 'evidence': dict(full_ev)}
    row_bad = {'staging_row_id': 's-bad',
               'evidence': {'proposed_new_player': True}}
    post_ev = dict(full_ev)
    post_ev.update({k: 'x' for k in PROMOTION_EVIDENCE_KEYS})
    row_post = {'staging_row_id': 's-post', 'evidence': post_ev}
    res['T13'] = (evidence_replaced_rows([row_ok], 'pre') == []
                  and evidence_replaced_rows([row_bad], 'pre')
                  == ['s-bad']
                  and evidence_replaced_rows([row_post], 'post')
                  == []
                  and evidence_replaced_rows([row_ok], 'post')
                  == ['s-ok'])
    # T14 v3: merge_partners — complete set merges clean; a
    # missing validation, a missing identity and a duplicated
    # partner are each NAMED (never silently dropped, the v2
    # inner-join failure shape)
    stg = [{'staging_row_id': 's0'}, {'staging_row_id': 's1'}]
    val = [{'staging_row_id': 's0'}, {'staging_row_id': 's1'}]
    idn = [{'staging_row_id': 's0'}, {'staging_row_id': 's1'}]
    rows_ok, probs_ok = merge_partners(stg, val, idn)
    _, probs_mv = merge_partners(stg, val[:1], idn)
    _, probs_mi = merge_partners(stg, val, idn[:1])
    _, probs_dup = merge_partners(
        stg, val + [{'staging_row_id': 's1'}], idn)
    res['T14'] = (len(rows_ok) == 2 and probs_ok == []
                  and probs_mv == ['s1: missing validation partner']
                  and probs_mi == ['s1: missing identity partner']
                  and probs_dup == ['s1: duplicate validation '
                                    'partners x2'])
    # T15 v3: evidence digest — stable on identical rows,
    # changes on a disposition flip, an evidence-text change,
    # and a dropped row
    def erow(i, disp='accepted', ev='{"a": 1}', det='{"f": []}'):
        return {'staging_row_id': f's{i}', 'row_index': i,
                'row_hash_sha256': f'h{i}',
                'resolution_status': 'unresolved',
                'evidence_text': ev, 'disposition': disp,
                'validation_detail_text': det}
    base_rows = [erow(0), erow(1)]
    d_base = evidence_digest(base_rows)
    res['T15'] = (
        evidence_digest([dict(r) for r in base_rows]) == d_base
        and evidence_digest([erow(0), erow(1, disp='rejected')])
        != d_base
        and evidence_digest([erow(0), erow(1, ev='{"a": 2}')])
        != d_base
        and evidence_digest([erow(0)]) != d_base)
    # T16 v3: BIS set digest — changes when one per-ID outcome
    # flips absent -> linked
    r_abs = per_id_bis_results(['10000001', '20000002'], {})
    r_one = per_id_bis_results(['10000001', '20000002'],
                               {'20000002': 'player-y'})
    res['T16'] = (bis_set_digest(r_abs) != bis_set_digest(r_one)
                  and bis_set_lines(r_one)[1]
                  == '20000002|linked|player-y')
    # T17 v3: transaction builders — SERIALIZABLE begin, the
    # lock set in the pinned order, the guard's named stops
    # (including the Night 3 anchor check and the three-way
    # BIS checks), LEFT JOIN digest expressions, the
    # reconciliation pass shape for this batch, and the
    # postcheck's in-transaction STABLE evidence re-read (the
    # ASIM_VAL closure, on the baseline that survives the
    # tool's own identity transitions — drill attempt-1 fix)
    locks = txn_lock_sql()
    guard_sql, ev_q, bis_q = build_guard_sql(
        {'run_id': '00000000-0000-4000-8000-000000000000'},
        {'players': [{'bis': '10000001', 'id': 'p-new',
                      'action': 'create'},
                     {'bis': '20000002', 'id': 'player-m',
                      'action': 'link_existing'}]})
    extra = build_postcheck_extra_sql(
        {'run_id': '00000000-0000-4000-8000-000000000000'},
        {'stable_evidence_digest': 'x'})
    s_pre = stable_evidence_digest(base_rows)
    own = [dict(r) for r in base_rows]
    for r in own:
        r['resolution_status'] = 'created_at_promotion'
        r['evidence_text'] = '{"a": 1, "promoted_player_id": "p"}'
    no_partner = [dict(base_rows[0]),
                  {k: v for k, v in base_rows[1].items()
                   if k not in ('resolution_status',
                                'evidence_text')}]
    res['T17'] = (
        'SERIALIZABLE' in txn_begin_sql()[0]
        and locks == tuple(
            f'LOCK TABLE {t} IN {m} MODE;'
            for t, m in TXN_LOCK_TABLES)
        and 'TXN_MISSING_VALIDATION_STOP' in guard_sql
        and 'TXN_MISSING_IDENTITY_STOP' in guard_sql
        and 'TXN_PARTNER_COUNT_STOP' in guard_sql
        and 'TXN_DUPLICATE_PROMOTION_STOP' in guard_sql
        and 'TXN_ANCHOR_STOP' in guard_sql
        and 'Q1_RUN_STATUS_STOP in-transaction' in guard_sql
        and 'proposed-new npb_bis' in guard_sql
        and 'matched npb_bis link moved' in guard_sql
        and 'matched npb_bis link missing' in guard_sql
        and 'identities_matched = 264' in guard_sql
        and 'identities_unresolved = 129' in guard_sql
        and 'TXN_RECONCILIATION_STOP' in guard_sql
        and 'TXN_VALIDATIONS_STOP' in guard_sql
        and ev_q.count('LEFT JOIN') == 2
        and "coalesce(md5(i.evidence::text), '<missing>')"
        in ev_q
        and 'LEFT JOIN core.external_identity' in bis_q
        and 'TXN_POSTCHECK_EVIDENCE_STOP' in extra
        and 'TXN_POSTCHECK_VALIDATIONS_FAIL' in extra
        and 'stable evidence digest changed' in extra
        and "'x'" in extra
        and 'md5(i.evidence::text)' not in extra
        and 'i.resolution_status' not in extra
        and stable_evidence_digest(own) == s_pre
        and evidence_digest(own) != d_base
        and stable_evidence_digest(
            [erow(0), erow(1, disp='rejected')]) != s_pre
        and stable_evidence_digest(no_partner) != s_pre)
    # T18 v3 GAP-C1: the guard-phase competition recheck —
    # a locked registry identical to the planning read passes
    # (create and reuse outcomes); a colliding row committed
    # in the window between that read and lock acquisition
    # refuses on the preflight's ValueError; a create-vs-reuse
    # flip, a renamed reuse target and a deleted reuse target
    # each produce an outcome differing from the plan and
    # refuse; the registry SELECT targets core.competition
    # and its output parses into preflight-shaped rows
    plan_create = {'id': U('n3-competition|NPB League'),
                   'action': 'create', 'name': 'NPB League'}
    plan_reuse = {'id': 'c1', 'action': 'reuse',
                  'name': 'NPB League'}
    reg_exact = [{'competition_id': 'c1', 'sport_key': 'baseball',
                  'canonical_name': 'NPB League'}]
    reg_clash = [{'competition_id': 'c2', 'sport_key': 'baseball',
                  'canonical_name': 'NPB  League'}]
    reg_renamed = [{'competition_id': 'c1',
                    'sport_key': 'baseball',
                    'canonical_name': 'NPB League (renamed)'}]
    res['T18'] = (
        competition_guard_problem([], plan_create) is None
        and competition_guard_problem(reg_exact, plan_reuse)
        is None
        and competition_guard_problem(reg_clash, plan_create)
        is not None
        and competition_guard_problem(reg_exact, plan_create)
        is not None
        and competition_guard_problem(reg_renamed, plan_reuse)
        is not None
        and competition_guard_problem([], plan_reuse) is not None
        and 'FROM core.competition' in sql_competition_registry()
        and 'chr(9)' in sql_competition_registry()
        and parse_competition_registry(
            ['c1\tbaseball\tNPB League']) == reg_exact)
    # T19 A3/A11: the plan digest binds the thin-evidence block
    # and the exception block — changing either, and only
    # either, changes the digest
    mini = {'players': [{'bis': '10000001', 'id': 'p1',
                         'name': 'n1', 'action': 'create'}],
            'events': {}, 'competition': plan_create,
            'sport': {'key': 'baseball',
                      'pre_existing': True,
                      'action': 'exists_noop'},
            'promotion_id': 'promo-x',
            'stats': [{'staging_row_id': 's0', 'stat_id': 'st0'}],
            'run_id': 'run-x', 'run_status_pre': 'registered',
            'validations_summary': {'by_disposition': [], 'total': 0,
                                    'all_accepted': True},
            'reconciliation_summary': [],
            'bis_per_id': {'count': 1, 'digest': 'd'},
            'evidence_digest': 'e', 'stable_evidence_digest': 'se',
            'bis_set_digest': 'b',
            'thin_evidence': {'criterion': THIN_CRITERION,
                              'count': 0, 'identities': []},
            'identity_exception': None}
    d0 = plan_digest(mini)
    mini_thin = dict(mini, thin_evidence={
        'criterion': THIN_CRITERION, 'count': 1,
        'identities': [{'identity_key': '10000001'}]})
    mini_exc = dict(mini, identity_exception={'bis_id': 'x'})
    res['T19'] = (plan_digest(mini_thin) != d0
                  and plan_digest(mini_exc) != d0
                  and plan_digest(dict(mini)) == d0)
    for k in sorted(res):
        print(k, 'PASS' if res[k] else 'FAIL')
    if all(res.values()):
        print('PAYLOADCHECK_OK exclusion/mapping fixtures T1-T6, '
              'exception fixtures T7-T8, thin fixture T9, gate '
              'fixtures T10-T12, lineage/merge fixtures T13-T14, '
              'v3 guard fixtures T15-T18, digest-binding fixture T19')
    else:
        fail(2, 'payloadcheck fixture tests failed')

# ---------------- live state ----------------
def load_state():
    st = {}
    user = q('SELECT current_user')[0]
    st['user'] = user
    if user in IMPORTER_LOGINS:
        fail(2, f'connected as importer login {user}; promotion is an '
                f'owner one-shot, never the importer')
    # A5: locate the anchor by the loader's L0 predicate
    # (register_source.py mints a fresh uuid4 per registration;
    # production's id is a staging-record fact, not a constant).
    anchors = qtab('SELECT source_file_id FROM '
                   'imports.source_file WHERE '
                   'content_hash_sha256 = ' +
                   lit(ANCHOR_MANIFEST_SHA) + " AND league = 'NPB' "
                   "AND notes->>'dataset_key' = " +
                   lit(DATASET_KEY) +
                   " AND notes->'mapping_spec'->>'sha256' = " +
                   lit(PIN_SPEC))
    if len(anchors) != 1:
        fail(2, f'expected exactly 1 Night 3 source anchor for '
                f'the loader L0 predicate, found {len(anchors)}')
    st['anchor_source_file'] = anchors[0].split('\t')[0]
    runs = qtab('SELECT import_run_id, status, notes::text FROM '
                'imports.import_run WHERE source_file_id = ' +
                lit(st['anchor_source_file']) + '::uuid AND league = '
                "'NPB' AND mapping_spec_hash = " + lit(PIN_SPEC))
    if len(runs) != 1:
        fail(2, f'expected exactly 1 NPB pilot run for the anchor '
                f'source + spec pin, found {len(runs)}')
    f = runs[0].split('\t')
    st['run_id'], st['run_status'] = f[0], f[1]
    st['run_notes'] = json.loads(f[2])
    # v3: the row set is built WITHOUT inner joins. Staging
    # rows, validation partners and identity partners are read
    # by three separate queries and merged in Python by
    # merge_partners(), which names every staging row whose
    # partner count is not exactly one. v2's JOIN silently
    # dropped such rows from st['rows'] and detection was only
    # by aggregate count; here the equality proof is explicit
    # and per-row (st['partner_problems']).
    staging = []
    for ln in qtab('SELECT staging_row_id, row_index, row_kind, '
                   'raw_row::text, row_hash_sha256, data_class '
                   'FROM imports.staging_row WHERE import_run_id = '
                   + lit(st['run_id']) + '::uuid ORDER BY row_index'):
        f = ln.split('\t')
        staging.append({'staging_row_id': f[0],
                        'row_index': int(f[1]), 'row_kind': f[2],
                        'raw': json.loads(f[3]),
                        'row_hash_sha256': f[4], 'data_class': f[5]})
    validations = []
    for ln in qtab('SELECT v.staging_row_id, v.disposition, '
                   'v.detail::text FROM imports.row_validation v '
                   'JOIN imports.staging_row s ON '
                   's.staging_row_id = v.staging_row_id '
                   'WHERE s.import_run_id = ' + lit(st['run_id']) +
                   '::uuid'):
        f = ln.split('\t')
        validations.append({'staging_row_id': f[0],
                            'disposition': f[1],
                            'detail_text': f[2]})
    identities = []
    for ln in qtab('SELECT i.staging_row_id, '
                   'i.resolution_status, i.evidence::text, '
                   'coalesce(i.candidate_entity_id::text, \'\') FROM '
                   'imports.identity_resolution i JOIN '
                   'imports.staging_row s ON '
                   's.staging_row_id = i.staging_row_id '
                   'WHERE s.import_run_id = ' + lit(st['run_id']) +
                   '::uuid'):
        f = ln.split('\t')
        identities.append({'staging_row_id': f[0],
                           'resolution_status': f[1],
                           'evidence_text': f[2],
                           'candidate_entity_id': f[3] or None})
    merged, problems = merge_partners(staging, validations,
                                      identities)
    st['partner_problems'] = problems
    rows = []
    for m in merged:
        rows.append({
            'staging_row_id': m['staging_row_id'],
            'row_index': m['row_index'], 'row_kind': m['row_kind'],
            'raw': m['raw'], 'row_hash_sha256': m['row_hash_sha256'],
            'data_class': m['data_class'],
            'resolution_status': m['identity']['resolution_status'],
            'candidate_entity_id':
                m['identity'].get('candidate_entity_id'),
            'evidence': json.loads(m['identity']['evidence_text']),
            'evidence_text': m['identity']['evidence_text'],
            'disposition': m['validation']['disposition'],
            'validation_detail': json.loads(
                m['validation']['detail_text']),
            'validation_detail_text': m['validation']['detail_text']})
    st['rows'] = rows
    st['evidence_digest'] = evidence_digest(rows)
    st['stable_evidence_digest'] = stable_evidence_digest(rows)
    st['validations'] = {ln.split('\t')[0]: int(ln.split('\t')[1])
                         for ln in qtab(
                             'SELECT v.disposition, count(*) FROM '
                             'imports.row_validation v JOIN '
                             'imports.staging_row s ON '
                             's.staging_row_id = v.staging_row_id '
                             'WHERE s.import_run_id = ' +
                             lit(st['run_id']) + '::uuid GROUP BY '
                             'v.disposition')}
    recs = qtab('SELECT staged_count, validated_count, accepted_count, '
                'rejected_count, quarantined_count, identities_matched, '
                'identities_ambiguous, identities_unresolved, '
                'unexplained_delta, verdict FROM '
                'imports.reconciliation_report WHERE import_run_id = ' +
                lit(st['run_id']) + '::uuid')
    st['reconciliations'] = [dict(zip(
        ('staged', 'validated', 'accepted', 'rejected', 'quarantined',
         'matched', 'ambiguous', 'unresolved', 'delta', 'verdict'),
        (int(x) if x.lstrip('-').isdigit() else x
         for x in ln.split('\t')))) for ln in recs]
    st['counts'] = {k: int(q(f'SELECT count(*) FROM {t}')[0])
                    for k, t in [
                        ('players', "core.player WHERE sport_key="
                                    "'baseball'"),
                        ('events', "core.event WHERE sport_key="
                                   "'baseball'"),
                        ('bat', 'stats_baseball.batter_event_stat'),
                        ('pit', 'stats_baseball.pitcher_event_stat'),
                        ('bis_links', 'core.external_identity WHERE '
                                      'provider_id = ' +
                                      lit(BIS_PROVIDER) + '::uuid'),
                        ('src_players', 'core.player WHERE '
                                        'source_provider_id = ' +
                                        lit(SRC_PROVIDER) + '::uuid'),
                        ('promotions', 'imports.dataset_promotion')]}
    st['sport_baseball'] = int(q("SELECT count(*) FROM core.sport "
                                 "WHERE sport_key = 'baseball'")[0]) > 0
    # v2 flag 1: load the WHOLE competition registry; the
    # preflight (competition_preflight, run inside derive_plan)
    # decides reuse/create and refuses any normalised-key
    # collision, instead of v1's exact-name lookup alone.
    st['competitions'] = [
        dict(zip(('competition_id', 'sport_key', 'canonical_name'),
                 ln.split('\t')))
        for ln in qtab('SELECT competition_id::text, sport_key, '
                       'canonical_name FROM core.competition')]
    st['existing_bis_links'] = {ln.split('\t')[0]: ln.split('\t')[1]
                                for ln in qtab(
                                    'SELECT external_id, entity_id '
                                    'FROM core.external_identity WHERE '
                                    'provider_id = ' +
                                    lit(BIS_PROVIDER) + '::uuid AND '
                                    "entity_kind = 'player' AND "
                                    'external_id IS NOT NULL')}
    # A1/A4: the warehouse (canonical) name of every linked
    # player, for the matched-class name-agreement gate and the
    # pinned exception. Keyed by BIS id like existing_bis_links.
    st['existing_bis_names'] = {ln.split('\t')[0]: ln.split('\t')[1]
                                for ln in qtab(
                                    'SELECT ei.external_id, '
                                    'p.canonical_full_name FROM '
                                    'core.external_identity ei JOIN '
                                    'core.player p ON p.player_id = '
                                    'ei.entity_id WHERE ei.provider_id = '
                                    + lit(BIS_PROVIDER) + '::uuid AND '
                                    "ei.entity_kind = 'player' AND "
                                    'ei.external_id IS NOT NULL')}
    st['existing_promotion'] = q(
        'SELECT promotion_id FROM imports.dataset_promotion WHERE '
        'dataset_key = ' + lit(DATASET_KEY))
    return st


def flag_counts(rows):
    fc = {}
    for r in rows:
        for fl in r['validation_detail'].get('flags', []):
            fc[fl] = fc.get(fl, 0) + 1
    return fc


def derive_plan(st):
    if st.get('partner_problems'):
        fail(2, 'MISSING_PARTNER_STOP the staged row set is not '
                'exactly partnered (staging vs validation/'
                'identity equality proof failed): ' +
                '; '.join(st['partner_problems'][:5]) +
                f" ({len(st['partner_problems'])} problem(s))")
    identities, games, stats, excluded = analyze(
        st['rows'], st['existing_bis_links'],
        st['existing_bis_names'])
    if excluded:
        fail(2, f'EXCLUSION_STOP {len(excluded)} row(s)/identities '
                f'would be excluded; the assessment permits no '
                f'partial promotion: '
                f'{json.dumps(excluded[:5], ensure_ascii=False)}')
    plan = {'dataset_key': DATASET_KEY, 'run_id': st['run_id'],
            'run_status_pre': st['run_status'],
            'promotion_id': U('promo|' + DATASET_KEY),
            'excluded': []}
    plan['sport'] = {'key': 'baseball', 'display_name': 'Baseball',
                     'pre_existing': st['sport_baseball'],
                     'action': 'exists_noop' if st['sport_baseball']
                               else 'create_in_transaction'}
    try:
        plan['competition'] = competition_outcome(
            st['competitions'], COMPETITION_NAME, 'baseball')
    except ValueError as e:
        fail(2, f'COMPETITION_PREFLIGHT_STOP {e}')
    # A1/A7: one plan entry per staged BIS id. Matched ids bind
    # the EXISTING registry player (id and warehouse name from
    # the live registry; no link is created); proposed_new ids
    # bind the deterministic created player + link ids.
    plan['players'] = []
    for bis, ident in sorted(identities.items()):
        if ident['class'] == 'matched':
            plan['players'].append({
                'bis': bis, 'id': ident['entity_id'],
                'name': st['existing_bis_names'][bis],
                'link_id': None,
                'row_count': len(ident['rows']),
                'action': 'link_existing'})
        else:
            plan['players'].append({
                'bis': bis, 'id': U('n3-player|bis:' + bis),
                'name': sorted(ident['names'])[0],
                'link_id': U('n3-link|bis:' + bis),
                'row_count': len(ident['rows']),
                'action': 'create'})
    pid_by_bis = {p['bis']: p['id'] for p in plan['players']}
    plan['events'] = {gid: U('n3-event|' + gid) for gid in sorted(games)}
    for s in stats:
        s['player_id'] = pid_by_bis[s['bis']]
        s['event_id'] = plan['events'][s['game_id']]
        s['stat_id'] = U(('n3-bat|' if s['kind'] == 'batter_game'
                          else 'n3-pit|') + s['staging_row_id'])
    plan['stats'] = stats
    plan['flag_counts'] = flag_counts(st['rows'])
    rows_by_index = {r['row_index']: r for r in st['rows']}
    plan['thin_evidence'] = thin_evidence_block(
        identities, stats, rows_by_index)
    plan['identity_exception'] = identity_exception_block(
        identities)
    created = [p for p in plan['players'] if p['action'] == 'create']
    existing = [p for p in plan['players']
                if p['action'] == 'link_existing']
    plan['counts'] = {
        'players': len(created),
        'players_existing': len(existing),
        'bis_links': len(created),
        'events': len(plan['events']),
        'competition': 1 if plan['competition']['action'] == 'create'
        else 0,
        'bat': sum(1 for s in stats if s['kind'] == 'batter_game'),
        'pit': sum(1 for s in stats if s['kind'] == 'pitcher_game'),
        'stats': len(stats), 'excluded_rows': 0,
        'identities_flipped': sum(p['row_count'] for p in created),
        'identities_matched': sum(p['row_count'] for p in existing)}
    # v2 Q1/Q2 evidence bound into the plan (and its digest):
    # the run's evidence summaries and the FULL per-ID BIS
    # lookup result set against the active npb_bis registry.
    plan['validations_summary'] = validations_summary(
        st['validations'])
    plan['reconciliation_summary'] = reconciliation_summary(
        st['reconciliations'])
    bis_results = per_id_bis_results(
        [p['bis'] for p in plan['players']], st['existing_bis_links'])
    plan['bis_per_id'] = {
        'count': len(bis_results),
        'linked': [r for r in bis_results
                   if r['state'] == 'linked'],
        'digest': per_id_digest(bis_results),
        'results': bis_results}
    plan['bis_registry_total'] = len(st['existing_bis_links'])
    # v3: the two digests the in-transaction guard recomputes
    # in SQL and compares — the per-row evidence digest over
    # the merged staged set, and the per-ID BIS set digest.
    # Plus the postcheck's stable evidence digest (fields the
    # promotion never writes; see stable_evidence_lines).
    plan['evidence_digest'] = st['evidence_digest']
    plan['stable_evidence_digest'] = st['stable_evidence_digest']
    plan['bis_set_digest'] = bis_set_digest(bis_results)
    return plan


def plan_digest(plan):
    core = {'players': [(p['bis'], p['id'], p['name'], p['action'])
                         for p in plan['players']],
            # A3/A4 (Nov 16 amendment pattern): the thin-evidence
            # block and the identity-exception block are bound
            # into the digest, so a change in either between
            # plan and promote changes the digest and stops
            # promote() on the EXPECTED_DIGEST comparison.
            'thin_evidence': plan['thin_evidence'],
            'identity_exception': plan['identity_exception'],
            'events': plan['events'],
            'competition': plan['competition'],
            'sport': plan['sport'],
            'promotion_id': plan['promotion_id'],
            'stat_ids': [(s['staging_row_id'], s['stat_id'])
                         for s in plan['stats']],
            'run_id': plan['run_id'],
            # v2 (audit Q1/Q2 gap): the digest now also binds
            # the run status, the validations summary, the
            # reconciliation summary, and the per-ID BIS lookup
            # (count + digest), so a change in any of them
            # between plan and promote changes the digest and
            # stops promote() on the EXPECTED_DIGEST comparison.
            'run_status': plan['run_status_pre'],
            'validations': plan['validations_summary'],
            'reconciliation': plan['reconciliation_summary'],
            'bis_per_id': {'count': plan['bis_per_id']['count'],
                           'digest': plan['bis_per_id']['digest']},
            # v3: the evidence digest and the BIS set digest
            # are bound too, so the pinned plan fixes the exact
            # evidence the in-transaction guard must re-derive.
            'evidence_digest': plan['evidence_digest'],
            # the postcheck's stable-digest baseline is bound
            # as well, so a pinned plan fixes both baselines.
            'stable_evidence_digest':
                plan['stable_evidence_digest'],
            'bis_set_digest': plan['bis_set_digest']}
    return hashlib.sha256(json.dumps(core, sort_keys=True,
                                     ensure_ascii=False).encode()
                          ).hexdigest()


def do_plan():
    st = load_state()
    plan = derive_plan(st)
    plan['baseline'] = st['counts']
    plan['digest'] = plan_digest(plan)
    json.dump(plan, open(os.environ['N3_PLAN'], 'w'), ensure_ascii=False)
    print('PLAN_TOOL_VERSION', TOOL_VERSION)
    print('PLAN_COUNTS', json.dumps(plan['counts']))
    print('PLAN_DIGEST', plan['digest'])
    print('PLAN_BASELINE', json.dumps(st['counts']))
    print('PLAN_RUN_STATUS_PRE', st['run_status'])
    print('PLAN_SPORT', json.dumps(plan['sport']))
    print('PLAN_BIS_PER_ID', json.dumps(
        {'count': plan['bis_per_id']['count'],
         'linked': len(plan['bis_per_id']['linked']),
         'digest': plan['bis_per_id']['digest'],
         'registry_total': plan['bis_registry_total']}))
    print('PLAN_THIN_EVIDENCE', json.dumps(
        {'count': plan['thin_evidence']['count'],
         'criterion': plan['thin_evidence']['criterion']},
        ensure_ascii=False))
    print('PLAN_IDENTITY_EXCEPTION', json.dumps(
        plan['identity_exception'], ensure_ascii=False))
    print('PLAN_EVIDENCE_DIGEST', plan['evidence_digest'])
    print('PLAN_STABLE_EVIDENCE_DIGEST',
          plan['stable_evidence_digest'])
    print('PLAN_BIS_SET_DIGEST', plan['bis_set_digest'])


# ---------------- selftest (live fail-closed pre-checks) ----------------
def selftest():
    st = load_state()
    plan = derive_plan(st)
    E = EXPECTED
    if st['run_status'] != REQUIRED_RUN_STATUS:
        fail(2, f"Q1_RUN_STATUS_STOP D1 run status "
                f"{st['run_status']!r} != required "
                f"{REQUIRED_RUN_STATUS!r} (equality gate, flags "
                f"ruling 2026-12-12; v1's blocklist also accepted "
                f"staged/validated/reconciled)")
    print(f"D1_OK run located uniquely, status pre = "
          f"{st['run_status']} (exact equality, Q1)")
    kinds = {}
    for r in st['rows']:
        kinds[r['row_kind']] = kinds.get(r['row_kind'], 0) + 1
    if len(st['rows']) != E['staging_rows'] or \
            kinds != {'batter_game': E['batter_rows'],
                      'pitcher_game': E['pitcher_rows']}:
        fail(2, f'D2 staging shape wrong: total={len(st["rows"])} '
                f'kinds={kinds}')
    if {r['data_class'] for r in st['rows']} != {'real_shadow'}:
        fail(2, 'D2 data_class not uniformly real_shadow')
    print(f"D2_OK staging {E['staging_rows']} = {E['batter_rows']} "
          f"batting + {E['pitcher_rows']} pitching, real_shadow")
    if st['validations'] != {'accepted': E['staging_rows']}:
        fail(2, f"D3 validations not uniformly accepted: "
                f"{st['validations']}")
    if len(st['reconciliations']) != 1:
        fail(2, f"D3 expected exactly 1 reconciliation row, found "
                f"{len(st['reconciliations'])}")
    rec = st['reconciliations'][0]
    if rec['verdict'] != 'pass' or rec['delta'] != 0 or \
            rec['staged'] != E['staging_rows'] or \
            rec['accepted'] != E['staging_rows'] or \
            rec['rejected'] != 0 or rec['quarantined'] != 0 or \
            rec['matched'] != E['matched_bis'] or \
            rec['ambiguous'] != 0 or \
            rec['unresolved'] != E['proposed_new_bis']:
        fail(2, f'D3 reconciliation does not match the Night 3 '
                f'pass shape: {rec}')
    print(f"D3_OK validations {E['staging_rows']} accepted; "
          f"reconciliation pass, delta 0, matched "
          f"{E['matched_bis']} / unresolved {E['proposed_new_bis']}")
    bad_hash = [r['row_index'] for r in st['rows']
                if row_hash(r['raw']) != r['row_hash_sha256']]
    if bad_hash:
        fail(2, f'D4 staged row hashes fail at {bad_hash[:5]}')
    print(f"D4_OK all {E['staging_rows']} staged payloads rehash "
          f"to their stored pins")
    # D5 (Q2, Night 3 form): the per-ID BIS state for all 393
    # staged ids, looked up individually against the active
    # npb_bis registry (the full result set is in the plan).
    # This batch's expected split is 264 linked / 129 absent —
    # an expectation the lookup RECHECKS (the assessment: a
    # different split without a recorded explanation aborts the
    # plan build), and analyze() has already enforced that each
    # linked entity equals the staged candidate and each absent
    # id is a clean proposed_new. An unrelated registry link
    # (not a staged ID) is recorded in the plan as
    # bis_registry_total but is not this batch's conflict.
    if plan['bis_per_id']['count'] != E['distinct_bis']:
        fail(2, f"D5 staged distinct BIS = "
                f"{plan['bis_per_id']['count']} != {E['distinct_bis']}")
    linked = plan['bis_per_id']['linked']
    if len(linked) != E['matched_bis'] or \
            plan['counts']['players'] != E['proposed_new_bis']:
        fail(2, f"D5 identity split drifted: linked "
                f"{len(linked)} / created {plan['counts']['players']} "
                f"!= expected {E['matched_bis']} / "
                f"{E['proposed_new_bis']} (a split change aborts "
                f"the plan; it is never silently accepted)")
    print(f"D5_OK identity split confirmed: {E['distinct_bis']} "
          f"distinct BIS, {len(linked)} linked (matched) / "
          f"{plan['counts']['players']} absent (proposed_new), "
          f"per-ID digest {plan['bis_per_id']['digest']}, "
          f"registry total {plan['bis_registry_total']}")
    if st['sport_baseball']:
        print("D5_SPORT_OK core.sport 'baseball' row pre-exists; the "
              "promotion transaction's ensure-insert is a no-op "
              "(production shape, M5-created row)")
    else:
        print("D5_SPORT_OK core.sport 'baseball' row absent; the "
              "promotion transaction creates it as its first "
              "statement (M5 precedent: migrations seed only "
              "'tennis')")
    if st['existing_promotion']:
        fail(2, 'D6 promotion row already exists (duplicate promotion)')
    sids = [s['staging_row_id'] for s in plan['stats']]
    arr = ','.join(lit(s) for s in sids)
    n = int(q('SELECT (SELECT count(*) FROM '
              'stats_baseball.batter_event_stat WHERE staging_row_id '
              f'= ANY(ARRAY[{arr}]::uuid[])) + (SELECT count(*) FROM '
              'stats_baseball.pitcher_event_stat WHERE staging_row_id '
              f'= ANY(ARRAY[{arr}]::uuid[]))')[0])
    if n:
        fail(2, 'D6 trusted rows already exist for batch staging rows')
    derived_ids = [p['id'] for p in plan['players']
                   if p['action'] == 'create'] + \
        list(plan['events'].values())
    arr2 = ','.join(lit(i) for i in derived_ids)
    n = int(q('SELECT (SELECT count(*) FROM core.player WHERE '
              f'player_id = ANY(ARRAY[{arr2}]::uuid[])) + '
              '(SELECT count(*) FROM core.event WHERE event_id = ANY'
              f'(ARRAY[{arr2}]::uuid[]))')[0])
    if n:
        fail(2, 'D6 derived created-player/event ids already present')
    link_ids = [p['link_id'] for p in plan['players']
                if p['action'] == 'create']
    arr3 = ','.join(lit(i) for i in link_ids)
    n = int(q('SELECT count(*) FROM core.external_identity WHERE '
              f'external_identity_id = ANY(ARRAY[{arr3}]::uuid[])')[0])
    if n:
        fail(2, 'D6 derived link ids already present')
    print('D6_OK no promotion row, no trusted rows, no derived '
          'created ids yet (the 264 matched player ids exist by '
          'design and are bound by the plan, not re-created)')
    fc = plan['flag_counts']
    if fc != {'null_pa': E['null_pa_records']}:
        fail(2, f'D7 flag counts drifted from the Night 3 record: '
                f'{fc} (expected exactly null_pa x '
                f"{E['null_pa_records']}, no other flags)")
    exc_rows = [r for r in st['rows']
                if 'identity_exception' in r['evidence']]
    if len(exc_rows) != EXCEPTION_UNIT_ROWS or \
            {bis_of(r) for r in exc_rows} != {EXCEPTION_BIS_ID}:
        fail(2, f'D7 identity_exception blocks on '
                f'{len(exc_rows)} row(s) for '
                f'{sorted({bis_of(r) for r in exc_rows})}; expected '
                f'exactly {EXCEPTION_UNIT_ROWS} rows, all BIS '
                f'{EXCEPTION_BIS_ID}')
    if plan['thin_evidence']['count'] != E['thin_evidence']:
        fail(2, f"D7 thin-evidence derivation = "
                f"{plan['thin_evidence']['count']} != the "
                f"assessment expectation {E['thin_evidence']} (the "
                f"derivation rechecks the count; it never forces "
                f"it — a drift stops here for disposition)")
    print(f"D7_OK flags exactly null_pa x {E['null_pa_records']}; "
          f"identity_exception on exactly {EXCEPTION_UNIT_ROWS} "
          f"rows, all BIS {EXCEPTION_BIS_ID}; thin-evidence "
          f"derivation = {plan['thin_evidence']['count']} "
          f"(assessment expectation {E['thin_evidence']})")
    total_pa = sum(s['mapped']['plate_appearances'] or 0
                   for s in plan['stats'] if s['kind'] == 'batter_game')
    so_bat = sum(s['mapped']['strikeouts'] for s in plan['stats']
                 if s['kind'] == 'batter_game')
    so_pit = sum(s['mapped']['strikeouts'] for s in plan['stats']
                 if s['kind'] == 'pitcher_game')
    starters = sum(1 for s in plan['stats']
                   if s['kind'] == 'pitcher_game'
                   and s['mapped']['is_starter'])
    markers = {}
    for s in plan['stats']:
        if s['kind'] == 'pitcher_game':
            d = s['mapped']['decision']
            markers[d] = markers.get(d, 0) + 1
    if total_pa != E['total_pa'] or so_bat != E['total_so'] or \
            so_pit != E['total_so'] or starters != E['starters'] or \
            markers != E['marker_decisions']:
        fail(2, f'D8 totals drift: pa={total_pa} so_bat={so_bat} '
                f'so_pit={so_pit} starters={starters} markers={markers}')
    print(f"D8_OK totals recomputed from staged payloads: PA "
          f"{E['total_pa']}, SO {E['total_so']} = K {E['total_so']}, "
          f"starters {E['starters']}, markers "
          f"{E['marker_decisions']}")
    if plan['counts']['bat'] != E['batter_rows'] or \
            plan['counts']['pit'] != E['pitcher_rows'] or \
            plan['counts']['events'] != E['games'] or \
            plan['counts']['stats'] != E['staging_rows'] or \
            plan['counts']['identities_flipped'] != \
            E['proposed_new_rows'] or \
            plan['counts']['identities_matched'] != E['matched_rows']:
        fail(2, f"D9 plan counts wrong: {plan['counts']}")
    print(f"D9_OK plan is total: {E['proposed_new_bis']} players/"
          f"links created, {E['matched_bis']} existing bound, "
          f"{E['games']} events, {E['batter_rows']} + "
          f"{E['pitcher_rows']} stats, flips "
          f"{E['proposed_new_rows']} / matched "
          f"{E['matched_rows']}, 0 excluded")
    print('D10_OK exclusion list empty (enforced inside derive_plan; '
          'any exclusion stops plan/selftest/promote before any write)')
    comp = plan['competition']
    print(f"D11_OK competition preflight (flag 1): {COMPETITION_NAME!r} "
          f"{comp['action']} id {comp['id']}; whole-registry "
          f"normalised-key scan over {len(st['competitions'])} "
          f"competitions found no collision")
    flip_set = [r for r in st['rows']
                if r['resolution_status'] == 'unresolved']
    replaced = evidence_replaced_rows(flip_set, 'pre')
    if replaced:
        fail(2, f'Q3_EVIDENCE_REPLACED_STOP D12 {len(replaced)} '
                f'identity row(s) in the expected update set have '
                f'evidence missing staging lineage keys (replaced, '
                f'not merged): {replaced[:5]}')
    print(f"D12_OK identity evidence lineage intact on all "
          f"{len(flip_set)} rows of the expected update set (the "
          f"proposed_new flip set; the matched rows are never "
          f"written; 0 replaced; Q3)")
    print(f"D13_OK v3 transaction-guard evidence bound: "
          f"partner equality proof explicit (0 missing, 0 "
          f"duplicate over {len(st['rows'])} staged rows); "
          f"evidence_digest {plan['evidence_digest']}; "
          f"bis_set_digest {plan['bis_set_digest']}; "
          f"stable_evidence_digest "
          f"{plan['stable_evidence_digest']} (postcheck "
          f"baseline: fields the promotion never writes)")
    print('SELFTEST_OK', json.dumps(plan['counts']))


# ---------------- v3 transaction session driver ----------------
class TxnError(Exception):
    """A statement inside the promotion transaction failed.
    Carries the psql stderr text; the transaction is rolled
    back (by the abort path, or by the session's death)."""

    def __init__(self, detail):
        super().__init__(detail)
        self.detail = detail


class PsqlSession:
    """One interactive psql session driven statement-by-
    statement over pipes, so promote() runs its transaction in
    phases (begin + locks + guard, optional drill hold, writes
    + postcheck + commit) on ONE connection — the construction
    that lets the PG18 drill interleave a second session
    against the REAL tool mid-transaction. Each send() appends
    a sentinel SELECT and returns the output lines produced up
    to it. psql runs with ON_ERROR_STOP=1: the first error
    terminates the session, which rolls the transaction back;
    stderr is drained on a thread and carried on TxnError."""

    def __init__(self, env):
        self.proc = subprocess.Popen(
            ['psql', '-X', '-A', '-t', '-q', '-v',
             'ON_ERROR_STOP=1'], env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1)
        self.err = []
        self._t = threading.Thread(target=self._drain,
                                   daemon=True)
        self._t.start()
        self.n = 0

    def _drain(self):
        for ln in self.proc.stderr:
            self.err.append(ln.rstrip('\n'))

    def err_text(self):
        time.sleep(0.2)
        return '\n'.join(self.err).strip()

    def send(self, sql, stage):
        self.n += 1
        sentinel = f'TXNSENTINEL{self.n}'
        try:
            self.proc.stdin.write(sql.rstrip() + '\n')
            self.proc.stdin.write(f"SELECT '{sentinel}';\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, ValueError):
            raise TxnError(f'{stage}: ' + self.err_text())
        out = []
        while True:
            ln = self.proc.stdout.readline()
            if ln == '':
                raise TxnError(f'{stage}: ' + self.err_text())
            ln = ln.rstrip('\n')
            if ln == sentinel:
                return out
            out.append(ln)

    def close(self):
        # Always close the stdin pipe explicitly, even when
        # psql has already exited: with ON_ERROR_STOP=1 the
        # first error kills psql mid-transaction, and a
        # TextIOWrapper left open past that is flushed at
        # interpreter shutdown, where flushing into the dead
        # child's broken pipe printed 'Exception ignored in:
        # <_io.TextIOWrapper ...> BrokenPipeError' noise into
        # the drill attempt-1 log on every aborted promote.
        # Closing here, with the broken-pipe case swallowed,
        # makes teardown silent on every path (commit, abort,
        # dead session); the wrapper is then already closed
        # when the interpreter finalizes it.
        try:
            if self.proc.stdin is not None and \
                    not self.proc.stdin.closed:
                try:
                    self.proc.stdin.close()
                except (BrokenPipeError, OSError, ValueError):
                    pass
            if self.proc.poll() is None:
                self.proc.wait(timeout=10)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


# ---------------- promote (single guarded transaction) ----------------
def promotion_notes(plan, st):
    return {
        'gate': 'NPB Night 3 promotion (PROMOTION_ASSESSMENT.md '
                '2026-12-19, prepared per ChatGPT\'s Night 3 '
                'staging acceptance ruling 2026-12-18; promotion '
                'executed only under its own later approval; Leo '
                'delegation 2026-11-24)',
        'batch_label': BATCH_LABEL,
        'mapping_spec': {'name': SPEC_NAME, 'version': SPEC_VERSION,
                         'sha256': PIN_SPEC},
        'partial': False,
        'promoted_rows': plan['counts']['stats'],
        'excluded_rows': 0,
        'total_staged_rows': EXPECTED['staging_rows'],
        'counts': {'players_created': plan['counts']['players'],
                   'players_existing_bound':
                       plan['counts']['players_existing'],
                   'bis_links_created': plan['counts']['bis_links'],
                   'events_created': plan['counts']['events'],
                   'competition': plan['competition'],
                   'batter_stats': plan['counts']['bat'],
                   'pitcher_stats': plan['counts']['pit'],
                   'identities_flipped_created_at_promotion':
                       plan['counts']['identities_flipped'],
                   'identities_matched_unchanged':
                       plan['counts']['identities_matched']},
        'sport_row_precondition': plan['sport'],
        'pre_promotion_count_check': {
            'staged_distinct_bis': plan['bis_per_id']['count'],
            'matched_existing': EXPECTED['matched_bis'],
            'proposed_new': EXPECTED['proposed_new_bis'],
            'pre_existing_npb_bis_links': st['counts']['bis_links'],
            'pre_existing_npb_players': st['counts']['src_players'],
            'interpretation': 'the 393 staged distinct BIS ids '
                              'split 264 matched (already linked '
                              'to the Night 8 registry players, '
                              'bound by the plan, not re-created) '
                              '/ 129 proposed_new (created by '
                              'this promotion); the split was '
                              'rechecked per-ID at plan and '
                              'promote time (assessment)'},
        'thin_evidence': plan['thin_evidence'],
        'identity_exception': plan['identity_exception'],
        'lineage': {
            'null_pa_records': plan['flag_counts'].get('null_pa', 0),
            'flag_counts': plan['flag_counts']},
        'plan_digest': plan['digest'],
        'gate_design': {
            'tool': TOOL_VERSION,
            'basis': 'batch adaptation of promote_v3 '
                     '(62a3c979...), accepted by ChatGPT '
                     '2026-12-17/18 for batch-specific use; '
                     'adaptations A1-A11 in the module docstring',
            'q1_run_status_required': REQUIRED_RUN_STATUS,
            'q1_run_status_observed': st['run_status'],
            'q1_validations': plan['validations_summary'],
            'q1_reconciliation': plan['reconciliation_summary'],
            'q2_bis_per_id': {
                'lookups': plan['bis_per_id']['count'],
                'linked': len(plan['bis_per_id']['linked']),
                'digest': plan['bis_per_id']['digest'],
                'registry_total': plan['bis_registry_total']},
            'q3_evidence': 'identity evidence merged (jsonb ||), '
                           'never replaced, on the 370 flipped '
                           'rows only; staging lineage keys '
                           'audited pre-promotion (D12) and '
                           'post-promotion (verify)',
            'isolation': 'SERIALIZABLE, lock_timeout '
                         + TXN_LOCK_TIMEOUT + '; abort on '
                         'serialization failure or changed plan; '
                         'no silent retry',
            'locks': [f'{t} {m}' for t, m in TXN_LOCK_TABLES],
            'evidence_digest': plan['evidence_digest'],
            'stable_evidence_digest':
                plan['stable_evidence_digest'],
            'postcheck_baseline': 'stable evidence digest '
                                  '(v3 drill attempt-1 fix: the '
                                  'full evidence digest cannot '
                                  'survive the promotion\'s own '
                                  'identity transitions)',
            'bis_set_digest': plan['bis_set_digest'],
            'partner_equality': 'staging set vs validation/'
                                'identity partners proven by '
                                'LEFT JOIN counts inside the '
                                'transaction; no inner-join row '
                                'set anywhere in the tool'},
        'restrictions': RESTRICTIONS,
        'research_eligible': False,
        'identities_basis': 'durable BIS IDs (npb.jp) per '
                            'npb_canonical_night3 v1; one '
                            'core.player per distinct BIS; '
                            'canonical name is the sourced name_jp '
                            'only (no English name attached, ever); '
                            'evidence-qualified, not league-verified '
                            'beyond the BIS key; BIS 23125136 under '
                            'the pinned identity exception (source '
                            'desk disposition, sha256 '
                            '8ba57e53...)'}


def promote():
    st = load_state()
    plan = derive_plan(st)
    # v2 Q1/Q2 gate recheck on this fresh state, at promotion
    # time. v1's evidence checks lived only in selftest and the
    # digest did not cover them (audit Q1/Q2 gaps); the flags
    # ruling requires the run to be tied to the passing N3
    # evidence and RECHECKED before any promotion. The named
    # refusals fire before the digest comparison so the
    # operative refusal is the specific gate.
    probs = q1_problems(st)
    if probs:
        fail(2, 'PROMOTE_GATE_STOP ' + '; '.join(probs))
    print('PROMOTE_Q1_OK run status exactly registered; Night 3 '
          'evidence (validations + reconciliation) rechecked at '
          'promotion time')
    # Q2 (Night 3 form): every per-ID live state must equal the
    # state the staged identity outcome implies — absent for a
    # proposed_new id, linked to the plan's bound entity for a
    # matched id. The first divergence is named.
    expect_state = {p['bis']: ('absent', None)
                    if p['action'] == 'create'
                    else ('linked', p['id'])
                    for p in plan['players']}
    for r in plan['bis_per_id']['results']:
        want_state, want_entity = expect_state[r['bis']]
        if r['state'] != want_state or \
                r['entity_id'] != want_entity:
            fail(2, f"Q2_BIS_LINK_STOP promote recheck: staged "
                    f"BIS {r['bis']} live state "
                    f"{r['state']}/{r['entity_id']} != staged "
                    f"outcome {want_state}/{want_entity}")
    print(f"PROMOTE_Q2_OK per-ID npb_bis recheck: "
          f"{plan['bis_per_id']['count']} lookups "
          f"({EXPECTED['matched_bis']} linked to the bound "
          f"entities, {EXPECTED['proposed_new_bis']} absent), "
          f"digest {plan['bis_per_id']['digest']}")
    plan['digest'] = plan_digest(plan)
    expected = os.environ.get('EXPECTED_DIGEST', '')
    if expected and expected != plan['digest']:
        fail(2, f'promote digest mismatch: derived {plan["digest"]} '
                f'!= pinned {expected}')
    print('PROMOTE_DIGEST', plan['digest'])
    # A11 (Nov 16 pattern): the pinned plan file is enforced —
    # its stored digest must equal the fresh derivation, and
    # its thin-evidence and exception blocks must equal the
    # freshly derived blocks field-by-field. A plan file whose
    # thin-evidence block was removed or altered refuses here,
    # before the transaction opens.
    plan_path = os.environ.get('N3_PLAN', '')
    if not plan_path or not os.path.exists(plan_path):
        fail(2, 'promote requires the pinned plan file (N3_PLAN); '
                'run the plan phase first')
    pinned = json.load(open(plan_path))
    if pinned.get('digest') != plan['digest']:
        fail(2, f"promote pinned-plan digest mismatch: file "
                f"{pinned.get('digest')} != derived "
                f"{plan['digest']}")
    if pinned.get('thin_evidence') != plan['thin_evidence']:
        fail(2, 'THIN_EVIDENCE_STOP the pinned plan file\'s '
                'thin-evidence block is missing or differs from '
                'the block derived from the staged evidence at '
                'promotion time (Nov 16 amendment pattern)')
    if pinned.get('identity_exception') != \
            plan['identity_exception']:
        fail(2, 'EXCEPTION_STOP the pinned plan file\'s identity '
                'exception block differs from the derived block')
    print('PROMOTE_PINNED_PLAN_OK pinned plan file digest, '
          'thin-evidence block and exception block all equal '
          'the fresh derivation')
    if st['existing_promotion']:
        fail(2, 'promotion row already exists; refusing to re-run')
    base = st['counts']
    fault = os.environ.get('N3TOOL_FAULT', '')
    comp = plan['competition']
    # ---- write statements (v2 generation, byte-identical) ----
    W = []
    # Ensure the FK parent for every trusted insert below:
    # migrations seed only 'tennis' in core.sport; production's
    # 'baseball' row was created inside M5's promotion
    # transaction (m5-exec/promote.py), so mirror that here.
    # ON CONFLICT DO NOTHING makes it a no-op where the row
    # already exists (production) and creates it where it does
    # not (the PG18 drill). Drill attempt 1 rolled back all
    # three promotes on this missing precondition.
    W.append("INSERT INTO core.sport (sport_key, display_name) "
             "VALUES ('baseball', 'Baseball') ON CONFLICT DO "
             "NOTHING;")
    if comp['action'] == 'create':
        W.append(f"INSERT INTO core.competition (competition_id, "
                 f"sport_key, canonical_name, competition_level, "
                 f"season_label, country_or_region, source_provider_id) "
                 f"VALUES ({lit(comp['id'])}, 'baseball', "
                 f"{lit(COMPETITION_NAME)}, 'professional', '2026', "
                 f"'Japan', {lit(SRC_PROVIDER)});")
    for gid, eid in sorted(plan['events'].items()):
        W.append(f"INSERT INTO core.event (event_id, sport_key, "
                 f"competition_id, scheduled_start_utc, venue_name, "
                 f"event_status, source_provider_id) VALUES "
                 f"({lit(eid)}, 'baseball', {lit(comp['id'])}, NULL, "
                 f"NULL, 'final', {lit(SRC_PROVIDER)});")
    for p in plan['players']:
        if p['action'] != 'create':
            continue
        W.append(f"INSERT INTO core.player (player_id, sport_key, "
                 f"canonical_full_name, source_provider_id) VALUES "
                 f"({lit(p['id'])}, 'baseball', {lit(p['name'])}, "
                 f"{lit(SRC_PROVIDER)});")
    for p in plan['players']:
        if p['action'] != 'create':
            continue
        W.append(f"INSERT INTO core.external_identity "
                 f"(external_identity_id, provider_id, entity_kind, "
                 f"entity_id, external_id, external_name_snapshot, "
                 f"normalized_name, resolution_status, resolved_by, "
                 f"resolved_at_utc) VALUES ({lit(p['link_id'])}, "
                 f"{lit(BIS_PROVIDER)}, 'player', {lit(p['id'])}, "
                 f"{lit(p['bis'])}, {lit(p['name'])}, {lit(p['name'])}, "
                 f"'matched', 'NPB Night 3 promotion (owner "
                 f"one-shot)', now());")
    for s in plan['stats']:
        m = s['mapped']
        if s['kind'] == 'batter_game':
            cols = list(BATM) + ['caught_stealing']
            vals = ', '.join(lit(m[c]) for c in cols)
            W.append(f"INSERT INTO stats_baseball.batter_event_stat "
                     f"(batter_event_stat_id, event_id, player_id, "
                     f"staging_row_id, data_class, {', '.join(cols)}, "
                     f"created_at_utc) VALUES ({lit(s['stat_id'])}, "
                     f"{lit(s['event_id'])}, {lit(s['player_id'])}, "
                     f"{lit(s['staging_row_id'])}, 'real_shadow', "
                     f"{vals}, now());")
        else:
            cols = list(PITM)
            vals = ', '.join(lit(m[c]) for c in cols)
            W.append(f"INSERT INTO stats_baseball.pitcher_event_stat "
                     f"(pitcher_event_stat_id, event_id, player_id, "
                     f"staging_row_id, data_class, is_starter, "
                     f"decision, {', '.join(cols)}, created_at_utc) "
                     f"VALUES ({lit(s['stat_id'])}, "
                     f"{lit(s['event_id'])}, {lit(s['player_id'])}, "
                     f"{lit(s['staging_row_id'])}, 'real_shadow', "
                     f"{lit(m['is_starter'])}, {lit(m['decision'])}, "
                     f"{vals}, now());")
    pid_by_sid = {s['staging_row_id']: s['player_id']
                  for s in plan['stats']}
    # A2: only the proposed_new rows flip; the matched rows are
    # never written.
    for r in st['rows']:
        if r['resolution_status'] != 'unresolved':
            continue
        ev_merge = {'promoted_player_id': pid_by_sid[r['staging_row_id']],
                    'promotion_dataset_key': DATASET_KEY,
                    'promotion_id': plan['promotion_id']}
        W.append(f"UPDATE imports.identity_resolution SET "
                 f"resolution_status = 'created_at_promotion', "
                 f"candidate_entity_id = "
                 f"{lit(pid_by_sid[r['staging_row_id']])}::uuid, "
                 f"resolved_at_utc = now(), resolved_by = "
                 f"'npb_night3_promotion (owner one-shot)', evidence = "
                 f"evidence || {sql_json(ev_merge)} WHERE "
                 f"staging_row_id = {lit(r['staging_row_id'])}::uuid;")
    notes = promotion_notes(plan, st)
    W.append(f"INSERT INTO imports.dataset_promotion (promotion_id, "
             f"import_run_id, dataset_key, league, research_eligible, "
             f"promotion_status, approved_by, approved_at_utc, notes) "
             f"VALUES ({lit(plan['promotion_id'])}, "
             f"{lit(st['run_id'])}, {lit(DATASET_KEY)}, 'NPB', false, "
             f"'promoted', {lit(APPROVED_BY)}, now(), "
             f"{sql_json(notes)});")
    run_merge = {'promotion': {'dataset_key': DATASET_KEY,
                               'promotion_id': plan['promotion_id'],
                               'promoted_rows': plan['counts']['stats'],
                               'excluded_rows': 0,
                               'plan_digest': plan['digest']}}
    W.append(f"UPDATE imports.import_run SET status = 'promoted', "
             f"finished_at_utc = now(), notes = notes || "
             f"{sql_json(run_merge)} WHERE import_run_id = "
             f"{lit(st['run_id'])}::uuid;")
    if fault == 'midway':
        W.append('SELECT 1/0; -- injected midway fault (drill only)')
    exp = {'players': base['players'] + plan['counts']['players'],
           'events': base['events'] + plan['counts']['events'],
           'bat': base['bat'] + plan['counts']['bat'],
           'pit': base['pit'] + plan['counts']['pit'],
           'bis_links': base['bis_links'] + plan['counts']['bis_links'],
           'promotions': base['promotions'] + 1}
    if fault == 'postcheck':
        exp['players'] += 1  # wrong expectation -> postcheck must raise
    sids = ','.join(lit(s['staging_row_id']) for s in plan['stats'])
    flip_ids = {p['bis'] for p in plan['players']
                if p['action'] == 'create'}
    flip_sids = ','.join(lit(s['staging_row_id'])
                         for s in plan['stats']
                         if s['bis'] in flip_ids)
    match_sids = ','.join(lit(s['staging_row_id'])
                          for s in plan['stats']
                          if s['bis'] not in flip_ids)
    chk = []
    for label, tbl, want in [
            ('players', "core.player WHERE sport_key='baseball'",
             exp['players']),
            ('events', "core.event WHERE sport_key='baseball'",
             exp['events']),
            ('bat', 'stats_baseball.batter_event_stat', exp['bat']),
            ('pit', 'stats_baseball.pitcher_event_stat', exp['pit']),
            ('bis_links', 'core.external_identity WHERE provider_id = '
                          + lit(BIS_PROVIDER) + '::uuid',
             exp['bis_links']),
            ('promotions', 'imports.dataset_promotion',
             exp['promotions']),
            ('run_bat', 'stats_baseball.batter_event_stat WHERE '
                        'staging_row_id = ANY(ARRAY[' + sids +
                        ']::uuid[])', plan['counts']['bat']),
            ('run_pit', 'stats_baseball.pitcher_event_stat WHERE '
                        'staging_row_id = ANY(ARRAY[' + sids +
                        ']::uuid[])', plan['counts']['pit']),
            ('flipped', "imports.identity_resolution WHERE "
                        "resolution_status = 'created_at_promotion' "
                        'AND staging_row_id = ANY(ARRAY[' + flip_sids +
                        ']::uuid[])', plan['counts']['identities_flipped']),
            ('matched_intact', "imports.identity_resolution WHERE "
                        "resolution_status = 'matched' "
                        'AND staging_row_id = ANY(ARRAY[' + match_sids +
                        ']::uuid[])',
             plan['counts']['identities_matched'])]:
        chk.append(f'SELECT count(*) INTO n FROM {tbl}; '
                   f'IF n <> {want} THEN RAISE EXCEPTION '
                   f"'POSTCHECK_FAIL {label} %', n; END IF;")
    chk.append(f"SELECT count(*) INTO n FROM imports.dataset_promotion "
               f"WHERE dataset_key = {lit(DATASET_KEY)} AND "
               f"research_eligible IS FALSE AND promotion_status = "
               f"'promoted'; IF n <> 1 THEN RAISE EXCEPTION "
               f"'POSTCHECK_FAIL promotion_row %', n; END IF;")
    chk.append(f"SELECT count(*) INTO n FROM imports.import_run WHERE "
               f"import_run_id = {lit(st['run_id'])}::uuid AND status "
               f"= 'promoted'; IF n <> 1 THEN RAISE EXCEPTION "
               f"'POSTCHECK_FAIL run_status %', n; END IF;")
    chk.append(build_postcheck_extra_sql(st, plan))
    postcheck_sql = ('DO $$ DECLARE n int; s text; BEGIN ' +
                     ' '.join(chk) + ' END $$;')
    # ---- the transaction, driven in phases on ONE session ----
    guard_sql, ev_q, bis_q = build_guard_sql(st, plan)
    sess = PsqlSession(PG)

    def abort(stage, detail):
        if 'could not serialize access' in detail or \
                'deadlock detected' in detail:
            print('TXN_SERIALIZATION_ABORT serialization failure '
                  'or deadlock; aborting, no silent retry')
        print(f'{stage}: ' + ' '.join(detail.split())[:400])
        try:
            sess.send('ROLLBACK;', 'rollback')
        except TxnError:
            pass  # session already dead; its transaction is gone
        sess.close()
        print('PROMOTE_RESULT ROLLED_BACK')
        return False

    try:
        sess.send('\n'.join(txn_begin_sql() + txn_lock_sql()),
                  'begin+locks')
    except TxnError as e:
        return abort('TXN_BEGIN_STOP', e.detail)
    print('TXN_LOCKS_OK SERIALIZABLE; locked ' +
          ', '.join(t for t, _ in TXN_LOCK_TABLES))
    try:
        sess.send(guard_sql, 'guard')
        digests = sess.send(ev_q + '\n' + bis_q, 'guard digests')
        comp_lines = sess.send(sql_competition_registry(),
                               'guard competition registry')
    except TxnError as e:
        return abort('TXN_GUARD_STOP', e.detail)
    if digests != [plan['evidence_digest'], plan['bis_set_digest']]:
        return abort('TXN_GUARD_DIGEST_STOP',
                     'in-transaction digests ' +
                     json.dumps(digests) + ' != plan digests ' +
                     plan['evidence_digest'] + ' / ' +
                     plan['bis_set_digest'])
    # GAP-C1: the plan's competition outcome was decided from
    # load_state()'s PRE-LOCK registry read; re-derive it from
    # the registry as this transaction sees it under the SHARE
    # lock and require exact equality before any write (see
    # competition_guard_problem and CONDITION1_ANALYSIS.md
    # section 5). Python-side comparison is deliberate:
    # norm_competition_key() is NFKC/casefold logic SQL would
    # have to duplicate — the same pattern as the digests.
    comp_problem = competition_guard_problem(
        parse_competition_registry(comp_lines),
        plan['competition'])
    if comp_problem:
        return abort('TXN_COMPETITION_STOP', comp_problem)
    print('TXN_GUARD_OK evidence digest and BIS set digest '
          'recomputed in-transaction and equal to the plan; '
          'row-set equality, dispositions, reconciliation shape, '
          'promotion uniqueness and per-ID BIS state verified '
          'under lock; competition outcome rechecked against '
          'the locked registry (GAP-C1)')
    hold = os.environ.get('N3TOOL_HOLD_FILE', '')
    if hold:
        # Drill-only interleave hook: pause with the guard
        # passed and the locks held, so a second session's
        # concurrent change can be attempted against the REAL
        # tool mid-transaction. Never set in production. The
        # flush matters: stdout is block-buffered when
        # redirected, and the drill harness waits to SEE this
        # marker before attempting its concurrent change.
        print('TXN_HOLD_WAITING', hold, flush=True)
        deadline = time.time() + float(
            os.environ.get('N3TOOL_HOLD_TIMEOUT', '300'))
        while not os.path.exists(hold):
            if time.time() > deadline:
                return abort('TXN_HOLD_TIMEOUT',
                             'release file never appeared')
            time.sleep(0.5)
        print('TXN_HOLD_RELEASED')
    try:
        sess.send('\n'.join(W), 'writes')
    except TxnError as e:
        return abort('TXN_WRITE_STOP', e.detail)
    try:
        sess.send(postcheck_sql + '\nCOMMIT;', 'postcheck+commit')
    except TxnError as e:
        return abort('TXN_POSTCHECK_STOP', e.detail)
    sess.close()
    print('N3TOOL_SQL_OK promote')
    print('PROMOTE_RESULT COMMITTED')
    return True


# ---------------- verify (independent, against staging) ----------------
def verify():
    st = load_state()
    plan_file = os.environ.get('N3_PLAN', '')
    if not (plan_file and os.path.exists(plan_file)):
        fail(2, 'verify requires the pinned plan manifest written by '
                'the plan phase (N3_PLAN); post-promotion state no '
                'longer derives a plan because identity rows are '
                'already flipped to created_at_promotion')
    plan = json.load(open(plan_file))
    base = plan['baseline']
    now = st['counts']
    exp = {'players': base['players'] + plan['counts']['players'],
           'events': base['events'] + plan['counts']['events'],
           'bat': base['bat'] + plan['counts']['bat'],
           'pit': base['pit'] + plan['counts']['pit'],
           'bis_links': base['bis_links'] + plan['counts']['bis_links'],
           'src_players': base['src_players'] + plan['counts']['players'],
           'promotions': base['promotions'] + 1}
    bad = {k: (now[k], exp[k]) for k in exp if now[k] != exp[k]}
    if bad:
        fail(2, f'VERIFY counts mismatch {bad}')
    # field-by-field: trusted rows vs staged payloads, parsed in Python
    stat_by_sid = {s['staging_row_id']: s for s in plan['stats']}
    checked = {'batter_game': 0, 'pitcher_game': 0}
    for kind, tbl, cols in (
            ('batter_game', 'stats_baseball.batter_event_stat',
             list(BATM) + ['caught_stealing']),
            ('pitcher_game', 'stats_baseball.pitcher_event_stat',
             ['is_starter', 'decision'] + list(PITM))):
        sel = ', '.join('t.' + c for c in cols)
        for ln in qtab(f'SELECT t.staging_row_id::text, t.event_id::text, '
                       f't.player_id::text, {sel} FROM {tbl} t JOIN '
                       'imports.staging_row s ON s.staging_row_id = '
                       't.staging_row_id WHERE s.import_run_id = ' +
                       lit(st['run_id']) + '::uuid'):
            f = ln.split('\t')
            want = stat_by_sid.get(f[0])
            if want is None or want['kind'] != kind:
                fail(2, f'VERIFY trusted row without staged source: '
                        f'{f[0]}')
            if f[1] != want['event_id'] or f[2] != want['player_id']:
                fail(2, f'VERIFY link mismatch at staging row {f[0]}')
            for i, c in enumerate(cols):
                got = f[3 + i]
                wv = want['mapped'][c]
                if wv is None:
                    ok = got == ''
                elif isinstance(wv, bool):
                    ok = got == ('t' if wv else 'f')
                else:
                    ok = got == str(wv)
                if not ok:
                    fail(2, f'VERIFY field mismatch {kind} {c} at '
                            f'staging row {f[0]}: trusted={got!r} '
                            f'staged={wv!r}')
            checked[kind] += 1
    if checked != {'batter_game': EXPECTED['batter_rows'],
                   'pitcher_game': EXPECTED['pitcher_rows']}:
        fail(2, f'VERIFY trusted row counts per kind wrong: {checked}')
    # identity outcomes (A2): the 370 proposed_new rows flipped
    # to created_at_promotion; the 1,023 matched rows stayed
    # matched. Every row's candidate must be the planned player.
    flips = qtab('SELECT resolution_status, count(*) FROM '
                 'imports.identity_resolution i JOIN imports.staging_row '
                 's ON s.staging_row_id = i.staging_row_id WHERE '
                 's.import_run_id = ' + lit(st['run_id']) +
                 '::uuid GROUP BY 1')
    want_flips = sorted(['created_at_promotion\t'
                         + str(EXPECTED['proposed_new_rows']),
                         'matched\t' + str(EXPECTED['matched_rows'])])
    if sorted(flips) != want_flips:
        fail(2, f'VERIFY identity outcomes wrong: {flips}')
    pid_by_bis = {p['bis']: p['id'] for p in plan['players']}
    for r in st['rows']:
        if r['candidate_entity_id'] != pid_by_bis[bis_of(r)]:
            fail(2, f"VERIFY candidate mismatch at staging row "
                    f"{r['staging_row_id']}: "
                    f"{r['candidate_entity_id']} != planned "
                    f"{pid_by_bis[bis_of(r)]}")
    # v2 Q3: post-promotion lineage re-audit — every flipped
    # row's evidence must still carry the full staging lineage
    # key set (the merge preserved it) plus the three promotion
    # keys; a row missing lineage keys was REPLACED, not merged.
    flipped_rows = [r for r in st['rows']
                    if r['resolution_status']
                    == 'created_at_promotion']
    replaced = evidence_replaced_rows(flipped_rows, 'post')
    if replaced:
        fail(2, f'Q3_EVIDENCE_REPLACED_STOP VERIFY '
                f'{len(replaced)} identity row(s) lost staging '
                f'lineage keys at promotion: {replaced[:5]}')
    print(f"VERIFY_Q3_OK identity evidence merged on all "
          f"{len(flipped_rows)} flipped rows: lineage keys "
          f"intact, promotion keys present, 0 replaced; the "
          f"{EXPECTED['matched_rows']} matched rows untouched")
    # A4: the excepted BIS rows still carry the pinned block.
    exc_rows = [r for r in st['rows']
                if bis_of(r) == EXCEPTION_BIS_ID]
    if len(exc_rows) != EXCEPTION_UNIT_ROWS or \
            any(exception_block_problem(r['evidence'],
                                        EXCEPTION_BIS_ID)
                for r in exc_rows):
        fail(2, 'VERIFY identity exception rows drifted from '
                'the pinned block')
    print(f"VERIFY_EXCEPTION_OK BIS {EXCEPTION_BIS_ID}: "
          f"{EXCEPTION_UNIT_ROWS} matched rows, pinned exception "
          f"block intact, no player created")
    for bis, pid in pid_by_bis.items():
        if st['existing_bis_links'].get(bis) != pid:
            fail(2, f'VERIFY BIS link mismatch for {bis}')
    promo = qtab('SELECT league, research_eligible, promotion_status, '
                 'notes::text FROM imports.dataset_promotion WHERE '
                 'dataset_key = ' + lit(DATASET_KEY))
    if len(promo) != 1:
        fail(2, 'VERIFY promotion row missing')
    f = promo[0].split('\t')
    notes = json.loads(f[3])
    if f[0] != 'NPB' or f[1] != 'f' or f[2] != 'promoted' or \
            notes.get('promoted_rows') != EXPECTED['staging_rows'] or \
            notes.get('excluded_rows') != 0 or \
            notes.get('restrictions') != RESTRICTIONS:
        fail(2, f'VERIFY promotion row shape wrong: {f[:3]}')
    # A3: the stored thin-evidence block must equal the pinned
    # plan's block (Nov 16 pattern: a missing stored block is a
    # failure, not a pass).
    if notes.get('thin_evidence') != plan['thin_evidence']:
        fail(2, 'VERIFY thin-evidence block in the promotion '
                'record is missing or differs from the pinned '
                'plan block')
    print(f"VERIFY_THIN_EVIDENCE_OK stored block equals the "
          f"pinned plan block (count "
          f"{plan['thin_evidence']['count']})")
    if notes.get('identity_exception') != \
            plan['identity_exception']:
        fail(2, 'VERIFY identity exception block in the '
                'promotion record differs from the pinned plan')
    if st['run_status'] != 'promoted':
        fail(2, f"VERIFY run status {st['run_status']} != promoted")
    print('VERIFY_OK', json.dumps(now))
    print(f"VERIFY_FIELD_BY_FIELD bat={plan['counts']['bat']} "
          f"pit={plan['counts']['pit']} "
          f"players_created={plan['counts']['players']} "
          f"links_created={plan['counts']['bis_links']} "
          f"identities_flipped="
          f"{plan['counts']['identities_flipped']} "
          f"identities_matched="
          f"{plan['counts']['identities_matched']} delta=0")


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    try:
        {'payloadcheck': payloadcheck, 'plan': do_plan,
         'selftest': selftest, 'promote': promote,
         'verify': verify}[mode]()
    except KeyError:
        print('BAD_MODE')
        sys.exit(2)
