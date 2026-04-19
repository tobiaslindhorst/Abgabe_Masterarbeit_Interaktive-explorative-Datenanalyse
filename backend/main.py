import os
import time
import math
from datetime import datetime
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import Optional

from backend.graph.workflow import create_graph
from backend.utils.db_utils import init_db
from backend.utils.mongo_logger import mongo_logger


load_dotenv()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
graph_app = create_graph()

# --- INPUT MODELS ---
class ChatRequest(BaseModel):
    message: str
    provider: str = "openai"
    thread_id: str
    use_correction: bool = False 
    require_review: bool = False
    experiment_phase: int = 2
    question_id: int = 1
    run_number: int = 1 

class ApprovalRequest(BaseModel):
    thread_id: str
    action: str
    modified_sql: Optional[str] = None

# --- HELPER FUNCTIONS ---
def serialize_item(item):
    if isinstance(item, pd.DataFrame):
        if item.empty: return "Keine Daten."
        # Bereinige das DataFrame von NaN/NaT bevor es zum Dict wird
        clean_df = item.where(pd.notnull(item), None)
        return clean_df.head(20).astype(str).to_dict(orient='records')
    elif isinstance(item, (pd.Series, pd.Index)):
        # Bereinige auch Series
        clean_series = item.where(pd.notnull(item), None)
        return clean_series.head(20).astype(str).tolist()
    elif isinstance(item, float):
        # Fange unendliche oder NaN Floats ab
        if math.isnan(item) or math.isinf(item):
            return None
    elif isinstance(item, list):
        # Rekursive Bereinigung für Listen
        return [serialize_item(x) for x in item]
    elif isinstance(item, dict):
        # Rekursive Bereinigung für Dictionaries
        return {k: serialize_item(v) for k, v in item.items()}
    return item

def run_and_trace_graph(inputs, config):
    trace = []
    for event in graph_app.stream(inputs, config=config, stream_mode="updates"):
        for node_name, node_output in event.items():
            trace_entry = {
                "node": node_name,
            }
            keys_to_track = [
                "sql_query", "sql_valid", "sql_feedback", "sql_retry_count",
                "python_code", "python_valid", "python_feedback", "python_retry_count",
                "strategy", "is_feasible"
            ]
            for key in keys_to_track:
                if key in node_output:
                    trace_entry[key] = node_output[key]
            
            trace.append(trace_entry)
            
    snapshot = graph_app.get_state(config)
    return snapshot, trace

def prepare_final_response(state, thread_id, inputs, start_time, trace, status="COMPLETED"):
    duration = time.time() - start_time
    mongo_logger.log_interaction(
        thread_id=thread_id, 
        inputs=inputs, 
        final_state=state, 
        duration_sec=duration, 
        trace=trace, 
        status=status
    )
    return {
        "status": "completed",
        "answer": state.get("final_answer"),
        "steps": {
            "sql": state.get("sql_query"),
            "sql_result": serialize_item(state.get("sql_result")),
            "code": state.get("python_code"),
            "analysis": serialize_item(state.get("python_result")),
            "image": state.get("python_image") 
        }
    }

def handle_error(e, thread_id, inputs, start_time):
    import traceback
    traceback.print_exc()
    duration = time.time() - start_time
    mongo_logger.log_interaction(
        thread_id=thread_id, inputs=inputs, final_state={}, 
        duration_sec=duration, trace=[], error=str(e), status="ERROR"
    )
    raise HTTPException(status_code=500, detail=str(e))

# --- ENDPOINT 1: Start Chat ---
@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    start_time = time.time()
    config = {"configurable": {"thread_id": req.thread_id}}
    
    inputs = {
        "question": req.message, 
        "provider": req.provider,
        "use_correction": req.use_correction,
        "require_review": req.require_review,
        "experiment_phase": req.experiment_phase,
        "question_id": req.question_id,
        "run_number": req.run_number
    }
    
    print(f"\n--- Start Run: {req.thread_id} | Provider: {req.provider} | Phase: {req.experiment_phase} | Frage: {req.question_id} | Durchlauf: {req.run_number} ---")
    
    try:
        snapshot, trace = run_and_trace_graph(inputs, config)
        
        if snapshot.next and 'human_review_node' in snapshot.next:
            print("-->  Pausiert für Human Review")
            mongo_logger.log_interaction(
                req.thread_id, inputs, snapshot.values, 
                time.time()-start_time, trace=trace, status="PAUSED_FOR_REVIEW"
            )
            return {
                "status": "review_required",
                "message": "Bitte SQL überprüfen.",
                "generated_sql": snapshot.values.get("sql_query", "")
            }
        
        return prepare_final_response(snapshot.values, req.thread_id, inputs, start_time, trace)

    except Exception as e:
        handle_error(e, req.thread_id, inputs, start_time)

# --- ENDPOINT 2: Human Approval ---
@app.post("/chat/approve")
async def approve_endpoint(req: ApprovalRequest):
    start_time = time.time()
    config = {"configurable": {"thread_id": req.thread_id}}
    
    print(f"\n--- Resume Run: {req.thread_id} | Action: {req.action} ---")
    
    try:
        snapshot = graph_app.get_state(config)
        if not snapshot.values:
            raise HTTPException(status_code=404, detail="Kein aktiver Chat gefunden.")
        
        original_sql = snapshot.values.get("sql_query", "")
        used_sql = original_sql 
        
        if req.action == "edit" and req.modified_sql:
            graph_app.update_state(config, {"sql_query": req.modified_sql})
            used_sql = req.modified_sql

        mongo_logger.log_hitl_action(req.thread_id, original_sql, used_sql, req.action)

        new_snapshot, trace = run_and_trace_graph(None, config)
        return prepare_final_response(new_snapshot.values, req.thread_id, {"question": "RESUME_AFTER_HITL"}, start_time, trace)

    except Exception as e:
        handle_error(e, req.thread_id, {"question": "RESUME_ERROR"}, start_time)

# --- STATIC FILES ---
base_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(base_dir)
frontend_path = os.path.join(root_dir, "frontend")
if not os.path.exists(frontend_path): frontend_path = "frontend"

if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)