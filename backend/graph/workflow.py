from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from backend.graph.state import AgentState

from backend.graph.nodes import (
    agent_question,
    agent_possible,
    agent_strategy,
    agent_sql_generation,
    agent_sql_validation,
    agent_python_generation, 
    agent_python_validation, 
    agent_final_response,
    agent_refusal,
    tool_sql_execution,    
    tool_python_execution 
)

# --- Routen ---

def human_review_node(state):
    print("--- Human Review ---")
    return {}

def route_feasibility_strat(state):
    if state["is_feasible"]:
        return "agent_strategy"
    else:
        return "agent_refusal"

# NEU: Router nach der SQL-Generierung
def route_after_sql_generation(state):
    # Wenn Self-Correction aktiv ist, validiere das SQL erst per LLM
    if state.get("use_correction", True):
        return "agent_sql_validation"
    # Wenn deaktiviert, überspringe Validierung und gehe direkt zu Review/Ausführung
    else:
        if state.get("require_review", False):
            return "human_review_node"
        else:
            return "tool_sql_execution"

def route_sql_validation(state):
    # Wenn SQL per LLM als valide eingestuft wurde
    if state.get("sql_valid", True):
        if state.get("require_review", False):
            return "human_review_node"
        else:
            return "tool_sql_execution"
            
    # Wenn SQL laut LLM invalide ist und wir reparieren dürfen
    if state.get("use_correction", True) and state.get("sql_retry_count", 0) < 3:
        return "agent_sql_generation"
    else:
        return "agent_refusal"

def route_after_sql_exec(state):
    # Wenn die SQL Ausführung (Tool) fehlschlägt, Schleife prüfen
    if not state.get("sql_valid", True):
        if state.get("use_correction", True) and state.get("sql_retry_count", 0) < 3:
            return "agent_sql_generation"
        else:
            return "agent_refusal"
    
    # Wenn SQL erfolgreich war, je nach Strategie weiter
    strat = state.get("strategy", "sql_aggregation")
    if strat == "python_analysis":
        return "agent_python_generation"
    else:
        return "agent_final_response"

# NEU: Router nach der Python-Generierung
def route_after_python_generation(state):
    # Wenn Self-Correction aktiv ist, validiere den Code erst per LLM
    if state.get("use_correction", True):
        return "agent_python_validation"
    # Wenn deaktiviert, überspringe Validierung und führe Code direkt aus
    else:
        return "tool_python_execution"

def route_python_validation(state):
    # Wenn der Python-Code laut LLM valide ist
    if state.get("python_valid", True):
        return "tool_python_execution"
    
    # Wenn laut LLM invalide, repariere wenn erlaubt
    if state.get("use_correction", True) and state.get("python_retry_count", 0) < 3:
        return "agent_python_generation"
    else:
        return "agent_final_response"

def route_after_python_exec(state):
    # Wenn die tatsächliche Ausführung erfolgreich war
    if state.get("python_valid", True):
        return "agent_final_response"
    
    # Wenn die Ausführung fehlgeschlagen ist (Exception)
    if state.get("use_correction", True) and state.get("python_retry_count", 0) < 3:
        return "agent_python_generation"
    
    return "agent_final_response"


# --- Graph ---

def create_graph():
    memory = MemorySaver()
    workflow = StateGraph(AgentState)

    # Nodes
    workflow.add_node("agent_question", agent_question)
    workflow.add_node("agent_possible", agent_possible)
    workflow.add_node("agent_strategy", agent_strategy)
    workflow.add_node("agent_refusal", agent_refusal)
    
    workflow.add_node("agent_sql_generation", agent_sql_generation)
    workflow.add_node("agent_sql_validation", agent_sql_validation)
    workflow.add_node("human_review_node", human_review_node)
    workflow.add_node("tool_sql_execution", tool_sql_execution)
    
    workflow.add_node("agent_python_generation", agent_python_generation)
    workflow.add_node("agent_python_validation", agent_python_validation)
    workflow.add_node("tool_python_execution", tool_python_execution)
    workflow.add_node("agent_final_response", agent_final_response)

    # Edges & Routing
    workflow.set_entry_point("agent_question")
    
    workflow.add_edge("agent_question", "agent_possible")
    workflow.add_conditional_edges(
        "agent_possible", 
        route_feasibility_strat, 
        {
            "agent_strategy": "agent_strategy", 
            "agent_refusal": "agent_refusal"
        }
    )
    
    workflow.add_edge("agent_strategy", "agent_sql_generation")
    
    # ANGEPASST: Statische Kante ersetzt durch dynamischen Router
    workflow.add_conditional_edges("agent_sql_generation", route_after_sql_generation, {
        "agent_sql_validation": "agent_sql_validation",
        "human_review_node": "human_review_node",
        "tool_sql_execution": "tool_sql_execution"
    })

    workflow.add_conditional_edges("agent_sql_validation", route_sql_validation, {
        "human_review_node": "human_review_node",     
        "tool_sql_execution": "tool_sql_execution", 
        "agent_sql_generation": "agent_sql_generation",
        "agent_refusal": "agent_refusal"
    })
    
    workflow.add_edge("human_review_node", "tool_sql_execution")
    
    workflow.add_conditional_edges(
        "tool_sql_execution", 
        route_after_sql_exec, 
        {
            "agent_python_generation": "agent_python_generation", 
            "agent_final_response": "agent_final_response", 
            "agent_sql_generation": "agent_sql_generation",
            "agent_refusal": "agent_refusal"
        }
    )
    
    # ANGEPASST: Statische Kante ersetzt durch dynamischen Router
    workflow.add_conditional_edges("agent_python_generation", route_after_python_generation, {
        "agent_python_validation": "agent_python_validation",
        "tool_python_execution": "tool_python_execution"
    })
    
    workflow.add_conditional_edges("agent_python_validation", route_python_validation, {
        "tool_python_execution": "tool_python_execution",
        "agent_python_generation": "agent_python_generation",
        "agent_final_response": "agent_final_response"
    })
    
    workflow.add_conditional_edges("tool_python_execution", route_after_python_exec, {
        "agent_python_generation": "agent_python_generation",
        "agent_final_response": "agent_final_response"
    })
    
    workflow.add_edge("agent_final_response", END)
    workflow.add_edge("agent_refusal", END)

    return workflow.compile(
        checkpointer=memory,
        interrupt_before=["human_review_node"]
    )