from langchain_core.prompts import ChatPromptTemplate
from backend.utils.db_utils import get_schema
from backend.graph.schemas import SQLValidation
from backend.graph.prompts.prompt_sql_validation import AGENT_SQL_VALIDATION_PROMPT
from backend.utils.llm_factory import get_llm

def agent_sql_validation(state):
    print("--- Agent: SQL Validation ---")
    provider = state.get("provider", "openai")
    llm = get_llm(provider)
    schema = get_schema()
    query = state["sql_query"]
    
    structured_llm = llm.with_structured_output(SQLValidation)
    prompt = ChatPromptTemplate.from_template(AGENT_SQL_VALIDATION_PROMPT)
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "query": query, 
        "schema": schema
    })
    
    print(f"--> SQL Validated: {'OK' if result.valid else 'INVALID'}")
    return {
        "sql_valid": result.valid, 
        "sql_feedback": result.feedback
    }