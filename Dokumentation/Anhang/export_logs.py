import os
import base64
import certifi
import unicodedata
import pandas as pd
from pymongo import MongoClient
from dotenv import load_dotenv
from pathlib import Path


SCRIPT_DIR = Path(__file__).parent
env_path = Path(__file__).parent.parent.parent/ ".env"

load_dotenv(dotenv_path="backend/.env")

BASE_EXPORT_DIR = SCRIPT_DIR / "export_logs_latex"
BASE_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

# Datenbank-Konfiguration
MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = "berlin_accidents_db"
COLLECTION_NAME = "chat_logs_experiment3_3" 

def escape_latex(text: str) -> str:
    if not isinstance(text, str): return str(text)
    text = unicodedata.normalize('NFKC', text)
    text = text.replace('„', '').replace('“', '').replace('”', '').replace('"', '')
    text = text.replace('’', "'").replace('‘', "'")
    text = text.replace('\\', r'\textbackslash{}')
    chars = {
        '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#',
        '_': r'\_', '{': r'\{', '}': r'\}',
        '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'
    }
    for char, replacement in chars.items():
        text = text.replace(char, replacement)
    return text

def format_trace_table(trace_data: list) -> str:
    if not trace_data: return "Kein Trace vorhanden."
    rows = []
    for idx, step in enumerate(trace_data):
        node_name = f"\\texttt{{{escape_latex(step.get('node', 'unknown'))}}}"
        standard_info = []
        if 'is_feasible' in step: standard_info.append(f"Feasible: {step['is_feasible']}")
        if 'strategy' in step: standard_info.append(f"Strategie: {step['strategy']}")
        
        sql_retry = step.get('sql_retry_count', step.get('retry_count'))
        if sql_retry is not None: standard_info.append(f"SQL Retry: {sql_retry}")
        if 'python_retry_count' in step: standard_info.append(f"Py Retry: {step['python_retry_count']}")
        if 'sql_valid' in step: standard_info.append(f"SQL Valid: {step['sql_valid']}")
        if 'python_valid' in step: standard_info.append(f"Py Valid: {step['python_valid']}")
        
        detail_str = escape_latex(", ".join(standard_info)) if standard_info else "-"
        rows.append(f"        {idx+1} & {node_name} & {detail_str} \\\\")
        
    row_strings = "\n".join(rows) 
    return f"""\\begin{{longtable}}{{@{{}} l l p{{10cm}} @{{}}}}
    \\toprule
    \\textbf{{Schritt}} & \\textbf{{Node}} & \\textbf{{Metadaten / Status}} \\\\
    \\midrule
    \\endfirsthead
    \\toprule
    \\textbf{{Schritt}} & \\textbf{{Node}} & \\textbf{{Metadaten / Status}} \\\\
    \\midrule
    \\endhead
    \\bottomrule
    \\endfoot
{row_strings}
\\end{{longtable}}"""

def export_experiments():
    print(f"Verbinde mit MongoDB: {DB_NAME}.{COLLECTION_NAME}...")
    try:
        if not MONGO_URI:
            raise ValueError("MONGO_URI konnte nicht aus der .env geladen werden. Pfad prüfen!")
            
        client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]
    except Exception as e:
        print(f"Fehler bei der Verbindung: {e}")
        return

    logs = list(collection.find({"experiment_metadata.status": {"$in": ["COMPLETED", "ERROR"]}}))
    print(f"{len(logs)} Experimente gefunden. Starte Export nach '{BASE_EXPORT_DIR}'...")

    grouped_logs = {}
    for log in logs:
        meta = log.get('experiment_metadata', {})
        phase = meta.get('experiment_phase', 1)
        run = meta.get('run_number', 1)
        group_key = (phase, run)
        if group_key not in grouped_logs:
            grouped_logs[group_key] = []
        grouped_logs[group_key].append(log)

    for (phase, run), group in grouped_logs.items():
        exp_dir_name = f"Experiment{phase}_{run}"
        export_dir = BASE_EXPORT_DIR / exp_dir_name
        img_dir = export_dir / "images"
        
        export_dir.mkdir(parents=True, exist_ok=True)
        img_dir.mkdir(parents=True, exist_ok=True)
        
        main_tex_filename = f"experiment{phase}_{run}.tex"
        main_tex_content = f"% Hauptdatei fuer den Anhang - {exp_dir_name}\n\\section{{Experiment-Protokolle: Phase {phase}, Durchlauf {run}}}\n\\label{{sec:phase{phase}_run{run}}}\n\n"
        
        group.sort(key=lambda x: x.get('experiment_metadata', {}).get('question_id', 0))
        question_counter = {}

        for log in group:
            meta = log.get('experiment_metadata', {})
            exp_id = meta.get('thread_id', 'unknown')
            q_id = meta.get('question_id', 'N/A')
            artifacts = log.get('artifacts', {})
            trace = log.get('graph_trace', [])
            
            question_counter[q_id] = question_counter.get(q_id, 0) + 1
            attempt = question_counter[q_id]
            
            phase_val = meta.get('experiment_phase', 'N/A')
            run_val = meta.get('run_number', 'N/A')
            
            image_tex = ""
            if artifacts.get('has_image') and artifacts.get('image_base64'):
                img_filename = f"{artifacts['image_id']}_v{attempt}.png"
                with open(img_dir / img_filename, "wb") as fh:
                    fh.write(base64.b64decode(artifacts['image_base64']))
                

                latex_img_path = f"export_dateien/{exp_dir_name}/images/{img_filename}"
                image_tex = f"\n\\vspace{{1em}}\n\\begin{{figure}}[h!]\n    \\centering\n    \\includegraphics[width=0.8\\textwidth]{{{latex_img_path}}}\n    \\caption[]{{Visualisierung Experiment {phase_val} - Frage {q_id} - Durchlauf {run_val} (Versuch {attempt})}}\n    \\label{{fig:exp{phase_val}_q{q_id}_run{run_val}_att{attempt}}}\n\\end{{figure}}\n"

            orig_q = escape_latex(log.get('input', dict()).get('prompt', 'N/A'))
            stan_q = escape_latex(log.get('input', dict()).get('standalone', 'N/A'))

            failed_attempts_tex = ""
            last_sql = ""
            last_py = ""
            for step in trace:
                if 'sql_query' in step: last_sql = step['sql_query']
                if 'python_code' in step: last_py = step['python_code']
                
                if step.get('sql_valid') is False:
                    failed_attempts_tex += f"\\textbf{{Fehlgeschlagenes SQL:}}\n\\begin{{lstlisting}}[language=SQL, breaklines=true, basicstyle=\\ttfamily\\scriptsize]\n{last_sql}\n\\end{{lstlisting}}\n"
                    failed_attempts_tex += f"\\textbf{{Feedback:}} \\textit{{{escape_latex(step.get('sql_feedback', ''))}}}\n\\vspace{{1em}}\n\n"
                    
                if step.get('python_valid') is False:
                    failed_attempts_tex += f"\\textbf{{Fehlgeschlagener Python-Code:}}\n\\begin{{lstlisting}}[language=Python, breaklines=true, basicstyle=\\ttfamily\\scriptsize]\n{last_py}\n\\end{{lstlisting}}\n"
                    failed_attempts_tex += f"\\textbf{{Feedback:}} \\textit{{{escape_latex(step.get('python_feedback', ''))}}}\n\\vspace{{1em}}\n\n"

            tex_content = f"""\\subsection{{Experiment {phase_val} - Frage {q_id} - Durchlauf {run_val} (Versuch {attempt})}}
\\label{{sec:exp{phase_val}_q{q_id}_run{run_val}_att{attempt}}}

\\noindent
\\begin{{tabular}}{{@{{}} l l | l l @{{}}}}
\\toprule
\\textbf{{Phase:}} & {phase_val} & \\textbf{{Dauer:}} & {meta.get('duration_seconds', 'N/A')} s \\\\
\\textbf{{Frage Nr.:}} & {q_id} & \\textbf{{Status:}} & {escape_latex(meta.get('status', 'N/A'))} \\\\
\\textbf{{Durchlauf:}} & {run_val} & \\textbf{{Selbstvalidierung aktiv:}} & {meta.get('settings', dict()).get('use_correction', 'N/A')} \\\\
\\textbf{{Versuch:}} & {attempt} & & \\\\
\\bottomrule
\\end{{tabular}}
\\vspace{{1em}}

\\noindent\\textbf{{Originalfrage:}} \\textit{{{orig_q}}} \\\\[0.5em]
\\noindent\\textbf{{Interpretierte Frage:}} \\textit{{{stan_q}}}

\\subsubsection*{{1. Agenten-Trace}}
{format_trace_table(trace)}
"""
            if failed_attempts_tex:
                tex_content += f"\n\\subsubsection*{{2. Fehlgeschlagene Validierungen (Self-Correction)}}\n{failed_attempts_tex}\n"
                tex_content += f"\\subsubsection*{{3. Finale Generierte Artefakte}}\n"
            else:
                tex_content += f"\n\\subsubsection*{{2. Generierte Artefakte}}\n"

            if artifacts.get('sql'): tex_content += f"\\textbf{{Generiertes SQL:}}\n\\begin{{lstlisting}}[language=SQL, breaklines=true, basicstyle=\\ttfamily\\scriptsize]\n{artifacts.get('sql')}\n\\end{{lstlisting}}\n"
            if artifacts.get('python_code'): tex_content += f"\\textbf{{Generierter Python Code:}}\n\\begin{{lstlisting}}[language=Python, breaklines=true, basicstyle=\\ttfamily\\scriptsize]\n{artifacts.get('python_code')}\n\\end{{lstlisting}}\n"
            if log.get('error_details') and log.get('error_details') != "None": tex_content += f"\\textbf{{Fehlermeldung:}}\n\\begin{{lstlisting}}[breaklines=true, basicstyle=\\ttfamily\\scriptsize]\n{log.get('error_details')}\n\\end{{lstlisting}}\n"
            if log.get('final_output'): tex_content += f"\\subsubsection*{{Resultat}}\n\\textbf{{Antwort des Agenten:}} \n\\vspace{{0.5em}}\n\\newline\n{escape_latex(log.get('final_output'))}\n"
            
            tex_content += image_tex + "\n\\clearpage\n"
            
            filename = f"exp_{int(q_id) if isinstance(q_id, int) else 0:03d}_v{attempt}_{exp_id[:8]}.tex"
            with open(export_dir / filename, "w", encoding="utf-8") as f: 
                f.write(tex_content)
            
            main_tex_content += f"\\input{{export_dateien/{exp_dir_name}/{filename}}}\n"

        with open(export_dir / main_tex_filename, "w", encoding="utf-8") as f: 
            f.write(main_tex_content)
            
        print(f"  -> Exportiert: {exp_dir_name} ({len(group)} Einträge)")

    print("\nAlle Exporte erfolgreich abgeschlossen!")

if __name__ == "__main__":
    export_experiments()