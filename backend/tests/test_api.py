import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from backend.main import app

client = TestClient(app)

@pytest.fixture
def mock_graph():
    with patch("backend.main.graph_app") as mock:
        yield mock

def test_chat_endpoint_hitl_pause(mock_graph):
    mock_graph.invoke.return_value = {} 
    
    mock_snapshot = MagicMock()
    mock_snapshot.next = ("human_review_node",) 
    mock_snapshot.values = {"sql_query": "SELECT * FROM test"}
    
    mock_graph.get_state.return_value = mock_snapshot
    
    response = client.post("/chat", json={
        "message": "Test Frage",
        "thread_id": "123",
        "provider": "openai",
        "require_review": True 
    })
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["status"] == "review_required"
    assert data["generated_sql"] == "SELECT * FROM test"

def test_approve_endpoint_resume(mock_graph):
    mock_snapshot = MagicMock()
    mock_snapshot.values = {"sql_query": "SELECT * FROM test"}
    mock_graph.get_state.return_value = mock_snapshot
    
    mock_graph.invoke.return_value = {
        "final_answer": "Das ist das Ergebnis.",
        "sql_query": "SELECT * FROM test",
        "sql_result": [{"id": 1}],
        "python_code": None,
        "python_result": None,
        "python_image": None
    }
    
    response = client.post("/chat/approve", json={
        "thread_id": "123",
        "action": "approve"
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"

def test_approve_endpoint_edit(mock_graph):
    mock_snapshot = MagicMock()
    mock_snapshot.values = {"sql_query": "SELECT * FROM old"}
    mock_graph.get_state.return_value = mock_snapshot
    
    mock_graph.invoke.return_value = {"final_answer": "Done"}
    
    response = client.post("/chat/approve", json={
        "thread_id": "123",
        "action": "edit",
        "modified_sql": "SELECT * FROM new"
    })
    
    assert response.status_code == 200
    
    call_args = mock_graph.update_state.call_args
    assert call_args is not None
    assert call_args[0][1]["sql_query"] == "SELECT * FROM new"