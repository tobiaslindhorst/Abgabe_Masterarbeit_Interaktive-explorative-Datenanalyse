from langchain_core.prompts import ChatPromptTemplate
from backend.utils.db_utils import get_schema
from backend.graph.schemas import FeasibilityCheck
from backend.graph.prompts.prompt_possible import AGENT_POSSIBLE_PROMPT
from backend.utils.llm_factory import get_llm

def agent_possible(state):
    print("--- Agent: Feasibility Check ---")
    provider = state.get("provider", "openai")
    llm = get_llm(provider)
    schema = get_schema()
    
    structured_llm = llm.with_structured_output(FeasibilityCheck)
    prompt = ChatPromptTemplate.from_template(AGENT_POSSIBLE_PROMPT)
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "question": state["standalone_question"],
        "schema": schema
    })
    
    print(f"--> Feasibility: {result.is_feasible} ({result.reason})")
    return {
        "is_feasible": result.is_feasible, 
        "feasibility_reason": result.reason
    }