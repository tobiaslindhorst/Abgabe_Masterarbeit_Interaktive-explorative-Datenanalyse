import os
import certifi
from pymongo import MongoClient
from datetime import datetime
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = "berlin_accidents_db"
COLLECTION_NAME = "chat_logs_experiment4_1"

class MongoLogger:
    def __init__(self):
        if not MONGO_URI:
            self.collection = None
            return
        try:
            self.client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
            self.db = self.client[DB_NAME]
            self.collection = self.db[COLLECTION_NAME]
            print(f"Verbunden mit MongoDB Atlas: {DB_NAME}.{COLLECTION_NAME}")
        except Exception as e:
            print(f"Fehler bei MongoDB Verbindung: {e}")
            self.collection = None

    def _sanitize(self, data):
        if isinstance(data, pd.DataFrame):
            if data.empty: return "Empty DataFrame"
            return data.head(50).to_dict(orient='records')
        elif isinstance(data, dict):
            return {k: self._sanitize(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._sanitize(v) for v in data]
        elif hasattr(data, "dict"): 
            return data.dict()
        return data

    def log_interaction(self, thread_id, inputs, final_state, duration_sec, trace, error=None, status="COMPLETED"):
        if self.collection is None: return

        has_image = final_state.get("python_image") is not None
        image_id = f"fig_{thread_id}_{int(datetime.now().timestamp())}" if has_image else None

        log_entry = {
            "experiment_metadata": {
                "thread_id": thread_id,
                "experiment_phase": inputs.get("experiment_phase", 1),
                "question_id": inputs.get("question_id", 0),
                "run_number": inputs.get("run_number", 1), # NEU
                "provider": inputs.get("provider", "unknown"),
                "settings": {
                    "use_correction": inputs.get("use_correction", True),
                    "require_review": inputs.get("require_review", False)
                },
                "duration_seconds": round(duration_sec, 2),
                "status": status 
            },
            
            "input": {
                "prompt": inputs.get("question"),
                "standalone": final_state.get("standalone_question")
            },
            "graph_trace": trace,
            "artifacts": {
                "strategy": final_state.get("strategy"),
                "sql": final_state.get("sql_query"),
                "sql_valid": final_state.get("sql_valid"),
                "sql_retries": final_state.get("sql_retry_count", 0),          # NEU
                "python_code": final_state.get("python_code"),
                "python_valid": final_state.get("python_valid", True),         # NEU
                "python_retries": final_state.get("python_retry_count", 0),    # NEU
                "python_output": final_state.get("python_result"),
                "has_image": has_image,
                "image_id": image_id,
                "image_base64": final_state.get("python_image") 
            },
            "final_output": final_state.get("final_answer"),
            "error_details": str(error) if error else None,
            "full_state_dump": self._sanitize(final_state)
        }
        
        try:
            self.collection.insert_one(log_entry)
            print(f"Experiment geloggt (Status: {status})")
        except Exception as e:
            print(f"Log Error: {e}")

    def log_hitl_action(self, thread_id, original_sql, new_sql, action_type):
        if self.collection is None: return

        entry = {
            "timestamp": datetime.now(),
            "thread_id": thread_id,
            "event_type": "HITL_DECISION",
            "action": action_type,
            "original_sql": original_sql,
            "final_sql": new_sql,
            "was_modified": (original_sql != new_sql)
        }
        try:
            self.collection.insert_one(entry)
            print(f"HITL Entscheidung geloggt: {action_type}")
        except Exception as e:
            print(f"Log Error: {e}")

mongo_logger = MongoLogger()