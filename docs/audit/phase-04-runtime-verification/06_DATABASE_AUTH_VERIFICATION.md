# 06 — Database, auth ও persistence verification

## Local SQLite ও protected HTTP

**PASS** disposable SQLite-এর schema ও mounted API। নতুন .venv-coworker-এ SHUDDHO_COWORKER_ENV=development, local object storage এবং synthetic HTTPS issuer identity.example.test ব্যবহার করেছি। Migration CLI চালানোর আগে নিশ্চিত করেছি যে destination audit-এর নতুন SQLite file। [Settings L230](../../../services/coworker/config.py#L230) · [Validation L878](../../../services/coworker/config.py#L878) · [Migrate L31–67](../../../services/coworker/migrate.py#L31)

| Check | Command or request | Result |
|---|---|---|
| Gated API missing DB | import services.api.shuddho_api.app, Coworker enabled, DB URL absent | Expected fail-closed exit 1, ValueError SHUDDHO_COWORKER_DATABASE_URL is required। |
| Schema before migration | python -m services.coworker.migrate --check | Expected exit 1, Coworker database is not at the required migration revision। |
| Disposable migration | python -m services.coworker.migrate, then --check | Exit 0 followed by 0; migrations applied and required revision verified, only isolated SQLite file। |
| Enabled route | Uvicorn 127.0.0.1:46587, GET /health | 200; writing health distinct from worker health। |
| Protected endpoints | GET /api/v1/me, /api/v1/documents, /api/v1/tasks without bearer | Each 401 sign_in_required, no external JWKS request needed. [Principal L89](../../../services/coworker/api.py#L89) |

**MOCK VERIFIED** generated signed identity, mocked JWKS ও local migration fixtures। Selected pytest-এ document ownership ও byte access, task/events/preferences isolation, memory ownership ও conversation admission চলেছে। Browser fixture synthetic login state ও intercepted network-এ চলেছে। Managed Supabase sign-in, session refresh ও logout **BLOCKED** অথবা **NOT TESTED**। [SQLite tests L66](../../../tests/test_coworker.py#L66) · [JWT fixture L141](../../../tests/test_coworker.py#L141) · [Auth test L236](../../../tests/test_coworker.py#L236) · [HTTP dispatch L180](../../../tests/test_conversation_dispatch.py#L180)

**BLOCKED** PostgreSQL integration, hosted identity, private S3 এবং পূর্ণ Temporal-backed persistence। Isolated PostgreSQL/Docker পাওয়া যায়নি। App HTTPS issuer যাচাই করে, non-development configuration-এ PostgreSQL/TLS, private S3 ও Temporal settings প্রযোজ্য। বিদ্যমান database-এ migration চালাইনি। [Non-dev requirements L924](../../../services/coworker/config.py#L924) · [Test evidence](13_AUTOMATED_TEST_RESULTS.md) · [Profiles](16_COMPLETE_LOCAL_SETUP_GUIDE.md)
