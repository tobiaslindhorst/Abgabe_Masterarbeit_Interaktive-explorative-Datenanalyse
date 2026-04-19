import sqlite3
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "../data/database.db")
CSV_PATH = os.path.join(BASE_DIR, "../data/berlin_accidents_2020_2021.csv")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='accidents'")
    exists = cursor.fetchone()[0]
    
    if exists == 0:
        print("--- Initialisiere Datenbank ---")
        if os.path.exists(CSV_PATH):
            print(f"Lade Daten aus {CSV_PATH}...")
            try:
                df = pd.read_csv(CSV_PATH, sep=None, engine='python') 
                df.columns = [c.strip().upper() for c in df.columns]
                
                df.to_sql('accidents', conn, if_exists='replace', index=False)
                print(f"Erfolg! {len(df)} Zeilen in Tabelle 'accidents' geladen.")
            except Exception as e:
                print(f"Fehler beim Laden der CSV: {e}")
        else:
            print(f"WARNUNG: Datei {CSV_PATH} nicht gefunden. Datenbank ist leer.")
    else:
        print("Datenbank bereits initialisiert.")
        
    conn.close()

def get_schema():
    conn = sqlite3.connect(DB_PATH)
    try:
        schema = pd.read_sql("SELECT sql FROM sqlite_master WHERE type='table' AND name='accidents'", conn)
        if not schema.empty:
            return schema.iloc[0,0]
        return "Keine Tabelle 'accidents' gefunden."
    except:
        return ""
    finally:
        conn.close()

def run_query(query):
    conn = sqlite3.connect(DB_PATH)
    try:
        clean_query = query.strip().lower()
        if not (clean_query.startswith("select") or clean_query.startswith("with")):
            return "Fehler: Nur SELECT oder WITH Abfragen erlaubt (kein INSERT/DROP/DELETE)."
        # ----------------------
            
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        conn.close()
        return f"SQL Error: {str(e)}"