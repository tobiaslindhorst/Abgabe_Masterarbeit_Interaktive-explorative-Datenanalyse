import os
import certifi
import pandas as pd
from pymongo import MongoClient
from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = "berlin_accidents_db"

COLLECTION_NAME = "chat_logs_experiment2_3" 


def export_durations_and_retries():
    print(f"Abfrage der Daten aus {COLLECTION_NAME}...")
    client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    query = {
        "experiment_metadata.status": {"$in": ["COMPLETED", "ERROR"]}
    }
    
    logs = list(collection.find(query))
    
    extracted_data = []
    for log in logs:
        meta = log.get("experiment_metadata", {})
        artifacts = log.get("artifacts", {})
        trace = log.get("graph_trace", [])
        
        if "sql_retries" in artifacts or "python_retries" in artifacts:
            sql_retries = artifacts.get("sql_retries", 0)
            py_retries = artifacts.get("python_retries", 0)
        else:
            sql_attempts = len([s for s in trace if s.get("node") == "agent_sql_generation"])
            py_attempts = len([s for s in trace if s.get("node") in ["agent_python_generation", "agent_python"]])
            sql_retries = max(0, sql_attempts - 1)
            py_retries = max(0, py_attempts - 1)

        extracted_data.append({
            "Phase": meta.get("experiment_phase"),
            "Frage_ID": meta.get("question_id"),
            "Durchlauf": meta.get("run_number"),
            "Modell": meta.get("provider"),
            "Status": meta.get("status"),
            "Gesamt_Dauer_Sekunden": meta.get("duration_seconds", 0),
            "SQL_Retries": sql_retries,
            "Python_Retries": py_retries,
            "Thread_ID": meta.get("thread_id")
        })

    if not extracted_data:
        print("Keine passenden Daten gefunden.")
        return

    df = pd.DataFrame(extracted_data)
    df["Gesamt_Dauer_Sekunden"] = pd.to_numeric(df["Gesamt_Dauer_Sekunden"], errors="coerce").fillna(0)

    # ---Dauer addieren, Rest beibehalten ---
    df = df.groupby(["Phase", "Frage_ID", "Modell"], dropna=False).agg(
        Gesamt_Dauer_Sekunden=("Gesamt_Dauer_Sekunden", "sum"),
        Durchlauf=("Durchlauf", "first"),                      
        Status=("Status", "first"),                            
        SQL_Retries=("SQL_Retries", "first"),                  
        Python_Retries=("Python_Retries", "first"),            
        Thread_ID=("Thread_ID", "first")                       
    ).reset_index()

    # Sauber sortieren
    df = df.sort_values(by=["Phase", "Frage_ID"])

    # Dateiname
    output_file = f"durations_and_retries_{COLLECTION_NAME}.csv"
    df.to_csv(output_file, index=False, sep=";", decimal=",")
    
    print(f"Export abgeschlossen: {len(df)} Zeilen in '{output_file}' gespeichert.")

if __name__ == "__main__":
    export_durations_and_retries()