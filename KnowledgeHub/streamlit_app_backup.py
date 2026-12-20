"""KnowledgeHub - Insurance Knowledge and Claims Assistant."""
from __future__ import annotations
import os
import re
from pathlib import Path
from uuid import uuid4
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="KnowledgeHub | Northstar Assurance", page_icon="🚗", layout="wide")
API_URL = os.getenv("KNOWLEDGEHUB_API_URL", "http://127.0.0.1:8000").rstrip("/")
KNOWN_POLICY_CLAIMS = {"POLICY-5001": ["CLM-1001"]}
st.markdown('''<style>
.stApp{background:#EFF7FF;color:#183153}
[data-testid="stSidebar"]{background:#DCEEFF;border-right:1px solid #B8D6F2}
.block-container{padding-top:2rem;padding-bottom:3rem;max-width:1250px}
h1,h2,h3{color:#263449;font-weight:700}
.kh-header{background:linear-gradient(120deg,#E0F2FE,#C9E8FF);padding:28px 32px;border-radius:14px;border:1px solid #334155;margin-bottom:24px}
.kh-label{color:#0369A1;font-size:12px;font-weight:700;letter-spacing:2px;margin-bottom:10px}
.kh-header h1{color:#1E293B;font-size:38px;margin:0}
.kh-header p{color:#64748B;font-size:15px;margin-top:10px;margin-bottom:0}
.stButton>button{border-radius:9px;border:1px solid #D5DCE5;background:#FFFFFF;color:#334155}
.stButton>button:hover{border-color:#14B8A6;color:#14B8A6}
.stButton>button[kind="primary"]{background:#087CB8;border-color:#087CB8;color:white}
[data-testid="stChatMessage"]{background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:14px;margin-bottom:12px}
.stTextInput input,[data-testid="stChatInput"] textarea{background:#F8FCFF;color:#183153;border-radius:8px}
.stTabs [data-baseweb="tab-list"]{gap:8px;flex-wrap:wrap}
.stTabs [data-baseweb="tab"]{background:#F8FAFC;border:1px solid #D5DCE5;border-radius:9px;color:#334155;padding:10px 16px}
.stTabs [aria-selected="true"]{background:#CDEBFF;color:#075985;border-color:#0284C7}
[data-testid="stMetric"]{background:#F8FCFF;border:1px solid #BFDBFE;border-radius:10px;padding:12px}
[data-testid="stAlert"]{border-radius:10px}
.kh-header{box-shadow:0 8px 22px #94A3B822}
.stTabs [data-baseweb="tab-panel"]{padding-top:18px}
hr{border-color:#E2E8F0}
</style>''', unsafe_allow_html=True)

for key, value in {
    "kh_messages": [], "kh_session": str(uuid4()), "kh_claim": None,
    "kh_assessment": None, "kh_ai_assessment": None, "kh_claim_id": "",
    "kh_review_result": None, "kh_audit": None, "kh_audit_claim_id": "",
    "kh_page": "Knowledge Search", "kh_last_claim_action": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = value


def call_api(method, endpoint, **kwargs):
    try:
        response = requests.request(method=method, url=f"{API_URL}{endpoint}", timeout=90, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else {}
    except requests.exceptions.HTTPError as exc:
        if exc.response.status_code == 404:
            st.warning("The requested record was not found.")
        else:
            st.error(f"API request failed ({exc.response.status_code}): {exc.response.text}")
    except requests.exceptions.RequestException as exc:
        st.error(f"Cannot connect to FastAPI: {exc}")
    except ValueError:
        st.error("Invalid JSON response from FastAPI.")
    return None


def format_field_name(name):
    return str(name).replace("_", " ").title()


def format_value(value, field_name=""):
    if value is None:
        return "Not available"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, dict):
        return ", ".join(f"{format_field_name(k)}: {format_value(v,k)}" for k,v in value.items()
                         if k not in {"recommended_payout", "net_payout", "rationale"}) or "None"
    if isinstance(value, list):
        return ", ".join(format_value(v) for v in value) or "None"
    if isinstance(value, (int, float)) and not isinstance(value, bool) and any(
        x in field_name.lower() for x in ("amount", "payout", "estimate")
    ):
        return f"₹{value:,.0f}"
    return str(value)


def show_cards(fields, columns_per_row=3):
    for start in range(0, len(fields), columns_per_row):
        columns = st.columns(columns_per_row)
        for column, (label, value) in zip(columns, fields[start:start + columns_per_row]):
            with column:
                with st.container(border=True):
                    st.caption(label)
                    st.markdown(f"**{value}**")


def show_details(data, title=None):
    if title:
        st.subheader(title)
    if not isinstance(data, dict) or not data:
        st.info("No information available.")
        return
    visible = [(format_field_name(k), format_value(v, k)) for k, v in data.items()
               if k not in {"recommended_payout", "net_payout", "rationale"}]
    if visible:
        show_cards(visible)
    else:
        st.info("No displayable details available.")


def show_citations(citations):
    if not citations:
        return
    rows, seen = [], set()
    for citation in citations:
        if isinstance(citation, dict):
            source = citation.get("source") or citation.get("filename") or citation.get("document") or "Unknown"
            page = citation.get("page", "N/A")
        else:
            source = str(citation)
            match = re.search(r"\s*\(p\.(\d+)\)\s*$", source)
            page = match.group(1) if match else "N/A"
            if match:
                source = source[:match.start()].strip()
        filename = Path(str(source).replace("\\", "/")).name
        key = (filename, str(page))
        if key in seen:
            continue
        seen.add(key)
        upper = filename.upper()
        kind = ("Insurance Policy" if upper.startswith("POL") else
                "Historical Claim" if upper.startswith("HIST") else
                "Procedure" if upper.startswith("SOP") else "Reference Document")
        rows.append({"Source Document": filename, "Document Type": kind, "Page": str(page)})
    if rows:
        st.markdown("#### Supporting Sources")
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def show_tool_trace(tool_trace):
    if not tool_trace:
        return
    with st.expander("Tool Execution Details"):
        for item in tool_trace:
            st.markdown(f"**Step {item.get('step','?')}: {item.get('tool','Unknown tool')}**")
            st.markdown("**Arguments**")
            st.json(item.get("args", {}))
            st.markdown("**Result**")
            result = item.get("result")
            if isinstance(result, (dict,list)):
                st.json(result)
            else:
                st.code(str(result))


def show_audit_table(data):
    events = data.get("events", data.get("items", data.get("records", []))) if isinstance(data, dict) else data
    if not events:
        st.info("No audit records found.")
        return
    df = pd.DataFrame(events)
    if df.empty:
        st.info("No audit records found.")
        return
    if "timestamp" in df.columns:
        original = df["timestamp"].astype(str)
        formatted = pd.to_datetime(df["timestamp"], errors="coerce", utc=True).dt.strftime("%d %b %Y, %H:%M UTC")
        df["timestamp"] = formatted.fillna(original)
    preferred = [c for c in ["timestamp", "actor", "event_type", "entity_id", "outcome"] if c in df.columns]
    if preferred:
        df = df[preferred]
    df.columns = [format_field_name(c) for c in df.columns]
    st.dataframe(df, width="stretch", hide_index=True)


def extract_claim_id(question):
    pattern = (r"^(?:tell\s+me\s+about\s+|show\s+me\s+|show\s+|get\s+|find\s+|check\s+|"
               r"details\s+(?:of|for)\s+)?(?:the\s+)?(?:claim\s+)?(?:CLM[-\s]?)?(\d+)\??$")
    match = re.fullmatch(pattern, question.strip(), flags=re.IGNORECASE)
    return f"CLM-{match.group(1)}" if match else None


def extract_policy_number(question):
    pattern = (r"^(?:show\s+me\s+|show\s+|tell\s+me\s+about\s+|get\s+|find\s+|check\s+|"
               r"details\s+(?:of|for)\s+)?POLICY[-\s]?(\d+)\??$")
    match = re.fullmatch(pattern, question.strip(), flags=re.IGNORECASE)
    return f"POLICY-{match.group(1)}" if match else None


def lookup_policy_claims(policy_number):
    claim_ids = KNOWN_POLICY_CLAIMS.get(policy_number)
    if not claim_ids:
        return None
    matching = []
    for claim_id in claim_ids:
        claim = call_api("GET", f"/claims/{claim_id}")
        if isinstance(claim, dict) and str(claim.get("policy_number", "")).strip().upper() == policy_number:
            matching.append(claim)
    return matching


def normalize_policy_question(question):
    question = re.sub(r"\bPOL[-\s]?(\d+)\b", lambda m: f"POL-{m.group(1)}", question.strip(), flags=re.IGNORECASE)
    match = re.fullmatch(r"(?:check\s+for\s+|search\s+for\s+|tell me about\s+)?(?:policy\s+)?(POL-\d+)\??", question, flags=re.IGNORECASE)
    if match:
        return (f"What does policy {match.group(1).upper()} cover? Explain the main coverage "
                "conditions, limitations, and exclusions.")
    if re.search(r"\bexclusions?\b", question, flags=re.IGNORECASE):
        return (question + " Explain what is not covered, including own-damage restrictions, "
                "coverage limitations, and non-covered damage. Use only the relevant policy documents.")
    return question


def is_calculation_request(question):
    return bool(re.search(r"\b(calculate|calculation|estimate|estimating|compute|repair\s+cost|"
                          r"repair\s+price|repair\s+amount|how\s+much.*repair)\b", question, flags=re.IGNORECASE))


STATUS_COLORS = {
    "ready_for_human_review": "blue", "awaiting_human_review": "blue",
    "needs_more_information": "orange", "needs_information": "orange",
    "needs_review": "orange", "approved": "green", "rejected": "red",
    "settled": "green", "closed": "gray", "failed": "red",
}


def status_label(status):
    text = str(status or "Not available").replace("_", " ").title()
    color = STATUS_COLORS.get(str(status or "").lower(), "gray")
    return f":{color}[**{text}**]"


def show_workflow_trace(data):
    if not isinstance(data, dict):
        return
    trace = data.get("trace") or data.get("tool_trace")
    if isinstance(trace, list) and trace:
        st.markdown("#### 🧭 Workflow trace")
        st.dataframe(pd.DataFrame(trace), hide_index=True, width="stretch")


def show_specialist_findings(data):
    if not isinstance(data, dict):
        return
    policy = data.get("policy_findings")
    evidence = data.get("evidence_findings")
    if not policy and not evidence:
        return
    st.markdown("#### Specialist findings")
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown("##### 📑 Policy Specialist")
            if isinstance(policy, dict):
                show_details(policy)
            else:
                st.info("No structured policy findings returned.")
    with right:
        with st.container(border=True):
            st.markdown("##### 🔎 Evidence Specialist")
            if isinstance(evidence, dict):
                show_details(evidence)
            else:
                st.info("No structured evidence findings returned.")


def show_ai_assessment(data):
    if not isinstance(data, dict):
        return
    answer = data.get("answer")
    st.subheader("AI Preliminary Review")
    if not isinstance(answer, dict):
        st.info("The multi-agent endpoint did not return a structured assessment.")
        return
    status = answer.get("review_status", "")
    if status == "needs_review":
        st.warning("Needs Review: Policy or coverage requires verification.")
    elif status == "needs_more_information":
        st.error("Needs More Information: Supporting evidence is missing.")
    elif status == "ready_for_human_review":
        st.success("Ready for Human Review: No policy or evidence blocker identified by the configured status rules.")
    else:
        st.info("AI review status is not available.")
    st.caption("Preliminary assessment only. Not an approval or rejection decision.")

    # Always show the specialist panels. Only populate findings actually returned by the API.
    st.markdown("### 🧩 Specialist Assessment")
    st.caption("Specialist roles are shown below. Findings are displayed only where the API provides them.")
    coordinator_col, policy_col, evidence_col = st.columns(3)
    with coordinator_col:
        with st.container(border=True):
            st.markdown("#### 🧭 Coordinator")
            st.write("Coordinates the preliminary review and consolidates the specialists' findings.")
            st.markdown(f"**Review status:** {status_label(answer.get('review_status'))}")
            st.markdown(f"**Route:** {format_value(answer.get('route'))}")
    with policy_col:
        with st.container(border=True):
            st.markdown("#### 📑 Policy Specialist")
            st.write("Reviews policy coverage, conditions, and exclusions.")
            coverage = answer.get("is_covered")
            st.markdown("**Coverage:** " + ("Covered" if coverage is True else "Not covered" if coverage is False else "Not reported"))
            policy_findings = answer.get("policy_findings") or data.get("policy_findings")
            if isinstance(policy_findings, dict) and policy_findings:
                show_details(policy_findings)
            else:
                st.caption("Detailed policy specialist findings were not returned by this endpoint.")
    with evidence_col:
        with st.container(border=True):
            st.markdown("#### 🔎 Evidence Specialist")
            st.write("Checks supporting claim evidence and missing information.")
            missing = answer.get("missing_information") or answer.get("missing_evidence")
            if missing:
                st.markdown("**Missing evidence:** " + format_value(missing))
            evidence_findings = answer.get("evidence_findings") or data.get("evidence_findings")
            if isinstance(evidence_findings, dict) and evidence_findings:
                show_details(evidence_findings)
            else:
                st.caption("Detailed evidence specialist findings were not returned by this endpoint.")

    m1, m2, m3 = st.columns(3)
    m1.metric("AI review status", str(status or "Not available").replace("_", " ").title())
    m2.metric("Indicative repair estimate", format_value(answer.get("indicative_estimate"), "indicative_estimate"))
    m3.metric("Coverage", "Covered" if answer.get("is_covered") is True else "Not covered" if answer.get("is_covered") is False else "Unknown")
    st.subheader("Multi-Agent Findings")
    cards = [
        ("Claim ID", format_value(answer.get("claim_id"))),
        ("Policy ID", format_value(answer.get("policy_id"))),
        ("Coverage Status", "Covered" if answer.get("is_covered") is True else
         "Not Covered" if answer.get("is_covered") is False else "Not available"),
        ("Indicative Repair Estimate", format_value(answer.get("indicative_estimate"), "indicative_estimate")),
        ("Total Loss", format_value(answer.get("total_loss"))),
        ("SIU Referral", format_value(answer.get("siu_referral"))),
        ("Human Review Required", format_value(answer.get("requires_human_review"))),
        ("Route", format_value(answer.get("route"))),
        ("Review Status", format_value(answer.get("review_status"))),
    ]
    show_cards(cards)
    agents = data.get("agents_used", [])
    if agents:
        st.caption("Agents reported: " + ", ".join(map(str, agents)))
    show_citations(answer.get("citations", []))
    show_workflow_trace(data)
    with st.expander("📋 Full preliminary report"):
        st.json({k: v for k, v in data.items() if k not in {"trace", "tool_trace"}})

with st.sidebar:
    st.header("⚙️ Settings")
    role_label = st.selectbox("Working as", ["Claims officer", "Claims reviewer"])
    api_role = {"Claims officer": "adjuster", "Claims reviewer": "supervisor"}[role_label]
    st.divider()
    st.subheader("Conversation")
    if st.button("New Conversation", width="stretch"):
        st.session_state.kh_messages = []
        st.session_state.kh_session = str(uuid4())
        st.rerun()
    st.caption(f"Session: {st.session_state.kh_session[:8]}")
    st.divider()
    st.subheader("Backend")
    st.caption(API_URL)
    if st.button("Check API Connection", width="stretch"):
        if call_api("GET", "/openapi.json") is not None:
            st.success("FastAPI is connected.")

st.markdown('''<div class="kh-header"><div class="kh-label">NORTHSTAR ASSURANCE</div>
<h1>🚗 KnowledgeHub</h1><p>Motor Claims Assistant | Policy Knowledge, AI Assessment &amp; Human Review</p></div>''', unsafe_allow_html=True)
st.caption(f"Decision support only. A human reviewer makes claim decisions. · Role: **{role_label}** · Session: **{st.session_state.kh_session[:8]}**")
page = st.segmented_control("Navigation", options=["Knowledge Search", "Claim Assessment", "Review & Audit"],
                            selection_mode="single", label_visibility="collapsed", key="kh_page")
st.divider()

if page == "Knowledge Search":
    st.header("Ask the knowledge base")
    st.write("Search insurance policies, retrieve claim details, or ask claim-related questions.")
    for message in st.session_state.kh_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                if message.get("claim_details"):
                    show_details(message["claim_details"], "Claim Details")
                if message.get("policy_claims"):
                    for linked in message["policy_claims"]:
                        show_details(linked, "Linked Claim Details")
                show_citations(message.get("citations", []))
                show_tool_trace(message.get("tool_trace", []))
    question = st.chat_input("Ask about policies or enter a claim ID...", key="knowledge_chat_input")
    if question:
        st.session_state.kh_messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            claim_id = extract_claim_id(question)
            policy_number = extract_policy_number(question)
            if claim_id:
                with st.spinner("Retrieving claim details..."):
                    claim_response = call_api("GET", f"/claims/{claim_id}")
                if isinstance(claim_response, dict):
                    answer = f"Claim **{claim_id}** was found. The claim details are shown below."
                    st.markdown(answer)
                    show_details(claim_response, "Claim Details")
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer, "claim_details": claim_response})
                else:
                    answer = f"Unable to retrieve claim **{claim_id}**."
                    st.markdown(answer)
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer})
            elif policy_number:
                if policy_number in KNOWN_POLICY_CLAIMS:
                    with st.spinner("Retrieving linked claim information..."):
                        linked_claims = lookup_policy_claims(policy_number)
                    if linked_claims:
                        ids = [str(c.get("claim_id", "Unknown")) for c in linked_claims]
                        answer = (f"**{policy_number}** is associated with claim record(s): **{', '.join(ids)}**.\n\n"
                                  "These are linked claim details, not the complete policy document.")
                        st.markdown(answer)
                        for linked in linked_claims:
                            show_details(linked, "Linked Claim Details")
                        st.session_state.kh_messages.append({"role": "assistant", "content": answer, "policy_claims": linked_claims})
                    else:
                        answer = f"Could not verify linked claims for **{policy_number}**."
                        st.markdown(answer)
                        st.session_state.kh_messages.append({"role": "assistant", "content": answer})
                else:
                    answer = (f"**{policy_number}** is a structured policy number.\n\n"
                              "A general policy-number lookup endpoint has not yet been verified in the backend. "
                              "Use a known claim ID to retrieve claim details, or a document ID such as `POL-001` for RAG policy searches.")
                    st.markdown(answer)
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer})
            else:
                rag_question = normalize_policy_question(question)
                calculation_request = is_calculation_request(question)
                if calculation_request:
                    with st.spinner("Running Gemini repair calculation agent..."):
                        response = call_api("POST", "/knowledge/chat", json={"question": question,
                                            "session_id": st.session_state.kh_session})
                else:
                    with st.spinner("Searching knowledge base and generating answer..."):
                        response = call_api("POST", "/knowledge/ask", json={"question": rag_question,
                                            "session_id": st.session_state.kh_session, "role": api_role, "top_k": 5})
                if isinstance(response, dict):
                    answer = response.get("answer", "No answer returned.")
                    citations = response.get("citations", [])
                    tool_trace = response.get("tool_trace", [])
                    st.markdown(answer)
                    show_citations(citations)
                    show_tool_trace(tool_trace)
                    if calculation_request and not tool_trace:
                        st.info("No tool execution was reported. A numerical repair calculation has not been verified.")
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer,
                                                         "citations": citations, "tool_trace": tool_trace})
                else:
                    answer = "The request could not be completed. Please check the FastAPI connection."
                    st.markdown(answer)
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer})

elif page == "Claim Assessment":
    st.header("Claim Assessment")
    st.caption("Open a claim, run the preliminary assessment, submit a review request, or complete human review.")
    claim_id = st.text_input("Enter Claim ID", value=st.session_state.kh_claim_id,
                             placeholder="Example: CLM-1006", key="claim_id_input").strip().upper()
    if claim_id != st.session_state.kh_claim_id:
        st.session_state.kh_claim_id = claim_id
        st.session_state.kh_claim = None
        st.session_state.kh_assessment = None
        st.session_state.kh_ai_assessment = None
        st.session_state.kh_review_result = None
    finalized_statuses = {"approved", "rejected", "settled", "closed"}

    # All details are INSIDE the four main tabs, not in a separate section below.
    tab_claim, tab_ai, tab_process, tab_review = st.tabs([
        "📋 Get Claim", "🤖 AI Preliminary Review", "📨 Review Request", "✅ Human Review"
    ])
    with tab_claim:
        if st.button("🔍 Get Claim Details", use_container_width=True, disabled=not claim_id):
            with st.spinner("Retrieving claim details..."):
                result = call_api("GET", f"/claims/{claim_id}")
            if isinstance(result, dict):
                st.session_state.kh_claim = result
        if isinstance(st.session_state.kh_claim, dict):
            record = st.session_state.kh_claim
            with st.container(border=True):
                st.markdown(f"**{claim_id}** · {status_label(record.get('claim_status') or record.get('status'))}")
                c1, c2, c3 = st.columns(3)
                c1.metric("Policy", str(record.get("policy_number") or record.get("policy_id") or "-"))
                c2.metric("Incident date", str(record.get("incident_date") or "-"))
                c3.metric("Damage type", str(record.get("damage_type") or "-").replace("_", " "))
            with st.expander("📋 Full claim record"):
                show_details(record)
            if str(record.get("claim_status", "")).lower() in finalized_statuses:
                st.warning("This claim has already reached a final status.")

    with tab_ai:
        st.caption("Preliminary assessment only. Not an approval or rejection decision.")
        if st.button("🧭 Run AI Preliminary Review", use_container_width=True, disabled=not claim_id):
            with st.spinner("Running Coordinator, Evidence Specialist and Policy Specialist..."):
                current_claim = call_api("GET", f"/claims/{claim_id}")
                if isinstance(current_claim, dict):
                    st.session_state.kh_claim = current_claim
                    result = call_api("POST", "/knowledge/multi-agent", json={"question": f"Assess claim {claim_id}"})
                    if isinstance(result, dict) and isinstance(result.get("answer"), dict):
                        returned_id = str(result.get("claim_id") or result["answer"].get("claim_id") or "").upper()
                        if returned_id and returned_id != claim_id:
                            st.error("The API returned a different claim ID; the assessment was not displayed.")
                            st.session_state.kh_ai_assessment = None
                        else:
                            st.session_state.kh_ai_assessment = result
                    else:
                        st.session_state.kh_ai_assessment = None
                else:
                    st.session_state.kh_ai_assessment = None
        if isinstance(st.session_state.kh_ai_assessment, dict):
            show_ai_assessment(st.session_state.kh_ai_assessment)
            show_tool_trace(st.session_state.kh_ai_assessment.get("tool_trace", []))

    with tab_process:
        st.caption("Submit the claim into your existing LangGraph Human-in-the-Loop workflow. This uses the current /claims/{claim_id}/process endpoint.")
        if st.button("📨 Submit for Review", type="primary", use_container_width=True, disabled=not claim_id):
            with st.spinner("Checking claim eligibility..."):
                current_claim = call_api("GET", f"/claims/{claim_id}")
            if isinstance(current_claim, dict):
                st.session_state.kh_claim = current_claim
                current_status = str(current_claim.get("claim_status", "")).strip().lower()
                if current_status in finalized_statuses:
                    st.warning(f"Claim {claim_id} is already '{current_status}'. Processing was not started.")
                else:
                    with st.spinner("Starting LangGraph claim assessment..."):
                        result = call_api("POST", f"/claims/{claim_id}/process")
                    if isinstance(result, dict):
                        st.session_state.kh_assessment = result
                        st.session_state.kh_review_result = None
                        if result.get("paused") is True:
                            st.success("Review request started. Open Human Review for the reviewer decision.")
                        else:
                            st.info("The backend did not report a paused HITL workflow.")
            else:
                st.warning("Claim details could not be verified. Processing was not started.")
        if isinstance(st.session_state.kh_assessment, dict):
            assessment = st.session_state.kh_assessment
            st.markdown(f"**Workflow status:** {status_label(assessment.get('status') or ('awaiting_human_review' if assessment.get('paused') else None))}")
            st.markdown("### 🧩 Multi-Agent Review")
            col_coord, col_policy, col_evidence = st.columns(3)
            with col_coord:
                with st.container(border=True):
                    st.markdown("#### 🧭 Coordinator")
                    st.write("Coordinates the review and consolidates specialist findings.")
                    st.markdown(f"**Status:** {status_label(assessment.get('status'))}")
            with col_policy:
                with st.container(border=True):
                    st.markdown("#### 📑 Policy Specialist")
                    policy_data = assessment.get("policy_findings") or assessment.get("answer", {}).get("policy_findings") if isinstance(assessment.get("answer", {}), dict) else assessment.get("policy_findings")
                    if isinstance(policy_data, dict) and policy_data:
                        show_details(policy_data)
                    else:
                        st.caption("Detailed findings were not returned by this endpoint.")
            with col_evidence:
                with st.container(border=True):
                    st.markdown("#### 🔎 Evidence Specialist")
                    evidence_data = assessment.get("evidence_findings") or (assessment.get("answer", {}).get("evidence_findings") if isinstance(assessment.get("answer"), dict) else None)
                    if isinstance(evidence_data, dict) and evidence_data:
                        show_details(evidence_data)
                    else:
                        st.caption("Detailed findings were not returned by this endpoint.")
            with st.expander("🛠️ Tools used and workflow"):
                st.markdown("""**Current API routes**
- `GET /claims/{claim_id}`: claim lookup
- `POST /knowledge/multi-agent`: preliminary AI assessment
- `POST /claims/{claim_id}/process`: start HITL review
- `POST /claims/{claim_id}/approve`: reviewer decision
- `GET /audit`: audit events

**Workflow:** Claim lookup → AI preliminary review → Review request → Human review → Audit.

Exact internal specialist tool names require backend confirmation.""")
            show_workflow_trace(assessment)
            with st.expander("📋 Full workflow result"):
                show_details(assessment)

    with tab_review:
        assessment = st.session_state.kh_assessment
        if isinstance(assessment, dict) and assessment.get("paused") is True:
            st.warning("The workflow is paused and requires a human reviewer decision.")
            if api_role == "supervisor":
                approve_col, reject_col = st.columns(2)
                approve_clicked = approve_col.button("Approve Claim", type="primary", use_container_width=True)
                reject_clicked = reject_col.button("Reject Claim", use_container_width=True)
                if approve_clicked or reject_clicked:
                    decision = "approved" if approve_clicked else "rejected"
                    with st.spinner("Submitting reviewer decision..."):
                        result = call_api("POST", f"/claims/{claim_id}/approve", json={"decision": decision})
                    if isinstance(result, dict):
                        st.session_state.kh_review_result = result
                        st.session_state.kh_assessment = None
                        st.success("Reviewer decision response received.")
            else:
                st.info("Switch to Claims reviewer in the sidebar to make a decision.")
        elif st.session_state.kh_review_result is None:
            st.info("Start claim processing in the Process Claim tab first. Review controls appear when the workflow pauses.")
        if st.session_state.kh_review_result is not None:
            show_details(st.session_state.kh_review_result, "Human Review Result")


elif page == "Review & Audit":
    st.header("✅ Review & Audit")
    st.caption("Reviewer decisions and claim activity. This screen uses your existing claim approval and audit endpoints.")
    review_tab, audit_tab = st.tabs(["✅ Reviewer Decision", "📒 Audit Trail"])
    with review_tab:
        if api_role != "supervisor":
            st.info("Switch the sidebar role to Claims reviewer to record a decision.")
        claim_for_review = st.text_input("Claim ID for reviewer decision", value=st.session_state.kh_claim_id,
                                         placeholder="CLM-1005", key="review_page_claim_id").strip().upper()
        assessment = st.session_state.kh_assessment
        paused = isinstance(assessment, dict) and assessment.get("paused") is True and claim_for_review == st.session_state.kh_claim_id
        with st.container(border=True):
            st.markdown("#### Human decision")
            if paused:
                st.markdown("**Workflow status:** " + status_label("awaiting_human_review"))
            else:
                st.info("A review can be submitted only after Process Claim returns a paused workflow for this claim in this session.")
            decision = st.radio("Decision", ["approved", "rejected"], horizontal=True,
                                format_func=lambda x: x.title(), key="audit_decision")
            if st.button("Submit decision", type="primary", use_container_width=True,
                         disabled=not (api_role == "supervisor" and paused and claim_for_review)):
                with st.spinner("Submitting reviewer decision..."):
                    result = call_api("POST", f"/claims/{claim_for_review}/approve", json={"decision": decision})
                if isinstance(result, dict):
                    st.session_state.kh_review_result = result
                    st.session_state.kh_assessment = None
                    st.success("Reviewer decision response received.")
        if isinstance(st.session_state.kh_review_result, dict):
            show_details(st.session_state.kh_review_result, "Human Review Result")
        st.caption("Override, reason, and request-more-information controls are not added because your current backend endpoint does not establish support for them.")
    with audit_tab:
        audit_claim_id = st.text_input("Case (claim) ID", value=st.session_state.kh_audit_claim_id or st.session_state.kh_claim_id,
                                       placeholder="CLM-1005", key="audit_claim_id_input").strip().upper()
        if audit_claim_id != st.session_state.kh_audit_claim_id:
            st.session_state.kh_audit_claim_id = audit_claim_id
            st.session_state.kh_audit = None
        if st.button("📒 Show audit trail", type="primary", use_container_width=True):
            with st.spinner("Loading audit records..."):
                params = {"limit": 50}
                if audit_claim_id:
                    params["entity_id"] = audit_claim_id
                response = call_api("GET", "/audit", params=params)
            if response is not None:
                st.session_state.kh_audit = response
        if st.session_state.kh_audit is not None:
            st.markdown("#### 🗂️ Audit events")
            show_audit_table(st.session_state.kh_audit)
            if isinstance(st.session_state.kh_audit, dict) and st.session_state.kh_audit.get("tool_calls"):
                st.markdown("#### 🛠️ Tool calls")
                st.dataframe(pd.DataFrame(st.session_state.kh_audit["tool_calls"]), hide_index=True, width="stretch")
        st.caption("Audit events and tool calls are displayed only when returned by the existing API.")
