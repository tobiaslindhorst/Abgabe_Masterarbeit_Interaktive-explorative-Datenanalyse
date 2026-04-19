import sys
import io
import pandas as pd
import matplotlib.pyplot as plt

from backend.utils.df_utils import ensure_dataframe
from backend.graph.nodes.utils import save_plot_to_base64

def tool_python_execution(state):
    print("--- Tool: Python Execution ---")
    
    code = state["python_code"]
    data_raw = state["sql_result"]
    
    
    df = ensure_dataframe(data_raw)
    
    output_buffer = io.StringIO()
    image_data = None 

    try:
        old_stdout = sys.stdout
        sys.stdout = output_buffer
        
        exec_globals = {
            "df": df, 
            "pd": pd, 
            "plt": plt,
            "io": io,
            "save_plot": save_plot_to_base64
        }
        exec(code, exec_globals, exec_globals)
        
        sys.stdout = old_stdout
        raw_output = output_buffer.getvalue()
        

        clean_output = []
        for line in raw_output.split('\n'):
            if "IMAGE_BASE64:" in line:
                image_data = line.replace("IMAGE_BASE64:", "").strip()
                clean_output.append("[Grafik generiert]")
            else:
                clean_output.append(line)
        
        final_text = "\n".join(clean_output).strip()
        if not final_text: 
            final_text = "Code erfolgreich ausgeführt (kein Text-Output)."
            
        return {
            "python_result": final_text, 
            "python_image": image_data,
            "python_valid": True,          # NEU: Erfolgs-Signal
            "python_feedback": ""          # NEU
        }

    except Exception as e:
        sys.stdout = sys.__stdout__ 
        error_msg = str(e)
        print(f"    -> Python Error: {error_msg}")
        return {
            "python_result": f"Fehler bei der Code-Ausführung: {error_msg}", 
            "python_image": None,
            "python_valid": False,         # NEU: Löst Loop aus
            "python_feedback": error_msg   # NEU: Geht zurück ins LLM
        }