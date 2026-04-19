from langchain_core.prompts import ChatPromptTemplate
from backend.utils.db_utils import get_schema
from backend.graph.schemas import SQLQuery
from backend.graph.prompts.prompt_sql_generation import AGENT_SQL_GENERATION_PROMPT
from backend.utils.llm_factory import get_llm

def agent_sql_generation(state):
    print(f"--> [SQL GEN] Versuch {state.get('sql_retry_count', 0) + 1}")
    provider = state.get("provider", "openai")
    llm = get_llm(provider)
    schema = get_schema()
    
    feedback_text = state.get("sql_feedback", "")
    if not state.get("sql_valid", True):
        feedback_text += " Die vorherige Query war syntaktisch inkorrekt oder verboten."
    
    structured_llm = llm.with_structured_output(SQLQuery)
    prompt = ChatPromptTemplate.from_template(AGENT_SQL_GENERATION_PROMPT)
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "schema": schema, 
        "question": state["standalone_question"], 
        "strategy": state.get("strategy", "sql_aggregation"),
        "feedback": feedback_text
    })
    
    return {
        "sql_query": result.query, 
        "sql_retry_count": state.get("sql_retry_count", 0) + 1
    }