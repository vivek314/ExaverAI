# PROJECT.md — Xaver.ai (Build Spec for Claude Code)

> This is the **engineering build spec**. It tells Claude Code exactly what to build, with what stack, in what order, and how to test each step. The product/vision rationale lives in `PROJECT_vision.md`; this file is the blueprint to execute.

---

## 0. How to use this document (read first)

**Build philosophy — non-negotiable:**

1. **Phased, gated build.** Build one phase (§13), test it against the phase's acceptance check, and **only proceed when it passes**. Do not scaffold later phases on top of an untested earlier phase.
2. **Minimal mock data.** Use **real components and real (small) data** wherever a real dependency exists: real Tesseract, real Supabase, real legal text, real Excel structure. Mock **only** when (a) an external service isn't provisioned yet (e.g. WhatsApp send before Meta approval — stub it), or (b) you need a controlled fixture for the deterministic reconciliation tests. **Never** build feature logic against fabricated data that hides whether the real path works.
3. **Every agent has a strict I/O contract** (Pydantic). An agent's output is validated before any handoff; invalid output is repaired or escalated, never passed downstream.
4. **Every step is logged** to an append-only audit trail (§9). Traceability is a feature, not an afterthought.
5. **Build the tool, not the prompt-around-it.** Whenever an agent needs to *do* something (read a file, query the DB, reconcile, search law), implement it as an explicit, typed, tested **tool** (§7). Agents call tools; agents do not improvise side effects.

---

## 1. Product context (tight)

An **AI Associate** inside an Indian CA firm doing a junior accountant's mechanical work — all human-approved before anything leaves the firm. Seven jobs: document collection, client follow-up, organizing records, GST reconciliation, drafting notice replies, preparing workpapers, internal Q&A.

**Flagship end-to-end flow to build first (the demo):** a **GST mismatch notice (GSTR-2A/2B vs GSTR-3B)** -> reconcile -> research the applicable provision -> draft a cited reply -> human review queue. Everything else is built around this spine.

---

## 2. Locked technical decisions (the stack)

| Layer | Decision | Notes |
|---|---|---|
| **Orchestration** | **LangGraph** | Single orchestration framework. Stateful graph, conditional routing, human-in-the-loop interrupts, Postgres checkpointer. |
| **Agent reasoning** | **OpenAI + Gemini APIs** (cloud) | No local/on-prem LLM. Per-agent model assignment (§6) for cost control. Use **zero-data-retention** endpoints + DPA. |
| **Vision/OCR fallback** | **Gemini vision** | For low-confidence / photo inputs where Tesseract fails. |
| **OCR (primary)** | **Tesseract** | Self-hosted as a **FastAPI microservice** (§8). Clean PDFs/scans. |
| **Relational DB** | **Supabase Postgres** | System of record (§3). |
| **Vector store** | **Supabase `pgvector`** | RAG chunks live here, co-located with relational data. No separate FAISS/Chroma. |
| **File storage** | **Supabase Storage buckets** | All raw documents. |
| **Auth + multi-tenancy** | **Supabase Auth + Row-Level Security (RLS)** | Tenant isolation by `firm_id` via RLS. (Supersedes the earlier Ory plan to stay consistent with the Supabase backbone.) |
| **Backend** | **FastAPI** | API + agent runtime host. |
| **Structured output** | **Pydantic** + provider structured-output (OpenAI JSON-schema / Gemini `responseSchema`) | Enforced per agent (§5.4). |
| **Tracing** | Append-only audit table (hash-chained) + **LangSmith** (optional dev observability) | §9. |
| **Embeddings** | OpenAI `text-embedding-3-large` (default) | 3072-dim. Configurable; verify current model ID at build. |
| **Frontend** | React web app | Worklist, client view, review queue, Associate chat (§13 Phase 11). |

> **Privacy reality:** This stack sends client data to third-party APIs. Mitigations: zero-retention API config, signed DPAs, and optional PII redaction before egress. Do **not** market "data never leaves the firm." The differentiator is **India GST/IT depth + full-firm workflow**, not on-prem isolation.

---

## 3. Data model (Supabase Postgres + pgvector)

Canonical system of record. Vector store is **derived** — the index must be fully rebuildable from these tables + the corpus. All tenant tables carry `firm_id` and are protected by **RLS**.

```
firms(id, name, deployment_config, created_at)
users(id, firm_id, email, role)                          -- Supabase Auth; RBAC
clients(id, firm_id, legal_name, gstins[], filing_frequency, profile_jsonb)
contacts(id, client_id, channel, address, verified_bool) -- identity resolution
documents(id, firm_id, client_id, type, period, source_message_id,
          storage_path, extracted_fields_jsonb, ocr_confidence, status)
filings(id, client_id, type, period, due_date, status)
checklists(id, client_id, filing_id, required_doc_type, satisfied_bool)
reconciliations(id, client_id, period, result_jsonb, status)
outputs(id, firm_id, client_id, type, payload_jsonb, confidence_flag, review_status)
reviews(id, output_id, user_id, action, diff_jsonb, ts)
messages(id, client_id, channel, direction, thread_id, body, ts)  -- conversation memory
audit_events(id, firm_id, actor, action, inputs_jsonb, sources_jsonb,
             model_used, human_diff_jsonb, prev_hash, this_hash, ts) -- append-only
corpus_chunks(id, source_id, doc_type, section_id, circular_id,
              effective_from, effective_to, superseded_by, text,
              embedding vector(3072), tenant_id NULL)  -- pgvector; tenant_id NULL = public law
```

**RLS:** every tenant table policy = `firm_id = auth.firm_id()`. `corpus_chunks` with `tenant_id IS NULL` (public law) is readable by all firms; `tenant_id = firm_id` (firm-private precedents) is firm-scoped.

---

## 4. RAG subsystem (the knowledge layer)

### 4.1 Corpus sources
- **Public law (no auth):** CGST/SGST Act sections, GST circulars/notifications (CBIC), IT Act sections, relevant case law. Ingested at build time, refreshed by a scheduled job at runtime.
- **Firm-private:** the firm's past replies/workpapers, tagged `tenant_id = firm_id`, never co-mingled across firms.

### 4.2 Chunking strategy (use this — do not use naive fixed-window)
**Structure-aware + small-to-big (parent-child):**
- Split on the document's **legal structure** — section -> sub-section -> clause for Acts; full circular -> numbered paragraph for circulars. Never split mid-clause.
- Each **child chunk** (the retrieval unit) is one clause/paragraph, embedded individually for precision.
- Each child stores a pointer to its **parent** (the full section/circular). At answer time, retrieve on children, then **expand to the parent** so the model reasons over complete context. (Small-to-big / parent-document retrieval.)
- **Metadata on every chunk:** `doc_type`, `section_id`/`circular_id`, `effective_from`, `effective_to`, `superseded_by`, `source_url`. This metadata is mandatory — it powers the effective-date filter below.

### 4.3 Retrieval strategy
**Hybrid + rerank + effective-date filter:**
1. **Vector search** over `corpus_chunks.embedding` (pgvector, cosine).
2. **Keyword search** in parallel — Postgres full-text (`tsvector`) over `text` (legal queries are full of exact section numbers/terms that embeddings miss).
3. **Merge** (reciprocal rank fusion), then **rerank** with a cross-encoder for precision.
4. **Effective-date filter:** for a notice covering period *P*, keep only provisions where `effective_from <= P <= effective_to (or null)`. **Citing superseded law is a correctness failure** the existence-check won't catch.
5. (Optional) **HyDE** for sparse/ambiguous queries.
6. Expand survivors to parent chunks (§4.2) before passing to the agent.

### 4.4 Versioning / freshness
Runtime **Ingestion Service** (scheduled) re-crawls sources, diffs against stored versions, sets `superseded_by`/`effective_to` on changed provisions, and re-embeds only changed chunks.

---

## 5. Orchestration, memory & tracing (LangGraph)

### 5.1 Graph design
- A typed **`GraphState`** (Pydantic/TypedDict) is the shared blackboard: current client, task, intermediate artifacts (extracted notice, recon result, retrieved law, draft), and routing fields.
- **Nodes = agents** (§6). **Edges = handoffs.** Use `add_conditional_edges` for routing (e.g. Intake decides recon-needed vs. pure-Q&A).
- **Human-in-the-loop = `interrupt` / `interrupt_before`** on review-gate nodes. The graph **pauses** at every review queue; a human Approve/Edit/Reject resumes it. Nothing crosses a gate without a human event.

### 5.2 Memory
- **Short-term (run/thread):** the `GraphState`, thread-scoped.
- **Durable / resumable:** **LangGraph Postgres checkpointer backed by Supabase**. A run survives restarts and can resume from the last node — also gives free step-by-step traceability.
- **Long-term:** Supabase — `messages` (conversation history per client), `outputs` (past work as retrievable precedent), and the firm-private corpus. Long-term memory is **retrieved**, not stuffed into context.

### 5.3 Per-step tracing (mandatory)
Every node, on entry and exit, writes an `audit_events` row: actor (agent name), action, inputs read, sources/citations used, **model used** (for the egress map), output produced, and any human diff. Rows are **hash-chained** (`prev_hash` -> `this_hash`) so tampering breaks the chain (§9). LangSmith optional for dev.

### 5.4 Output enforcement (this is how each agent "doesn't deviate")
Every agent node:
1. Calls its LLM with the provider's **structured-output mode** bound to the agent's Pydantic output schema.
2. **Validates** the response against the schema.
3. On validation failure -> **one repair attempt** (re-prompt with the validator error) -> if still invalid, **escalate to human**, never emit a malformed handoff.
4. Emits only the validated object into `GraphState`.

---

## 6. Agents & their contracts

Each agent = a LangGraph node with: a model tier, a **Pydantic input schema**, a **Pydantic output schema**, an explicit **tool list** (tools defined in §7), and behavior constraints. There is also a **Supervisor/Router** node that owns routing decisions.

### 6.1 Roster

| Agent | Model tier | Tools (from §7) | Output schema (key fields) |
|---|---|---|---|
| **Supervisor/Router** | cheap (gpt-4o-mini / gemini-flash) | `resolve_client`, `get_deadlines` | `route`, `client_id`, `task_type` |
| **Intake** | cheap | `ocr_extract`, `classify_document`, `extract_invoice_fields`, `validate_gstin`, `resolve_client` | `NoticeMeta` / `DocMeta` (type, section, deadline, amount, client_id) |
| **Collection** | cheap | `ocr_extract`, `extract_invoice_fields`, `store_file`, `save_document_record`, `get_checklist`, `log_audit_event` | `FiledDocument` (doc_id, client_id, type, period) |
| **Follow-up** | cheap | `get_checklist`, `get_deadlines`, `draft_message`, `enqueue_review` | `DraftMessage` (client_id, channel, body, template_id) |
| **Reconciliation** | **none (deterministic)** + cheap for narration | `load_register`, `load_gstr`, `reconcile`, `save_reconciliation` | `ReconResult` (matched/mismatched/missing, gaps, causes) |
| **Research** | reasoning (gpt-4o / gemini-pro) | `vector_search`, `keyword_search`, `rerank`, `effective_date_filter` | `RetrievedLaw` (provisions[] with section_id, effective dates, text) |
| **Drafting** | reasoning | `draft_reply`, `verify_citations`, `enqueue_review` | `NoticeReplyDraft` (body, citations[], confidence, evidence_refs) |
| **Q&A** | reasoning | `vector_search`, `keyword_search`, `rerank`, `search_firm_precedent` | `CitedAnswer` (answer, citations[], precedents[]) |

### 6.2 Universal behavior constraints (apply to all)
- Output **must** validate against the schema (§5.4).
- Research/Drafting/Q&A: **answers constrained to retrieved sources only**; no provision may be cited unless it came back from retrieval and passes `verify_citations` (existence **and** effective-date).
- Reconciliation numbers come **only** from the deterministic `reconcile` tool — the LLM may narrate causes but **never produces or alters a number**.
- Every agent calls `log_audit_event` (or the framework logs it) on each step.
- Every client-facing or filing output ends in a **human review gate** — agents `enqueue_review`, they do not send/file.

---

## 7. Tool registry (build these explicitly)

Implement each as a typed function with a docstring the agent sees as its tool description. Signatures are the contract; bodies are the implementation notes.

| Tool | Signature -> returns | Description / implementation |
|---|---|---|
| `ocr_extract` | `(file_id) -> OCRResult{text, confidence, blocks}` | POST file to the **Tesseract microservice** (§8). If `confidence < threshold` or input is a photo, **fall back to Gemini vision**. |
| `extract_invoice_fields` | `(text\|file_id) -> InvoiceFields` | LLM structured extraction (supplier, GSTIN, inv_no, date, taxable, CGST/SGST/IGST, total) with per-field confidence. |
| `validate_gstin` | `(gstin) -> bool` | **Deterministic** GSTIN format + checksum. No LLM. Catches OCR errors cheaply. |
| `classify_document` | `(text) -> {doc_type, period, likely_client_id}` | LLM classifier; structured output. |
| `resolve_client` | `(contact{channel,address}) -> client_id \| UNMAPPED` | Lookup in `contacts`. **UNMAPPED -> human triage**, never guess (misfile = confidentiality breach). |
| `store_file` | `(bytes, metadata) -> file_id` | Supabase Storage upload; returns storage path. |
| `save_document_record` | `(DocMeta) -> doc_id` | Insert into `documents`; update checklist. |
| `get_checklist` | `(client_id, filing) -> Checklist` | Required vs. present docs for a filing. |
| `get_deadlines` | `(client_id) -> Deadline[]` | From the **compliance-calendar engine** (§10). |
| `load_register` | `(file_id) -> DataFrame` | Parse purchase/sales register Excel/CSV (or Tally export). pandas. |
| `load_gstr` | `(file_id) -> DataFrame` | Parse GSTR-2A/2B/3B export (JSON/Excel). |
| `reconcile` | `(register_df, gstr_df) -> ReconResult` | **Deterministic** (pandas). Normalize invoice numbers, fuzzy-match within tolerance, handle timing/amendments/credit notes/RCM, classify each mismatch cause. **No LLM.** |
| `save_reconciliation` | `(ReconResult) -> recon_id` | Persist to `reconciliations`. |
| `vector_search` | `(query, filters) -> Chunk[]` | pgvector cosine search with metadata filters. |
| `keyword_search` | `(query) -> Chunk[]` | Postgres full-text (`tsvector`). |
| `rerank` | `(query, chunks) -> Chunk[]` | Cross-encoder rerank. |
| `effective_date_filter` | `(chunks, period) -> Chunk[]` | Drop provisions not in force for `period`. |
| `search_firm_precedent` | `(query, firm_id) -> Output[]` | Retrieve firm's past similar work. |
| `draft_reply` | `(notice, recon, law) -> NoticeReplyDraft` | LLM drafting in firm format; cites only `law` items. |
| `draft_message` | `(client_id, context) -> DraftMessage` | Polite follow-up; maps to an approved WhatsApp template if proactive. |
| `verify_citations` | `(draft, retrieved) -> VerifiedDraft` | **Guardrail**: strip any citation not in `retrieved` or not effective-for-period; flag stripped ones. |
| `enqueue_review` | `(output) -> review_id` | Insert into `outputs` with `review_status=pending`; surfaces in queue. |
| `send_whatsapp_template` | `(client_id, template_id, params) -> msg_id` | WhatsApp Cloud API **approved template** send (§8). **Stub until Meta approval.** |
| `send_email` | `(client_id, subject, body) -> msg_id` | Shared-inbox send. |
| `log_audit_event` | `(event) -> void` | Append hash-chained row to `audit_events` (§9). |

---

## 8. Integrations & service hosting

- **Tesseract OCR microservice:** containerized FastAPI service, endpoint `POST /ocr` (file -> `{text, confidence, blocks}`). Preprocess (deskew, threshold, denoise) before OCR. Deployed as a separate container alongside the backend. Low-confidence -> caller falls back to Gemini vision.
- **WhatsApp Business Cloud API:** verified Meta business + number. **Proactive messages require pre-approved templates** (parametrized: client, document, deadline) — submit these to Meta early. Free-form replies only inside the 24-hour window. Inbound webhook -> identity resolution -> file/route.
- **Email:** shared inbox via IMAP / Gmail API / MS Graph (per firm). Same identity resolution + threading into `messages`.
- **File sources:** Supabase Storage (primary). Optional **Google Drive OAuth** (narrow single-folder scope) + local upload fallback.
- **GST data:** **manual export upload** (MVP). **GSP/ASP API with taxpayer consent+OTP** is the scale path — never store client portal credentials. *Verify current GSP onboarding at build time.*

---

## 9. Audit & guardrails

- `audit_events` is **append-only** (no UPDATE/DELETE grant) and **hash-chained** (`this_hash = H(prev_hash + payload)`); a verifier can detect tampering.
- **Hallucination guardrail** = `verify_citations` (existence + effective-date) runs before any draft is shown.
- **Confidence flags** on every output: High / Review-needed / Escalate; low confidence forces a human gate.
- **Data-egress map:** each audit row records the model used, so you can always answer "what left the firm, to whom."

---

## 10. Compliance-calendar engine

Data-driven rule set (not hardcoded) producing per-client, per-period deadlines: GSTR-1, GSTR-3B (staggered / QRMP quarterly vs monthly), GSTR-9/9C, plus IT deadlines. Output feeds the Worklist and triggers Follow-up. *Verify current due dates / QRMP rules at build time — they change via notification.*

---

## 11. Repo structure

```
/backend            FastAPI app, LangGraph graph, agents/, tools/, schemas (Pydantic)
/ocr-service        Tesseract FastAPI microservice + preprocessing
/ingestion          corpus crawlers, chunker, embedder, versioning job
/db                 Supabase migrations (schema + RLS policies), seed (real sample law)
/frontend           React app (worklist, client view, review queue, Associate chat)
/tests              per-phase tests (real components; fixtures only where allowed)
/infra              docker-compose, env templates
PROJECT.md          this file
```

---

## 12. Environment / secrets

`OPENAI_API_KEY`, `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_ANON_KEY`, `EMBEDDING_MODEL`, `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `EMAIL_*`, `OCR_SERVICE_URL`, `LANGSMITH_API_KEY` (optional). Zero-retention flags set on OpenAI/Gemini where available.

---

## 13. Phased build plan (build -> test -> only then proceed)

Each phase has an **acceptance check** using **real** components. Do not advance on a failing check. Mock policy per §0.2.

| # | Phase | Build | Acceptance check (real, not mocked) |
|---|---|---|---|
| 0 | **Skeleton** | Repo, docker-compose, Supabase project, migrations, FastAPI health route | Migrations apply; RLS policies present; `/health` 200 |
| 1 | **Storage + OCR service** | Supabase Storage wiring; Tesseract microservice + preprocessing | Upload a **real invoice PDF** -> `store_file` returns id -> `/ocr` returns correct text |
| 2 | **Field extraction** | `extract_invoice_fields`, `validate_gstin`, Gemini-vision fallback | A **real invoice** yields correct fields; a valid GSTIN passes checksum, a corrupted one fails |
| 3 | **Data model + RLS** | All tables, CRUD, Supabase Auth, tenant RLS | Two firms; firm A **cannot** read firm B's rows (RLS proven) |
| 4 | **RAG** | Ingest a **real subset** (a few real CGST sections + **Circular 183/2022**), structure-aware chunk, embed -> pgvector, hybrid+rerank+date-filter | Query "ITC timing mismatch" returns the correct circular; a query about a superseded provision is filtered by effective date |
| 5 | **Reconciliation** | `load_register`, `load_gstr`, deterministic `reconcile` | A controlled **realistic** GSTR-2B vs register pair -> correct matched/mismatched/missing with cause labels; arithmetic exact. (Fixture data allowed here — use realistic structure.) |
| 6 | **First agent + contract** | Reconciliation agent as a tool-using node with Pydantic I/O + validation/repair | Agent returns schema-valid `ReconResult`; invalid LLM narration triggers repair, not a bad handoff |
| 7 | **Flagship graph** | LangGraph: Intake -> Reconciliation -> Research -> Drafting -> **review interrupt**; Postgres checkpointer | Upload a **real notice + real client Excel** -> cited draft lands in review queue; graph pauses at the gate; approve resumes |
| 8 | **Channels + identity** | WhatsApp inbound webhook (send stubbed), email intake, `resolve_client`, threading | A real inbound message files under the correct client; UNMAPPED routes to triage |
| 9 | **Calendar + follow-up** | Compliance-calendar engine, checklist gaps, Follow-up agent (template send stubbed) | For a client missing a doc near a deadline, a correct template draft appears in the review queue |
| 10 | **Audit + guardrails** | Hash-chained `audit_events`, confidence flags, `verify_citations` end-to-end | Tampering with one audit row breaks the chain; a fabricated citation is stripped and flagged |
| 11 | **Frontend** | Worklist, client view, review queue, Associate chat | A CA approves a draft from the queue; action recorded in audit; full flow visible |

---

## 14. Verify-at-build-time (do not hardcode from memory)

- Current **OpenAI / Gemini model IDs** and structured-output API shape.
- Current **LangGraph** checkpointer + `interrupt` API.
- Current **GSP/ASP** onboarding and API scope (GSTN-governed).
- Current **GST due dates / QRMP** rules.
- Current **WhatsApp Cloud API** template-approval flow and 24-hour-window rules.

Claude Code should confirm these against live docs before implementing the dependent phase, not assume the values in this file are current.
