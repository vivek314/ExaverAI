# PROJECT.md — Xaver.ai: AI Associate for CA Firms

## 1. One-Line Description

An **AI Associate** that works inside a Chartered Accountant firm — collecting documents, following up with clients, organizing records, performing GST reconciliation, drafting notice responses, preparing workpapers, and answering the team's internal tax questions. It does the work of a junior accountant, plugged into the tools the firm already uses (Excel, Tally, WhatsApp, Email), with every output reviewed and approved by a human CA before anything leaves the firm.

> **Pitch line:** *"Add an AI Associate to your team for ₹20,000/month — it works 24 hours, never misses a deadline, and your juniors stop doing donkey work and start learning real work."*

---

## 2. The Problem

Indian CA firms are buried in repetitive, deadline-driven compliance work. A mid-size firm (3–5 CAs, 5–10 article assistants) handles 50–200 clients, and the bulk of a junior accountant's day is mechanical: chasing clients for documents, sorting files, matching GST invoices in Excel, drafting notice replies, and interrupting seniors with basic questions.

The pain is acute because:

- **The government auto-generates notices** for every mismatch, with hard 7–30 day deadlines and penalties for delay.
- **GST reconciliation** (matching GSTR-2A/2B vs purchase register vs GSTR-3B) is a multi-hour Excel grind every month, per client.
- **Document collection and follow-up** consume hours of nagging clients over WhatsApp and email.
- **Cloud AI tools (ChatGPT) cannot be used** — client financial data cannot leave the firm under ICAI confidentiality norms.
- **Capacity is capped by headcount** — firms cannot take on more clients without hiring more juniors.

The market is validated: YC-backed companies (TaxGPT — $4.6M raised, Cranston, Minerva) are building exactly this category for the US/global market. None serve Indian GST/IT compliance, and none offer private, on-premise deployment — which is precisely our wedge.

---

## 3. The Solution

A single web application — the **AI Associate** — that runs as the firm's internal tool. It connects to the firm's existing channels and software, performs the seven core jobs of a junior accountant, and routes every output to a human review queue. The CA directs and approves; the Associate executes.

The system is **private by design**: deployed for the firm's own data isolation (private cloud or on-premise), so no client data is exposed to public AI services. This is our core differentiator versus cloud SaaS competitors.

---

## 4. Core Capabilities (The Seven Jobs)

All seven capabilities are part of the complete product and are built together as one integrated system.

### 4.1 Document Collection
**What it replaces:** A junior watching the firm's WhatsApp and email, saving and filing every document clients send.

**How it works:** Connects to the firm's WhatsApp Business number and a shared email inbox. When a client sends a document (invoice, bank statement, salary slip, GST data), the Associate reads it via OCR, identifies the sender (which client), the document type, and the relevant period, then files it automatically under the correct client and category.

**Example:** Client "Ramesh Textiles" WhatsApps three invoice photos at 9pm. By morning the Associate has read them, named them `Ramesh_PurchaseInvoice_Sept2025_01/02/03`, filed them under Ramesh → GST → September, and updated that client's document checklist.

### 4.2 Client Follow-up
**What it replaces:** A junior repeatedly nagging clients for missing documents before a filing deadline.

**How it works:** The Associate knows the required document checklist for each filing per client. As a deadline approaches, it detects what's missing and drafts a polite, context-aware follow-up message. The message is routed to the CA's review queue for approval before sending (firm can later enable autonomous sending once trust is established).

**Example:** GST filing for Ramesh is due in 4 days; his September sales register is missing. The Associate drafts: *"Namaste sir, gentle reminder — we need your September sales register to file GSTR-1 before the 11th. Please share at your convenience."* The CA approves; it sends.

### 4.3 Organizing Records
**What it replaces:** Manual filing of a chaotic mix of WhatsApp downloads, email attachments, and desktop folders.

**How it works:** Every incoming document is auto-classified by client, document type, and period, then stored in a clean, searchable folder structure (Client → Category → Year → Month). Full-text and metadata search across all clients.

**Example:** Search "TDS certificates 2024" instantly returns all TDS certificates across all 80 clients. Ask "show Ramesh's purchase invoices for Q2" and get them in one second.

### 4.4 GST Reconciliation
**What it replaces:** The monthly multi-hour Excel grind of matching invoices across GST returns.

**How it works:** The Associate ingests both datasets (GSTR-2A/2B from portal export, and the purchase register / GSTR-3B from Excel or Tally export) and runs a **deterministic** invoice-by-invoice match — no AI guessing, pure arithmetic. It produces a clean table: matched / mismatched / missing invoices, the rupee gap for each, and the likely cause (timing difference, supplier non-filing, data entry error).

**Example:** Reconciliation for Ramesh, September: 142 invoices matched, 3 mismatched. *"Invoice INV-441 (₹18,000): claimed in your 3B but supplier filed it in October — appears in next month's 2A. Timing difference."* A 3-hour Excel job done in 10 seconds, with zero arithmetic errors.

### 4.5 Drafting Responses (Notice Replies)
**What it replaces:** A junior drafting replies to GST/IT notices, corrected by a senior.

**How it works:** A multi-agent pipeline — Intake (classify notice type, section, deadline, amount) → Reconciliation (find the underlying mismatch) → Research (retrieve the applicable section/circular via RAG) → Drafting (produce a formatted reply with citations). Routed to the CA for review and filing.

**Example:** A GST mismatch notice for Ramesh produces a formatted reply explaining the timing difference, citing Circular 183/2022, with evidence attached — ready for the CA to review and file on the portal.

### 4.6 Preparing Workpapers
**What it replaces:** Juniors preparing structured supporting documents for audits and filings.

**How it works:** From the organized records and reconciliation output, the Associate generates the firm's standard workpaper templates, pre-filled with the relevant figures and source-document links.

**Example:** For Ramesh's GST annual return, the Associate produces a reconciliation workpaper: turnover per books vs per returns, ITC claimed vs available, with differences explained and source documents linked.

### 4.7 Answering Internal Questions
**What it replaces:** Juniors interrupting seniors with basic tax-law questions.

**How it works:** A cited Q&A chat over GST/IT law and the firm's own past work. Anyone in the firm asks a question and gets an answer grounded in retrieved sources, with citations — plus relevant precedents from the firm's own history.

**Example:** *"Can we claim ITC on the office AC purchase?"* → a cited answer with the relevant section, plus *"your firm handled a similar case for client Sharma in March; here's how."*

---

## 5. Trust & Reliability Layer

These features apply across all seven capabilities and are what make a CA willing to use AI on client files. They are core to the product, not optional.

| Feature | Purpose |
|---|---|
| **Source-pinned citations** | Every legal claim links to the exact circular/section text in a side panel. Clickable, verifiable. |
| **Hallucination guardrail** | Before any draft is shown, a verification step confirms every cited section actually exists in the knowledge base and was actually retrieved — fabricated citations are stripped and flagged. |
| **Confidence + escalation flags** | Each output is labeled High / Review-needed / Escalate. Low-confidence results are flagged for mandatory human attention rather than presented as final. |
| **Immutable audit log** | Every step recorded — what was read, what was cited, what the human changed, who approved, with timestamps — exportable for compliance. |
| **Human-in-the-loop approval** | Nothing leaves the firm without a human click. Every AI output waits in a review queue. This is the central trust model. |

---

## 6. Application Layout (UI/UX)

The product is a **web application** the firm logs into, deployed with the firm's data isolated for privacy. It should feel like *a colleague's desk you check*, not software you operate.

### Primary Screens

**Home — Today's Worklist**
The CA opens this every morning. A prioritized list of what needs attention: notices awaiting approval, reconciliations completed, follow-up messages to send, deadlines approaching. This is the daily-engagement engine.

**Client View**
Click a client (e.g. Ramesh Textiles) → all their documents, current filing status, past notices, reconciliation history, and the document checklist with missing items highlighted.

**The Associate (Chat / Task interface)**
Ask it anything ("what's the ITC rule for motor vehicles?") or give it a task ("reconcile Ramesh's September GST"). The Associate works in the background and posts results to the review queue.

**Review Queues**
Every AI output — draft reply, follow-up message, workpaper, reconciliation — waits here for a human click: Approve / Edit / Reject. Visually central. Each item shows its sources and confidence flag.

**Audit Log**
A complete, searchable, exportable record of every action taken by the Associate and every human decision.

### Design Principles
- The CA reviews and approves; the Associate does the work in the background.
- Every output shows its sources and confidence before approval.
- Searchable everything — clients, documents, past work.
- Clean, fast, deadline-aware (the calendar/deadline tracker is woven throughout).

---

## 7. Integrations (Plug Into Existing Tools — Never Replace Them)

The firm will not abandon Tally and Excel. The Associate plugs into their existing stack.

| Tool | Integration | Notes |
|---|---|---|
| **Excel / CSV** | Read uploaded or watched Excel files (purchase/sales registers, ledger exports); write output back as Excel. | The primary, always-available integration. Covers most workflows. |
| **Tally** | Pull data via Tally's export (XML/ODBC). | The dominant accounting software in India. |
| **GST Portal** | Ingest the firm's existing GSP/portal data exports (GSTR-2A/2B/3B). | Use exports, not portal scraping (fragile and against terms). |
| **WhatsApp Business** | Connect the firm's WhatsApp number for document collection and follow-ups. | Powers the document-collection capability. |
| **Email** | Connect a shared inbox for incoming documents and notices. | Powers collection and notice intake. |

**Integration principle:** Excel in / Excel out covers the majority of value. The Associate meets the firm where it already works.

---

## 8. Technical Architecture

### Orchestration
- **LangGraph** multi-agent orchestration — each of the seven jobs is handled by specialized agents that share state and hand off work.
- **(Hackathon)** Agents collaborate through **Band** as the coordination layer — visible agent-to-agent handoffs, recruitment by task type, and human-in-the-room approval.

### Agents
| Agent | Role |
|---|---|
| Intake Agent | Reads incoming documents/notices, classifies type, extracts key fields, routes to the right specialist. |
| Collection Agent | Monitors channels, OCRs and files documents, tracks checklists. |
| Follow-up Agent | Detects missing documents, drafts client reminders. |
| Reconciliation Agent | Deterministic invoice matching (Python/pandas — no LLM in the matching itself). |
| Research Agent | RAG over GST/IT law and firm history; returns cited provisions. |
| Drafting Agent | Composes notice replies, workpapers, and memos in the firm's format. |
| Q&A Agent | Cited answers to internal questions over the knowledge base. |

### Knowledge & Retrieval (RAG)
- Vector store (FAISS / Chroma) over a curated corpus: CGST/SGST Act sections, GST circulars and notifications, IT Act sections, relevant case law, and **the firm's own past replies and workpapers**.
- Retrieval pipeline: HyDE + reranking (CrossEncoder) for precision; RAGAS for evaluation.
- Citation discipline: answers are constrained to retrieved sources; every citation is verified against the corpus before display.

### Models
- General frontier model (Claude / GPT via API) for reasoning, classification, and drafting.
- **No fine-tuning required** — knowledge comes from RAG, not baked-in weights, so the corpus stays current as GST rules change.
- OCR (on-device/edge model option) for document reading, supporting private deployment.

### Backend & Frontend
- **Backend:** FastAPI + LangGraph; mTLS between services; Ory (Kratos/Oathkeeper/Keto) for IAM.
- **Frontend:** Web app (dashboard, client view, review queues, Associate chat).
- **Deployment:** Private cloud or on-premise; firm's data isolated. Audit logging built in.

### Security & Privacy
- Client data never sent to public AI services in the private-deployment configuration.
- Immutable audit trail of all actions.
- Role-based access control via the Ory IAM stack.
- Encryption at rest and in transit (mTLS).

---

## 9. Onboarding a CA Firm

Onboarding is designed as a guided ramp, mirroring how a firm onboards a human junior.

1. **Free pilot on one client, one workflow.** "Give us one client's September data — we'll show you the reconciliation and a notice reply." Low effort, fast proof.
2. **White-glove setup.** As a focused team, we sit with the firm, load the first client, point the Associate at their Excel/Tally, and configure their reply format. One hour of setup buys a believer.
3. **Train it on the firm's templates and past replies.** Outputs come in *their* format, citing *their* preferred precedents — the "it works the way our firm works" hook.
4. **Expand client by client** as the firm grows comfortable.
5. **Onboard it like a new junior:** it starts with internal work under review; as the firm trusts it, it takes on more, including client-facing follow-ups.

---

## 10. Business Model

- **Pricing:** Positioned against a junior accountant's salary — ~₹20,000/month per firm (tiered by client volume), framed as a team member, not a software subscription.
- **Value:** Replaces the mechanical work of one junior; frees senior CA time for billable advisory work; lets the firm take on more clients without hiring.
- **Differentiation vs YC/cloud competitors:** Indian GST/IT compliance focus + private/on-premise deployment + deep on the full firm workflow (not a horizontal co-pilot).

---

## 11. Hackathon Mapping (Band of Agents — Track 3: Regulated & High-Stakes Workflows)

- **3+ agents collaborating through Band:** Intake, Reconciliation, Research, and Drafting agents coordinate through Band rooms with visible handoffs and shared context.
- **Human-in-the-room:** the CA reviews and approves inside the Band room.
- **Cross-framework:** at least one agent runs on a different framework / open model (Featherless) to satisfy the cross-framework theme and partner prize.
- **Judging fit:** traceability (audit log + citations), escalation (confidence flags), careful decision-making (human approval) — directly matching the regulated-track criteria.
- **Demo scope:** GST mismatch notice (GSTR-2A vs 3B) as the flagship end-to-end flow, showcasing reconciliation + research + drafting + human approval, with the full AI Associate vision presented around it.

---

## 12. Success Criteria

- A CA can upload a real notice + client Excel and receive a correct, cited draft reply within minutes.
- GST reconciliation produces an accurate, deterministic mismatch table from real Excel/Tally exports.
- Every AI output is traceable to its sources and gated behind human approval.
- The firm uses the worklist daily (stickiness), not just at deadline crunches.
- Private deployment verified — no client data leaves the firm's environment.

---

> **NOTE ON SECTIONS 13–24 (ADDED):** The sections below are *additions* filling gaps in the spec above. Nothing in §1–§12 is changed. Each added section names the section it extends.

---

## 13. Data Acquisition & Knowledge Freshness (extends §8 — RAG)

The corpus is described in §8 as "curated" and "stays current," but the *mechanism* for building and refreshing it was not specified. It is specified here.

### 13.1 Build-time vs. Runtime — Critical Distinction
- A coding agent (Claude Code) is used at **build time** to write the ingestion scrapers/parsers and to run them *once* to bootstrap the initial corpus. It is **not** the production freshness mechanism, and it does **not** hold any firm's credentials.
- A dedicated **Ingestion Service** (part of the product) runs at **runtime** on a schedule to keep the corpus current. This service, not the coding agent, is what keeps GST law up to date in production.

### 13.2 Public Law Sources (no auth — public data)
- CBIC-GST portal (Acts, Rules, Circulars, Notifications).
- GST Council site (recommendations, press releases).
- Income Tax Department site (IT Act sections, circulars).
- Relevant case law (where licensed/available).
These require **no client authentication** — they are public. Claude Code can fetch them directly during the build.

### 13.3 Ingestion Pipeline
1. **Fetch** — scheduled crawl of the source list (scope respects each site's robots/terms; legal text itself is public).
2. **Parse & chunk** — section/clause-aware chunking (not naive fixed-window), preserving section numbers and circular IDs as metadata.
3. **Embed & index** — write to the vector store; tag each chunk with source URL, document ID, and ingestion timestamp.
4. **Diff & version** (see 13.4).
5. **Re-embed only changed chunks** to control cost.

### 13.4 Legal Versioning / Effective Dates (was missing — important)
GST law changes frequently and provisions are superseded. A notice covers a *specific period*; the law that applies is the law **in force for that period**, not today's law. Therefore each provision/circular chunk must carry:
- `effective_from`, `effective_to` (or `null` if current),
- `supersedes` / `superseded_by` links,
- `source_version_hash`.
Retrieval for a notice must filter by the period under dispute. Without this, the Research Agent will cite dead law and the hallucination guardrail (§5) will *not* catch it, because a fabricated-citation check confirms existence, not temporal validity. Add an **effective-date check** alongside the existence check.

### 13.5 Firm-Private Corpus
The firm's own past replies/workpapers are ingested separately, tagged `tenant_id`, and never co-mingled across firms in the index.

---

## 14. Privacy vs. Frontier Model — Resolving the Core Contradiction (extends §3, §8 Models, §5)

§3/§10 sell "client data never leaves the firm." §8 routes reasoning to "Claude / GPT via API." **Sending client data to a frontier API is client data leaving the firm.** This contradiction must be resolved explicitly per deployment tier — it cannot be left ambiguous, because it is the exact thing an ICAI-conscious CA will probe.

### 14.1 Deployment Tiers (pick per firm)
| Tier | Reasoning model | Data boundary | Honest claim to the CA |
|---|---|---|---|
| **A — Managed cloud** | Frontier API (Claude/GPT) under a signed DPA + zero-data-retention | Data leaves the firm but is contractually non-retained, non-trained-on | "Processed by a vetted provider under a no-retention contract" — NOT "never leaves the firm" |
| **B — Private cloud** | Frontier API in the firm's own VPC where available, else self-hosted open model | Stays in firm-controlled cloud | "Stays in your cloud tenant" |
| **C — On-premise** | Self-hosted open-weight model (e.g. Llama / Qwen class) on firm hardware | Never leaves the building | "Never leaves your premises" — fully truthful |

### 14.2 Consequences to Accept
- Tier C is the only configuration where the literal "never leaves the firm" claim holds. It also has the **lowest reasoning quality** and **highest infra cost**, and weakens the "frontier reasoning, no fine-tuning" story in §8.
- OCR being on-device (§8) is good but only covers *reading*; the **drafting/reasoning** model is the actual data-egress point and must be addressed by tier.
- Marketing copy must match the tier sold. Selling "never leaves the firm" while running Tier A is a misrepresentation a regulated buyer can act on.

### 14.3 What Runs Where (must be documented per deployment)
Maintain an explicit data-flow map: which fields/documents are sent to which model, in which tier. This map is itself an audit artifact (§5).

---

## 15. GST Portal Access — The Real Integration Path (extends §7)

§7 chose "exports, not scraping." Correct for MVP, but incomplete as a product answer. The portal login is owned by *each client*, not the firm, so there are three real paths:

### 15.1 Path A — Manual Export Upload (MVP, current)
Firm/client downloads GSTR-2A/2B/3B JSON/Excel from the portal and uploads. Zero integration risk. Manual effort. **Use for the hackathon and first pilots.**

### 15.2 Path B — GSP / ASP API (the scalable answer)
India's GST system exposes data through licensed **GST Suvidha Providers (GSP)** and **Application Suvidha Providers (ASP)**. Access is via API with the **taxpayer's consent and OTP authentication** — not by storing the client's portal password. Either become/partner with a GSP or integrate an existing one (commercial GSPs exist). This is how compliance SaaS legitimately pulls returns data at scale.
> *Verify current GSP onboarding requirements and API scope at build time — these are governed by GSTN and change.*

### 15.3 Path C — Credential Scraping (rejected — do not build)
Storing and replaying each client's GST portal credentials to scrape the UI: against portal terms, fragile against UI/captcha/OTP changes, and a severe security/liability exposure (you become custodian of clients' government login credentials). Explicitly out of scope.

### 15.4 Decision
MVP = Path A. Production scale = Path B (GSP). Path C never.

---

## 16. Channel Integration Details — WhatsApp & Email (extends §7, §4.1, §4.2)

§7 lists WhatsApp and Email; the operational constraints were not specified.

### 16.1 WhatsApp Business — Real Constraints
- Use the **WhatsApp Business Cloud API** (via Meta) — requires a verified Meta Business account and a registered business phone number.
- **Proactive messages are restricted.** Outside the 24-hour customer-service window, you can only send **pre-approved message templates**. The follow-up reminders in §4.2 are therefore *template messages requiring Meta approval* — design and submit these templates in advance (parametrized: client name, document, deadline). Free-form reminders sent cold will be blocked.
- Inside the 24-hour window (client messaged you recently), free-form replies are allowed.

### 16.2 Client Identity Resolution (was missing)
Mapping an inbound message/email to the right client is not automatic and not always clean:
- Maintain a **contact → client mapping table** (`phone`/`email` → `client_id`), many-to-one (a client may use multiple numbers; staff/accountants of the client may message).
- **Unmapped sender → route to a human triage queue**, never silently guess and misfile. Misfiling one client's invoices under another is a confidentiality breach.
- Confirmation-on-first-contact flow to bind a new number/email to a client.

### 16.3 Conversation / Thread Model (was missing)
Both channels need a per-client **conversation store** so the Associate has context (a document submission vs. a question vs. a complaint look different and route differently):
- Threaded message history per client per channel.
- Message-type classification (document / query / instruction / acknowledgement / other).
- Link every saved document back to the message it arrived in (provenance for the audit log).

### 16.4 Email Specifics
- Connect via a shared inbox (IMAP/Graph/Gmail API depending on the firm's provider).
- Same identity-resolution and threading as WhatsApp.
- Notice intake (§4.5) is primarily an email/portal-PDF path — wire notice detection here.

---

## 17. Google Workspace / File-Source Integration (extends §7 — Excel)

§7 assumes uploaded or locally-watched Excel files. Firms also keep registers in **Google Sheets / Google Drive**, and the desired UX is "click a button, authenticate Google, we read the files."

- Add **Google OAuth** (Drive + Sheets scopes) as a file source: the firm clicks "Connect Google," authenticates once, and grants read (and optionally write) on a chosen folder.
- Support a **watched Drive folder** model (mirror of the local watched-folder model) plus direct Sheets read.
- Keep **local upload as the always-available fallback** (not every firm uses Google).
- Note scope minimization for the privacy story: request the narrowest Drive scope (a single folder), not full-Drive read.

---

## 18. Core Data Model & Source of Truth (new — foundational, was absent)

The spec describes a vector store and a folder tree but no **system of record**. The vector store is *derived* and must not be the source of truth. Define a relational store (e.g. Postgres) as canonical:

- `firms` (tenant) — id, deployment_tier, config.
- `users` — id, firm_id, role (RBAC via Ory).
- `clients` — id, firm_id, legal_name, GSTIN(s), filing_frequency (monthly/QRMP), profile.
- `contacts` — id, client_id, channel (whatsapp/email), address/number → identity resolution (§16.2).
- `documents` — id, client_id, type, period, source_message_id, storage_path, extracted_fields, ocr_confidence.
- `filings` — id, client_id, type (GSTR-1/3B/9, ITR…), period, due_date, status.
- `checklists` — required docs per filing per client; missing-item tracking (drives §4.2).
- `reconciliations` — id, client_id, period, result_table, status.
- `outputs` — id, type (reply/followup/workpaper/recon), payload, confidence_flag, review_status.
- `reviews` — id, output_id, human_user_id, action (approve/edit/reject), diff, timestamp.
- `audit_events` — append-only (see §22).

Vector store rows reference `documents`/corpus entries by id; rebuilding the index must be possible purely from the canonical store + corpus.

---

## 19. Compliance Calendar Engine (extends §6 — Worklist)

The §6 worklist is "deadline-aware," but nothing defines *what* generates deadlines. The worklist cannot exist without this engine.

- Encode **GST due-date rules**: GSTR-1 and GSTR-3B (note the staggered/state-wise and QRMP quarterly vs monthly schedules), GSTR-9/9C annual, plus IT deadlines (TDS returns, advance tax, ITR).
- Per-client **filing frequency** drives which deadlines apply (a QRMP client and a monthly client have different calendars).
- Engine outputs, per client per period: upcoming filings, their due dates, and the checklist gap — this is the feed for Home/Today's Worklist (§6) and the trigger for follow-ups (§4.2).
> *Due dates and QRMP rules are set by GSTN/CBIC and change (extensions, notifications). Make the rule set data-driven and updatable, and verify current dates at build time — do not hardcode.*

---

## 20. Reconciliation — Edge Cases & Matching Logic (extends §4.4)

§4.4 says "pure arithmetic, no AI guessing." The arithmetic is deterministic, but **invoice matching is inherently fuzzy** and must be specified, or recon will produce false mismatches:

- **Invoice-number normalization** — suppliers format the same invoice differently (`INV-441`, `INV/441`, `441`). Normalize + fuzzy-match invoice numbers; deterministic does not mean exact-string.
- **Tolerance thresholds** — rupee rounding differences (₹1–2) should match within tolerance, not flag as mismatch.
- **GSTIN-level matching** before invoice-level, then roll up.
- **Timing differences** — the supplier filed in a different period; match across an N-month window (already implied by the example, make it explicit).
- **Amendments** — GSTR-1 amendments (B2BA etc.) change earlier invoices; reconcile against amended values.
- **Credit/debit notes** and **RCM** supplies — handle as distinct categories, not as plain invoices.
- Output each mismatch with a **cause classification** (timing / supplier non-filing / amendment / data-entry / genuine gap), as already shown in the example.

The matching engine stays LLM-free; the **cause explanation** narrative may use the LLM, but the numbers come only from the deterministic engine.

---

## 21. Document Field Extraction (extends §4.1)

§4.1 says "reads via OCR." OCR is necessary but not sufficient — structured extraction was not specified:

- Extract structured fields: supplier name, **GSTIN**, invoice number, date, taxable value, tax split (CGST/SGST/IGST), total.
- **Validate GSTIN** via its checksum/format before trusting it (catches OCR errors cheaply).
- **De-duplicate** invoices (same invoice photographed twice / sent on two channels).
- Handle real-world inputs: phone photos, rotation, skew, partial crops, regional-language headers, scanned PDFs vs. native.
- Attach an **extraction confidence** to each field; low confidence → review flag (§5), not silent acceptance.

---

## 22. Audit Log Immutability — Mechanism (extends §5)

§5 calls the audit log "immutable" without a mechanism. Specify one, or the claim is hollow for a regulated buyer:

- **Append-only** event store (no UPDATE/DELETE grants on the table/role).
- **Hash chaining** — each event stores the hash of the previous event, so any tampering breaks the chain and is detectable.
- Capture per event: actor (AI agent or user), action, inputs read, sources/citations used, model + tier used (ties to §14.3 data-flow map), human edits (diff), approval, timestamp.
- **Exportable** for compliance review (already stated in §5).

---

## 23. Unit Economics & Cost Guardrails (extends §10)

§10 prices at ~₹20,000/month/firm but contains no cost model. A firm has 50–200 clients with monthly document processing + drafting; per-firm model/infra cost is not obviously below ₹20k, especially on Tier C (self-hosted GPU) or with heavy OCR/LLM volume.

- Build a **per-firm cost model**: tokens per document, per reconciliation, per draft × monthly volume × clients; plus OCR, storage, and (Tier C) GPU/hosting.
- Set **cost guardrails**: cap LLM calls per task, prefer the deterministic engine (§20) over LLM where possible, cache retrievals, batch embeddings.
- Validate that **margin is positive at the smallest tier** before committing to the ₹20k anchor. The price is a positioning claim, not a verified-profitable number yet.

---

## 24. Liability & Professional Responsibility (new)

"Never misses a deadline" (§1 pitch) and AI-drafted notice replies on client files create professional-liability exposure that the spec did not address:

- **The CA signs and bears responsibility** — the product is an assistant, every output is human-approved (§5). Make this explicit in T&C and in-product (no output is "filed by the AI").
- **Scope limits / disclaimers** — the Associate drafts and reconciles; it does not give independent professional opinions or file unsupervised.
- **Deadline promise** — soften the marketing claim to what the system actually does (surfaces and tracks deadlines) vs. an absolute guarantee it cannot make on the client's behalf (clients still must supply data).
- **Data-handling consent** — per the deployment tier (§14), the firm must be able to represent the data-flow accurately to *its* clients under ICAI norms; provide the documentation to support that.
