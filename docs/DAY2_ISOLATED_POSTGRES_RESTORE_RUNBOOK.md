# Day 2 — isolated PostgreSQL restore operator runbook

**Status: BLOCKED_OPERATOR.** This is the command-level database companion to
[Controlled Staging Backup and Restore](CONTROLLED_STAGING_BACKUP_RESTORE.md).
Complete its original 0070 backup/attestation (Phase 0) and synthetic task
preparation (Phase 1) first, using the existing guarded commands only after
actual separate approval. Do not treat local verification or this runbook
as a hosted receipt. The source remains read-only during backup.

## Phase 2 — take a **separate post-synthetic** task-state backup

Only after the original-state baseline has been independently captured and
`prepare` has completed, freeze source writers again. Run in the approved
**source** operator environment (from the reviewed checkout, non-root):

```bash
set -euo pipefail
set +x
umask 077
uv run --locked --extra coworker python -m scripts.staging_postgres_backup \
  --pg-bin /usr/lib/postgresql/17/bin \
  --directory /secure/private-backups/source-db
SHUDDHO_STAGING_ALLOW_OBJECT_ARCHIVE=true \
uv run --locked --extra coworker python -m scripts.staging_object_backup archive \
  --directory /secure/private-backups/staging-source-objects
```

Use the installed PostgreSQL 17-or-newer tool directory approved for this
rehearsal; do not download tools into the operator session. The first command
already restores the dump into a disposable socket-only local cluster and
checks the structural catalog, row digests and private grants. The second
must produce `archived`, not `baseline_archived`. Check the archive SHA-256
and source identities without printing rows, object keys or credentials:

```bash
uv run --locked --extra coworker python - <<'PY'
from pathlib import Path
from scripts.staging_day2_archive_attestation import _file_sha, _inventory, _private_json
from scripts.staging_object_backup import _manifest

root = Path('/secure/private-backups')
pg = _private_json(root / 'source-db/verification.json', 'Source PostgreSQL receipt')
state = _private_json(Path('/secure/path/backup-restore-state.json'), 'Prepared state')
obj, _, _ = _manifest(root / 'staging-source-objects')
if (pg.get('status') != 'verified'
        or _file_sha(root / 'source-db/coworker.dump') != pg.get('archive_sha256')
        or _inventory(pg.get('source'))['revision'] != '0073_worker_runtime_identity'
        or pg.get('source_database_fingerprint') != state['source_fingerprints']['database']
        or obj['status'] != 'archived'
        or obj['source_storage_fingerprint'] != state['source_fingerprints']['storage']):
    raise SystemExit('STOP: post-task archive verification or source identity mismatch')
print('Post-task archive integrity and source identities verified (local evidence only).')
PY
```

Keep the complete original and post-task archives in the protected volume,
immutable to other writers for the entire restore and verification window.
Close the source secret session. A backup alone does not qualify recovery.

## Phase 3 — restore into separately authorized isolated targets

**BLOCKED_OPERATOR until the actual dated Founder+C decisions exist.** Do
not execute this phase using a placeholder receipt, historical budget approval,
or the live source credentials. The operator and independent reviewer must
first verify the actual provider resource IDs (not just hostnames or hashes),
empty destination database/schema and private bucket, candidate release,
TLS trust, exact budget/time window and rollback owner. Do not use aliases
of the source bucket or any production destination. Keep source writers
frozen until the required consistent snapshot is secured.

Open a fresh, protected **target-only** secret session. Load the target
schema-owner libpq profile `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`,
`PGPASSFILE` (a private mode-0600 file), `PGSSLMODE=verify-full`, and
`PGSSLROOTCERT` (the reviewed target CA path). Use a single host, not a
connection URI, list of hosts, or service-file alias. Load only target
S3 SigV4 credentials and target runtime settings via the secure environment;
use the actual approved `SHUDDHO_STAGING_RESTORED_API_BASE_URL` and
`SHUDDHO_STAGING_API_BASE_URL=https://shuddho-api-staging.onrender.com`.
Do not load owner JWTs yet. The frozen candidate and rollout path must match
`prepare`. Do not enable workers, provider actions, public storage or Data API
access on the target.

Run the following guarded operator command **only after authorization**.
First unset `SHUDDHO_STAGING_ALLOW_BACKUP_RESTORE_EXERCISE` and execute
the block as a read-only target preflight. C and D then confirm the actual
resource IDs, frozen candidate, approval window and backup custody. Only
with that separate permission, export the existing exercise guard as `true`
and rerun the identical block. It rechecks the decision, target database
identity and empty bucket immediately before native `pg_restore`, using the
same explicit libpq profile. It is not a new restore service or an approval
issuer. Keep the terminal and any diagnostics private; never paste raw
provider errors into tickets.

```bash
set -euo pipefail
set +x
umask 077
uv run --locked --extra coworker python - <<'PY'
import hashlib
import os
import re
import stat
from pathlib import Path

import psycopg
from scripts.staging_day2_archive_attestation import _file_sha, _inventory, _private_json
from scripts.staging_day2_authorization import preflight_restored_destination, read_private_authorization
from scripts.staging_object_backup import _inventory as object_inventory, _manifest, storage_fingerprint
from scripts.staging_postgres_backup import run_pg
from scripts.staging_prerequisite_preflight import EXPECTED_BUCKET, EXPECTED_S3_ENDPOINT, _validate_https_endpoint
from scripts.staging_release_evidence import validate_prepared_release_context
from services.coworker.config import Settings
from services.coworker.storage import make_storage

root = Path('/secure/private-backups')
archive = root / 'source-db/coworker.dump'
pg = _private_json(root / 'source-db/verification.json', 'Source PostgreSQL receipt')
state = _private_json(Path('/secure/path/backup-restore-state.json'), 'Prepared state')
obj, _, _ = _manifest(root / 'staging-source-objects')
source = state['source_fingerprints']
if (pg.get('status') != 'verified' or _file_sha(archive) != pg.get('archive_sha256')
        or _inventory(pg.get('source'))['revision'] != '0073_worker_runtime_identity'
        or pg.get('source_database_fingerprint') != source['database']
        or obj['status'] != 'archived' or obj['source_storage_fingerprint'] != source['storage']):
    raise SystemExit('STOP: local archive or prepared source mismatch')
keys = {'PGHOST', 'PGPORT', 'PGDATABASE', 'PGUSER', 'PGPASSFILE', 'PGSSLMODE', 'PGSSLROOTCERT'}
if any(k.startswith('PG') and k not in keys for k in os.environ):
    raise SystemExit('STOP: remove ambient libpq overrides from target session')
profile = {k: os.environ.get(k, '') for k in keys}
if (not all(profile.values()) or profile['PGSSLMODE'] != 'verify-full'
        or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*', profile['PGHOST']) is None
        or any(re.fullmatch(r'[A-Za-z0-9_.-]+', profile[k]) is None
               for k in ('PGDATABASE', 'PGUSER'))
        or not profile['PGPORT'].isdigit()
        or not 1 <= int(profile['PGPORT']) <= 65535):
    raise SystemExit('STOP: explicit single-host verified-TLS target profile required')
passfile = Path(profile['PGPASSFILE'])
ca = Path(profile['PGSSLROOTCERT'])
if (not passfile.is_absolute() or passfile.is_symlink() or not passfile.is_file()
        or stat.S_IMODE(passfile.stat().st_mode) != 0o600
        or not ca.is_absolute() or not ca.is_file()):
    raise SystemExit('STOP: protected target passfile and reviewed CA required')
settings = Settings.from_env()
if settings.environment != 'staging' or settings.storage_backend != 's3':
    raise SystemExit('STOP: target must be staging S3')
_validate_https_endpoint(settings.storage_endpoint or '', 'isolated restore S3 endpoint')
if (settings.storage_endpoint == EXPECTED_S3_ENDPOINT
        and settings.storage_bucket == EXPECTED_BUCKET):
    raise SystemExit('STOP: source bucket cannot be a restore target')
context = validate_prepared_release_context(
    state['release_context'], settings, Path('/secure/release/cohort-rollout.json'),
)
approval = read_private_authorization(Path('/secure/day2/founder-c-authorization.json'))
with psycopg.connect(connect_timeout=10) as db:
    db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
    name, address, port, schema = db.execute(
        "SELECT current_database(), coalesce(inet_server_addr()::text, 'local'), "
        "coalesce(inet_server_port(), 0), to_regnamespace('shuddho_coworker')"
    ).fetchone()
    if schema is not None or db.info.server_version // 10000 not in (17, 18):
        raise SystemExit('STOP: target must have no Coworker schema and run PG17/18')
    database = hashlib.sha256(f'{address}|{port}|{name}'.encode()).hexdigest()
    storage = storage_fingerprint(settings)
    if database == source['database'] or storage == source['storage']:
        raise SystemExit('STOP: source and target must differ')
    preflight_restored_destination(
        approval, source_revision=context['source_revision'], release_id=context['release_id'],
        rollout_manifest_sha256=context['rollout_manifest_sha256'],
        source_api_origin=os.environ['SHUDDHO_STAGING_API_BASE_URL'],
        restored_api_origin=os.environ['SHUDDHO_STAGING_RESTORED_API_BASE_URL'],
        target_database_fingerprint=database, target_storage_fingerprint=storage,
    )
    if object_inventory(make_storage(settings)):
        raise SystemExit('STOP: target bucket is not empty')
# No cloud operation is authorized merely by passing these consistency checks.
if os.environ.get('SHUDDHO_STAGING_ALLOW_BACKUP_RESTORE_EXERCISE') != 'true':
    print('Isolated target preflight passed (read-only); native restore NOT RUN.')
    raise SystemExit(0)
# Keep the approved destination exclusive and frozen until restore completes.
run_pg(Path('/usr/lib/postgresql/17/bin'), 'pg_restore', '--no-password',
       '--dbname', profile['PGDATABASE'], '--single-transaction', '--no-owner', '--no-privileges', '--exit-on-error',
       str(archive), db_env=profile)
print('Native isolated PostgreSQL restore exited successfully; parity not yet verified.')
PY
```

Do not use `--clean`, `--create`, `--if-exists`, or an unqualified admin
connection. Do not run a schema migration over this restored archive to make
its revision match. Provision the isolated runtime role and narrowly reviewed
private-schema grants only under the approved target-specific change record;
`--no-owner --no-privileges` intentionally does not restore source grants.
Never grant `anon`/`authenticated` access or enable blanket RLS to mask a
parity failure. Reconfirm the target profile and approval window before the
next command. If the database restore fails, stop; retain evidence, quarantine
the target and have C decide how to reset it, rather than rerunning on it.

Restore the separate private bucket using the reviewed command in
[Day 2 private object backup — Phase 2](DAY2_PRIVATE_OBJECT_BACKUP.md#phase-2--restore-only-to-a-separately-authorized-empty-target).
Require the exact-release candidate that checks the protected `--authorization`
and `--rollout` before constructing the target S3 client (tracked by
[PR #997](https://github.com/rumman52/Shuddho/pull/997)); do not run an older
unguarded CLI. Keep the same target-only profile and independently recheck
approval, actual resource IDs and the remaining window before any object PUT.

The restore helper rejects an occupied target or corrupted archive before PUT,
then verifies all keys, lengths, byte digests and MIME metadata. On any error,
leave partial resources quarantined; no retry over an occupied destination.
Before starting the separate restored API, use the **same target-only**
profile to compare the actual catalog and rows with the source snapshot:

```bash
uv run --locked --extra coworker python - <<'PY'
from pathlib import Path
import psycopg
from scripts.staging_day2_archive_attestation import _inventory, _private_json
from scripts.staging_postgres_backup import inventory

receipt = _private_json(Path('/secure/private-backups/source-db/verification.json'), 'Source receipt')
with psycopg.connect(connect_timeout=10) as db:
    db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
    if inventory(db) != _inventory(receipt['source']):
        raise SystemExit('STOP: restored catalog, revision, grants or row digest mismatch')
print('Isolated PostgreSQL inventory parity verified; authenticated API proof still required.')
PY
```

Continue with [Phase 4 of the controlled restore drill](CONTROLLED_STAGING_BACKUP_RESTORE.md#phase-4--verify-the-isolated-restore-and-its-authenticated-api). It independently repeats parity through the actual restored runtime connection, binds the approved fingerprints and performs owner read-only verification. Do not label this interim database/object readback hosted PASS.

## Phase 5 — controlled cleanup and custody handoff

After Phase 4 and independent reviewer D's evidence capture (or at the first
failure), stop work and keep all flags off. C must record the exact isolated
provider resource IDs and rollback/change reference, stop the isolated API
and any separately approved compute before expiry, revoke the short-lived
synthetic tokens, close both secret sessions, and return temporary credentials
to their approved secret-store lifecycle. Do not delete the original source
bucket, source database, original 0070 archives or the later task archive.
Cleanup of a partially restored or temporary hosted target is a **separate
approved provider action** against the recorded target IDs; this runbook
intentionally supplies no guessed destructive provider command. Retain the
private backup artifacts according to the approved retention window; publish
only nonsecret receipt digests/statuses and the independent review reference.
In the operator shell remove the temporary restore guards and close the session:

```bash
unset SHUDDHO_STAGING_ALLOW_OBJECT_ARCHIVE SHUDDHO_STAGING_ALLOW_OBJECT_RESTORE
unset SHUDDHO_STAGING_ALLOW_BACKUP_RESTORE_EXERCISE SHUDDHO_STAGING_ALLOW_RESTORED_API_READBACK
unset SHUDDHO_STAGING_SYNTHETIC_ACCOUNT SHUDDHO_STAGING_TOKEN_A SHUDDHO_STAGING_TOKEN_B
unset SHUDDHO_COWORKER_DATABASE_URL AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
unset SHUDDHO_STAGING_S3_ACCESS_KEY_ID SHUDDHO_STAGING_S3_SECRET_ACCESS_KEY
unset PGHOST PGPORT PGDATABASE PGUSER PGPASSFILE PGSSLMODE PGSSLROOTCERT
```

Unset is not revocation or deletion of the injected passfile; the secret-store
operator must remove the ephemeral material and revoke the credentials through
the approved lifecycle. No actual cleanup or retention action is authorized
by this document. If independent receipts are absent, report `BLOCKED_OPERATOR`.

