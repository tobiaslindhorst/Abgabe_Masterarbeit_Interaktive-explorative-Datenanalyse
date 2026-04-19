import pandas as pd
from langchain_core.prompts import ChatPromptTemplate

from backend.utils.df_utils import get_dataframe_profile, ensure_dataframe
from backend.utils.llm_factory import get_llm
from backend.graph.schemas import PythonCode
from backend.graph.prompts.prompt_python_generation import AGENT_PYTHON_PROMPT

def agent_python_generation(state):
    retries = state.get('python_retry_count', 0)
    print(f"--> [PYTHON GEN] Versuch {retries + 1}")
    
    provider = state.get("provider", "openai")
    llm = get_llm(provider)
    
    data_raw = state["sql_result"]
    df = ensure_dataframe(data_raw)
    
    data_info = ""
    if not df.empty:
        try:
            data_info = get_dataframe_profile(df)
        except Exception as e:
            data_info = f"Fehler beim Profiling: {e}"
    else:
        data_info = "Das DataFrame `df` ist leer (0 Zeilen)."

    # Feedback aus vorherigem Fehlversuch holen (Wichtig für die Schleife!)
    feedback_text = ""
    if not state.get("python_valid", True):
        feedback_text = f"\nFEHLER BEIM LETZTEN CODE-VERSUCH:\n{state.get('python_feedback')}\nBitte korrigiere den Fehler im Code."

    structured_llm = llm.with_structured_output(PythonCode)
    prompt = ChatPromptTemplate.from_template(AGENT_PYTHON_PROMPT)
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "data_info": data_info, 
        "question": state["standalone_question"],
        "feedback": feedback_text
    })
    
    return {
        "python_code": result.code,
        "python_retry_count": retries + 1,
        "trace": [{
            "step": "PYTHON_GENERATION",
            "agent": "Data Scientist (LLM)",
            "action": "Python Code erstellt",
            "content": result.code,
            "retry_attempt": retries + 1
        }]
    }