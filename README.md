# 🧠 Autonomous Data Analyst with DeepSeek-V3.2

> An agentic AI system that ingests datasets, writes & executes Python code, and generates insights — all autonomously.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![DeepSeek](https://img.shields.io/badge/DeepSeek-V3.2-4F46E5?style=for-the-badge&logo=openai&logoColor=white)](https://deepseek.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.1+-10b981?style=for-the-badge)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Colab](https://img.shields.io/badge/Open%20in-Colab-F9AB00?style=for-the-badge&logo=googlecolab&logoColor=white)](https://colab.research.google.com/github/YOUR_USERNAME/autonomous-data-analyst/blob/main/notebooks/Autonomous_Data_Analyst_DeepSeek.ipynb)

---

## ✨ What It Does

Upload **any dataset** → describe what you want → the agent autonomously:

1. 📂 **Loads & explores** the data
2. 🐍 **Writes and executes** Python analysis code
3. 📊 **Generates visualizations** (histograms, scatter plots, heatmaps, box plots)
4. 🔍 **Detects patterns** — outliers, correlations, distributions
5. 💡 **Synthesizes insights** in plain English

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                  DataMind AI Frontend                │
│           (Vanilla HTML + CSS + JavaScript)          │
│   Upload ─► Chat ─► Charts ─► Settings              │
└─────────────────────┬───────────────────────────────┘
                      │ HTTP/REST
┌─────────────────────▼───────────────────────────────┐
│               FastAPI Backend                        │
│   /upload  /analyze  /chat  /charts  /models        │
└─────────────────────┬───────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────┐
│           LangGraph Agentic Workflow                 │
│                                                      │
│   ┌──────────┐    tool_calls    ┌─────────────────┐ │
│   │  Agent   │ ──────────────► │   Tool Node      │ │
│   │(DeepSeek)│ ◄────────────── │  6 Analysis Tools│ │
│   └──────────┘    results      └─────────────────┘ │
│                                                      │
│   Tools: load_dataset │ execute_python_code          │
│          statistical_summary │ create_visualization  │
│          generate_insights │ install_package         │
└──────────────────────────────────────────────────────┘
                      │
           ┌──────────┴──────────┐
           │                     │
    ┌──────▼──────┐     ┌───────▼──────┐
    │ DeepSeek API│     │  Local Ollama │
    │  V3.2 Cloud │     │ (DeepSeek-R1) │
    └─────────────┘     └──────────────┘
```

---

## 🔄 Agent Workflow

```
User Query
    │
    ▼
┌───────────────────────────────────┐
│  DeepSeek-V3.2 Reasoning Engine   │
│  (Decides: which tools to call)   │
└────────────┬──────────────────────┘
             │ tool_call
    ┌────────▼─────────────────────────────────┐
    │              TOOL EXECUTION              │
    │                                          │
    │  1. load_dataset()      → DataFrame      │
    │  2. execute_python_code() → stdout       │
    │  3. generate_statistical_summary()       │
    │  4. create_visualization() → PNG chart   │
    │  5. generate_insights()   → findings     │
    │  6. install_python_package() → pip       │
    └────────┬─────────────────────────────────┘
             │ tool results
    ┌────────▼──────────────────────────────────┐
    │    DeepSeek synthesizes all results        │
    │    into coherent insights & explanations   │
    └────────────────────────────────────────────┘
             │
             ▼
    Final Response + Charts
```

---

## 🚀 Quick Start

### Option A: Cloud (DeepSeek API)

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/autonomous-data-analyst.git
cd autonomous-data-analyst

# 2. Install backend deps
pip install -r backend/requirements.txt

# 3. Set your API key
cp .env.example .env
# Edit .env: DEEPSEEK_API_KEY=sk-...

# 4. Start everything
chmod +x start.sh && ./start.sh
```

Then open **http://localhost:3000** 🎉

### Option B: Local LLM (Ollama)

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model
ollama pull deepseek-r1:7b
# or: ollama pull llama3.2

# Start the backend
cd backend && uvicorn main:app --reload

# Open frontend — toggle "Local" in the UI
```

### Option C: Google Colab ☁️

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/YOUR_USERNAME/autonomous-data-analyst/blob/main/notebooks/Autonomous_Data_Analyst_DeepSeek.ipynb)

No setup needed — runs entirely in your browser.

---

## 📁 Project Structure

```
autonomous-data-analyst/
│
├── 📂 backend/
│   ├── agent.py          # LangGraph agent + 6 tools
│   ├── main.py           # FastAPI REST API
│   └── requirements.txt  # Python dependencies
│
├── 🎨 frontend/
│   ├── index.html        # App structure
│   ├── style.css         # Dark-mode UI
│   └── app.js            # Chat, upload, charts logic
│
├── 📓 notebooks/
│   └── Autonomous_Data_Analyst_DeepSeek.ipynb  # Google Colab
│
├── 📊 sample_data/
│   └── sample_sales.csv  # 1000-row sample dataset
│
├── start.sh              # One-command startup
└── .env.example          # API key template
```

---

## 🛠️ Tools Available to the Agent

| Tool | What It Does |
|------|-------------|
| `load_dataset` | Reads CSV, Excel, JSON, Parquet into a DataFrame |
| `execute_python_code` | Runs arbitrary Python code with full library access |
| `generate_statistical_summary` | Descriptive stats, correlations, categorical analysis |
| `create_visualization` | Saves histogram/scatter/bar/box/heatmap/line/pie charts |
| `generate_insights` | Detects outliers, skew, strong correlations, trends |
| `install_python_package` | Installs any PyPI package on-the-fly |

---

## 💬 Example Prompts

```
"Load the dataset and give me a complete EDA with all key statistics."

"Find outliers in all numeric columns and create box plots."

"What are the top 5 correlations? Show a heatmap."

"Segment customers by age group and compare their average spend."

"Run a linear regression to predict profit from sales and quantity."

"Create 4 different visualizations that tell the story of this data."
```

---

## 🤖 Supported Models

| Model | Provider | Best For |
|-------|----------|----------|
| `deepseek-chat` (V3.2) | DeepSeek API | General analysis ⭐ |
| `deepseek-reasoner` (R1) | DeepSeek API | Complex reasoning |
| `deepseek-r1:7b` | Ollama (local) | Privacy-first |
| `llama3.2:latest` | Ollama (local) | Fast local runs |
| `qwen2.5-coder:7b` | Ollama (local) | Code-heavy tasks |

---

## 🔌 API Reference

```
POST /upload          Upload a dataset file
POST /analyze         Run a full analysis (new session)
POST /chat            Continue a conversation
GET  /charts          List generated chart URLs
DELETE /charts        Clear all charts
GET  /models          List available models
GET  /sample-queries  Get example prompts
GET  /health          Backend health check
```

Full interactive docs at: **http://localhost:8000/docs**

---

## 🧰 Tech Stack

- **AI**: DeepSeek-V3.2 via OpenAI-compatible API
- **Agentic Framework**: LangGraph (state machine workflow)
- **Backend**: FastAPI + Uvicorn
- **Data**: Pandas, NumPy, SciPy, Scikit-learn
- **Visualization**: Matplotlib, Seaborn, Plotly
- **Frontend**: Vanilla HTML + CSS + JavaScript (no framework needed)
- **Local LLM**: Ollama (optional)

---

## 📝 How I Built This

I built this as a learning project to understand **agentic AI workflows**. The core insight is that giving an LLM *tools* — actual executable functions — transforms it from a chatbot into an autonomous agent that can:

1. **Plan** which tools to call (and in what order)
2. **Execute** code and react to the output
3. **Iterate** until the task is complete

LangGraph made the tool-calling loop clean. The hardest part was making code execution safe and stateful — the `_execution_globals` dict persists the `df` variable across multiple tool calls in the same session.

---

## ⚡ Known Limitations

- Code execution is **not sandboxed** — don't use on untrusted data in production
- Large datasets (>100MB) may be slow without chunking
- Local Ollama models are slower and less capable than DeepSeek API

---

## 📄 License

MIT — feel free to use, modify, and share.

---

*Built with ❤️ as a learning project exploring autonomous AI agents.*
