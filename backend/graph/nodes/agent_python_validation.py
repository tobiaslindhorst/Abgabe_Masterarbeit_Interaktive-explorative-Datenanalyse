from langchain_core.prompts import ChatPromptTemplate
from backend.graph.schemas import PythonValidation
from backend.graph.prompts.prompt_python_validation import AGENT_PYTHON_VALIDATION_PROMPT
from backend.utils.llm_factory import get_llm
from backend.utils.df_utils import get_dataframe_profile, ensure_dataframe

def agent_python_validation(state):
    print("--- Agent: Python Validation ---")
    provider = state.get("provider", "openai")
    llm = get_llm(provider)
    code = state["python_code"]
    question = state["standalone_question"]

    data_raw = state.get("sql_result")
    df = ensure_dataframe(data_raw)
    
    if not df.empty:
        try:
            data_info = get_dataframe_profile(df)
        except Exception as e:
            data_info = f"Fehler beim Profiling: {e}"
    else:
        data_info = "Das DataFrame `df` ist leer (0 Zeilen)."

    structured_llm = llm.with_structured_output(PythonValidation)
    prompt = ChatPromptTemplate.from_template(AGENT_PYTHON_VALIDATION_PROMPT)
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "code": code,
        "question": question,
        "data_info": data_info
    })
    
    print(f"--> Python Validated: {'OK' if result.valid else 'INVALID'} ({result.feedback})")
    
    return {
        "python_valid": result.valid,
        "python_feedback": result.feedback
    }