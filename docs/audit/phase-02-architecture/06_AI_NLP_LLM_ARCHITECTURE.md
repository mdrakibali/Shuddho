# 06 — AI, NLP ও LLM architecture

## উদ্দেশ্য ও evidence

Writing request-এ deterministic, checkpoint-backed ও provider-backed অংশের boundary এবং output trust trace করা হয়েছে। Source Verified · উচ্চ, provider/ML paths Feature Flagged। External request, checkpoint load, live model evaluation বা quality benchmark এই phase-এ হয়নি।

## Local path

1. /api/check-এর check_canonical Pydantic canonical request বানায় এবং analyze চালায়। analyze payload dictionary, persisted personal dictionary ও preferences dictionary মিশিয়ে content/mode/dictionary cache key করে। Suppression ও preference filter cached result-এর পরে প্রয়োগ হয়। [check_canonical L503–531](../../../services/api/shuddho_api/app.py#L503) · [analyze L433–477](../../../services/api/shuddho_api/app.py#L433)
2. AnalysisPipeline.analyze_artifacts original text-এ sentence spans ও rule suggestions করে, normalization original offset map ধরে, normalized text দিয়ে spell analysis করে। Rules-এ postposition, agreement, register, Bengali typo, punctuation ও spacing আছে। [Pipeline L101–130](../../../services/analysis/shuddho_analysis/pipeline.py#L101) · [Normalizer L63](../../../services/normalizer/shuddho_normalizer/normalizer.py#L63) · [RuleEngine L19](../../../services/rules/shuddho_rules/engine.py#L19) · [SpellEngine L50–105](../../../services/spell/shuddho_spell/engine.py#L50)
3. Detector span evidence এবং sentence corrector candidates ঐচ্ছিক। Custom PyTorch detector এবং attention corrector model আছে। Runtime loaders flag, dependency ও checkpoint দেখে degraded statusে ফিরতে পারে। BanglaBERT loader branch-ও আছে, base dependency list-এ Transformers নেই। Docker lightweight default profile detector/corrector off, optional ml-cpu stage dependencies যোগ করে। [Detector L310](../../../services/analysis/shuddho_analysis/detector.py#L310) · [L498–539](../../../services/analysis/shuddho_analysis/detector.py#L498) · [Corrector L213–256](../../../services/analysis/shuddho_analysis/corrector_service.py#L213) · [Pyproject L10](../../../pyproject.toml#L10) · [Dockerfile L3–35](../../../Dockerfile#L3)
4. CandidateGenerator → SuggestionManager → rank → mode/precision gate → conflict resolution → exact-text validation ও UI enrichment। Corrected preview, source metadata ও diagnostics canonical adapter-এর পরে আসে। Editor apply-তে current text আবার যাচাই করে এবং অবশিষ্ট ranges shift করে। [Pipeline L115–145](../../../services/analysis/shuddho_analysis/pipeline.py#L115) · [Canonical adapter L27](../../../services/api/shuddho_api/adapters.py#L27) · [Suggestion transaction L20–79](../../../apps/web-editor/src/lib/suggestionTransaction.ts#L20)

## AI selection ও structured output

| Condition | Actual canonical /api/check আচরণ |
|---|---|
| SHUDDHO_LLM_ON_CHECK manual/default | Explicit true/false আগে পড়ে। Option অনুপস্থিত হলে SHUDDHO_CHECK_STRATEGY=ai_first সিদ্ধান্তে আসে। |
| SHUDDHO_LLM_ON_CHECK always/true | Request even if includeLLM=false। Empty text, provider disabled বা missing configuration guard প্রযোজ্য। |
| SHUDDHO_LLM_ON_CHECK never/off/false | includeLLM=true AI requested হিসেবে গণ্য হতে পারে, কিন্তু actual provider call skip হয়। |
| Standalone /api/ai/check এবং /api/llm/review | আলাদা entry দিয়ে _run_ai_check-এ পৌঁছায়। Canonical route policy check তাদের handler-এর অংশ নয়। |

[Policy L542–547](../../../services/api/shuddho_api/app.py#L542) · [L578–602](../../../services/api/shuddho_api/app.py#L578) · [Legacy review endpoints L753–793](../../../services/api/shuddho_api/app.py#L753) · [Helpers L1049–1086](../../../services/api/shuddho_api/app.py#L1049) · [Async worker L1496](../../../services/api/shuddho_api/app.py#L1496)

resolve_llm_config default DeepSeek, explicit Gemma এবং disabled/unsupported provider state দেয়। Backend key ও model prefix validate হয়। run_configured_provider এক adapter চালায়। _run_provider_chain এক primary attempt record করে। DeepSeek HTTPX-এ JSON-object envelope, Gemma Google Gen AI-তে schema function call ব্যবহার করে। Gemma automatic function execution disabled। Explicit opt-in legacy schema mode আছে। এই function call agent-tool execution-এর অংশ নয়। [Resolver L86–113](../../../services/api/shuddho_api/llm_provider.py#L86) · [Dispatch L1158–1179](../../../services/api/shuddho_api/app.py#L1158) · [Primary L1323–1336](../../../services/api/shuddho_api/app.py#L1323) · [DeepSeek L104–187](../../../services/api/shuddho_api/llm_deepseek.py#L104) · [Gemma L178–205](../../../services/api/shuddho_api/llm_gemma.py#L178) · [Mode guard L14–29](../../../services/api/shuddho_api/gemma_response_mode.py#L14)

_run_ai_check প্রথমে input cap প্রয়োগ করে, তারপর bounded sentence candidates বানায়। build_review_messages fullText ও offset-based anchors পাঠায়। Provider status, JSON/schema, original span, meaning-sensitive boundaries ও overlap policy যাচাইয়ের পরে merge হয়। Canonical complete preview validated edits থেকে নির্মিত। Provider failure হলে পূর্বের local suggestions response-এ থাকে। Truncation warning এবং local preview branch আলাদা। Document assessment ও counters UI-তে independently projected। [Cap L1352–1373](../../../services/api/shuddho_api/app.py#L1352) · [Prompt L224](../../../services/api/shuddho_api/ai_review_schema.py#L224) · [Merge L140–211](../../../services/api/shuddho_api/suggestion_merge.py#L140) · [L261](../../../services/api/shuddho_api/suggestion_merge.py#L261) · [Result L606–651](../../../services/api/shuddho_api/app.py#L606)

| AI surface | Authority |
|---|---|
| Deep AI Review | Default editor synchronous /api/check with includeLLM=true; browser controller + request snapshot। Legacy queued endpoint ThreadPool path। [Editor L563–581](../../../apps/web-editor/src/App.tsx#L563) · [Worker L1406](../../../services/api/shuddho_api/app.py#L1406) |
| Rewrite ও tone | Python /api/rewrite ও /api/tone local RewriteService/ToneAnalyzer। Intent-specific heuristic candidates ও validation; LLM assist বলতে Deep AI Review path আলাদা। [API L853–899](../../../services/api/shuddho_api/app.py#L853) · [RewriteService L44–117](../../../services/analysis/shuddho_analysis/rewrite_service.py#L44) |
| Coworker models | Direct chat-ও SHUDDHO_LLM_PROVIDER পড়ে, তবে DeepSeek/Gemma reply adapter ও schema writing review থেকে পৃথক; task drafting ও intelligent planner নিজস্ব DeepSeek classes/contract। Gemma review function schema Coworker tools-এর পৃথক boundary। [Chat setting L422](../../../services/coworker/config.py#L422) · [Chat provider L210](../../../services/coworker/conversation_replies.py#L210) · [Draft L69](../../../services/coworker/drafting.py#L69) · [Planner L100](../../../services/coworker/agent_planning_model.py#L100) |

## ঝুঁকি ও handoff

Env/request precedence, exact reviewed range এবং process-local legacy jobs [register](14_ARCHITECTURE_ISSUE_REGISTER.md)-এ নথিভুক্ত। Phase 03-এ mocked transport দিয়ে local-only, timeout/schema rejection, Unicode offsets ও long-input status fixtures নেওয়া যায়। Model quality Phase 09-এ যাচাইযোগ্য। [চারটি writing/AI diagrams](16_ARCHITECTURE_DIAGRAMS.md#writing-intelligence)
