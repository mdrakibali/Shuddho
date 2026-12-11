# 11 — Documents ও artifacts

## Source document: reserve, upload, read ও delete

Signed-in Editor/Coworker client hashes file bytes and POST /api/v1/documents with metadata/idempotency key। Repository reserves owner quota, Document + DocumentVersion and private key। PUT content bounds stream/time, validates size/hash and selected magic headers, writes bytes then marks uploaded। GET metadata strips object key; content route loads bounded bytes and compares hash। Owner/lifetime checked on read and task source admission। TXT/DOCX/PDF base input, CSV/XLSX/PPTX under artifact gate। [Client L1359–1404](../../../apps/web-editor/src/coworker/client.ts#L1359) · [API L2638–2716](../../../services/coworker/api.py#L2638) · [Repo L1254–1315](../../../services/coworker/repository.py#L1254)

## Generated artifact: evidence থেকে publication

1. DocumentRunner loads exact source/version and verifies bytes। Extraction subprocess bounded; scanned/encrypted/unsupported PDF errors surfaced, OCR evidence absent। Tavily research optional; draft structured and source/language validated। [Runner L63–116](../../../services/coworker/runner.py#L63) · [Extraction L41–91](../../../services/coworker/extraction.py#L41)
2. render_in_subprocess emits expected filename set। Report/email/research style outputs DOCX/PDF/TXT + manifest, presentation PPTX/PDF/TXT + manifest, spreadsheet XLSX/PDF/CSV + manifest। Runner rejects size/manifest mismatch, stores private content-addressed bytes, preserves potential referenced outputs on ambiguous checkpoint commit। [Skills L128–144](../../../services/coworker/skills.py#L128) · [Render L297–322](../../../services/coworker/exports.py#L297) · [Runner L248–298](../../../services/coworker/runner.py#L248)
3. Before completion readback verifies all expected keys, bytes, SHA and source/language, then locked SQL transaction adds Artifact metadata + Task terminal event। Artifacts server records, rendered downloads and editable copies are different resources। Read route makes authenticated content or short-lived HTTPS reference; browser-source bytes use authorized content route। [Runner L300–345](../../../services/coworker/runner.py#L300) · [Repo L2130–2170](../../../services/coworker/repository.py#L2130) · [API L2776–2809](../../../services/coworker/api.py#L2776) · [S3 sign L191](../../../services/coworker/storage.py#L191)

## Library and Editor handoff

| User action | Actual scope/behavior |
|---|---|
| Open library | Editor merges source docs with recent task-derived artifact cards; Coworker Files lists source docs। Direct authorized artifact deep link can reach outputs outside recent projection। Lists are different projections; this matters for task visibility and later read. [Editor L366–390](../../../apps/editor/src/App.tsx#L366) · [L681–688](../../../apps/editor/src/App.tsx#L681) · [FilesWorkspace L14–42](../../../apps/web-editor/src/coworker/FilesWorkspace.tsx#L14) |
| Open / save | Text/Markdown artifact/source read verifies IDs, size/hash and UTF-8, prompts on unsaved overwrite। Office/PDF download. Save verifies digest/size/version against manifest + metadata, reuses exact candidate or uploads new TXT copy; actual byte readback on open। [Editor L463–512](../../../apps/editor/src/App.tsx#L463) · [L563–608](../../../apps/editor/src/App.tsx#L563) · [Save L46–82](../../../apps/editor/src/persistence.mjs#L46) · [Client L1466–1507](../../../apps/web-editor/src/coworker/client.ts#L1466) |
| Send to Coworker | Verify source origin/project revision, save TXT copy, resolve exact available version, create/reuse conversation, append selected version message, same-origin navigation। Agent runs start after separate reviewed dispatch। [Handoff L43–169](../../../apps/editor/src/handoff.ts#L43) · [Editor L775–802](../../../apps/editor/src/App.tsx#L775) |
| History/trash | Version schema exists; UI displays unavailable history/trash views। Save copies separate docs, delete hides and routes object lifecycle via cleanup। Restore and editable DOCX/PDF lifecycle Partial। [Editor L1016–1028](../../../apps/editor/src/App.tsx#L1016) · [Repo L1317](../../../services/coworker/repository.py#L1317) |

## Risks ও verification

Source Verified · উচ্চ. Source eligibility, signed reference expiry, real format fidelity, expired-list mismatch and cleanup after failure need Phase 03 fixtures। Hosted storage content, user records and actual generated files were not accessed। [Artifact lifecycle](16_ARCHITECTURE_DIAGRAMS.md#memory-and-artifacts) · [Flows E/F](05_REQUEST_LIFECYCLES.md#e--artifact-generation)
