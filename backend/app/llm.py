import os 
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
# from os import path
# ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv()

def get_llm():
    model = os.getenv("LLM_MODEL")
    provider =os.getenv("LLM_PROVIDER")
    if not model or not provider:
        raise ValueError("set llm provider or llm model in .env")
    return init_chat_model( model = model,model_provider=provider,temperature = 0)