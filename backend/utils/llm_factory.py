import os
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()

def get_llm(provider):
    if provider == "gemini":
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY nicht in .env gefunden!")
            
        return ChatGoogleGenerativeAI(
            model="gemini-3-pro-preview",
            google_api_key=api_key,
            temperature=0
        )       
    elif provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY nicht in .env gefunden!")
            
        return ChatOpenAI(
            model="gpt-5.4-mini",
            api_key=api_key,
            temperature=0
        )
        
    else:
        raise ValueError(f"Unbekannter LLM Provider: '{provider}'. Erlaubt sind: 'openai', 'gemini'.")