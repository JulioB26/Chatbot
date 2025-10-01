# godin_app/openai_client.py
from openai import OpenAI
from godin_app.settings import get_settings

_settings = get_settings()
# El SDK usa OPENAI_API_KEY del entorno; pasamos explícita si la hay
client = OpenAI(api_key=_settings.openai_api_key) if _settings.openai_api_key else OpenAI()
