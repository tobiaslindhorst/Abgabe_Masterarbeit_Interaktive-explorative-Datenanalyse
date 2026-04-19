from langchain_core.prompts import ChatPromptTemplate
from backend.utils.db_utils import get_schema
from backend.graph.schemas import StrategyDecision
from backend.graph.prompts.prompt_strategey import AGENT_STRATEGY_PROMPT
from backend.utils.llm_factory import get_llm

def agent_strategy(state):
    print("--- Agent: Strategy ---")
    provider = state.get("provider", "openai")
    llm = get_llm(provider)
    schema = get_schema()
    
    structured_llm = llm.with_structured_output(StrategyDecision)
    prompt = ChatPromptTemplate.from_template(AGENT_STRATEGY_PROMPT)
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "question": state["standalone_question"],
        "schema": schema
    })
    
    print(f"--> Strategy: {result.strategy} ({result.reason})")
    return {"strategy": result.strategy}