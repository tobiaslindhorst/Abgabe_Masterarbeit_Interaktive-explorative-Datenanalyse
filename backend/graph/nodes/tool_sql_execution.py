from backend.utils.db_utils import run_query
import pandas as pd 

def tool_sql_execution(state):
    print("--- Tool: SQL Execution ---")
    query = state["sql_query"]
    
    try:
        df = run_query(query)
        
        if isinstance(df, str) and (df.startswith("Fehler") or df.startswith("SQL Error")):
             return {"sql_valid": False, "sql_feedback": df, "sql_result": None}
        df_clean = df.where(pd.notnull(df), None)
        
        result_list = df_clean.to_dict(orient="records")
        return {"sql_result": result_list, "sql_valid": True}
        
    except Exception as e:
        return {"sql_valid": False, "sql_feedback": str(e), "sql_result": None}