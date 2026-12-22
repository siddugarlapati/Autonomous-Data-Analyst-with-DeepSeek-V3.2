"""Maintained local data profiling API. No model, execution, filesystem paths or shared sessions."""
import csv
import io
import json
import math
import statistics
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles

MAX_BYTES = 131_072
MAX_ROWS = 1000
MAX_COLS = 30
MAX_CELL = 500

class InvalidData(ValueError):
    pass

def parse_csv(text):
    if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BYTES:
        raise InvalidData("CSV must be text under 128 KiB")
    try:
        reader = csv.reader(io.StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
        headers = [x.strip() for x in next(reader, [])]
        if not headers or len(headers) > MAX_COLS or len(set(headers)) != len(headers) or any(not x or len(x)>MAX_CELL for x in headers):
            raise InvalidData("Use 1–30 distinct nonempty column names")
        rows = []
        for raw in reader:
            if len(raw) != len(headers):
                raise InvalidData("Every row must have the header's column count")
            if len(rows) >= MAX_ROWS or any(len(x)>MAX_CELL for x in raw):
                raise InvalidData("CSV exceeds the row or cell limit")
            rows.append([x.strip() for x in raw])
        if not rows:
            raise InvalidData("CSV must have at least one data row")
        return headers, rows
    except (csv.Error, UnicodeError):
        raise InvalidData("Malformed CSV") from None

def numeric(values):
    result=[]
    for value in values:
        if value == "":
            continue
        try:
            n=float(value)
        except ValueError:
            return None
        if not math.isfinite(n) or abs(n)>1e12:
            return None
        result.append(n)
    return result or None

def profile(text):
    headers, rows = parse_csv(text)
    columns=[]
    for i,name in enumerate(headers):
        values=[r[i] for r in rows]
        present=[x for x in values if x]
        ns=numeric(present)
        item={"name":name,"missing":len(values)-len(present),"distinct":len(set(present))}
        if ns is not None:
            item.update({"kind":"numeric","count":len(ns),"min":min(ns),"max":max(ns),"mean":statistics.fmean(ns),"median":statistics.median(ns)})
        else:
            item["kind"]="text" if present else "empty"
        columns.append(item)
    return {"rows":len(rows),"columns":columns,"mode":"deterministic CSV profiling"}

app=FastAPI(title="DataMind | Local CSV profiler",version="2.0.0")
@app.get("/health")
def health():
    return {"status":"healthy","mode":"offline CSV profile only"}

@app.post("/api/profile")
async def api_profile(request: Request):
    # Stream only a fixed maximum; avoid unbounded request JSON or disk spooling.
    body=bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk)>MAX_BYTES:
            raise HTTPException(413, "Request exceeds 128 KiB")
        body.extend(chunk)
    try:
        data=json.loads(body)
        if not isinstance(data,dict) or set(data)!={"csv_text"}:
            raise InvalidData("Expected only csv_text")
        return profile(data["csv_text"])
    except (InvalidData, UnicodeError) as exc:
        raise HTTPException(422, str(exc) if isinstance(exc,InvalidData) else "Invalid encoding") from None
    except (ValueError, RecursionError):
        raise HTTPException(422,"Malformed JSON") from None

# The legacy agent and frontend are deliberately not imported or served.
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent/"safe_ui",html=True),name="local-ui")
