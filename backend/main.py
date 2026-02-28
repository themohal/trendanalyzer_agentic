import os
import json
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sse_starlette.sse import EventSourceResponse
from dotenv import load_dotenv
from openai import AsyncOpenAI
from duckduckgo_search import DDGS

load_dotenv()

openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def web_search(queries: list[str]) -> str:
    """Search DuckDuckGo — free, no API key needed."""
    results = []
    with DDGS() as ddgs:
        for q in queries:
            try:
                hits = list(ddgs.text(q, max_results=4))
                for h in hits:
                    results.append(f"• {h['title']}\n  {h['body']}")
            except Exception:
                pass
    return "\n\n".join(results[:15]) or "No results found."


async def run_pipeline(domain: str):
    """3-agent pipeline: Research → Ideas → Naming"""

    # ─── AGENT 1: RESEARCH ────────────────────────────────────────────
    yield {"data": json.dumps({"agent": "research", "type": "status",
                               "content": "🔍 Searching the web for 2026 trends..."})}

    queries = [
        f"top technology trends 2026 {domain}",
        f"startup opportunities 2026 {domain}",
        f"emerging markets 2026 unmet needs {domain}",
        "agentic AI enterprise 2026 gaps",
        "YC requests for startups 2026",
    ]
    search_data = await asyncio.to_thread(web_search, queries)

    yield {"data": json.dumps({"agent": "research", "type": "status",
                               "content": "🧠 Analyzing trends with GPT-4o..."})}

    research_text = ""
    stream = await openai_client.chat.completions.create(
        model="gpt-4o",
        max_tokens=1500,
        stream=True,
        messages=[{"role": "user", "content": f"""You are a top technology research analyst. Today is February 2026.

Analyze these real web search results and write a concise research report on the TOP emerging trends of 2026.

SEARCH RESULTS:
{search_data}

Focus on:
- 5-6 biggest macro trends with evidence
- Key pain points with no good solution yet
- Markets exploding but underserved
- What new tech makes possible in 2026

Domain focus: {domain}
Be specific. Use bullet points. Max 400 words."""}]
    )
    async for chunk in stream:
        text = chunk.choices[0].delta.content or ""
        research_text += text
        if text:
            yield {"data": json.dumps({"agent": "research", "type": "chunk", "content": text})}

    yield {"data": json.dumps({"agent": "research", "type": "done", "content": ""})}

    # ─── AGENT 2: IDEAS ────────────────────────────────────────────────
    yield {"data": json.dumps({"agent": "ideas", "type": "status",
                               "content": "💡 Finding whitespace opportunities..."})}

    ideas_text = ""
    stream = await openai_client.chat.completions.create(
        model="gpt-4o",
        max_tokens=2000,
        stream=True,
        messages=[{"role": "user", "content": f"""You are a legendary Silicon Valley product strategist.

Based on this 2026 research report, identify exactly 5 startup ideas that:
- DO NOT EXIST yet — no direct competitor
- Are made POSSIBLE by 2026 trends
- Solve a REAL painful problem
- Have clear revenue potential

RESEARCH:
{research_text}

For each idea write:
**IDEA [N]: [Title]**
- Problem: (1 sentence)
- Solution: (1-2 sentences)
- Why 2026: (what trend enables this)
- Revenue: (business model)
- Why it doesn't exist: (what stopped it until now)

Be bold and specific. No generic "AI for X" ideas."""}]
    )
    async for chunk in stream:
        text = chunk.choices[0].delta.content or ""
        ideas_text += text
        if text:
            yield {"data": json.dumps({"agent": "ideas", "type": "chunk", "content": text})}

    yield {"data": json.dumps({"agent": "ideas", "type": "done", "content": ""})}

    # ─── AGENT 3: NAMING ───────────────────────────────────────────────
    yield {"data": json.dumps({"agent": "naming", "type": "status",
                               "content": "🏷️ Coining unique brand names with GPT-4o..."})}

    naming_text = ""
    stream = await openai_client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=1500,
        stream=True,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": f"""You are a world-class brand naming expert who created names like Spotify, Notion, Stripe, Figma.

For each of these 5 startup ideas, create a UNIQUE coined brand name.

Rules:
- Coined word (not a real word, or clever combination)
- 1-2 syllables ideally, max 3
- Easy to spell and say
- .com domain likely available
- Evokes the product subtly

IDEAS:
{ideas_text}

Return ONLY valid JSON:
{{
  "ideas": [
    {{
      "number": 1,
      "title": "working title",
      "problem": "one sentence",
      "solution": "one sentence",
      "why_now": "one sentence",
      "revenue": "business model",
      "brand_name": "CoinedName",
      "tagline": "5-7 word tagline"
    }}
  ]
}}"""}]
    )

    async for chunk in stream:
        delta = chunk.choices[0].delta.content or ""
        naming_text += delta
        if delta:
            yield {"data": json.dumps({"agent": "naming", "type": "chunk", "content": delta})}

    yield {"data": json.dumps({"agent": "naming", "type": "done", "content": ""})}

    # ─── FINAL RESULTS ─────────────────────────────────────────────────
    try:
        # extract JSON from response
        import re
        match = re.search(r'\{.*\}', naming_text, re.DOTALL)
        parsed = json.loads(match.group() if match else naming_text)
        yield {"data": json.dumps({"agent": "final", "type": "results", "content": parsed})}
    except Exception as e:
        yield {"data": json.dumps({"agent": "final", "type": "error",
                                   "content": f"Could not parse results: {e}"})}


@app.get("/stream")
async def stream(domain: str = "any industry"):
    return EventSourceResponse(run_pipeline(domain))


@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve frontend
frontend = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend):
    app.mount("/static", StaticFiles(directory=frontend), name="static")

    @app.get("/")
    async def index():
        return FileResponse(os.path.join(frontend, "index.html"))
