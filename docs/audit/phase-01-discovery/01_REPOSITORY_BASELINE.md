# 01 — Repository baseline

১১ ডিসেম্বর ২০২৬ (Asia/Dhaka) checkout snapshot।

| ক্ষেত্র | পর্যবেক্ষণ |
|---|---|
| Root | /home/rakib/Documents/personal-projects/Shuddho |
| Branch ও commit | main · 1b3ea3b39dcf7559c8fe9d69fa82eca01923015e |
| Upstream | স্থানীয় cached origin/main একই SHA। HEAD...origin/main left/right count 0 0। |
| অন্য local branch | feat/coworker-multilingual-artifact-recovery-20261211 · 3afb868b (short SHA) |
| Remote | origin fetch/push [userinfo redacted]@github.com:rumman52/Shuddho.git। Fetch refspec +refs/heads/*:refs/remotes/origin/*। origin/HEAD → origin/main। |
| Remote-tracking refs | স্থানীয় list-এ ১,০৬৬ remote-tracking branch এবং origin/HEAD symbolic alias। প্রধান group codex/*, fix/*, feat/*, docs/*, test/*, audit/*। সম্পূর্ণ list-এর command নিচে। |
| Working tree শুরুতে | Unstaged modified package-lock.json, ১২০ deletions। Staged বা untracked entry ছিল না। |
| Pre-existing diff SHA256 | d83e43a5b88d51b72d999625185da960c018f178d489065145c5c3d7816a4e92 |
| Runtime contract | Node.js ≥22, npm workspaces, lockfile v3, Python ≥3.11 ও <3.15, setuptools এবং uv lock। [package.json L5–15](../../../package.json#L5) · [pyproject.toml L1–21](../../../pyproject.toml#L1) · [uv.lock](../../../uv.lock) |
| Shell tools | Git 2.47.3 ও Python 3.13.5। Discovery shell-এ Node.js, npm ও uv PATH-এ পাওয়া যায়নি। |
| Evidence level | Local Git ও static source inspection। Remote refs refresh, build, tests, migrations, service start ও hosted probe এই audit-এ চালানো হয়নি। |

```bash
git for-each-ref --format='%(refname:short)' refs/heads refs/remotes/origin
git log -12 --date=short --format='%h %ad %s'
git status --short --branch
git diff -- package-lock.json | sha256sum
```

## সাম্প্রতিক history

| Commit | তারিখ | পরিবর্তনের বিষয় |
|---|---|---|
| 1b3ea3b3, 2e791b20 | 2026-12-11 | PR #1075 merge এবং recurring goal-এ multilingual Coworker output choice |
| 0077d5f0 | 2026-12-11 | PR #1067 merge, dated operator handoff |
| dd2897e9, 5d790960 | 2026-12-09 / 08 | PR #1074 এবং scheduled profile HTTP transport isolation |
| 313329ce, 2954d51f | 2026-12-08 | PR #1073 এবং Fly repair-এর editor snapshot admission |
| d3b5acdb, 85f34bf5 | 2026-12-08 | PR #1068 এবং Fly repository-test retry identity |

## Conventions ও workflows

Root AGENTS.md Bangla fallback, backend-only provider keys, explicit Gemma ও diagnostic response নির্ধারণ করে। Coworker skill owner-bound context, durable replay ও release evidence-এর প্রত্যাশা দেয়। tsconfig.base.json strict TypeScript, ES2022 ও bundler resolution নির্ধারণ করে। Python test discovery tests/test_*.py এবং coworker_integration marker PostgreSQL বা Temporal service চায়। [AGENTS.md L16–26](../../../AGENTS.md#L16) · [Skill L28–55](../../../.agents/skills/shuddho-engineering/SKILL.md#L28) · [tsconfig L2–19](../../../tsconfig.base.json#L2) · [pyproject L67–77](../../../pyproject.toml#L67)

| Workflow | Configured scope |
|---|---|
| ci.yml | Push, pull request ও review। Frozen Python lock, npm build/test, frontend/Coworker jobs, PostgreSQL ও Chromium qualification, ancestry, merge gate ও governance audit। [CI L1–29](../../../.github/workflows/ci.yml#L1) · [L193–245](../../../.github/workflows/ci.yml#L193) · [L858–929](../../../.github/workflows/ci.yml#L858) · [L1056–1203](../../../.github/workflows/ci.yml#L1056) |
| claude.yml | Issue/PR interaction-এ Claude automation। [Workflow L1](../../../.github/workflows/claude.yml#L1) |
| cw11-staging-evidence.yml, runtime-v3-live-qualification.yml | Manual staging evidence ও qualification। [CW-11 L1](../../../.github/workflows/cw11-staging-evidence.yml#L1) · [Runtime v3 L1](../../../.github/workflows/runtime-v3-live-qualification.yml#L1) |
| pa10-staging-prerequisite-preflight.yml, provision-pa10-staging-worker.yml | Manual prerequisite check ও provisioning। [Preflight L1](../../../.github/workflows/pa10-staging-prerequisite-preflight.yml#L1) · [Provisioning L1](../../../.github/workflows/provision-pa10-staging-worker.yml#L1) |

CI setup-এ uv 0.7.22, Python 3.11 এবং Node 22 আছে। Coworker checks-এ Temporal history replay, PostgreSQL 16 ও 17/18 rehearsal, native Office rendering, Chromium browser journeys ও JUnit no-skip gate আছে। [CI setup L48](../../../.github/workflows/ci.yml#L48) · [Temporal replay L557](../../../.github/workflows/ci.yml#L557) · [PostgreSQL L929](../../../.github/workflows/ci.yml#L929) · [Mandatory gate L9](../../../scripts/mandatory_test_gate.py#L9)

Current SHA-তে job result, native GitHub ruleset ও hosted service identity অযাচাইকৃত।
