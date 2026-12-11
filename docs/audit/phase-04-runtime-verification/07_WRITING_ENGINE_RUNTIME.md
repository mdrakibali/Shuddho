# 07 — Writing engine runtime

## Test conditions

Loopback :8000 ও :18080-এ Uvicorn থেকে actual POST /api/check চালিয়েছি। Synthetic text, language bn এবং যেখানে আলাদা করে বলা হয়নি সেখানে options.includeLLM=false। LLM/detector/corrector ও Coworker off। Expected behavior নেওয়া হয়েছে [rules cases L16–56](../../../tests/test_rule_engine.py#L16), [agreement L182–189](../../../tests/test_rule_engine.py#L182), [spelling L230–249](../../../tests/test_spell_engine.py#L230), [API schema L151](../../../services/api/shuddho_api/app.py#L151). API returned backend_rules_and_spell_only profile.

| ID | Synthetic input | Expected check | HTTP · actual | Status |
|---|---|---|---|---|
| W01 | আমি বাংলা ভাষা ভালোবাসি। | Valid sample, stable text | 200 · 0 | PASS |
| W02 | আমি  আজ স্কুলে যাবো । | Space and punctuation candidates | 200 · SPACE_001 double space→space; PUNC_002 space-before punctuation→punctuation | PASS suggestions |
| W03 | বাংলাদেশ একটি সুন্দর দেশ | Accept fragment; no assumed terminal rule | 200 · 0 | PASS |
| W04 | আমি programing শিখছি। | Accept mixed input; no English correction asserted | 200 · 0 | PASS input handling |
| W05 | আজকে আবহাওয়া খুব সুন্দর। | Stable text and Unicode | 200 · 0 | PASS |
| W06 | আমি বাংলা লিখি  ।। | Duplicate stop + pre-punctuation space signals | 200 · PUNC_002 and PUNC_001; 2 items | PASS |
| W07 | আমি গেলাম।তুমি এলে? | Post-terminator spacing | 200 · SPACE_005, ।ত→। ত | PASS |
| W08 | আমি স্কুলে যায়। | Tracked agreement case | 200 · GRAM_005, যায়→যাই | PASS |
| W09 | Empty string | Reject min-length | 422 · request_validation_error | PASS validation |
| W10 | Two ASCII spaces | Accept minimum length; no suggestions | 200 · 0 | PASS |
| W11 | আমি আজ লিখি। then newline আমি  বাংলা শিখি । | Multiline spacing + punctuation | 200 · SPACE_001 and PUNC_002 | PASS |
| W12 | 🙂 আমি  বাংলা লিখি । | Non-BMP mixed input accepted and findings remain | 200 · SPACE_001 and PUNC_002 | PASS input; emoji apply not separately measured |
| W13 | ভূল | Observe free spelling sample; no assumed correction | 200 · 0 | PASS transport, no correction asserted |
| W14 | আমি  বাংলা লিখি ।, explicit includeLLM true with never | Requested field true, no attempt and local findings | 200 · skipped, attempted/used false, 2 local | PASS |
| W15 | Same spacing via Node :4000 pass-through | Local suggestions propagated from Python | 200 · 2 same rules | PASS gateway (dedicated loopback harness) |
| W16 | কিন্ত ব্যাবহার ঠিক না। | Curated hard-spelling fixture | 200 · SPELL_001 কিন্ত→কিন্তু and ব্যাবহার→ব্যবহার | PASS spelling/lexicon |

**NLP-001 — local preview discrepancy।** W02/W06/W16-এ actionable suggestions থাকলেও canonical correctedText input-এর মতোই ছিল। W02-এর সমতুল্য text সরাসরি /analyze handler-এ দিলে corrected_text ‘আমি বাংলা লিখি।’ আসে, A01-এর canonical response-এ original text থাকে। Source-এ qualifying AI outcome-তে preview rebuild হয়, অন্য ক্ষেত্রে existing correctedText বা input ব্যবহৃত হয়। Chrome-এ একটি spacing suggestion Apply করলে ‘আমি  বাংলা লিখি ।’ থেকে ‘আমি বাংলা লিখি ।’ হয়েছে। [Analyze L470–477](../../../services/api/shuddho_api/app.py#L470) · [Preview L647–650](../../../services/api/shuddho_api/app.py#L647) · [Editor apply L847](../../../apps/web-editor/src/App.tsx#L847)

এই smoke tests-এ নির্বাচিত writing checks ও একটি actual Apply দেখা গেছে। Bangla/English quality, দীর্ঘ document-এ accuracy এবং সব ধরনের correction Phase 09-এর বিষয়। [Frontend evidence](12_FRONTEND_EXTENSION_SMOKE_TESTS.md) · [LLM](08_LLM_INTEGRATION_VERIFICATION.md)
