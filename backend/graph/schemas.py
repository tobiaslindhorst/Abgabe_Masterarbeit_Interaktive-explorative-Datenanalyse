from pydantic import BaseModel, Field
from typing import Literal, Optional

# Agent Question
class StandaloneQuestion(BaseModel):
    standalone_question: str = Field(
        description="Die umformulierte, eigenständige Frage, die ohne Chat-Historie verständlich ist."
    )
# Agent Possible
class FeasibilityCheck(BaseModel):
    is_feasible: bool = Field(
        description="True, wenn die Frage mit SQL-Daten und Python-Visualisierung beantwortbar ist."
    )
    reason: str = Field(
        description="Kurze Begründung für die Entscheidung."
    )
# Agent Strategy
class StrategyDecision(BaseModel):
    strategy: Literal["sql_aggregation", "python_analysis"] = Field(
        description="Wähle 'sql_aggregation' für einfache Zahlen/Listen. Wähle 'python_analysis' für Grafiken, Plots oder komplexe Statistik."
    )
    reason: str = Field(description="Warum diese Strategie gewählt wurde.")

# Agent SQL Generation
class SQLQuery(BaseModel):
    query: str = Field(description="Der generierte SQL-Code.")

# Agent SQL Validation
class SQLValidation(BaseModel):
    valid: bool = Field(description="True, wenn die Query sicher und syntaktisch korrekt ist.")
    feedback: str = Field(description="Leer lassen wenn valid, sonst Fehlerbeschreibung.")

# Agent Python Generation
class PythonCode(BaseModel):
    code: str = Field(description="Der ausführbare Python-Code (ohne Markdown-Backticks).")
    
# Agent Python Validation
class PythonValidation(BaseModel):
    valid: bool = Field(description="True, wenn der Python Code sicher, syntaktisch korrekt und zielführend ist.")
    feedback: str = Field(description="Leer lassen wenn valid, sonst eine konkrete Fehlerbeschreibung.")

# Agent Final Response
class FinalResponse(BaseModel):
    answer: str = Field(description="Die finale Antwort an den Nutzer in natürlicher Sprache.")