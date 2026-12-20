# KnowledgeHub

### Insurance Knowledge and Claims Assistant

KnowledgeHub is a prototype decision-support application for motor insurance claims teams. It combines document-grounded question answering, structured claim lookup, a multi-agent preliminary claim assessment, a rate-card-based indicative repair estimate, and a human-in-the-loop review workflow.

**Project:** Northstar Assurance (fictional insurer)  
**Developer:** Smrutymayee Rout  
**Purpose:** Educational / demonstration use with synthetic claim data. **Not** a production insurance decision engine.

> **Important:** KnowledgeHub supports decisions; it does not autonomously approve, reject, settle, or pay claims. A human reviewer makes the final decision. The indicative repair estimate is **not** a recommended payout.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Core workflows](#core-workflows)
- [Roles and access](#roles-and-access)
- [Project structure](#project-structure)
- [Setup and run](#setup-and-run)
- [API overview](#api-overview)
- [Example usage](#example-usage)
- [Testing and troubleshooting](#testing-and-troubleshooting)
- [Limitations and future improvements](#limitations-and-future-improvements)

## Features

### 1. Knowledge Search (RAG)

- Ask natural-language questions about insurance policies, standard operating procedures (SOPs), and historical claim summaries.
- Retrieve indexed document chunks using **dense semantic search (ChromaDB)** and **BM25 keyword search**.
- Combine ranked results using **Reciprocal Rank Fusion (RRF)**.
- Generate answers with **Google Gemini**, grounded in retrieved context, with document/page citations.
- Use session conversation history to interpret follow-up questions.
- Return an insufficient-context response when evidence is not adequate.
- Route recognized claim IDs to structured lookup rather than asking the language model to invent claim facts.

### 2. Gemini tool-calling assistant

The tool-calling path can invoke registered functions for structured lookups, coverage checks, repair calculations, and knowledge search. The Streamlit UI exposes tool execution details for inspection.

Registered tools described in the implementation:

| Tool | Responsibility |
| --- | --- |
| `get_claim_details` | Retrieve a structured claim record by ID |
| `lookup_policy_coverage` | Check policy coverage for a damage type |
| `calculate_repair_estimate` | Perform a repair-cost calculation |
| `search_knowledge` | Retrieve supporting knowledge documents |

### 3. Multi-agent preliminary assessment

Three components collaborate:

| Component | Responsibility |
| --- | --- |
| `AssessmentCoordinator` | Orchestrates specialists and consolidates the preliminary assessment |
| `EvidenceSpecialist` | Retrieves claim facts, checks supporting evidence/SOP context, and calculates an indicative repair estimate |
| `PolicySpecialist` | Checks policy existence, active status, and coverage for the damage type, with policy citations |

The output may include coverage status, indicative estimate, review status, routing, human-review requirement, and citations. This assessment is **advisory only**.

### 4. Indicative repair estimate

The estimate uses the controlled `rate_card.json` rather than an LLM-generated number. At a high level:

```text
Parts cost       = Sum of applicable parts
Labour cost      = Labour hours × Labour rate for vehicle type
Base cost        = Parts cost + Labour cost
Adjusted cost    = Base cost × Severity multiplier
Tax              = Adjusted cost × Tax rate
Indicative total = Adjusted cost + Tax
```

A verified example in the project documentation is **CLM-1006: ₹29,972** (rear bumper, SUV, moderate severity). Coverage and repair cost are separate: an uncovered claim can still have a nonzero indicative repair estimate.

### 5. Human review and audit

- A **LangGraph** workflow loads the claim, checks policy coverage, and pauses at a human approval step.
- A claims reviewer can submit **Approve** or **Reject** in the documented implementation.
- The workflow resumes and updates the claim status, and a review record/audit event is written.
- The Review & Audit interface shows current status and audit history.
- A development-only reset can restore a demo claim to `submitted` when enabled.

## Architecture

```mermaid
flowchart TD
    U[Claims Officer / Claims Reviewer] --> UI[Streamlit UI]
    UI --> API[FastAPI Backend]
    API --> KS[Knowledge Search]
    API --> MA[Multi-Agent Assessment]
    API --> HR[Human Review]
    KS --> RET[Hybrid Retriever: ChromaDB + BM25 + RRF]
    RET --> DOCS[Indexed Policies / SOPs / History]
    KS --> GEM[Gemini Grounded Answer]
    MA --> CO[AssessmentCoordinator]
    CO --> ES[EvidenceSpecialist]
    CO --> PS[PolicySpecialist]
    ES --> CLAIMS[Claims JSON + Rate Card]
    PS --> POL[Policy Records / Documents]
    HR --> GRAPH[LangGraph Interrupt / Resume]
    GRAPH --> AUDIT[Claim Status + Review Records + Audit]
```

**Design boundary:** The RAG answer path, multi-agent assessment, and human-review workflow are separate backend capabilities. Running the AI preliminary assessment does not automatically approve a claim.

## Technology stack

| Layer | Technology | Use |
| --- | --- | --- |
| UI | Streamlit | Knowledge Search, Claim Assessment, Review & Audit |
| API | FastAPI / Uvicorn | HTTP endpoints and validation |
| LLM | Google Gemini | Grounded responses and tool-calling agent |
| Embeddings | Gemini embedding model | Vector representations of chunks and queries |
| Orchestration | LangChain | Document loading/splitting, prompt templates, runnables, model integration, tools |
| Vector database | ChromaDB | Persistent embedding storage and similarity retrieval |
| Keyword retrieval | BM25 | Lexical retrieval |
| Fusion | RRF | Merge dense and keyword rankings |
| Workflow | LangGraph | Human-in-the-loop interrupt and resume |
| Data | JSON files | Synthetic claims and repair rate card |
| UI data handling | pandas / requests | Tables and API calls |

### Where LangChain is used

- `rag/chain.py`: `RunnableLambda` wraps the retrieval-to-answer execution.
- `rag/prompts.py`: `ChatPromptTemplate` manages the answer and query-rewrite prompts.
- `rag/answer_generator.py`: `ChatGoogleGenerativeAI` and `StrOutputParser` are composed with the prompt using LCEL (`prompt | llm | parser`).
- Document ingestion uses LangChain loaders and text splitting; the tool agent integrates callable tools with Gemini.

**LangChain vs LangGraph:** LangChain supplies LLM/retrieval/tool integration building blocks; LangGraph controls the stateful pause-and-resume review process.

## Core workflows

### Knowledge Search

1. A user enters a question in Streamlit.
2. Recognized claim-ID questions can use `GET /claims/{claim_id}` directly.
3. Other policy/SOP questions go to `POST /knowledge/ask`.
4. The backend normalizes/contextualizes the question and performs hybrid retrieval.
5. Gemini receives the retrieved context and produces a grounded answer.
6. The UI displays the answer and supporting sources, or an insufficient-context response.

**Example questions**

```text
What does POL-001 cover?
What is the difference between POL-001 and POL-002?
What evidence is needed for bumper damage?
What is claim CLM-1001?
```

A comparison requires relevant evidence for **both** policy IDs; if one is absent from retrieved context, the answer may correctly abstain. Policy-ID-aware retrieval should be tested against actual indexed metadata and role filters before being treated as reliable.

### Claim Assessment

1. Enter a claim ID (for example, `CLM-1006`).
2. Select **Get Claim Details** to retrieve the current structured record.
3. Select **Run AI Preliminary Review** to invoke `/knowledge/multi-agent`.
4. Review the coordinator, policy, and evidence findings.
5. Inspect the indicative repair estimate and cited sources.
6. Start the **separate** human-review workflow when appropriate.

Possible preliminary statuses include `needs_review`, `needs_more_information`, and `ready_for_human_review`.

### Human Review

```text
Start Review → Load Claim → Check Policy → Pause for Human Decision
                                                ↓
                                       Approve / Reject
                                                ↓
                                  Resume → Update Claim → Audit
```

A completed review changes the structured claim status; it is not an automatic result of the preliminary assessment.

## Roles and access

The Streamlit sidebar provides two working roles:

| Role | API role value | Intended activities |
| --- | --- | --- |
| Claims Officer | `adjuster` | Knowledge search, claim lookup, preliminary assessment, start human review |
| Claims Reviewer | `supervisor` | Officer activities plus final approve/reject decision |

The retrieval filter module defines document-role hierarchy:

- `public`: public documents
- `adjuster`: public + adjuster documents
- `supervisor`: public + adjuster + supervisor documents

**Security note:** The interface role selector is not authentication. Backend authorization and trusted identity enforcement must be independently verified before using real confidential data. UI-only hiding of approval controls is not sufficient security.

## Project structure

```text
KnowledgeHub/
├── streamlit_app.py
├── data/
│   └── synthetic_db/
│       ├── claims.json
│       └── rate_card.json
└── src/
    └── knowledgehub/
        ├── api/
        │   ├── main.py
        │   └── routes/
        │       ├── claims.py
        │       └── knowledge.py
        ├── agents/
        │   ├── assessment_coordinator.py
        │   ├── evidence_specialist.py
        │   ├── policy_specialist.py
        │   └── gemini_tool_agent.py
        ├── ingestion/
        │   └── indexer.py
        ├── rag/
        │   ├── chain.py
        │   ├── prompts.py
        │   └── answer_generator.py
        ├── retrieval/
        │   ├── dense.py
        │   ├── lexical.py
        │   ├── fusion.py
        │   ├── filters.py
        │   └── retriever.py
        ├── workflows/
        │   ├── claim_graph.py
        │   └── review_flow.py
        ├── tools/
        ├── schemas/
        ├── repositories/
        └── observability/
```

This is a **representative** layout based on the shared implementation and technical documentation. Confirm exact filenames against the current repository before publishing.

## Setup and run

### Prerequisites

- Python **3.11**
- A Gemini API key
- Dependencies installed from the repository's dependency manifest (for example, `requirements.txt` if present)
- Indexed policy/SOP documents and synthetic data available locally

### 1. Clone and open the project

```powershell
git clone <YOUR_REPOSITORY_URL>
cd KnowledgeHub
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies using the dependency file in your repository, for example:

```powershell
pip install -r requirements.txt
```

### 3. Configure environment

Configure the Gemini API key and model settings as required by `src/knowledgehub/config/settings.py`. Keep secrets in a local `.env` or environment variables and **never commit API keys**.

If using `.env`, ensure `.gitignore` excludes it.

### 4. Start FastAPI

From the project root:

```powershell
$env:PYTHONPATH="src"
python -m uvicorn knowledgehub.api.main:app --reload
```

Backend default: `http://127.0.0.1:8000`  
Interactive API docs: `http://127.0.0.1:8000/docs`

### 5. Start Streamlit

In a second terminal:

```powershell
streamlit run streamlit_app.py
```

The UI uses `KNOWLEDGEHUB_API_URL` if configured; otherwise it defaults to `http://127.0.0.1:8000`.

### Optional: demo reset

For **local demonstrations only**, enable the reset endpoint before starting FastAPI:

```powershell
$env:KNOWLEDGEHUB_ENABLE_DEMO_RESET="1"
```

The demo reset changes the selected claim's status back to `submitted`. It does **not** erase audit history and may not clear existing in-memory workflow checkpoints.

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/knowledge/ask` | RAG answer with citations |
| `POST` | `/knowledge/chat` | Gemini tool-calling assistant |
| `POST` | `/knowledge/multi-agent` | Preliminary multi-agent assessment |
| `GET` | `/claims` | List claims |
| `GET` | `/claims/{claim_id}` | Retrieve structured claim record |
| `POST` | `/claims/{claim_id}/process` | Start human-review workflow |
| `GET` | `/claims/{claim_id}/review-status` | Check paused review state |
| `POST` | `/claims/{claim_id}/approve` | Resume with approve/reject decision |
| `POST` | `/claims/{claim_id}/reset-demo` | Reset demo claim when enabled |
| `GET` | `/audit` | Retrieve audit events |

**Note:** API payloads and response fields are defined by the current FastAPI/Pydantic schemas; consult `/docs` for exact contracts.

## Example usage

### Example: grounded policy question

Ask in **Knowledge Search**:

```text
Tell me about POL-001
```

Expected behavior: Retrieve relevant policy chunks, generate a cited answer, and display supporting source filenames/pages.

### Example: structured claim lookup

```text
WHAT IS CLAIM CLM-1001
```

Expected behavior: Resolve `CLM-1001` and call the direct claim endpoint rather than sending the request to the RAG answer generator.

### Example: indicative estimate

Use **Claim Assessment** with `CLM-1006`. In the documented test scenario, the rate-card-based indicative repair estimate was **₹29,972**. This is a repair-cost estimate, **not a payout**.

### Example: reviewer decision

1. Select **Claims reviewer**.
2. Open **Review & Audit** and enter a claim ID.
3. Start Human Review if not already paused.
4. Select **Approved** or **Rejected**, then submit.
5. Inspect the final status and audit trail.

## Testing and troubleshooting

### Suggested smoke tests

- [ ] FastAPI health / OpenAPI endpoint responds.
- [ ] `WHAT IS CLAIM CLM-1001` calls the claim endpoint and displays structured details.
- [ ] `CHECK POLICY 001` routes to document-based policy search (`POL-001`), not structured `POLICY-001` lookup.
- [ ] A policy answer displays source citations.
- [ ] A comparison between `POL-001` and `POL-002` retrieves authorized evidence from **both** policies or explicitly reports insufficient context.
- [ ] The AI preliminary review returns an indicative estimate and review status.
- [ ] The human-review workflow pauses, resumes, and records the decision.
- [ ] The audit trail shows workflow events.
- [ ] Reset Demo Claim works only when the development flag is enabled.

### Common issues

| Symptom | Check |
| --- | --- |
| `Insufficient context` for a policy comparison | Inspect retrieved chunk filenames; verify both policies are present and accessible; inspect top-k and duplicate PDF/TXT chunks |
| Claim question gets `Insufficient context` | Verify Streamlit's `extract_claim_id()` recognizes the wording and routes to `GET /claims/{claim_id}` |
| Wrong policy route | Distinguish document IDs (`POL-001`) from structured policy numbers (`POLICY-5001`) |
| Cannot connect to FastAPI | Confirm backend is running and `KNOWLEDGEHUB_API_URL` is correct |
| Review cannot resume after backend restart | In-memory LangGraph checkpoints may have been lost; start the review again if appropriate |
| Unexpected previous claim status | Check `claims.json` and use development-only reset if enabled |

## Limitations and future improvements

- **Prototype scope:** Synthetic data only; not suitable for live claim adjudication.
- **Authorization:** Verify server-side identity and permissions; a sidebar role selector is not a security boundary.
- **Retrieval completeness:** Hybrid top-k results may omit one policy in multi-document comparisons. Preserve access filters when improving policy-ID-aware retrieval.
- **Duplicate document formats:** PDF and TXT copies may occupy multiple retrieval positions.
- **Workflow persistence:** The documented `MemorySaver` checkpointer is in-memory; paused reviews may not survive backend restarts.
- **Demo reset:** Resets claim status, not all historical records or checkpoints.
- **Reviewer decisions:** The documented current workflow supports approve/reject; more decision types are possible future work.
- **Observability and tests:** Add automated regression tests for claim routing, policy routing, retrieval coverage, and review-state transitions.

## Responsible use

This repository is a learning and demonstration project. It uses fictional insurance data and does not provide legal, coverage, settlement, or payment advice. Validate every consequential decision against authoritative policy terms and retain human accountability.

---

**Built by Smrutymayee Rout**  
*KnowledgeHub: grounded insurance knowledge, transparent preliminary assessment, and human-controlled claim decisions.*
