import pytest
from backend.graph.nodes.tool_python_execution import tool_python_execution

def test_python_tool_simple_calculation():
    """Testet einfache Berechnung ohne Imports."""
    state = {
        "python_code": "print(1 + 1)",
        "sql_result": []
    }
    result = tool_python_execution(state)
    assert result["python_result"].strip() == "2"
    assert result["python_image"] is None

def test_python_tool_with_pandas_and_io():
    """Testet den Namespace-Fix: IO und Pandas Verfügbarkeit."""
    code = """
import io
df_info = df.shape
print(f"Shape: {df_info}")
buffer = io.StringIO()
print("IO works")
"""
    sql_data = [{"id": 1, "val": 10}, {"id": 2, "val": 20}]
    
    state = {
        "python_code": code,
        "sql_result": sql_data
    }
    
    result = tool_python_execution(state)
    
    assert "Fehler" not in result["python_result"]
    assert "Shape: (2, 2)" in result["python_result"]
    assert "IO works" in result["python_result"]

def test_python_tool_plotting():
    """Testet die Bildgenerierung."""
    code = """
import matplotlib.pyplot as plt
plt.plot([1,2],[1,2])
print(save_plot())
"""
    state = {
        "python_code": code,
        "sql_result": []
    }
    
    result = tool_python_execution(state)
    
    assert "Fehler" not in result["python_result"]
    assert result["python_image"] is not None
    assert len(result["python_image"]) > 100