from langchain_core.prompts import ChatPromptTemplate
from backend.graph.schemas import FinalResponse
from backend.graph.prompts.prompt_final_response import AGENT_FINAL_RESPONSE_PROMPT
from backend.utils.llm_factory import get_llm

def agent_final_response(state):
    print("--- Agent: Final Response ---")
    provider = state.get("provider", "openai")
    llm = get_llm(provider)

    python_res = state.get("python_result")
    python_img = state.get("python_image")
    sql_res = state.get("sql_result")
    
    final_data_source = ""

    if python_res:
        final_data_source = str(python_res)
        if python_img:
            final_data_source += "\n\n(SYSTEM HINWEIS: Eine Grafik/Plot wurde erfolgreich generiert und wird dem User direkt angezeigt. Beziehe dich in deiner Antwort darauf.)"
    else:
        final_data_source = f"Direktes SQL Ergebnis: {str(sql_res)}"

    structured_llm = llm.with_structured_output(FinalResponse)
    prompt = ChatPromptTemplate.from_template(AGENT_FINAL_RESPONSE_PROMPT)
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "original_question": state["question"],
        "standalone_question": state["standalone_question"],
        "result": final_data_source
    })
    
    answer_text = result.answer
    print(f"--> Final Answer generated: {answer_text[:50]}...")
    
    new_history_entry = f"User: {state['question']}\nAnalyst: {answer_text}"
    
    return {
        "final_answer": answer_text,
        "chat_history": [new_history_entry],
        "python_image": python_img 
    }