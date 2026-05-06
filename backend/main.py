"""
FastAPI backend for the Autonomous Data Analyst Agent
"""

import os
import json
import uuid
import shutil
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
import uvicorn

try:
    from agent import create_agent, run_analysis, _execution_globals
except ModuleNotFoundError:
    from backend.agent import create_agent, run_analysis, _execution_globals
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# ── Directories ─────────────────────────────────────────
UPLOAD_DIR = Path("uploads")
CHARTS_DIR = Path("charts")
UPLOAD_DIR.mkdir(exist_ok=True)
CHARTS_DIR.mkdir(exist_ok=True)

# ── App Setup ────────────────────────────────────────────
app = FastAPI(
    title="Autonomous Data Analyst API",
    description="AI-powered data analysis using DeepSeek-V3.2",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/charts", StaticFiles(directory="charts"), name="charts")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


# ── Request/Response Models ──────────────────────────────
class AnalysisRequest(BaseModel):
    query: str
    dataset_path: Optional[str] = None
    model_name: str = "deepseek-chat"
    use_local: bool = False
    local_url: str = "http://localhost:11434/v1"
    api_key: Optional[str] = None
    temperature: float = 0.1


class AnalysisResponse(BaseModel):
    session_id: str
    response: str
    charts: List[str] = []
    code_blocks: List[str] = []
    status: str = "success"


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    session_id: str
    message: str
    model_name: str = "deepseek-chat"
    use_local: bool = False
    local_url: str = "http://localhost:11434/v1"
    api_key: Optional[str] = None
    temperature: float = 0.1


# ── Session Store ────────────────────────────────────────
sessions: dict = {}


# ── Helpers ──────────────────────────────────────────────
def extract_charts_from_dir() -> List[str]:
    """Return list of chart URLs created after last call."""
    charts = []
    for f in CHARTS_DIR.glob("*.png"):
        charts.append(f"/charts/{f.name}")
    return charts


def extract_code_blocks(text: str) -> List[str]:
    """Extract Python code blocks from markdown text."""
    blocks = []
    lines = text.split("\n")
    in_block = False
    block_lines = []
    for line in lines:
        if line.strip().startswith("```python") or line.strip() == "```python":
            in_block = True
            block_lines = []
        elif line.strip() == "```" and in_block:
            blocks.append("\n".join(block_lines))
            in_block = False
        elif in_block:
            block_lines.append(line)
    return blocks


# ── Routes ───────────────────────────────────────────────
@app.get("/")
async def root():
    return {"message": "Autonomous Data Analyst API", "status": "running", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "data-analyst-agent"}


@app.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """Upload a dataset file (CSV, Excel, JSON, Parquet)."""
    allowed = {".csv", ".xlsx", ".xls", ".json", ".parquet"}
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported file type: {ext}. Supported: {allowed}")

    session_id = str(uuid.uuid4())[:8]
    save_path = UPLOAD_DIR / f"{session_id}_{file.filename}"

    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    file_size = save_path.stat().st_size
    sessions[session_id] = {
        "dataset_path": str(save_path),
        "filename": file.filename,
        "messages": [],
    }

    return {
        "session_id": session_id,
        "filename": file.filename,
        "file_size": file_size,
        "dataset_path": str(save_path),
        "message": f"File uploaded successfully. Session: {session_id}",
    }


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze(request: AnalysisRequest):
    """Run a full analysis query on a dataset."""
    session_id = str(uuid.uuid4())[:8]

    # Clear chart directory for fresh charts
    for f in CHARTS_DIR.glob("*.png"):
        f.unlink()

    try:
        response = run_analysis(
            query=request.query,
            dataset_path=request.dataset_path,
            model_name=request.model_name,
            api_key=request.api_key or os.getenv("DEEPSEEK_API_KEY", ""),
            use_local=request.use_local,
            local_url=request.local_url,
            temperature=request.temperature,
        )
    except Exception as e:
        raise HTTPException(500, f"Analysis failed: {str(e)}")

    charts = extract_charts_from_dir()
    code_blocks = extract_code_blocks(response)

    sessions[session_id] = {
        "messages": [{"role": "user", "content": request.query},
                     {"role": "assistant", "content": response}],
        "dataset_path": request.dataset_path,
    }

    return AnalysisResponse(
        session_id=session_id,
        response=response,
        charts=charts,
        code_blocks=code_blocks,
        status="success",
    )


@app.post("/chat")
async def chat(request: ChatRequest):
    """Continue a conversation with follow-up questions."""
    session = sessions.get(request.session_id)
    if session is None:
        session = {"messages": [], "dataset_path": None}
        sessions[request.session_id] = session

    # Add user message
    session["messages"].append({"role": "user", "content": request.message})

    # Rebuild message history
    messages = []
    for msg in session["messages"]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        else:
            messages.append(AIMessage(content=msg["content"]))

    dataset_path = session.get("dataset_path")
    if dataset_path and len(messages) == 1:
        messages[0] = HumanMessage(content=f"Dataset path: {dataset_path}\n\nTask: {request.message}")

    try:
        agent = create_agent(
            model_name=request.model_name,
            api_key=request.api_key or os.getenv("DEEPSEEK_API_KEY", ""),
            use_local=request.use_local,
            local_url=request.local_url,
            temperature=request.temperature,
        )
        state = {"messages": messages, "dataset_path": dataset_path,
                 "dataset_info": None, "execution_results": [],
                 "insights": [], "charts": [], "error": None}
        final_state = agent.invoke(state)
        ai_msgs = [m for m in final_state["messages"] if isinstance(m, AIMessage)]
        response = ai_msgs[-1].content if ai_msgs else "No response."
    except Exception as e:
        raise HTTPException(500, f"Chat failed: {str(e)}")

    session["messages"].append({"role": "assistant", "content": response})
    charts = extract_charts_from_dir()
    code_blocks = extract_code_blocks(response)

    return {
        "session_id": request.session_id,
        "response": response,
        "charts": charts,
        "code_blocks": code_blocks,
        "status": "success",
    }


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get session information."""
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    return session


@app.get("/charts")
async def list_charts():
    """List all generated charts."""
    charts = [f"/charts/{f.name}" for f in CHARTS_DIR.glob("*.png")]
    return {"charts": charts, "count": len(charts)}


@app.delete("/charts")
async def clear_charts():
    """Clear all generated charts."""
    for f in CHARTS_DIR.glob("*.png"):
        f.unlink()
    return {"message": "Charts cleared"}


@app.get("/models")
async def list_models():
    """List available models."""
    return {
        "deepseek": [
            {"id": "deepseek-chat", "name": "DeepSeek-V3.2 (Recommended)", "provider": "DeepSeek API"},
            {"id": "deepseek-reasoner", "name": "DeepSeek-R1 (Reasoning)", "provider": "DeepSeek API"},
        ],
        "local": [
            {"id": "deepseek-r1:1.5b", "name": "DeepSeek-R1 1.5B (Local)", "provider": "Ollama"},
            {"id": "deepseek-r1:7b", "name": "DeepSeek-R1 7B (Local)", "provider": "Ollama"},
            {"id": "llama3.2:latest", "name": "Llama 3.2 (Local)", "provider": "Ollama"},
            {"id": "mistral:latest", "name": "Mistral (Local)", "provider": "Ollama"},
            {"id": "qwen2.5-coder:7b", "name": "Qwen 2.5 Coder (Local)", "provider": "Ollama"},
        ],
    }


@app.get("/sample-queries")
async def sample_queries():
    """Return sample analysis queries."""
    return {
        "queries": [
            "Load the dataset and give me a full exploratory data analysis with all key statistics.",
            "Find all outliers and anomalies in the data. Create box plots for numeric columns.",
            "What are the top correlations in this dataset? Create a correlation heatmap.",
            "Segment the data and identify the most important patterns in each segment.",
            "Create a comprehensive visualization dashboard with 4 different chart types.",
            "Run a regression analysis to predict the target variable.",
            "What insights can you extract? Give me 5 actionable recommendations.",
            "Show the distribution of all numeric columns and flag any skewed variables.",
        ]
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
