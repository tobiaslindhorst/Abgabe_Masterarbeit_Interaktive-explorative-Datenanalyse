import io
import base64
import matplotlib
import matplotlib.pyplot as plt
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI


matplotlib.use('Agg')

def save_plot_to_base64():
    """Wird in den exec-Scope injiziert, um Plots abzufangen."""
    buf = io.BytesIO()
    try:
        plt.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        plt.close('all') 
        return f"IMAGE_BASE64:{img_str}"
    except Exception as e:
        return f"Fehler beim Speichern des Plots: {e}"