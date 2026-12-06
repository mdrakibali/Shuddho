# CW-10 / Package 03 — scoped AppArmor image qualification prototype

## Current integration — selected empty-procfs runtime (6 December 2026)

The earlier stacked-profile attempts below remain historical RED evidence. This
continuation resolves their demonstrated nested-procfs incompatibility by
integrating #1046's refreshed #1040 runtime instead of broadening a mount rule.
The final reviewed old head `a33b4ca236ae67c1beb6b40fedefe4da50e448e5`
failed its real image in [run 47566539464 / job 145819635496](https://github.com/rumman52/Shuddho/actions/runs/47566539464/job/145819635496)
at `bwrap: Can't mount proc on /newroot/proc: Operation not permitted`.
That failure is retained; it is not recast as a passing isolation result.

The refreshed #1046 integration parent is
`049017b055bcba4beb6098eea7782b9542fdb07a`, combining its original
`5c20ec32b78b399744e3d43b979f279b2bd5b53a` with reviewed #1040
`5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9`. The worker, existing worker
regressions and active `infra/sandbox-worker.apparmor` are byte-identical to
that parent. The entire real-image qualifier is extracted with AST equality,
including its original nested `worker_identity` evidence. No later functional
stdio, repository-context, API, schema or capability work is imported.

### Selected enforcement and evidence contract

The active contract is `shuddho-sandbox-apparmor-seccomp-v2`: one enforced
`shuddho-sandbox-worker` profile, an empty candidate `/proc`, and the parent's
immutable architecture-checked seccomp launcher before candidate code. It retains
UID/GID 65532, no-new-privileges, zero host capabilities, private namespaces,
read-only root/device/devpts mounts, cleared candidate environment, monitored
scratch and the payload's hard/soft NPROC1. Trusted setup retains its inherited
host limit under Docker PID64. No worker launch or filter instruction changes.

The old five sources under `infra/apparmor/` remain archival prototype material.
They are neither copied into the selected image nor compiled/loaded by its
helper. The selected single policy comes from the reviewed parent unchanged.
There is no current claim to a three-profile child label or procfs inspection;
the eight inherited real isolation cases instead directly assert absent procfs,
raw namespace/mount/process/socket denials, writable boundaries and payload
resource limits. Legacy execution, failed and zero-test outcomes, timeout,
cleanup, re-exec filter persistence and failed-filter-setup rejection remain.

The host helper and fixed entry guard reuse the selected-profile implementation
reviewed at #1055 `0ec481b685cc1148b19af5ebef7547a18e9eb6d8`. Its absent-name
ADD, exact raw compiled/kernel hashes, global/profile enforce checks, durable
load/create intents and exact owned-container cleanup are preserved. A fresh
read-only root-owned receipt and fixed root-owned image scripts are mandatory;
the entry additionally checks effective, permitted and bounding capabilities
and the exact UID/GID. Old stacked-profile receipts are rejected. Unknown or
retained containers and uncertain destruction block policy unload. The single
legacy qualifier envelope is parsed strictly; extra output envelopes and an
image-supplied host attestation are rejected, including on cleanup paths.

CI keeps all inherited application and mandatory worker gates. Its old
replace-based loader is replaced by absent-name ADD/attest/readback/cleanup;
there is no global profile package installation or policy replacement. The
explicit image lane remains mandatory and zero-skip. Root owns publication and
fresh exact-head hosted validation of this combined tree.

### Local verification and remaining boundary

The combined focused run passed **123 tests, zero failures/errors/skips**:
54 host/policy/parser cases, 63 repository-worker cases and 6 worker-lifecycle
cases. All three mandatory module assertions passed. The compiler was the
checksum-verified official Debian AppArmor4.1.0 package, extracted only to a
local tools directory and used with ABI4.0; no kernel policy was loaded.
The real image program and embedded Python compile, the workflow parses, all
non-image CI gates are preserved, and `git diff --check` passes. The active
worker/policy blobs and parent qualifier AST match the intended parent.

```bash
SHUDDHO_TEST_APPARMOR_PARSER=/workspace/scratch/27f21944541d/review2-tools/apparmor/root/usr/sbin/apparmor_parser \
SHUDDHO_TEST_APPARMOR_INCLUDE=/workspace/scratch/27f21944541d/review2-tools/apparmor/root/etc/apparmor.d \
SHUDDHO_TEST_APPARMOR_FEATURES=/workspace/scratch/27f21944541d/review2-tools/apparmor/root/etc/apparmor.d/abi/4.0 \
PYTHONPATH=.:tests PYTHONDONTWRITEBYTECODE=1 \
/workspace/scratch/27f21944541d/shuddho-review-20261206/.venv/bin/python -m pytest \
  tests/test_sandbox_apparmor_policy.py tests/test_fly_repository_worker.py \
  tests/test_sandbox_worker_lifecycle.py -q -rs --tb=short -p no:cacheprovider \
  --junitxml=/tmp/review2-devops-1049-integration.xml
```

This environment has no Docker daemon; no local real-image execution is claimed.
The already-green #1040/#1055 evidence supports the selected components but does
not replace the combined published-head image run. Independent maintainer
approval, persistent-host policy/launch custody, staging security qualification
and release authorization remain separate. No hosted policy change, credential,
deployment, provider action or activation occurred. Status: integrated source,
local focused checks passed; exact-head image CI and review pending;
**SOURCE_ONLY / NO-GO** for operated qualification.

## Historical stacked-profile prototype and original attempts

## Task contract

- Objective: qualify the existing private Python worker image on an AppArmor host without disabling AppArmor or granting host capabilities. Trusted namespace setup and untrusted project execution must have different, monotonic authority.
- Base: [PR #1046](https://github.com/rumman52/Shuddho/pull/1046), exact head `5c20ec32b78b399744e3d43b979f279b2bd5b53a`, including parent #1040 `a5b7c2f85df7284aabdb88ca1c695828b5429abd` and main `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`. Reuse these updates; do not overwrite their branches.
- Work branch: `feat/fly-sandbox-apparmor-ci-20261206`; a separate source-only draft stacked on the identity child. Independent source review and actual final-head container qualification remain mandatory.
- Reused interfaces: `scripts/sandbox_worker.py::execute_claim`, existing repository/legacy executor contracts, actual Docker isolation pytest, mandatory JUnit gate and default-off feature flags. No worker/API/schema/history format change.
- New files: five policy sources in `infra/apparmor`, host helper `scripts/sandbox_apparmor.py`, fixed image entry guard and controlled image fixture, focused guard/hash/parser tests, and this contract. Existing Dockerfile, actual container pytest, CI and progress evidence are the bounded integration points.
- Out of scope: hosted profile deployment, production activation, credentials, DDL, paid inference, provider traffic, arbitrary test-report authentication, Node/TypeScript qualification and security approval.

## Actual failure, distinct from source tests

The original identity candidate `c9f0fab2d697ff2215d950c2913f747f14f96ee3` built successfully in [run 47561168099 / job 145802627611](https://github.com/rumman52/Shuddho/actions/runs/47561168099/job/145802627611). UID/GID 10002 advanced beyond the earlier namespace-clone `EAGAIN` failure, then the controlled image failed at:

```text
bwrap: Failed to make / slave: Permission denied
```

Actual label: `docker-default (enforce)`. Both inert process-limit probes, at 8 and 64, reached the same mount denial. Private source/scratch cleanup was verified; **one case failed in 0.46 seconds**. This is not a passing isolation receipt.

The refreshed parent/identity head `5c20ec32b78b399744e3d43b979f279b2bd5b53a` independently reproduced the same denial in [run 47562369556 / job 145806889564](https://github.com/rumman52/Shuddho/actions/runs/47562369556/job/145806889564), **one failed case in 0.71 seconds**. Its image built and UID/GID 10002 and cleanup were confirmed. General, PostgreSQL, frontend and browser jobs passed; the mandatory worker-image gate remained red.

Docker's [documented AppArmor behavior](https://docs.docker.com/engine/security/apparmor/) and [default policy template](https://github.com/moby/profiles/blob/main/apparmor/template.go) explain the independent mount boundary. Adding another profile on top of `docker-default` cannot remove its denial. The prototype therefore selects an explicit, separately reviewed setup profile for this one container; it never changes `docker-default` or global host policy.

## Authority transitions

| Stage | Enforced profile set | Permitted authority |
| --- | --- | --- |
| Fixed image entry and supervisor | `shuddho-sandbox-setup-v1` | Root-owned fixed scripts; private temporary source/scratch; existing supervisor control path; bounded namespace construction rules |
| Exact `/usr/bin/bwrap` execution | setup + `shuddho-sandbox-bwrap-v1` | Same trusted setup rules, narrowed executable set; no caller-supplied shell or interpreter command |
| Exact inner `/usr/bin/python3.11` execution | setup + bwrap + `shuddho-sandbox-payload-v1` | Read-only runtime/source, private `/tmp` scratch, ordinary safe device I/O; no mount, pivot, unmount, capability, network or profile-change authority |

The setup profile's bwrap transition is `Px -> setup//&bwrap`. The bwrap component adds `bwrap//&payload` at the interpreter execution while the setup component inherits. Every component is retained. Re-executing Python retains all three. There is no fallback transition to unconfined and no profile-change grant.

The [upstream AppArmor stacking description](https://gitlab.com/apparmor/apparmor/-/wikis/AppArmorStacking/diff?version_id=a6670913fcbf1b5030ac458e58595bb2fae529fa) specifies independent per-profile transitions and intersection of permissions. Linux [v6.8 `security/apparmor/domain.c`](https://github.com/torvalds/linux/blob/v6.8/security/apparmor/domain.c) implements subset checks under no-new-privileges, including monotonic stacking. Ordinary profile replacement must not be substituted for these stack transitions.

The Docker entry guard uses isolated Python startup, checks root ownership and non-writability by the worker UID of the image programs/policy sources, and dispatches only the fixed worker or fixed synthetic qualification program. Arbitrary Docker command text is rejected by this entry point. An operator able to override Docker entrypoints, images, mounts or host policy remains outside this untrusted-project boundary; CI records and reviews the exact Docker invocation.

## Concrete setup permissions

The allowlist is derived from upstream bubblewrap **v0.8.0** [namespace construction](https://github.com/containers/bubblewrap/blob/v0.8.0/bubblewrap.c), [bind/remount implementation](https://github.com/containers/bubblewrap/blob/v0.8.0/bind-mount.c) and [private loopback setup](https://github.com/containers/bubblewrap/blob/v0.8.0/network.c), matching the Debian worker image's reviewed implementation.

The setup and bwrap components enumerate:

- Root recursive-slave propagation; tmpfs at `/tmp`; recursive bind of `/tmp/newroot`; first pivot into that tmpfs with `/tmp/oldroot`.
- Proc at `/newroot/proc`, device tmpfs at `/newroot/dev` and devpts at its `pts` directory.
- The exact Python executable, runtime libraries, private main/launcher files and repository snapshot as read-only bind destinations; the separate private scratch as writable `/newroot/tmp`.
- Only the existing safe device files and the proc covers selected by bubblewrap. Explicit remount flag sets retain the runtime/source/root/device read-only state and writable scratch.
- Old-root recursive-private propagation, detachment, final pivot and old-root detachment.

There is no unrestricted `mount,` grant. Unexpected paths, filesystems or mount options fail closed and require inspection of the actual denial before changing the allowlist.

AppArmor capability checks allow `sys_admin`, `sys_chroot`, `setuid`, `setgid` and `net_admin` only in the trusted setup components. They do **not** add Linux host capabilities: Docker retains `--cap-drop ALL`, and bubblewrap receives only its existing capabilities inside newly created user/network namespaces. The payload component explicitly denies every capability. Local Unix/netlink setup sockets are allowed only in setup components; payload has no network allow rule. The trusted supervisor's stream sockets do not bypass the controlled Docker `--network none` setting.

All existing resource controls remain: trusted setup inherits the parent's host process limit, the immutable launcher lowers hard and soft NPROC to **1** before project code, the outer image has PID cap **64**, and CPU/memory/file-size/descriptors/core/wall-time limits and process-group cleanup remain. The inherited CI `seccomp=unconfined` choice is unchanged by this prototype and is not a production seccomp qualification. No AppArmor-unconfined fallback or additional Docker capability is introduced.

## Policy identity and host mutation boundaries

The stdlib host helper has five operations: compile, load, readback, run and unload. Compile does not mutate kernel policy. Load/run/unload require root and an explicit GitHub-hosted disposable-runner context; the helper is not an operator deployment command.

It snapshots the exact five checked-in sources, compiles each named profile as its own binary load buffer with cache disabled and unsupported/downgraded-rule warnings treated as errors, and checks that each source declares exactly its expected name. It checks kernel stacking and post-NNP-subset support. All three names must be absent before load; each is **added**, never replaced.

Each added profile must be in `enforce` mode and its kernel `raw_sha256` must equal the SHA-256 of the exact binary submitted. The host must also report AppArmor enabled and global mode `enforce`; no global setting is changed. Linux's [AppArmor securityfs implementation](https://github.com/torvalds/linux/blob/v6.8/security/apparmor/apparmorfs.c) exposes profile mode/raw policy hashes; [policy unpacking](https://github.com/torvalds/linux/blob/v6.8/security/apparmor/policy_unpack.c) hashes the supplied load buffer. Its [profile mode macros](https://github.com/torvalds/linux/blob/v6.8/security/apparmor/include/policy.h) also account for global mode, so per-profile labels alone are insufficient. This is a live byte/mode identity check, not a name-only assertion.

A root-owned receipt records source hashes, binary hashes, actual kernel hashes/modes, feature support, parser version, kernel identity and observation time. The image requires a read-only receipt mount, source hashes matching its own root-owned source copies, all three enforced hash records, actual setup label, no-new-privileges **1**, effective capabilities **0**, and a readback no more than five minutes old. The same live readback must run after the image test. A host root administrator remains trusted and must not mutate profiles during the run.

The helper records profile-load intent before invoking the parser. If a successful kernel add loses its userspace acknowledgement, recovery reads that exact attempted name and binary hash; it does not blindly add again or claim cleanup while the policy remains. Cleanup refuses changed or unknown policy bytes and verifies that no target name remains before reporting success.

Container creation is also recorded before the daemon call. The fixed command binds an immutable image ID, generated owner nonce/name and then exact container ID. A lost create response is reconciled by those bindings. A timed-out Docker client does not imply that its container stopped: `finally` cleanup removes the exact owned container and queries the daemon to verify removal. The always-run unload operation recovers this cleanup after an interrupted test and refuses to remove any profile while an owned, unknown or indeterminately retained container still uses it. No anonymous `--rm` assumption or best-effort cleanup can produce a passing receipt.

## Acceptance and evidence

The fixed image program retains controlled positive/failing/zero-test cases, timeout rejection, private cleanup and legacy direct Python. It extends the actual repository case to **ten** checks, including all six private namespace identities, exact enforced payload stack, NNP/capability state, denied profile removal and mount syscalls, real read-only mount flags, source/host/secret/network/process boundaries and writable monitored scratch. A separate legacy Python re-exec must retain the full stack. The arbitrary unittest report boundary remains **unverified**; these are known synthetic image fixtures, not authenticated user-authored tests.

The old broad `/usr` + `/usr/bin/true` startup probes are outside this profile's deliberately smaller mount/executable allowlist and are not repeated by the new qualifier. Historical receipts remain above. The actual worker's bounded stderr, label and cleanup diagnostics remain available on failure.

Local acceptance began with an expected collection failure for the absent new guard/helper. Independent review then reproduced missing daemon-side container cleanup, unrecorded successful profile adds after a lost acknowledgement, and incomplete global-mode attestation. All three have targeted regression coverage and source fixes. The independent recheck passed **43 focused cases, zero skips/failures/errors**, against unchanged reviewed source hashes. A deliberately different older feature fixture returned **42 passed / one compile failure** because a Unix socket rule would be downgraded; refusing that downgrade is expected and no fallback was added.

The final combined source run passed **101 tests with zero skips/failures/errors** across the guard/hash/parser, existing worker and lifecycle modules. These counts overlap with the focused review and earlier 92-case run. The three profiles compiled using a checksum-verified Debian AppArmor 3.0.8 parser against ABI 3.0, with no kernel load. All ten embedded image cases compile. These checks do not replace the mandatory real image lane.

```bash
uv run --locked --extra coworker pytest \
  tests/test_sandbox_apparmor_policy.py tests/test_fly_repository_worker.py \
  tests/test_sandbox_worker_lifecycle.py -q -rs --junitxml=/tmp/fly-apparmor-source.xml
uv run --locked python -m scripts.mandatory_test_gate /tmp/fly-apparmor-source.xml \
  --required-module tests.test_sandbox_apparmor_policy
```

The source-only parser check requires an installed parser; it may use an explicitly supplied test parser/ABI location on a host without AppArmor. The mandatory CI module cannot skip it. Local Docker is unavailable and local namespace setup is denied; no local isolation execution is claimed.

| Level | Status | Boundary |
| --- | --- | --- |
| Implemented | Source prototype | Policy/entry/hash/readback design and source tests exist |
| Repository-verified | Source checks pass; image RED at nested procfs mount | Exact latest source/host evidence is recorded below; payload isolation is not qualified |
| Staging-verified | No | No hosted profile or worker change |
| Production-qualified | No | Independent security and release/operator review still required |
| Activated | No | Existing capability flags remain off |

## Compatibility, operator inputs and rollback

Hosts lacking enforced AppArmor, stacking/post-NNP-subset support, exported raw policy hashes, the reviewed parser ABI or the exact mount sequence are unsupported and fail closed. An old image invocation without a fresh read-only receipt also fails before claiming work. There is no compatibility fallback that runs project code under setup-only or unconfined policy.

A future host deployment needs explicit approval of the exact profile source and compiled hashes, kernel/parser/image identities, Docker entrypoint and security options, root-owned policy custody, UID allocation/concurrency topology, supervisor control-plane network policy, an independently reviewed seccomp posture, and an operator rollback/cleanup procedure. CI approval covers only loading these names on its disposable runner. It supplies neither hosted policy authority nor production security approval.

Rollback of this source prototype is a reviewed image rebuild with the corresponding prior host contract; do not restore an unqualified broad profile or enable the feature while doing so. Preserve old executor/history formats and keep Package 02's hosted qualification blockers and Package 03's default-off state.

The CI lane now requires source tests and their zero-skip gate, uses the runner's existing parser, adds only these three profiles, runs the fixed real image, reads back global/profile hashes, proves container destruction and removes only matching policy bytes. Its failure artifact includes at most 80 kernel denial lines matching these profile names. It does not install global profiles, change kernel settings, or replace host policy. Successful source tests and this reviewed sequence are not a hosted security approval.

## First enforced-host attempt: serializer correction

Draft [PR #1049](https://github.com/rumman52/Shuddho/pull/1049), exact head `3e22575b56f525992eac32ee36867a309ba90d5a`, ran in [47564212592 / Coworker 145812240792](https://github.com/rumman52/Shuddho/actions/runs/47564212592/job/145812240792). The real image built and all **43 source cases** passed without skips on the runner. Load/attest then failed at the kernel hash comparison before any container was launched; cleanup correctly refused to delete a mismatched policy. No image isolation result exists for that head.

Artifact `15951445997`, ZIP SHA-256 `6bae69ed61e5f1af4a24c55594ef0b635330179e2bd787bd70572770f09c6cef`, records Ubuntu 26.04, kernel `7.0.0-1020-azure` and AppArmor parser **5.0.2**. Its three compiled files contain the new eight-byte container header followed by a Zstd frame. The payload archive SHA-256 is `074e5df6c1e886a4341c91c582609343bbd9e67cbee34ddc87673431b0595da6`; its decompressed 9,537-byte policy SHA-256 is `5726d862332785e81378a1f8228c534f2f0cda63799baf66b8e8aa6ec4636869`. Comparing the compressed archive with the kernel's raw-policy hash is an incorrect byte boundary.

Upstream [AppArmor v5.0.2 serialization](https://gitlab.com/apparmor/apparmor/-/blob/v5.0.2/parser/parser_interface.c) distinguishes compressed-container output from original raw policy output. Its [parser option handling](https://gitlab.com/apparmor/apparmor/-/blob/v5.0.2/parser/parser_main.c) and [documented compression option](https://www.apparmor.net/man/master/apparmor_parser/) provide `--zstd-compress-level=0` for the latter. The helper detects that supported option, requests raw output and verifies the raw serialization header before recording/loading it. Older parsers retain their existing raw output. It still compares the exact submitted binary SHA-256 with the actual kernel hash, rather than accepting a name or bypassing the comparison. Mismatch errors now include bounded expected/observed hashes and mode for diagnosis.

Targeted reproduction: **two failures and one pass** for modern compressed output and legacy compatibility. After the correction, the complete focused module passes **46 cases, zero skips/failures/errors**. This changes serialization and diagnostics only; policy permissions, container lifecycle, global enforcement checks and resource controls are unchanged. A new exact-head host readback is required to confirm the correction and reach the actual image fixture.

Next action: publish this bounded serialization follow-up to the existing draft and inspect its exact-head disposable CI result. Preserve every failure and adjust only a demonstrated, bounded incompatibility. Do not present a drafted or compiled policy as an enforced image pass.

## Second enforced-host attempt: target executable mapping

Head `4b6f7e626ddf4ab03b43a145af016f1e753d19d3`, tree `c1e5fdc9f0e4d371c4450c710d5f3a9af555e225`, ran in [47564945540 / Coworker 145814502008](https://github.com/rumman52/Shuddho/actions/runs/47564945540/job/145814502008). All **46 source cases** passed without skips. The serialization correction is confirmed: all three submitted binary hashes exactly matched their enforced kernel raw hashes, global mode was `enforce`, and stack/post-NNP features were present. The fixed image entry passed its checks and started the controlled qualifier.

The first real image case then failed in **0.83 seconds** with `sandbox_resource_limit`. Artifact `15952230244`, ZIP SHA-256 `66c89f8c64759773adb35390aa7aa1274fc43409d8e63114b6050ae62799fe89`, records the causal loader denial: `file_mmap`, profile `shuddho-sandbox-bwrap-v1`, fixed path `/usr/bin/bwrap`, requested/denied read. After the exec transition, the target profile lacked read/mapping access to its own executable. The bounded correction adds `mr` only for that fixed executable in the bwrap component; it grants no new execution path and is absent from the payload component. The qualifier now preserves bounded synthetic stdout/stderr for every `WorkerError`, including resource failures, while production worker errors remain unchanged.

The failed image's exact owned container `96c5abdd1ea003571a081b1dc613a211c2ab8cc48f5e6f701496a73871bb2f1b` was verified removed before all three matching policies were removed. Live post-run hash/mode readback and cleanup completed successfully. This proves those lifecycle/attestation operations for this attempt; it does not prove payload isolation. The local follow-up again passes **46 focused cases, zero skips/failures/errors**, including real compile-only policy validation and the mandatory gate. Actual next-head image execution is still required.

The concurrently published single-profile/seccomp alternative in #1040 at `a9709b0bbd711ff42fdda69db34822aa6590bcbe` is preserved separately. Its empty-procfs and payload-filter contract is not silently merged into this stacked-profile prototype; integration requires an explicit review of the resulting controls and new actual image evidence.

## Third enforced-host attempt: read-only namespace setup inputs

Head `5d55d05559a0bb5042c9205f8406f8f2e6a1d9a3` ran in [47565312352 / Coworker 145815781523](https://github.com/rumman52/Shuddho/actions/runs/47565312352/job/145815781523). The exact kernel hashes, global/profile enforcement, image entry and executable mapping passed. The first image case failed in **0.89 seconds** at `bwrap: Can't read /proc/sys/kernel/overflowuid: Permission denied`; kernel audit also records the preceding read denial for `/proc/filesystems`. Artifact `15950409848` has ZIP SHA-256 `34fe8f9b898211d99a97cd272f07d86e0e68d8a1d8dbeaab10ef9130da9e4faf`. Bounded stderr and private cleanup were preserved, the owned container was removed, and all three matching profiles were removed.

Upstream [bubblewrap 0.8.0](https://github.com/containers/bubblewrap/blob/v0.8.0/bubblewrap.c) reads both `/proc/sys/kernel/overflowuid` and `/proc/sys/kernel/overflowgid` unconditionally in its overflow-ID initialization. The follow-up adds read access only to that pair and `/proc/filesystems` in the setup fragment. No proc/sys write, payload permission, namespace relaxation or network authority is added. **46 focused source cases** and the mandatory gate pass; the independent review of unchanged prior head also passed all 46 and found no concrete bypass of the setup/bwrap/payload exec intersection. Actual image execution is still RED, with the next bounded setup step unqualified.

## Fourth enforced-host attempt: exact mount-call flags

Head `a9c25238193291d31398b9fb5d88cc0c8b273b5c` ran in [47565651033 / Coworker 145816861241](https://github.com/rumman52/Shuddho/actions/runs/47565651033/job/145816861241). Read-only setup inputs passed; **46 source cases** passed without skips. The first image case failed in **0.95 seconds** at the first root propagation call. The audit reports `failed flags match`, target `/`, and `rw, silent, rslave` in both setup components. Artifact `15951697446` has ZIP SHA-256 `b2690d568f9e0b04270aa127183110e7fd958ae457c2baa04f25d22873a4ecd8`. Exact enforced policy hashes, entry checks, private cleanup, owned container removal and matching-profile removal again passed.

The original allowlist omitted `MS_SILENT`. Upstream [bubblewrap.c](https://github.com/containers/bubblewrap/blob/v0.8.0/bubblewrap.c) uses it for root/old-root propagation and initial recursive bind; [bind-mount.c](https://github.com/containers/bubblewrap/blob/v0.8.0/bind-mount.c) uses it for bind and bind-remount operations. Existing flag sets now include that exact flag, with explicit writable semantics on initial propagation/bind calls. Paths, mount types, readonly/nodev/nosuid/noexec restrictions and payload denials are unchanged; no blanket mount or remount rule is added. Optional `sys_ptrace` and `setpcap` capability checks also appeared in audit but were not the fatal operation; neither is granted by this correction. The focused parser/host/entry module and gate pass **46 cases, zero skips**. Next-head real image qualification remains required.

## Fifth enforced-host attempt and coordinated integration boundary

Exact source head `cb8fcaac090e4d1da9aa238a32abec5326ba8c00`, tree `47374a2c8f54e8cf2521e45aa5a03eff81d3a9af`, ran in [47566095896 / Coworker 145818278690](https://github.com/rumman52/Shuddho/actions/runs/47566095896/job/145818278690). **46 source cases and the mandatory gate passed without skips.** Corrected propagation/bind flags passed. The real image failed one case in **0.71 seconds** at `bwrap: Can't mount proc on /newroot/proc: Operation not permitted`. The scoped audit contains no AppArmor mount denial. Artifact `15952187297`, ZIP SHA-256 `f69e7607c4c2d3c6cdffb4b765ebb9305b7f589af3bc56b4fd902ef2f3c1cc0b`, preserves the real stderr, exact kernel-policy readbacks and cleanup. Container `4addd4be0661cf1098e23da7773e60b2ff65240b9de7c12fea36a468c6f330c7` was verified removed before all three matching policies were removed.

This is consistent with the nested procfs restriction explained by a Bubblewrap maintainer in [upstream issue #738](https://github.com/containers/bubblewrap/issues/738#issuecomment-4576652733): a new unprivileged procfs must not reveal paths hidden by the outer container. Broadening the AppArmor allowlist would not establish a valid solution. Host procfs must not be unmasked or exposed to candidate code, and host capabilities must not be added merely to pass the test.

Meanwhile, concurrent #1040 head `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9` has an actual passing empty-procfs/seccomp image lane in [47565461338 / Coworker 145816135206](https://github.com/rumman52/Shuddho/actions/runs/47565461338/job/145816135206). Downloaded artifact `15951403817`, ZIP SHA-256 `ebb73712e23cd994c08e3103c9e0af3150280b491e7a7bf5cb425a0475b18b14`, contains **one passed mandatory test, zero failures/errors/skips, 1.948 seconds**, exercising eight controlled isolation checks plus failing/zero-test cases, timeout, legacy Python, filter persistence after exec and failed-filter-setup rejection. Its receipt records UID/GID 65532, enforced `shuddho-sandbox-worker`, NNP/cap-drop, private cleanup, and profile source SHA-256 `27f5deeba55a1b6beb58503821891156fce429f57559bf61d072a65611aa8bab`. That result belongs to its distinct design; it does not supply this prototype's three-profile payload label, raw-kernel-hash or owned-daemon-cleanup evidence. Arbitrary unittest reports remain unverified in both designs.

The next dependency-ready source slice is coordinated integration with the demonstrated empty-procfs/immutable-filter worker, preserving the exact host policy attestation and daemon lifecycle fixes reviewed here. The integration owner must select and document the resulting payload enforcement/evidence contract; if stacked profiles are retained, replace procfs-dependent evidence through an independently reviewed trusted observation path rather than deleting the checks. Retain the external filter's reserved setup-failure handling, all namespace/resource/cleanup controls, #1050 selected-file context cases and the separate trusted JSON evaluator work. No competing runtime branch was merged or overwritten during this prototype.

Current status: **source prototype published; actual payload isolation RED; coordinated source integration required; hosted deployment/activation unauthorized and unqualified**. This is not solely an operator staging blocker: a real compatible source path exists in the external branch, and integration plus exact-head mandatory image evidence remains to be completed. This final checkpoint changes evidence documentation only; the production source is the exact `cb8fcaac` tree exercised above.
