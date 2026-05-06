"""
Autonomous Data Analyst Agent
Core agentic workflow using LangGraph + DeepSeek-V3.2
"""

import os
import json
import traceback
import subprocess
import sys
import io
import contextlib
from typing import Annotated, Any, Dict, List, Optional, TypedDict

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

import pandas as pd
import numpy as np


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    dataset_path: Optional[str]
    dataset_info: Optional[Dict[str, Any]]
    execution_results: Optional[List[Dict]]
    insights: Optional[List[str]]
    charts: Optional[List[str]]
    error: Optional[str]


_execution_globals: Dict[str, Any] = {}


@tool
def load_dataset(file_path: str) -> str:
    """Load a CSV/Excel/JSON/Parquet dataset and return a summary.

    Args:
        file_path: Absolute or relative path to the dataset file.
    """
    try:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".csv":
            df = pd.read_csv(file_path)
        elif ext in [".xlsx", ".xls"]:
            df = pd.read_excel(file_path)
        elif ext == ".json":
            df = pd.read_json(file_path)
        elif ext == ".parquet":
            df = pd.read_parquet(file_path)
        else:
            return f"Unsupported file format: {ext}"

        _execution_globals["df"] = df
        summary = (
            f"Dataset Loaded!\n"
            f"Shape: {df.shape[0]} rows x {df.shape[1]} columns\n"
            f"Columns: {', '.join(df.columns.tolist())}\n"
            f"Numeric cols: {', '.join(df.select_dtypes(include='number').columns.tolist())}\n"
            f"Categorical cols: {', '.join(df.select_dtypes(include='object').columns.tolist())}\n"
            f"Missing values: {df.isnull().sum().sum()} total\n"
            f"Sample (first 3 rows):\n{df.head(3).to_string()}"
        )
        return summary
    except Exception as e:
        return f"Error loading dataset: {str(e)}\n{traceback.format_exc()}"


@tool
def execute_python_code(code: str) -> str:
    """Execute Python code for data analysis. The loaded dataframe is available as 'df'.

    Args:
        code: Python code to execute.
    """
    try:
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        exec_globals = {**_execution_globals, "__builtins__": __builtins__,
                        "pd": pd, "np": np}
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import seaborn as sns
            exec_globals.update({"plt": plt, "sns": sns, "matplotlib": matplotlib})
        except ImportError:
            pass
        try:
            import plotly.express as px
            import plotly.graph_objects as go
            exec_globals.update({"px": px, "go": go})
        except ImportError:
            pass

        with contextlib.redirect_stdout(stdout_capture), contextlib.redirect_stderr(stderr_capture):
            exec(code, exec_globals)

        _execution_globals.update(exec_globals)
        output = stdout_capture.getvalue()
        err = stderr_capture.getvalue()
        result = ""
        if output:
            result += f"Output:\n{output}\n"
        if err:
            result += f"Warnings:\n{err}\n"
        return result.strip() or "Code executed successfully (no stdout output)."
    except Exception:
        return f"Execution Error:\n{traceback.format_exc()}"


@tool
def generate_statistical_summary(columns: Optional[List[str]] = None) -> str:
    """Generate a detailed statistical summary of the loaded dataset.

    Args:
        columns: Optional list of column names to focus on.
    """
    df = _execution_globals.get("df")
    if df is None:
        return "No dataset loaded. Use load_dataset first."
    try:
        target = df[columns] if columns else df
        numeric = target.select_dtypes(include="number")
        parts = []
        if not numeric.empty:
            parts.append("Numeric Statistics:\n" + numeric.describe().to_string())
        if len(numeric.columns) > 1:
            corr = numeric.corr()
            pairs = []
            cols = corr.columns.tolist()
            for i in range(len(cols)):
                for j in range(i + 1, len(cols)):
                    pairs.append((cols[i], cols[j], corr.iloc[i, j]))
            pairs.sort(key=lambda x: abs(x[2]), reverse=True)
            top = "\n".join(f"  {a} <-> {b}: {v:.3f}" for a, b, v in pairs[:5])
            parts.append(f"Top Correlations:\n{top}")
        cat = target.select_dtypes(include="object")
        if not cat.empty:
            cat_info = [
                f"  {c}: {df[c].nunique()} unique, top='{df[c].value_counts().index[0]}'"
                for c in cat.columns
            ]
            parts.append("Categorical Columns:\n" + "\n".join(cat_info))
        missing = df.isnull().sum()
        missing = missing[missing > 0]
        if not missing.empty:
            miss_str = "\n".join(f"  {col}: {cnt} ({cnt/len(df)*100:.1f}%)" for col, cnt in missing.items())
            parts.append("Missing Values:\n" + miss_str)
        return "\n\n".join(parts) if parts else "No numeric data to summarize."
    except Exception as e:
        return f"Error: {str(e)}"


@tool
def create_visualization(chart_type: str, x_col: str = "", y_col: str = "",
                          title: str = "", color_col: str = "",
                          output_path: str = "") -> str:
    """Create and save a visualization from the loaded dataset.

    Args:
        chart_type: 'histogram', 'scatter', 'bar', 'box', 'heatmap', 'line', 'pie'
        x_col: X-axis column name.
        y_col: Y-axis column name.
        title: Chart title.
        color_col: Column for color grouping.
        output_path: Path to save the chart PNG.
    """
    df = _execution_globals.get("df")
    if df is None:
        return "No dataset loaded."
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import seaborn as sns

        fig, ax = plt.subplots(figsize=(10, 6))
        sns.set_theme(style="darkgrid", palette="husl")

        if chart_type == "histogram":
            col = x_col or df.select_dtypes(include="number").columns[0]
            sns.histplot(data=df, x=col, hue=color_col or None, ax=ax, kde=True)
        elif chart_type == "scatter" and x_col and y_col:
            sns.scatterplot(data=df, x=x_col, y=y_col, hue=color_col or None, ax=ax, alpha=0.7)
        elif chart_type == "bar" and x_col:
            if y_col:
                plot_df = df.groupby(x_col)[y_col].mean().reset_index()
                sns.barplot(data=plot_df, x=x_col, y=y_col, ax=ax, palette="viridis")
            else:
                df[x_col].value_counts().head(20).plot(kind="bar", ax=ax, color="#6366f1")
        elif chart_type == "box" and x_col:
            sns.boxplot(data=df, x=x_col, y=y_col or None, hue=color_col or None, ax=ax)
        elif chart_type == "heatmap":
            corr = df.select_dtypes(include="number").corr()
            sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax)
        elif chart_type == "line" and x_col and y_col:
            sns.lineplot(data=df, x=x_col, y=y_col, hue=color_col or None, ax=ax)
        elif chart_type == "pie" and x_col:
            counts = df[x_col].value_counts().head(8)
            ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90)
            ax.axis("equal")
        else:
            return f"Unknown chart_type '{chart_type}' or missing required columns."

        ax.set_title(title or f"{chart_type.capitalize()} Chart", fontsize=14, fontweight="bold")
        plt.tight_layout()

        if not output_path:
            os.makedirs("charts", exist_ok=True)
            safe_name = f"{chart_type}_{x_col}_{y_col}".replace(" ", "_")
            output_path = f"charts/{safe_name}.png"

        plt.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close()
        return f"Chart saved: {output_path}"
    except Exception as e:
        return f"Visualization error: {str(e)}\n{traceback.format_exc()}"


@tool
def generate_insights(focus_area: str = "general") -> str:
    """Generate data-driven insights from the loaded dataset.

    Args:
        focus_area: 'general', 'outliers', 'trends', 'distribution', 'correlations'
    """
    df = _execution_globals.get("df")
    if df is None:
        return "No dataset loaded."
    try:
        insights = []
        numeric = df.select_dtypes(include="number")
        if focus_area in ["general", "distribution"]:
            for col in numeric.columns[:5]:
                skew = numeric[col].skew()
                desc = "right-skewed" if skew > 0.5 else "left-skewed" if skew < -0.5 else "normal"
                insights.append(f"{col}: {desc} distribution (skew={skew:.2f})")
        if focus_area in ["general", "outliers"]:
            for col in numeric.columns[:5]:
                Q1, Q3 = numeric[col].quantile([0.25, 0.75])
                IQR = Q3 - Q1
                outlier_count = ((numeric[col] < Q1 - 1.5*IQR) | (numeric[col] > Q3 + 1.5*IQR)).sum()
                insights.append(f"{col}: {outlier_count} outliers ({outlier_count/len(df)*100:.1f}%)")
        if focus_area in ["general", "correlations"] and len(numeric.columns) > 1:
            corr = numeric.corr()
            cols = corr.columns.tolist()
            for i in range(len(cols)):
                for j in range(i+1, len(cols)):
                    v = corr.iloc[i, j]
                    if abs(v) > 0.7:
                        insights.append(f"Strong correlation: {cols[i]} <-> {cols[j]} ({v:.3f})")
        if focus_area in ["general", "trends"]:
            for col in df.select_dtypes(include="object").columns[:3]:
                vc = df[col].value_counts()
                pct = vc.iloc[0]/len(df)*100
                insights.append(f"{col}: '{vc.index[0]}' is top category ({pct:.1f}%)")
        return "\n".join(insights) if insights else "No significant insights found."
    except Exception as e:
        return f"Error: {str(e)}"


@tool
def install_python_package(package_name: str) -> str:
    """Install a Python package via pip.

    Args:
        package_name: Name of the package (e.g., 'scikit-learn').
    """
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", package_name, "-q"],
            capture_output=True, text=True, timeout=120
        )
        return f"Installed {package_name}" if result.returncode == 0 else f"Failed: {result.stderr}"
    except Exception as e:
        return f"Error: {str(e)}"


TOOLS = [load_dataset, execute_python_code, generate_statistical_summary,
         create_visualization, generate_insights, install_python_package]

SYSTEM_PROMPT = """You are an expert Data Analyst AI powered by DeepSeek-V3.2.

Your workflow:
1. Load & Explore: Use load_dataset, then execute_python_code for exploration
2. Analyze: Use generate_statistical_summary and generate_insights
3. Visualize: Use create_visualization for charts
4. Synthesize: Provide clear, actionable insights

Be proactive, write clean code, and explain findings in plain language."""


def create_agent(model_name: str = "deepseek-chat",
                 base_url: str = "https://api.deepseek.com",
                 api_key: str = "",
                 temperature: float = 0.1,
                 use_local: bool = False,
                 local_url: str = "http://localhost:11434/v1"):
    """Create the data analyst agent."""
    if use_local:
        llm = ChatOpenAI(model=model_name, base_url=local_url, api_key="ollama",
                         temperature=temperature, streaming=True)
    else:
        llm = ChatOpenAI(model=model_name, base_url=base_url,
                         api_key=api_key or os.getenv("DEEPSEEK_API_KEY", ""),
                         temperature=temperature, streaming=True)

    llm_with_tools = llm.bind_tools(TOOLS)
    tool_node = ToolNode(TOOLS)

    def agent_node(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        return {"messages": [llm_with_tools.invoke(messages)]}

    def should_continue(state: AgentState):
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")
    return workflow.compile()


def run_analysis(query: str, dataset_path: Optional[str] = None, **agent_kwargs) -> str:
    """Run a data analysis query through the agent."""
    agent = create_agent(**agent_kwargs)
    content = f"Dataset path: {dataset_path}\n\nTask: {query}" if dataset_path else query
    state = {
        "messages": [HumanMessage(content=content)],
        "dataset_path": dataset_path,
        "dataset_info": None,
        "execution_results": [],
        "insights": [],
        "charts": [],
        "error": None,
    }
    final_state = agent.invoke(state)
    ai_msgs = [m for m in final_state["messages"] if isinstance(m, AIMessage)]
    return ai_msgs[-1].content if ai_msgs else "No response generated."
