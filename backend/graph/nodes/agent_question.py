from langchain_core.prompts import ChatPromptTemplate
from backend.graph.schemas import StandaloneQuestion
from backend.graph.prompts.prompt_question import AGENT_QUESTION_PROMPT
from backend.utils.llm_factory import get_llm

def agent_question(state):
    print("--- Agent: Question Contextualizer ---")
    provider = state.get("provider", "openai")
    llm = get_llm(provider)
    
    question = state["question"]
    history = state.get("chat_history", [])
    
    if not history:
        return {"standalone_question": question}

    # Extrahiere die letzte Nutzerfrage aus dem Chatverlauf
    last_entry = history[-1]
    previous_question = "Unbekannt"
    
    if last_entry.startswith("User: "):
        # Normaler Chat-Turn: "User: <Frage>\nAnalyst: <Antwort>"
        previous_question = last_entry.split("\nAnalyst:")[0].replace("User: ", "").strip()
    elif "User: " in last_entry:
        # Rückfragen-Turn (HitL): "Analyst: <Rückfrage>\nUser: <Antwort>"
        previous_question = last_entry.split("User: ")[-1].strip()

    structured_llm = llm.with_structured_output(StandaloneQuestion)
    prompt = ChatPromptTemplate.from_template(AGENT_QUESTION_PROMPT)
    chain = prompt | structured_llm
    
    # Historie für das LLM als lesbaren String formatieren
    history_text = "\n\n".join(history)
    
    result = chain.invoke({
        "chat_history": history_text, 
        "previous_question": previous_question,
        "question": question
    })
    
    print(f"  -> Vorherige Frage erkannt: '{previous_question}'")
    print(f"  -> Standalone Question: '{result.standalone_question}'")
    
    return {"standalone_question": result.standalone_question}