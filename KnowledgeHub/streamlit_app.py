"""KnowledgeHub Streamlit UI. Uses existing FastAPI endpoints."""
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
FINALIZED = {"approved", "rejected", "settled", "closed"}
st.markdown('''<style>
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stHeader"]{background:#F3F8FF!important;color:#1D3553!important}
[data-testid="stSidebar"],[data-testid="stSidebarContent"]{background:#E3F0FF!important}
.kh-header{background:linear-gradient(120deg,#DFEFFF,#EAF6FF);border:1px solid #C9DCEE;border-radius:14px;padding:28px 32px;margin-bottom:24px}
.kh-header h1{color:#17375A!important;font-size:38px;margin:0}.kh-header p{color:#526F89;margin-top:10px}
.kh-label{color:#14699B;font-size:12px;font-weight:700;letter-spacing:2px}
[data-testid="stChatMessage"],[data-testid="stMetric"],[data-testid="stExpander"]{background:#FFF;border:1px solid #C9DCEE;border-radius:10px;padding:12px}
h1,h2,h3,h4{color:#1D3553!important}.block-container{max-width:1250px;padding-top:2rem;padding-bottom:3rem}
</style>''', unsafe_allow_html=True)

DEFAULTS = {"kh_messages": [], "kh_session": str(uuid4()), "kh_claim": None, "kh_assessment": None,
            "kh_ai_assessment": None, "kh_claim_id": "", "kh_review_result": None, "kh_audit": None,
            "kh_audit_claim_id": "", "kh_page": "Knowledge Search", "kh_process_claim_id": "",
            "kh_review_claim_id": "", "kh_review_loaded_claim_id": "", "kh_review_claim": None,
            "kh_review_status": None}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

def call_api(method, endpoint, **kwargs):
    try:
        response = requests.request(method, f"{API_URL}{endpoint}", timeout=90, **kwargs)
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

def normalize_claim_id(value):
    return str(value or "").strip().upper()

def clear_claim_results():
    for k in ("kh_claim", "kh_assessment", "kh_ai_assessment", "kh_review_result"):
        st.session_state[k] = None
    st.session_state.kh_process_claim_id = ""
    st.session_state.kh_review_claim_id = ""

def clear_review_display():
    for k in ("kh_review_claim", "kh_review_status", "kh_review_result"):
        st.session_state[k] = None
    st.session_state.kh_review_claim_id = ""

def set_active_claim(claim_id):
    if claim_id != st.session_state.kh_claim_id:
        clear_claim_results()
        st.session_state.kh_claim_id = claim_id

def is_finalized(claim):
    return isinstance(claim, dict) and str(claim.get("claim_status") or claim.get("status") or "").lower() in FINALIZED

def get_claim(claim_id):
    claim_id = normalize_claim_id(claim_id)
    if not claim_id:
        st.warning("Enter a claim ID.")
        return None
    result = call_api("GET", f"/claims/{claim_id}")
    if isinstance(result, dict) and normalize_claim_id(result.get("claim_id") or claim_id) == claim_id:
        return result
    if isinstance(result, dict):
        st.error("The backend returned a different claim ID.")
    return None

def get_backend_review_status(claim_id):
    claim_id = normalize_claim_id(claim_id)
    if not claim_id:
        return None
    result = call_api("GET", f"/claims/{claim_id}/review-status")
    if isinstance(result, dict) and normalize_claim_id(result.get("claim_id") or claim_id) == claim_id:
        return result
    if isinstance(result, dict):
        st.error("Review status response belongs to another claim.")
    return None

def has_paused_review(claim_id):
    result = get_backend_review_status(claim_id)
    return isinstance(result, dict) and result.get("paused") is True

def reset_demo_claim(claim_id):
    if not claim_id:
        st.warning("Enter a claim ID first.")
        return False
    with st.spinner("Resetting demo claim..."):
        result = call_api("POST", f"/claims/{claim_id}/reset-demo")
    if not isinstance(result, dict) or result.get("reset") is not True:
        st.error("Demo reset was not confirmed by the backend.")
        return False
    clear_claim_results()
    clear_review_display()
    st.session_state.kh_claim_id = claim_id
    st.session_state.kh_claim = result.get("claim")
    st.session_state.kh_audit = None
    st.success(f"Demo claim {claim_id} was reset successfully.")
    return True

def start_review_request(claim_id):
    claim = get_claim(claim_id)
    if not isinstance(claim, dict):
        st.error("Unable to retrieve claim information.")
        return False
    st.session_state.kh_review_claim = claim
    if is_finalized(claim):
        st.warning("Claim has a final status. Use Reset Demo Claim before another review.")
        return False
    status = get_backend_review_status(claim_id)
    if status is None:
        st.error("Could not verify backend review state.")
        return False
    if status.get("paused") is True:
        st.info("This claim already has a pending human review.")
        return True
    with st.spinner("Starting LangGraph review workflow..."):
        result = call_api("POST", f"/claims/{claim_id}/process")
    if not isinstance(result, dict) or normalize_claim_id(result.get("claim_id") or claim_id) != claim_id:
        st.error("The workflow did not return a matching claim.")
        return False
    st.session_state.kh_assessment = result
    st.session_state.kh_process_claim_id = claim_id
    if result.get("paused") is True:
        st.success("Human review started. Awaiting reviewer decision.")
        return True
    st.warning("Backend did not confirm a paused workflow.")
    return False

def submit_review_decision(claim_id, decision):
    if decision not in {"approved", "rejected"} or not claim_id:
        st.error("Select a valid decision and claim.")
        return False
    if not has_paused_review(claim_id):
        st.error("No paused workflow was found. Start Human Review first.")
        return False
    claim = get_claim(claim_id)
    if not isinstance(claim, dict) or is_finalized(claim):
        st.warning("Claim is unavailable or already finalized.")
        return False
    with st.spinner("Submitting reviewer decision..."):
        result = call_api("POST", f"/claims/{claim_id}/approve", json={"decision": decision})
    if not isinstance(result, dict) or normalize_claim_id(result.get("claim_id") or claim_id) != claim_id or str(result.get("final_status", "")).lower() != decision:
        st.error("Backend did not confirm the selected final decision.")
        return False
    st.session_state.kh_review_result = result
    st.session_state.kh_review_claim_id = claim_id
    st.session_state.kh_assessment = None
    st.session_state.kh_process_claim_id = ""
    st.session_state.kh_claim = None
    st.session_state.kh_audit = None
    st.success(f"Claim {claim_id} was {decision} successfully.")
    return True

def field_name(name):
    return str(name).replace("_", " ").title()

def fmt(value, field=""):
    if value is None:
        return "Not available"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, dict):
        return ", ".join(f"{field_name(k)}: {fmt(v, k)}" for k, v in value.items() if k not in {"recommended_payout", "net_payout", "rationale"}) or "None"
    if isinstance(value, list):
        return ", ".join(fmt(v) for v in value) or "None"
    if isinstance(value, (int, float)) and any(x in field.lower() for x in ("amount", "estimate", "payout")):
        return f"₹{value:,.0f}"
    return str(value)

def show_cards(fields, per_row=3):
    for start in range(0, len(fields), per_row):
        cols = st.columns(per_row)
        for col, (label, value) in zip(cols, fields[start:start + per_row]):
            with col:
                with st.container(border=True):
                    st.caption(label)
                    st.markdown(f"**{value}**")

def show_details(data, title=None):
    if title:
        st.subheader(title)
    if not isinstance(data, dict) or not data:
        st.info("No information available.")
        return
    fields = [(field_name(k), fmt(v, k)) for k, v in data.items() if k not in {"recommended_payout", "net_payout", "rationale"}]
    if fields:
        show_cards(fields)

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
        if (filename, str(page)) in seen:
            continue
        seen.add((filename, str(page)))
        upper = filename.upper()
        kind = "Insurance Policy" if upper.startswith("POL") else "Historical Claim" if upper.startswith("HIST") else "Procedure" if upper.startswith("SOP") else "Reference Document"
        rows.append({"Source Document": filename, "Document Type": kind, "Page": str(page)})
    if rows:
        st.markdown("#### Supporting Sources")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

def show_tool_trace(trace):
    """Show tool arguments and results as tables and fields, never raw JSON."""
    if not trace:
        return
    with st.expander("🛠️ Tool Execution Details"):
        for i, item in enumerate(trace, 1):
            if not isinstance(item, dict):
                st.write(item)
                continue
            st.markdown(f"### Step {item.get('step', i)}: {item.get('tool', 'Unknown tool')}")
            args = item.get("args", {})
            if isinstance(args, dict) and args:
                st.markdown("**Input Parameters**")
                st.dataframe(pd.DataFrame([{"Parameter": field_name(k), "Value": fmt(v, k)} for k, v in args.items()]), hide_index=True, width="stretch")
            st.markdown("**Tool Result**")
            result = item.get("result")
            if isinstance(result, dict):
                docs = result.get("results")
                if isinstance(docs, list):
                    rows = [{"Source": d.get("source", "Unknown"), "Page": d.get("page", "N/A"), "Retrieved Information": d.get("text", "")} for d in docs if isinstance(d, dict)]
                    if rows:
                        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
                    else:
                        st.info("No documents returned.")
                other = {k: v for k, v in result.items() if k != "results"}
                if other:
                    show_details(other)
            elif isinstance(result, list):
                if result and all(isinstance(row, dict) for row in result):
                    st.dataframe(pd.DataFrame(result), hide_index=True, width="stretch")
                elif result:
                    for value in result:
                        st.write(fmt(value))
                else:
                    st.info("No results returned.")
            elif result is not None:
                st.write(result)
            else:
                st.info("No tool result available.")
            if i < len(trace):
                st.divider()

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
        converted = pd.to_datetime(df["timestamp"], errors="coerce", utc=True).dt.strftime("%d %b %Y, %H:%M UTC")
        df["timestamp"] = converted.fillna(original)
    cols = [c for c in ("timestamp", "actor", "event_type", "entity_id", "outcome") if c in df.columns]
    if cols:
        df = df[cols]
    df.columns = [field_name(c) for c in df.columns]
    st.dataframe(df, hide_index=True, width="stretch")

def extract_claim_id(question):
    pattern = (r"^(?:what\s+is\s+|what\s+are\s+|tell\s+me\s+about\s+|show\s+me\s+|show\s+|get\s+|find\s+|check\s+|details\s+(?:of|for)\s+)?"
               r"(?:the\s+)?(?:claim\s+)?(?:CLM[-\s]?)?(\d+)\??$")
    match = re.fullmatch(pattern, question.strip(), flags=re.IGNORECASE)
    return f"CLM-{match.group(1)}" if match else None

def extract_policy_number(question):
    pattern = (r"^(?:show\s+me\s+|show\s+|tell\s+me\s+about\s+|get\s+|find\s+|check\s+|details\s+(?:of|for)\s+)?POLICY[-\s]?(\d+)\??$")
    match = re.fullmatch(pattern, question.strip(), flags=re.IGNORECASE)
    return f"POLICY-{match.group(1)}" if match and len(match.group(1)) >= 4 else None

def lookup_policy_claims(policy_number):
    if policy_number not in KNOWN_POLICY_CLAIMS:
        return None
    matches = []
    for claim_id in KNOWN_POLICY_CLAIMS[policy_number]:
        claim = get_claim(claim_id)
        if isinstance(claim, dict) and str(claim.get("policy_number", "")).upper() == policy_number:
            matches.append(claim)
    return matches

def normalize_policy_question(question):
    question = question.strip()
    # A short policy number (001) refers to an indexed POL-001 document.
    # Structured policy identifiers such as POLICY-5001 are kept separate.
    question = re.sub(
        r"\bpolicy[\s-]+(\d{1,3})\b",
        lambda m: f"POL-{m.group(1).zfill(3)}",
        question,
        flags=re.IGNORECASE,
    )
    question = re.sub(
        r"\bPOL[-\s]?(\d+)\b",
        lambda m: f"POL-{m.group(1)}",
        question,
        flags=re.IGNORECASE,
    )
    match = re.fullmatch(
        r"(?:check\s+(?:for\s+)?|search\s+for\s+|tell\s+me\s+about\s+|show\s+me\s+)?"
        r"(?:policy\s+)?(POL-\d+)\??",
        question,
        flags=re.IGNORECASE,
    )
    if match:
        return (
            f"What does policy {match.group(1).upper()} cover? "
            "Explain the main coverage conditions, limitations, and exclusions."
        )
    if re.search(r"\bexclusions?\b", question, flags=re.IGNORECASE):
        return question + (
            " Explain what is not covered, including own-damage restrictions, "
            "coverage limitations, and non-covered damage. Use only the relevant policy documents."
        )
    return question

def is_calculation_request(question):
    return bool(re.search(r"\b(calculate|calculation|estimate|estimating|compute|repair\s+cost|repair\s+price|repair\s+amount|how\s+much.*repair)\b", question, flags=re.IGNORECASE))

STATUS_COLORS = {"ready_for_human_review": "blue", "awaiting_human_review": "blue", "needs_more_information": "orange", "needs_information": "orange", "needs_review": "orange", "approved": "green", "rejected": "red", "settled": "green", "closed": "gray", "failed": "red"}
def status_label(status):
    return f":{STATUS_COLORS.get(str(status or '').lower(), 'gray')}[**{str(status or 'Not available').replace('_', ' ').title()}**]"

def show_workflow_trace(data):
    if isinstance(data, dict):
        trace = data.get("trace") or data.get("tool_trace")
        if isinstance(trace, list) and trace:
            st.markdown("#### 🧭 Workflow trace")
            st.dataframe(pd.DataFrame(trace), hide_index=True, width="stretch")

def show_preliminary_report(data):
    """Format the full assessment without exposing raw JSON or payout fields."""
    if not isinstance(data, dict) or not isinstance(data.get("answer"), dict):
        st.info("No structured preliminary report available.")
        return
    answer = data["answer"]
    with st.expander("📋 Full preliminary report"):
        st.markdown("### Claim Information")
        show_cards([("Claim ID", fmt(answer.get("claim_id") or data.get("claim_id"))), ("Policy ID", fmt(answer.get("policy_id")))], 2)
        st.markdown("### Coverage and Review Assessment")
        covered = answer.get("is_covered")
        show_cards([("Coverage", "Covered" if covered is True else "Not Covered" if covered is False else "Unknown"),
                    ("Review Status", fmt(answer.get("review_status"))), ("Review Route", fmt(answer.get("route"))),
                    ("Human Review Required", fmt(answer.get("requires_human_review"))),
                    ("Total Loss", fmt(answer.get("total_loss"))), ("SIU Referral", fmt(answer.get("siu_referral")))])
        st.markdown("### Indicative Repair Estimate")
        show_cards([("Estimated Repair Cost", fmt(answer.get("indicative_estimate"), "indicative_estimate"))], 1)
        st.caption("Indicative repair cost only, not a settlement or approved payout.")
        for title, key in (("Policy Specialist", "policy_findings"), ("Evidence Specialist", "evidence_findings")):
            findings = answer.get(key) or data.get(key)
            if findings:
                st.markdown(f"### {title}")
                if isinstance(findings, dict):
                    show_details(findings)
                elif isinstance(findings, list) and all(isinstance(x, dict) for x in findings):
                    st.dataframe(pd.DataFrame(findings), hide_index=True, width="stretch")
                else:
                    st.write(fmt(findings))
        missing = answer.get("missing_information") or answer.get("missing_evidence")
        if missing:
            st.markdown("### Missing Information")
            st.write(fmt(missing))
        agents = data.get("agents_used", [])
        if agents:
            st.markdown("### Agents Used")
            st.dataframe(pd.DataFrame([{"Agent": str(a)} for a in agents]), hide_index=True, width="stretch")
        excluded = {"claim_id", "policy_id", "is_covered", "review_status", "route", "requires_human_review", "total_loss", "siu_referral", "indicative_estimate", "policy_findings", "evidence_findings", "missing_information", "missing_evidence", "citations", "recommended_payout", "net_payout", "rationale"}
        additional = {k: v for k, v in answer.items() if k not in excluded}
        if additional:
            st.markdown("### Additional Assessment Details")
            show_details(additional)
        if answer.get("citations"):
            show_citations(answer["citations"])
        else:
            st.info("No supporting sources returned.")
        st.info("This is an AI preliminary assessment. A human reviewer makes the final decision.")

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
    st.markdown("### 🧩 Specialist Assessment")
    st.caption("Specialist findings are displayed only when returned by the API.")
    coordinator, policy, evidence = st.columns(3)
    with coordinator:
        with st.container(border=True):
            st.markdown("#### 🧭 Coordinator")
            st.write("Coordinates the preliminary review and consolidates specialist findings.")
            st.markdown("**Review status:** " + status_label(status))
            st.markdown("**Route:** " + fmt(answer.get("route")))
    with policy:
        with st.container(border=True):
            st.markdown("#### 📑 Policy Specialist")
            st.write("Reviews policy coverage, conditions, and exclusions.")
            covered = answer.get("is_covered")
            st.markdown("**Coverage:** " + ("Covered" if covered is True else "Not covered" if covered is False else "Not reported"))
            findings = answer.get("policy_findings") or data.get("policy_findings")
            if isinstance(findings, dict) and findings:
                show_details(findings)
            else:
                st.caption("Detailed policy specialist findings were not returned by this endpoint.")
    with evidence:
        with st.container(border=True):
            st.markdown("#### 🔎 Evidence Specialist")
            st.write("Checks supporting claim evidence and missing information.")
            missing = answer.get("missing_information") or answer.get("missing_evidence")
            if missing:
                st.markdown("**Missing evidence:** " + fmt(missing))
            findings = answer.get("evidence_findings") or data.get("evidence_findings")
            if isinstance(findings, dict) and findings:
                show_details(findings)
            else:
                st.caption("Detailed evidence specialist findings were not returned by this endpoint.")
    a, b, c = st.columns(3)
    a.metric("AI review status", str(status or "Not available").replace("_", " ").title())
    b.metric("Indicative repair estimate", fmt(answer.get("indicative_estimate"), "indicative_estimate"))
    c.metric("Coverage", "Covered" if answer.get("is_covered") is True else "Not covered" if answer.get("is_covered") is False else "Unknown")
    st.subheader("Multi-Agent Findings")
    show_cards([("Claim ID", fmt(answer.get("claim_id"))), ("Policy ID", fmt(answer.get("policy_id"))),
                ("Coverage Status", "Covered" if answer.get("is_covered") is True else "Not Covered" if answer.get("is_covered") is False else "Not available"),
                ("Indicative Repair Estimate", fmt(answer.get("indicative_estimate"), "indicative_estimate")),
                ("Total Loss", fmt(answer.get("total_loss"))), ("SIU Referral", fmt(answer.get("siu_referral"))),
                ("Human Review Required", fmt(answer.get("requires_human_review"))),
                ("Route", fmt(answer.get("route"))), ("Review Status", fmt(answer.get("review_status")))])
    if data.get("agents_used"):
        st.caption("Agents reported: " + ", ".join(map(str, data["agents_used"])))
    show_citations(answer.get("citations", []))
    show_workflow_trace(data)
    show_preliminary_report(data)

with st.sidebar:
    st.header("⚙️ Settings")
    role_label = st.selectbox("Working as", ["Claims officer", "Claims reviewer"])
    api_role = {"Claims officer": "adjuster", "Claims reviewer": "supervisor"}[role_label]
    st.divider()
    st.subheader("Conversation")
    if st.button("New Conversation", width="stretch"):
        keys = list(DEFAULTS) + ["claim_id_input", "review_page_claim_id", "audit_claim_id_input", "audit_decision", "knowledge_chat_input"]
        for key in keys:
            st.session_state.pop(key, None)
        st.session_state.kh_messages = []
        st.session_state.kh_session = str(uuid4())
        st.session_state.kh_claim_id = ""
        st.session_state.kh_process_claim_id = ""
        st.session_state.kh_review_claim_id = ""
        st.session_state.kh_audit_claim_id = ""
        st.rerun()
    st.caption(f"Session: {st.session_state.kh_session[:8]}")
    st.divider()
    st.subheader("Backend")
    st.caption(API_URL)
    if st.button("Check API Connection", width="stretch"):
        if call_api("GET", "/openapi.json") is not None:
            st.success("FastAPI is connected.")

st.markdown('''<div class="kh-header"><div class="kh-label">NORTHSTAR ASSURANCE</div><h1>🚗 KnowledgeHub</h1><p>Motor Claims Assistant | Policy Knowledge, AI Assessment &amp; Human Review</p></div>''', unsafe_allow_html=True)
st.caption(f"Decision support only. A human reviewer makes claim decisions. · Role: **{role_label}** · Session: **{st.session_state.kh_session[:8]}**")
page = st.segmented_control("Navigation", options=["Knowledge Search", "Claim Assessment", "Review & Audit"], selection_mode="single", label_visibility="collapsed", key="kh_page")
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
                for linked in message.get("policy_claims", []):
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
                    claim = get_claim(claim_id)
                if isinstance(claim, dict):
                    answer = f"Claim **{claim_id}** was found. The claim details are shown below."
                    st.markdown(answer)
                    show_details(claim, "Claim Details")
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer, "claim_details": claim})
                else:
                    answer = f"Unable to retrieve claim **{claim_id}**."
                    st.markdown(answer)
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer})
            elif policy_number:
                if policy_number in KNOWN_POLICY_CLAIMS:
                    with st.spinner("Retrieving linked claim information..."):
                        linked = lookup_policy_claims(policy_number)
                    if linked:
                        ids = [str(c.get("claim_id", "Unknown")) for c in linked]
                        answer = f"**{policy_number}** is associated with claim record(s): **{', '.join(ids)}**.\n\nThese are linked claim details, not the complete policy document."
                        st.markdown(answer)
                        for item in linked:
                            show_details(item, "Linked Claim Details")
                        st.session_state.kh_messages.append({"role": "assistant", "content": answer, "policy_claims": linked})
                    else:
                        answer = f"Could not verify linked claims for **{policy_number}**."
                        st.markdown(answer)
                        st.session_state.kh_messages.append({"role": "assistant", "content": answer})
                else:
                    answer = f"**{policy_number}** is a structured policy number.\n\nA general policy-number lookup endpoint has not yet been verified in the backend. Use a known claim ID to retrieve claim details, or a document ID such as `POL-001` for RAG policy searches."
                    st.markdown(answer)
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer})
            else:
                calc = is_calculation_request(question)
                if calc:
                    with st.spinner("Running Gemini repair calculation agent..."):
                        response = call_api("POST", "/knowledge/chat", json={"question": question, "session_id": st.session_state.kh_session})
                else:
                    with st.spinner("Searching knowledge base and generating answer..."):
                        response = call_api("POST", "/knowledge/ask", json={"question": normalize_policy_question(question), "session_id": st.session_state.kh_session, "role": api_role, "top_k": 5})
                if isinstance(response, dict):
                    answer = response.get("answer", "No answer returned.")
                    citations = response.get("citations", [])
                    trace = response.get("tool_trace", [])
                    st.markdown(answer)
                    show_citations(citations)
                    show_tool_trace(trace)
                    if calc and not trace:
                        st.info("No tool execution was reported. A numerical repair calculation has not been verified.")
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer, "citations": citations, "tool_trace": trace})
                else:
                    answer = "The request could not be completed. Please check the FastAPI connection."
                    st.markdown(answer)
                    st.session_state.kh_messages.append({"role": "assistant", "content": answer})

elif page == "Claim Assessment":
    st.header("Claim Assessment")
    st.caption("Retrieve claim details and run a multi-agent AI preliminary assessment.")
    if "claim_id_input" not in st.session_state:
        st.session_state.claim_id_input = st.session_state.kh_claim_id
    claim_id = normalize_claim_id(st.text_input("Enter Claim ID", placeholder="Example: CLM-1006", key="claim_id_input"))
    set_active_claim(claim_id)
    _, reset_col = st.columns([4, 1.5])
    with reset_col:
        if st.button("🔄 Reset Demo Claim", key="reset_demo_top", use_container_width=True, disabled=not claim_id):
            if reset_demo_claim(claim_id):
                st.rerun()
    tab_claim, tab_ai = st.tabs(["📋 Get Claim", "🤖 AI Preliminary Review"])
    with tab_claim:
        if st.button("🔍 Get Claim Details", key="get_claim_details_btn", use_container_width=True, disabled=not claim_id):
            with st.spinner("Retrieving claim details..."):
                result = get_claim(claim_id)
            if isinstance(result, dict):
                st.session_state.kh_claim = result
                st.success(f"Claim {claim_id} loaded successfully.")
            else:
                st.session_state.kh_claim = None
                st.error(f"Unable to load claim {claim_id}.")
        if isinstance(st.session_state.kh_claim, dict):
            record = st.session_state.kh_claim
            with st.container(border=True):
                st.markdown(f"**{claim_id}** · " + status_label(record.get("claim_status") or record.get("status")))
                a, b, c = st.columns(3)
                a.metric("Policy", str(record.get("policy_number") or record.get("policy_id") or "-"))
                b.metric("Incident date", str(record.get("incident_date") or "-"))
                c.metric("Damage type", str(record.get("damage_type") or "-").replace("_", " "))
            with st.expander("📋 Full claim record"):
                show_details(record)
            if is_finalized(record):
                st.warning("This claim has reached a final status. Use Reset Demo Claim to test it again.")
    with tab_ai:
        st.caption("Preliminary assessment only. The AI does not approve or reject claims.")
        if st.button("🧭 Run AI Preliminary Review", use_container_width=True, disabled=not claim_id):
            with st.spinner("Running Coordinator, Evidence Specialist and Policy Specialist..."):
                current_claim = get_claim(claim_id)
                if isinstance(current_claim, dict):
                    st.session_state.kh_claim = current_claim
                    result = call_api("POST", "/knowledge/multi-agent", json={"question": f"Assess claim {claim_id}"})
                    if isinstance(result, dict) and isinstance(result.get("answer"), dict):
                        returned_id = normalize_claim_id(result.get("claim_id") or result["answer"].get("claim_id"))
                        if returned_id and returned_id != claim_id:
                            st.error("The API returned a different claim ID.")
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

elif page == "Review & Audit":
    st.header("✅ Review & Audit")
    st.caption("Start human review, approve or reject claims, and inspect the audit trail.")
    review_tab, audit_tab = st.tabs(["✅ Reviewer Decision", "📒 Audit Trail"])
    with review_tab:
        if api_role != "supervisor":
            st.info("Switch to Claims reviewer in the sidebar to submit a human decision.")
        if "review_page_claim_id" not in st.session_state:
            st.session_state.review_page_claim_id = st.session_state.kh_claim_id
        claim_for_review = normalize_claim_id(st.text_input("Claim ID for reviewer decision", placeholder="CLM-1005", key="review_page_claim_id"))
        if claim_for_review != st.session_state.kh_review_loaded_claim_id:
            clear_review_display()
            st.session_state.kh_review_loaded_claim_id = claim_for_review
        claim = get_claim(claim_for_review) if claim_for_review else None
        status = get_backend_review_status(claim_for_review) if claim_for_review else None
        paused = isinstance(status, dict) and status.get("paused") is True
        final = is_finalized(claim)
        claim_status = str(claim.get("claim_status") or claim.get("status") or "").strip().lower() if isinstance(claim, dict) else ""
        with st.container(border=True):
            st.markdown("### Human Review")
            if not claim_for_review:
                st.warning("Enter a claim ID to begin human review.")
            elif not isinstance(claim, dict):
                st.error("Claim details could not be retrieved. Review cannot continue.")
            elif final:
                if claim_status == "approved":
                    st.success(f"✅ Claim {claim_for_review} has been approved.")
                elif claim_status == "rejected":
                    st.error(f"❌ Claim {claim_for_review} has been rejected.")
                else:
                    st.info(f"Claim {claim_for_review} has final status: {claim_status}.")
                a, b = st.columns(2)
                a.metric("Claim ID", claim_for_review)
                b.metric("Final Status", claim_status.replace("_", " ").title())
                st.caption("This claim has completed review. Use Reset Demo Claim under Claim Assessment for another test.")
            elif paused:
                st.success("LangGraph is paused and awaiting a human reviewer decision.")
                st.markdown("**Workflow status:** " + status_label("awaiting_human_review"))
                if api_role == "supervisor":
                    with st.form("review_audit_decision_form"):
                        decision = st.radio("Human Decision", ["approved", "rejected"], horizontal=True, format_func=lambda x: x.title(), key="audit_decision")
                        submitted = st.form_submit_button("✅ Submit Decision", type="primary", use_container_width=True)
                    if submitted and submit_review_decision(claim_for_review, decision):
                        st.rerun()
                else:
                    st.info("Select Claims reviewer in the sidebar to approve or reject this claim.")
            elif status is None:
                st.error("Unable to verify LangGraph review status. Check the FastAPI connection.")
            else:
                st.info("This claim has not started its human-review workflow.")
                st.markdown("**Current claim status:** " + status_label(claim_status))
                if st.button("📨 Start Human Review", type="primary", use_container_width=True, key="start_human_review_btn"):
                    if start_review_request(claim_for_review):
                        st.rerun()
        if isinstance(st.session_state.kh_review_result, dict) and st.session_state.kh_review_claim_id == claim_for_review:
            st.markdown("### Human Review Result")
            result = st.session_state.kh_review_result
            a, b, c = st.columns(3)
            a.metric("Claim ID", claim_for_review)
            b.metric("Workflow Paused", "Yes" if result.get("paused") else "No")
            c.metric("Final Decision", str(result.get("final_status") or "-").title())
            if isinstance(result.get("review_record"), dict):
                with st.expander("📋 Review Record"):
                    show_details(result["review_record"])
        st.caption("The human reviewer makes the final decision. AI Preliminary Review provides decision support only.")
    with audit_tab:
        if "audit_claim_id_input" not in st.session_state:
            st.session_state.audit_claim_id_input = st.session_state.kh_audit_claim_id or st.session_state.kh_claim_id
        audit_id = normalize_claim_id(st.text_input("Case (claim) ID", placeholder="CLM-1005", key="audit_claim_id_input"))
        if audit_id != st.session_state.kh_audit_claim_id:
            st.session_state.kh_audit_claim_id = audit_id
            st.session_state.kh_audit = None
        if st.button("📒 Show audit trail", type="primary", use_container_width=True):
            with st.spinner("Loading audit records..."):
                params = {"limit": 50}
                if audit_id:
                    params["entity_id"] = audit_id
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
