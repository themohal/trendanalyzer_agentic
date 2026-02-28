# TrendForge — Multi-Agent Research App

3 AI agents that research 2026 trends, find unique startup ideas, and coin brand names.

## Agents
1. **Research Agent** (claude-haiku) — searches DuckDuckGo, analyzes 2026 trends
2. **Ideas Agent** (claude-haiku) — finds 5 whitespace startup opportunities
3. **Naming Agent** (gpt-4o-mini) — coins unique brand names like Spotify/Notion

## Setup

### 1. Add API keys
```bash
cd backend
cp .env.example .env
# Edit .env and add your keys
```

### 2. Install dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 3. Run the backend
```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 4. Open the frontend
Open `frontend/index.html` directly in your browser,
OR go to: http://localhost:8000

## Project Structure
```
project_6/
├── backend/
│   ├── main.py          ← FastAPI + 3 agent pipeline
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── index.html       ← Single-page UI
```
