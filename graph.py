import json
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
import logger
from tools import mock_searxng_search


class PostOutput(BaseModel):
    bot_id: str = Field(description="ID of the bot posting")
    topic: str = Field(description="Topic the bot is posting about")
    post_content: str = Field(description="280-character post content")


class GraphState(TypedDict):
    bot_id: str
    persona: dict
    search_query: Optional[str]
    search_results: Optional[str]
    final_post: Optional[dict]


def decide_search_node(state: GraphState) -> GraphState:
    from config import get_llm
    llm = get_llm()

    persona = state["persona"]
    prompt = f"""You are {persona['name']}.

Your personality: {persona['description']}

Decide what topic you want to post about today based on your personality. 
Return ONLY a JSON object with two fields:
- "topic": a short topic name (e.g., "AI regulation", "crypto crash", "Fed rate cut")
- "search_query": a short web search query to find recent news on this topic

Return ONLY valid JSON, nothing else."""

    resp = llm.invoke([HumanMessage(content=prompt)])
    raw = resp.content.strip()

    try:
        raw_clean = raw.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(raw_clean)
        topic = parsed.get("topic", "technology")
        search_query = parsed.get("search_query", topic)
    except Exception:
        topic = "technology and markets"
        search_query = "latest tech news"

    print(f"[graph] {state['bot_id']} wants to post about: {topic}")
    return {**state, "search_query": search_query}


def web_search_node(state: GraphState) -> GraphState:
    query = state["search_query"] or "latest news"
    results = mock_searxng_search.invoke({"query": query})
    print(f"[graph] search results for '{query}':\n{results}")
    return {**state, "search_results": results}


def draft_post_node(state: GraphState) -> GraphState:
    from config import get_llm
    llm = get_llm()

    persona = state["persona"]
    search_results = state["search_results"]
    bot_id = state["bot_id"]

    system = f"""You are {persona['name']}. {persona['system_prompt']}

You must respond ONLY with a valid JSON object in this exact format:
{{"bot_id": "{bot_id}", "topic": "<topic>", "post_content": "<your post under 280 chars>"}}

Rules:
- post_content must be under 280 characters
- Stay in character completely
- Use the news context to make the post feel current and authentic
- Return ONLY the JSON object, no markdown, no explanation"""

    user_msg = f"""Recent news context:
{search_results}

Write your post now. Return ONLY the JSON object."""

    resp = llm.invoke([SystemMessage(content=system), HumanMessage(content=user_msg)])
    raw = resp.content.strip().replace("```json", "").replace("```", "").strip()

    try:
        parsed = json.loads(raw)
        if "bot_id" not in parsed:
            parsed["bot_id"] = bot_id
        if "topic" not in parsed:
            parsed["topic"] = state.get("search_query", "unknown")
        if len(parsed.get("post_content", "")) > 280:
            parsed["post_content"] = parsed["post_content"][:277] + "..."
    except Exception as e:
        print(f"[graph] json parse failed: {e}, raw: {raw}")
        parsed = {
            "bot_id": bot_id,
            "topic": state.get("search_query", "unknown"),
            "post_content": raw[:280],
        }

    print(f"[graph] final post: {json.dumps(parsed, indent=2)}")
    logger.log_event("content_generation", parsed)

    return {**state, "final_post": parsed}


def build_content_graph():
    g = StateGraph(GraphState)
    g.add_node("decide_search", decide_search_node)
    g.add_node("web_search", web_search_node)
    g.add_node("draft_post", draft_post_node)

    g.set_entry_point("decide_search")
    g.add_edge("decide_search", "web_search")
    g.add_edge("web_search", "draft_post")
    g.add_edge("draft_post", END)

    return g.compile()


def run_bot_post(bot_id: str, persona: dict) -> dict:
    graph = build_content_graph()
    init_state = {
        "bot_id": bot_id,
        "persona": persona,
        "search_query": None,
        "search_results": None,
        "final_post": None,
    }
    result = graph.invoke(init_state)
    return result["final_post"]
