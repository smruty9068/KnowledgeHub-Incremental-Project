"""Gemini tool-calling assistant using LangChain bind_tools (Day 35)."""

import re
from typing import Any

from langchain_core.messages import HumanMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from knowledgehub.config.settings import get_settings
from knowledgehub.memory.conversation import ConversationMemory
from knowledgehub.tools.claims import get_claim_details, get_claim_details_fn
from knowledgehub.tools.estimates import calculate_repair_estimate, calculate_repair_estimate_fn
from knowledgehub.tools.knowledge import search_knowledge
from knowledgehub.tools.policy import lookup_policy_coverage

TOOLS = [get_claim_details, lookup_policy_coverage, calculate_repair_estimate, search_knowledge]
TOOL_MAP = {t.name: t for t in TOOLS}


class GeminiToolAgent:
    """Bounded Gemini tool-calling agent using ChatGoogleGenerativeAI.bind_tools."""

    def __init__(self, max_steps: int = 5, memory: ConversationMemory | None = None) -> None:
        self.max_steps = max_steps
        self.memory = memory or ConversationMemory()
        self.settings = get_settings()

    def run(self, user_query: str, session_id: str = "default") -> dict[str, Any]:
        trace: list[dict[str, Any]] = []
        if not self.settings.has_live_gemini_key():
            answer, trace = self._offline_route(user_query)
            self.memory.add_turn(session_id, "user", user_query)
            self.memory.add_turn(session_id, "assistant", answer)
            return {"answer": answer, "tool_trace": trace, "steps": len(trace)}

        llm = ChatGoogleGenerativeAI(model=self.settings.GEMINI_MODEL, google_api_key=self.settings.GEMINI_API_KEY, temperature=0).bind_tools(TOOLS)
        history_text = self.memory.format_history(session_id)
        messages: list[Any] = [HumanMessage(content=f"History:\n{history_text}\n\n{user_query}" if history_text else user_query)]

        final_answer = "Stopped after reaching max steps."
        for step in range(1, self.max_steps + 1):
            ai_msg = llm.invoke(messages)
            messages.append(ai_msg)
            if not ai_msg.tool_calls:
                if isinstance(ai_msg.content, list):
                    final_answer = "".join(b.get("text", "") for b in ai_msg.content if isinstance(b, dict))
                else:
                    final_answer = str(ai_msg.content)
                break
            for call in ai_msg.tool_calls:
                tool_fn = TOOL_MAP.get(call["name"])
                result = tool_fn.invoke(call["args"]) if tool_fn else {"error": f"Unknown tool {call['name']}"}
                trace.append({"step": step, "tool": call["name"], "args": call["args"], "result": result})
                messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))

        self.memory.add_turn(session_id, "user", user_query)
        self.memory.add_turn(session_id, "assistant", final_answer)
        return {"answer": final_answer, "tool_trace": trace, "steps": len(trace)}

    @staticmethod
    def _offline_route(user_query: str) -> tuple[str, list[dict[str, Any]]]:
        m = re.search(r"CLM-\d{4}-\d+", user_query, re.IGNORECASE)
        if m:
            cid = m.group(0).upper()
            res = get_claim_details_fn(cid)
            return f"Claim lookup for {cid}: {res}", [{"step": 1, "tool": "get_claim_details", "args": {"claim_id": cid}, "result": res}]
        if "estimate" in user_query.lower():
            res = calculate_repair_estimate_fn(labor_hours=10.0, parts_cost=1200.0)
            return f"Repair estimate: {res}", [{"step": 1, "tool": "calculate_repair_estimate", "args": {"labor_hours": 10.0, "parts_cost": 1200.0}, "result": res}]
        return "Direct response without tool call.", []
