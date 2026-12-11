# 13 — Runtime ও deployment topology

## Local এবং configured boundaries

| Profile | Process graph ও required dependencies | Evidence / limitation |
|---|---|---|
| Default developer | npm run dev → Vite shell :5173 and Uvicorn :8000। Standalone Coworker :5174/Editor :5175 custom scripts, frontend Vite proxies available। This entry alone does not bring up DB/Temporal/worker. | Source Verified · উচ্চ। [Root scripts L18–33](../../../package.json#L18) · [Vite proxy L12](../../../apps/web-editor/vite.config.ts#L12) |
| Coworker local Compose | PostgreSQL 16, Temporal dev history volume, migration job, API, separate worker, shared local file volume। Auth/provider-dependent edges still require configuration। | Configuration Only · উচ্চ। [Compose L4–59](../../../infra/compose.coworker.yml#L4) |
| Legacy Compose | Next :3000, Node :4000, PG16/Redis7 declared. No Python service in this file; Python provider upstream must be reachable or opt-in local fallback. Prisma/Redis runtime connections unverified. | Configuration Only with source provider corroboration। [Compose L2–33](../../../infra/docker-compose.yml#L2) · [PythonBanglaProvider L8](../../../apps/api/src/providers/PythonBanglaProvider.ts#L8) |
| Vercel target | web-editor/dist SPA, /backend rewrite to configured writing Render origin, main-only deployment declaration and route fallback. Staging Render blueprint is distinct. Separate standalone builds have no matching Vercel entry here. | Configuration Only · উচ্চ. Hosted routing unverified। [Root config L3–20](../../../vercel.json#L3) · [App config L3–20](../../../apps/web-editor/vercel.json#L3) |
| Render staging | API and dedicated worker commands, separate instances, frozen Coworker extra, schema check, auto deploy disabled। Blueprint describes credential/config keys; no actual worker or flags evidenced. | Configuration Only · উচ্চ। [Render L1–17](../../../infra/render.staging.yaml#L1) · [L149–160](../../../infra/render.staging.yaml#L149) |
| Python images | Dockerfile production lightweight disables optional ML; ml-cpu installs extras and config auto. Coworker image has frozen extras and nonroot UID. Sandbox image separate nonroot Python/Node environment. | Configuration Only for images, settings corroborated in source। [Writing L3–35](../../../Dockerfile#L3) · [Coworker L1–25](../../../Dockerfile.coworker#L1) · [Sandbox L1–24](../../../Dockerfile.sandbox-worker#L1) |

Configured non-development Coworker PostgreSQL/TLS, private S3-compatible store/HTTPS, Supabase identity, Temporal TLS ও compatible queue/configuration-এর ওপর নির্ভর করে। Provider credential অনুপস্থিত হলে সংশ্লিষ্ট gated path প্রভাবিত হয়। Health/deep health writing dependency দেখায়। Restricted v3 runtime manifest worker identity ও readiness signals দেখায়। [Settings L924–936](../../../services/coworker/config.py#L924) · [Writing health L1605–1675](../../../services/api/shuddho_api/app.py#L1605) · [Runtime identity L1373–1389](../../../services/coworker/api.py#L1373)

## Risks ও verification limits

Vercel route declaration, dated operator reports, staged capability values and live running identity distinct। Phase 02 did no deployment, build, runtime startup, migration, remote status refresh or provider call। Historic SOURCE_ONLY/NO-GO remains tied to recorded snapshot. Actual health probes, platform timeouts, callback routing, worker parity & backup/restore Phase 05 evidence scope। [Dec handoff L5–28](../../coworker-roadmap/DAY10_NO_GO_OPERATOR_HANDOFF_2026-12-06.md#L5) · [Topology diagrams](16_ARCHITECTURE_DIAGRAMS.md#deployment-topologies)
