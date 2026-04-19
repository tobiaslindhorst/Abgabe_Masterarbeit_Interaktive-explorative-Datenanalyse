from typing import TypedDict, Annotated, List, Any, Optional 
import operator

class AgentState(TypedDict):
    chat_history: Annotated[List[str], operator.add]
    question: str
    standalone_question: str
    strategy: str
    
    provider: str
    use_correction: bool  
    require_review: bool
    schema: str
    is_feasible: bool
    feasibility_reason: str
    
    sql_query: str
    sql_valid: bool
    sql_feedback: str
    sql_retry_count: int      
    sql_result: Any
    
    python_code: str
    python_valid: bool    
    python_feedback: str  
    python_retry_count: int
    python_result: str
    python_image: Optional[str] 
    
    final_answer: str
    
    trace: Annotated[List[dict], operator.add]