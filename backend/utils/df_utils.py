import pandas as pd
import io

def get_dataframe_profile(df: pd.DataFrame) -> str:
  
    if df.empty:
        return "Das DataFrame ist leer."

    buffer = io.StringIO()
    
    buffer.write(f"DataFrame Form: {df.shape[0]} Zeilen, {df.shape[1]} Spalten\n\n")
    buffer.write("SPALTEN DETAILS:\n")
    
    for col in df.columns:
        dtype = str(df[col].dtype)
        
        sample_values = df[col].dropna().unique()[:3].tolist()
        
        stats = ""
        if pd.api.types.is_numeric_dtype(df[col]):
            stats = f" | Min: {df[col].min()}, Max: {df[col].max()}"
            
        buffer.write(f"- '{col}' (Typ: {dtype}): Bsp: {sample_values}{stats}\n")
        
    return buffer.getvalue()

import pandas as pd

def ensure_dataframe(data):
    if isinstance(data, pd.DataFrame):
        return data
    if isinstance(data, list) and len(data) > 0:
        return pd.DataFrame(data)
    return pd.DataFrame() 