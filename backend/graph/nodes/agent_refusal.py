def agent_refusal(state):
    print("--- Agent: Refusal ---")
    reason = state.get("feasibility_reason", "Anfrage nicht durch Daten deckbar.")
    return {
        "final_answer": f"Ich kann diese Frage leider nicht beantworten. Grund: {reason}",
        "sql_query": None,
        "python_code": None
    }