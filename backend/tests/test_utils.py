import pandas as pd
import matplotlib.pyplot as plt
import pytest

from backend.utils.df_utils import ensure_dataframe
from backend.graph.nodes.utils import save_plot_to_base64

def test_ensure_dataframe_valid_list():
    """Testet, ob eine Liste von Dicts korrekt in ein DF gewandelt wird."""
    data = [{"col1": 1, "col2": 2}, {"col1": 3, "col2": 4}]
    df = ensure_dataframe(data)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert "col1" in df.columns

def test_ensure_dataframe_empty():
    """Testet leere Eingaben."""
    assert ensure_dataframe([]).empty
    assert ensure_dataframe(None).empty

def test_save_plot_to_base64():
    """Testet, ob ein Plot korrekt als Base64 String zurückkommt."""
    plt.figure()
    plt.plot([1, 2, 3], [1, 2, 3])
    
    result = save_plot_to_base64()
    
    assert isinstance(result, str)
    assert result.startswith("IMAGE_BASE64:")
    assert len(result) > 50