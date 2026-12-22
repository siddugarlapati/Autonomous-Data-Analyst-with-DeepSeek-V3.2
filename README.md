# DataMind — local CSV analysis workbench

The original project explored DeepSeek/LangGraph tool-calling for dataset analysis. The maintained local mode is a **deterministic CSV profiler**, not an autonomous LLM or production multi-tenant service. It replaces the default unsandboxed server with bounded, fixed analysis operations and no provider calls.

## Run
```sh
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-safe.txt
sh start.sh
# http://127.0.0.1:8000
```

The UI uses a bundled synthetic CSV or pasted text. Requests are bounded to 128 KiB, 1,000 rows, 30 columns and 500 characters per cell. Data is not written to disk or shared in a session. Results include missing and distinct counts and numeric min, max, mean and median. Numeric summaries exclude blank cells and require all present values to be finite and bounded. No raw path, arbitrary Python, shell command, package installation, provider URL, or credentials are accepted.

API: POST `/api/profile` with {"csv_text":"a,b\\n1,2"}; GET `/health`. Test with `pip install -r backend/requirements-test.txt && python -m unittest discover -s tests -v`.

## Security and scope

The historical `backend/agent.py`, old frontend and notebooks remain for research history only. They contain unrestricted code execution, package installation, arbitrary paths, global state and unsafe data exposure; **do not run or deploy them**, including in notebooks, with untrusted input or secrets. The maintained default server never imports the legacy agent or serves legacy uploads/charts. It accepts no old chat/analyze endpoints or API keys. This is an intentional breaking change; review it in a branch before replacing a running service. If a prior deployed legacy service held real credentials, remove its public access and rotate those credentials. Do not expose this new local prototype publicly without authentication, network/body limits at the proxy and operational security review. GitHub Pages cannot run the FastAPI backend; no hosted demo is claimed.

For future model integration, use only fixed typed analytical operations, a scoped server-side model credential, per-request isolation, budget caps, user-approved evidence and monitored evaluation. Never expose arbitrary Python execution to an LLM.
