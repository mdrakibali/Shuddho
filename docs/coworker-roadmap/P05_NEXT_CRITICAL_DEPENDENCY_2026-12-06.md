# Package 05 — bounded legacy Next.js dependency repair

- Objective: remove the critical Next.js dependency findings observed in the final Fly CI npm notice, with the smallest compatible 15.5.x patch covering the remaining direct Next advisories. Preserve the Bangla editor and all current application interfaces.
- Base: main `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`.
- Work branch: `fix/package05-next-critical-20261206`; a separate draft PR. Final Fly #1057 remains unchanged.
- Exact files: `apps/web/package.json`, root `package-lock.json`, this contract and `PROGRESS.md`.
- Change: raise the manifest floor from `^15.1.3` to `^15.5.29`; lock Next and all eight platform SWC packages plus `@next/env` at 15.5.29. Refresh only the compatible sharp closure to sharp 0.35.6, native packages 0.35.6 and libvips packages 1.3.5. Its WASM runtime and nested semver resolutions change with that closure. All 40 changed lock entries belong to the application binding or these dependencies; unrelated entries are unchanged. No integrity hash was edited manually.
- Interfaces/schema/flags: unchanged. No provider, credentials, egress, deployment, activation, migration, history or approval behavior changes.
- Rollback: revert this isolated dependency patch through review; the former versions retain the documented findings. No runtime capability is enabled by the patch.

## Reproduction and advisory basis

The baseline and final Fly lockfiles are identical blob `383c52adeb58785ff5d607bb3ea045dd1b8acf45`, SHA-256 `6cd3ae894cd94c98b5affc4e1b7d5fe1f3a7c1e77ec1a77be040a7402114b505`. They lock Next 15.5.18 and sharp 0.34.5. This finding predates the Fly change.

| Evidence stage | npm package severity counts | Installed/locked qualification |
| --- | --- | --- |
| Baseline audit, critical threshold exit 1 | 1 critical, 9 high, 3 moderate, 1 low | Three critical advisories aggregate under Next |
| Next 15.5.28 only, threshold exit 0 | 0 critical, 9 high, 4 moderate, 1 low | **Insufficient**: npm retained sharp 0.34.5 under Next's union range |
| Next 15.5.28 plus sharp 0.35.6, exit 0 | 0 critical, 8 high, 4 moderate, 1 low | Three direct moderate Next advisories still apply |
| Next 15.5.29 plus sharp 0.35.6, exit 0 | 0 critical, 8 high, 4 moderate, 1 low | All six identified direct Next advisories absent; remaining Next entry is via PostCSS only |

Maintainer advisories establish the affected and patched versions:

- [GHSA-p293-qw3h-jr36](https://github.com/vercel/next.js/security/advisories/GHSA-p293-qw3h-jr36): Windows-hosted RCE; 15.5.24 patches the affected 15.x range.
- [GHSA-2xp9-vwfh-vxw4](https://github.com/vercel/next.js/security/advisories/GHSA-2xp9-vwfh-vxw4): AVIF optimization RCE; patched in 15.5.24.
- [GHSA-2464-fhr4-w9xw](https://github.com/vercel/next.js/security/advisories/GHSA-2464-fhr4-w9xw): glibc image optimization RCE through 15.5.27; patched Next floor 15.5.28 and sharp floor 0.35.5.
- [GHSA-7qx7-33qx-rqx2](https://github.com/vercel/next.js/security/advisories/GHSA-7qx7-33qx-rqx2) and [GHSA-f3mh-rxg3-f5g2](https://github.com/vercel/next.js/security/advisories/GHSA-f3mh-rxg3-f5g2): affected `>=15.0.0 <=15.5.28`, patched in 15.5.29.
- [GHSA-pc58-hwjq-p385](https://github.com/vercel/next.js/security/advisories/GHSA-pc58-hwjq-p385): affected `<=15.5.28`, patched in 15.5.29.

Original, intermediate and final audit JSON are retained separately. Baseline audit SHA-256: `535820daf62378f63c1d6f2a0b2d5d9ba4bf2c4f933dbdaab3dbfa2ec56cb341`. Final audit: `f88e57a88521be3d8dc381aaa1e1cdde1ba9bdd4c0d81bec4172bb03abe211ed`. Final lock: `9954b8f1abbbb9b0f374b207945c4884951fd545ae91aa3b718a174de9ba2973`. These are dated registry observations, not claims about exploitability of a live service.

## Local checks and required acceptance

The isolated candidate uses the exact candidate manifest/lock and tracked web/shared source. Node 24.22.3/npm 11.19.1 performed a clean, scripts-disabled workspace install with Linux x64 glibc optional packages. Runtime resolution confirms Next 15.5.29 and native sharp 0.35.6/libvips 8.18.8; an actual PNG encode/decode preserves the 3-by-2 dimensions. The shared package regression command and web TypeScript check both passed against those installed versions.

Reproduction commands, with a clean temporary npm config/cache and no credentials:

```sh
npm install next@15.5.29 --workspace @shuddho/web --save-prefix='^' --package-lock-only --ignore-scripts --no-audit --no-fund
npm update sharp --workspace @shuddho/web --package-lock-only --ignore-scripts --no-audit --no-fund
npm audit --package-lock-only --ignore-scripts --json --audit-level=critical
npm ci --workspace @shuddho/web --include-workspace-root=false --ignore-scripts --no-audit --no-fund
npm run test --workspace @shuddho/shared
npm run build --workspace @shuddho/web
```

`@shuddho/web` build/test scripts are TypeScript checks, **not** `next build`. A direct production Next build/start smoke check is pending and will be recorded in the PR body. The existing legacy Dockerfile invokes that TypeScript-only build before `next start`; the dependency repair does not repair or qualify that pre-existing deployment path.

The unchanged CI classifier requires **full CI** for both dependency paths: general tests/build, ancestry, frontend tests/builds, browser qualification, Coworker and PostgreSQL 18 compatibility. Exact published-head results and independent review remain required. Current checked-in npm install notices and release/governance contract gates do not themselves enforce a vulnerability threshold.

## Limits and completion

The repository documents `apps/web` as the separate legacy/preview Next application; the current writing surface is `apps/web-editor`. Inspected Next source contains a page/layout and client editor, without custom image configuration, middleware or route handlers. This read does not establish live routing or vulnerability applicability. No production endpoint or provider was exercised.

Thirteen lower-severity package entries remain. The Next audit entry now references only its pinned PostCSS dependency; npm proposes Next 16.5.0, a major upgrade, for that aggregate. That and unrelated dependency families are outside this bounded repair. Neither a clean security audit nor full Package 05 acceptance is claimed.

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Yes | Separate four-file dependency/source-record patch |
| Repository-verified | Pending | Local audit/identity/shared/typecheck checks; mandatory exact-head CI and review pending |
| Staging-verified | No | No deployed identity or operated receipt |
| Production-qualified | No | Remaining dependency and release/operator requirements |
| Activated | No | No deployment or capability change |

Next: independently review the immutable dependency delta, publish the separate draft, inspect full exact-head CI and direct Next build/start evidence without advancing the source head solely for results.
