# 10 — Memory ও context architecture

## Scope ও ownership

Current implementation owner/workspace-scoped relational memory, versioned facts, explicit proposals এবং use-time source validation। Direct chat history ও MemoryFact পৃথক records/entry paths। Confidence উচ্চ, Feature Flagged। কোনো user record বা actual model prompt capture এই audit-এ দেখা হয়নি।

| Context | Persistence ও use |
|---|---|
| Conversation history | ConversationMessage row ও reply JSON, bounded whole turns, optional project/attached scope। Grounded reply selected sources revalidates around provider use। Direct reply path-এ MemoryFact selection call পাওয়া যায়নি। [Models L148–165](../../../services/coworker/models.py#L148) · [Reply L226–281](../../../services/coworker/conversation_replies.py#L226) · [L327–385](../../../services/coworker/conversation_replies.py#L327) |
| Structured memory | MemoryFact & MemoryProposal। Owner list/add/update/delete, version increment; proposal derives from owned source/run and is inert until explicit accept. Accept rechecks source, reject/expiry and deletion prevent resurrection. [Routes L975–1014](../../../services/coworker/api.py#L975) · [Fact/proposal models L739–779](../../../services/coworker/models.py#L739) · [Repository L115–205](../../../services/coworker/memory_repository.py#L115) · [L301–409](../../../services/coworker/memory_repository.py#L301) |
| Reviewed task pins | Selected fact_id + expected_version, explicit empty pins express no memory। Version/owner/workspace checked at admission and use. Runtime scope can include exact document/version/project sources, memory selections ও reviewed constraints। [Memory pins L24–84](../../../services/coworker/memory_repository.py#L24) · [Dispatch L289](../../../services/coworker/conversation_dispatch.py#L289) |
| Retrieval | Legacy path bounded owner scope, expiry/stale/contradiction exclusions, lexical/recency/source scoring, redaction ও UTF-8 byte/count cap। Embedding/vector search in inspected retrieval path পাওয়া যায়নি। [Selection L411–522](../../../services/coworker/memory_repository.py#L411) · [Scoring L178–197](../../../services/coworker/context_policy.py#L178) |
| Model use | context.py passes selected facts/context to v3 planner; DocumentRunner draft receives eligible facts, validates current source before completion। V3 decision may write proposal, no automatic fact approval। [Context L635–657](../../../services/coworker/context.py#L635) · [Runtime L223–238](../../../services/coworker/agent_runtime.py#L223) · [Draft L176–190](../../../services/coworker/runner.py#L176) · [Proposal L2282](../../../services/coworker/agent_repository.py#L2282) |

Writing preferences/feedback SQLite এবং workspace Account.preferences JSON আলাদা। Goal tools automation policy ও approved source set use করে; stored fact authority grant করে না। [Writing preferences L489](../../../services/api/shuddho_api/app.py#L489) · [Account prefs L1200](../../../services/coworker/repository.py#L1200) · [Permission policy](../../../services/coworker/permission_gateway.py#L106)

ConversationWorkspace UI manual facts create/edit/delete ও reviewed task pins expose করে। AgentWorkspace inert proposal-এর accept/reject UI দেয়। Effective use scope owner ও version check-এ নির্ধারিত হয়। [Conversation memory L318–349](../../../apps/web-editor/src/coworker/ConversationWorkspace.tsx#L318) · [Agent proposal UI L339](../../../apps/web-editor/src/coworker/AgentWorkspace.tsx#L339)

## Risks ও next verification

Lexical ranking-এর relevance ও multilingual precedence source থেকে reads trace করা যায়; recall ও user usefulness জানতে fixtures দরকার। Late revoke/delete, wrong version, empty pin and cross-owner selections Phase 03/04। Chat history ও long-term retrieval আলাদা UI promise হিসেবে যাচাই করুন। [Memory lifecycle](16_ARCHITECTURE_DIAGRAMS.md#memory-and-artifacts)
