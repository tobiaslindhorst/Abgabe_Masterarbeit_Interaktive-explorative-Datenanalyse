AGENT_SQL_VALIDATION_PROMPT = """Du bist ein SQL-Reviewer (SQLite). Überprüfe diesen Code auf Fehler.

Schema:
{schema}

Query:
{query}

Ist die Query syntaktisch korrekt und sinnvoll für das Schema?
Antworte NUR mit "VALID" oder "INVALID: <Begründung>".
"""