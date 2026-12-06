# CW-10 single-profile host attestation and owned-container cleanup

## Bounded contract

- **Objective:** make the selected Fly image refuse an unverified confinement
  context, and make disposable CI prove exact policy identity and owned-container
  destruction before removing its policy. Preserve the existing reviewed
  functional-profile implementation and its output evidence.
- **Base:** #1052, `feat/rukh-fly-verified-io-20261206`,
  `a1e13d3ef3becfc6313f1f68feb88c19c5e76e99`, tree
  `3e2b94cd90571d7f1869a6a6211b0ab0bf3266c7`. This contains #1051's lifecycle
  correction and #1040's `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9` runtime.
- **Work branch:** `fix/fly-functional-host-attestation-20261206`; draft
  publication and exact published-head CI are separate follow-up evidence.
- **Reused interfaces:** the existing single `shuddho-sandbox-worker` AppArmor
  profile, fixed Python 3.11 supervisor, immutable launcher/seccomp filter,
  `python_stdio_v1` supervisor/oracle contract, existing worker claim/control/
  completion records, and `scripts.mandatory_test_gate`.
- **Touched files:** the Dockerfile, CI workflow, outer image test, new
  `scripts/sandbox_apparmor.py`, `scripts/sandbox_entrypoint.py`, fixed
  `scripts/sandbox_image_qualification.py`, focused host-boundary tests, this
  contract, the isolation runbook and progress log. No API, database, worker,
  stdio evaluator, AppArmor rule, feature default or budget changes.

## Selected runtime and changed evidence contract

The selected runtime uses **one enforced AppArmor profile and an irreversible
inner seccomp filter**, with an empty candidate `/proc`. It does not use the
three-profile stacking prototype in #1049. That prototype's host lifecycle and
attestation fixes are reused here; its nested-procfs behavior, profile names,
stack-transition assertions and qualification claims are not carried forward.
Its actual nested-procfs failure remains historical evidence in that branch.

Trusted Bubblewrap setup inherits the host `RLIMIT_NPROC` under Docker's 64-PID
limit. The immutable launcher lowers the candidate's hard and soft limit to one
and installs its architecture-checked filter before importing candidate code.
This is the selected runtime's intentional change from the earlier setup limit
of eight. The existing UID/GID 65532, read-only root/device/devpts mounts, private
namespaces, cleared candidate environment and monitored scratch remain. The
outer Docker `seccomp=unconfined` setup exception is inherited unchanged; the
candidate's mandatory inner filter and explicit AppArmor policy remain enforced.
No privileged container, added host capability, AppArmor unconfined mode,
global-policy replacement or unmasking of outer procfs is introduced.

The new receipt version is `shuddho-sandbox-apparmor-seccomp-v2`. Receipts from
the former stacked-profile contract are rejected. The source AppArmor file,
worker and stdio evaluator are byte-identical to the selected base:

| File | SHA-256 |
| --- | --- |
| `infra/sandbox-worker.apparmor` | `27f5deeba55a1b6beb58503821891156fce429f57559bf61d072a65611aa8bab` |
| `scripts/sandbox_worker.py` | `ce6d351d6a8ecfc18d9929e28958299e8a3b69efc319c1cef6549010229c83ea` |
| `scripts/fly_stdio_profile.py` | `a8ed73bbe3efd17a82e151e04e46c7f726b7fdf32e2a16cc1403108482f77763` |

## Host loader and image entry

The stdlib host helper snapshots the exact checked-in source, compiles without
loading or cache reuse, rejects downgraded/unenforced rules, and records parser,
kernel and raw compiled-policy SHA-256. AppArmor 5's optional compressed output
is disabled; a compressed result is rejected rather than compared with the
kernel's hash of the unpacked serialization. The helper requires the profile
name to be absent and uses **ADD only**, never `--replace`.

Before adding a policy, it writes an attempted-load intent into root-owned state.
A parser timeout after the kernel accepts the add remains reconcilable from the
exact name and binary hash. Readback requires the actual securityfs profile
name, enforce mode and `raw_sha256`, plus the kernel's global AppArmor enabled
and enforce parameters. A per-profile label alone does not establish global
enforcement. Missing readback, a different hash, a pre-existing profile or
global complain mode fails closed; the helper never alters global host settings.

Docker starts through a fixed root-owned Python entry with `-I -S -B`. Before
dispatching either the fixed worker or fixed qualifier, it requires UID/GID
65532, the actual enforced profile label, no-new-privileges, zero effective,
permitted and bounding capabilities, root-owned non-writable image programs,
and a read-only root-owned receipt mount. The receipt must match image policy
source hashes and the single-profile compiled/kernel hash, with a readback no
older than 300 seconds (at most five seconds future skew). Arbitrary image
commands, missing or stale evidence and old receipt contracts stop with exit78.
Python/loader environment variables are removed before fixed dispatch.

Only explicit root execution on a disposable GitHub-hosted runner may load,
run or unload through this helper. Compilation and observation do not grant
mutation authority. CI uses the runner's existing AppArmor parser and does not
install a global policy package as part of this slice.

## Container ownership and cleanup

The helper resolves and pins the built image ID, writes a nonce/name/image create
intent, creates one labelled container, and records its exact CID. A lost create
acknowledgement is reconciled using the exact name, nonce label, profile and
image identity. It starts only the image's fixed `qualify` command.

Every start, parse or timeout outcome goes through exact-CID removal and a
daemon-side absence check. Cleanup never removes a mismatching or unrelated
container. Before profile unload, it reconciles its own container and refuses
removal while **any** retained container uses the profile, including an exited
or unknown container. Failed or uncertain removal keeps the policy loaded and
fails the cleanup step. A different live kernel-policy hash is never unloaded.
CI's always-run cleanup also handles a previous helper process interruption.
An interrupted runner is not reported as a completed cleanup observation.

The host wrapper preserves the qualifier's two original JSON reports and adds
host enforcement evidence only after container destruction and a fresh kernel
readback. Missing/malformed functional evidence, extra output envelopes or an
image-supplied host attestation are rejected. StdIO evidence retains its original
schema and separate artifact path. No candidate bytes become host authority.

## Acceptance and verification

The complete embedded program from base #1052 was extracted into the fixed
image script without AST changes. Its original dedented program SHA-256 is
`de7fc19013fe5192b4ae975a9cd81efa6f31b24ca459df863ac4d1f6c249e521`.
All **eight isolation cases and seven stdio scenarios** remain, including exact
English/Bangla output bytes, excluded oracle, forged-positive and zero-case
rejection, aggregate output limits, cancellation, both reserved-exit125 paths,
legacy Python, re-exec confinement and private cleanup. #1050's separate
repository-context work is not silently substituted into this base.

Focused host tests use real entry/helper functions and the real parser, with
only unavailable kernel/Docker observations simulated. They cover load lost
acknowledgement, create lost acknowledgement, start timeout, unconfirmed
destruction, retained unknown containers, changed live hashes, global complain
mode, stale/wrong receipts, absent privilege controls and malformed evidence.
The real image module remains mandatory and zero-skip in CI; source doubles do
not establish actual Docker isolation.

Local test-first collection failed once because the new helper was absent
(`fly-single-host-red.xml`). The first complete adapted source suite passed
46 cases; the final report/enforcement and unknown-container additions passed
**54 tests, zero failures/errors/skips**, with the required-module gate. These
overlapping runs are not added. AppArmor 4.1.0 was used only for compilation with
its ABI4.0 fixture; no local kernel policy was loaded. AST preservation, fixed
program compilation, workflow YAML parsing, unchanged runtime hashes and
`git diff --check` also passed.

```bash
SHUDDHO_TEST_APPARMOR_PARSER=/tmp/rukh-apparmor-parser/root/usr/sbin/apparmor_parser \
SHUDDHO_TEST_APPARMOR_INCLUDE=/tmp/rukh-apparmor-parser/root/etc/apparmor.d \
SHUDDHO_TEST_APPARMOR_FEATURES=/tmp/rukh-apparmor-parser/root/etc/apparmor.d/abi/4.0 \
uv run --locked --extra coworker pytest tests/test_sandbox_apparmor_policy.py \
  -q -rs --junitxml=/workspace/scratch/a277a9794633/fly-single-host-green.xml
uv run --locked python -m scripts.mandatory_test_gate \
  /workspace/scratch/a277a9794633/fly-single-host-green.xml \
  --required-module tests.test_sandbox_apparmor_policy
```

The earlier selected functional implementation passed its real image step at
`ee88a884146e13515457f5190b8d0ec0fd38e598`,
[run 47566185917 / job 145818386964](https://github.com/rumman52/Shuddho/actions/runs/47566185917/job/145818386964).
That is historical evidence for the preserved fixtures, not a pass for this new
image entry/host wrapper. New exact published-head CI must produce source JUnit,
image JUnit, both original evidence reports, load/readback/run/cleanup receipts,
raw binaries and bounded named-profile audit diagnostics.

## Limits, rollback and operator inputs

The trusted root host, parser/include/ABI installation, Docker daemon and image
build are outside candidate authority. Raw-hash agreement binds the actual
compiled policy to kernel readback; it is not a proof of every policy semantic
or a defense against a malicious host administrator. The receipt is a local
read-only root-owned observation, not a remote signed attestation. Finite image
cases do not establish arbitrary-program correctness or capacity under shared
host UID contention. Arbitrary unittest results remain explicitly unverified.

Persistent-host use still needs an approved operator-owned attestation/launch
integration, matching kernel/parser/ABI support, exact image identity, policy
review, durable cleanup custody and authorized staging qualification. The
disposable-CI helper must not be enabled on such a host by forging CI variables.
Existing unqualified launches without the required receipt now stop at image
entry. Missing raw-policy hashes, unavailable ABI4 rules or unreadable global
mode are incompatibilities, not permission to weaken the gate.

All capability flags and `qualified_test_profiles=[]` remain unchanged. No
deployment, registered worker, provider call, paid action or pilot activation
occurs. Rollback means revert this bounded source slice before an approved
deployment; never unload a policy around an unremoved container or replace a
live unrelated policy. No database/history/schema rollback is needed.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Source complete | Bounded host/entry/CI integration on the exact #1052 base |
| Repository-verified | Local focused checks passed; exact-head CI pending | 54 source cases, mandatory module gate, parser compile-only and unchanged fixture/runtime checks |
| Staging-verified | No | Operator launch/identity/policy custody and operated scenarios remain required |
| Production-qualified | No | No approved release or security qualification |
| Activated | No | Defaults and profile qualification declarations unchanged |

Independent automated read-only review at source head
`85fa5308fe13892f82237b8b76cc83d4219f87cb`, tree
`e1f09a1bcb980a52c7040589cb3f5b506cad45d3`, found no blocking source issue.
It independently passed all 54 tests with zero skips (0.25 seconds) and the
mandatory module gate, confirmed the selected runtime bytes and qualifier AST,
and closed the prior lost-load-acknowledgement, owned-container cleanup and
global-enforcement findings on the single-profile path. Source remained clean
during that review. Its local evidence is `/tmp/master-single-host-independent.xml`,
the matching log and source-identity JSON. This is automated source review, not
independent maintainer approval or an actual image/host-policy run. The following
documentation update does not change that reviewed executable source.

Published-head CI and independent maintainer review remain the next actions.
Primary policy/runtime references remain in [the isolation runbook](../../infra/SANDBOX_WORKER_ISOLATION.md).
For raw-policy serialization see [AppArmor parser 5.0.2](https://gitlab.com/apparmor/apparmor/-/blob/v5.0.2/parser/parser_interface.c);
for global mode and kernel policy hashes see
[Linux AppArmor policy modes](https://github.com/torvalds/linux/blob/v6.8/security/apparmor/include/policy.h)
and [securityfs readback](https://github.com/torvalds/linux/blob/v6.8/security/apparmor/apparmorfs.c).
