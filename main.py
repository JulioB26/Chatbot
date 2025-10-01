# godin_app/main.py
from __future__ import annotations
import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, APIRouter, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# 1) Define la APP **antes** de cualquier import interno
app = FastAPI(
    title="Godín - FastAPI + OpenAI",
    version="1.2.0",
    description="Menú inicial + chat tipo burbujas + quick replies.",
)

# 2) Middleware base
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # restringe en prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = logging.getLogger("uvicorn.error")

# 3) Carga .env y settings **de forma segura**
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(env_path)
except Exception as e:
    logger.exception("No se pudo cargar .env: %s", e)

# Intenta cargar settings; si falla, dejamos valores por defecto
try:
    from godin_app.settings import get_settings
    settings = get_settings()
except Exception as e:
    logger.exception("Error importando settings: %s", e)
    class _S:  # fallback mínimo para no romper
        openai_api_key = os.getenv("OPENAI_API_KEY")
        openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    settings = _S()

# 4) Crea el router API
api = APIRouter(prefix="/api")

@api.get("/health")
def health():
    return {
        "status": "ok",
        "model": getattr(settings, "openai_model", None),
        "has_key": bool(getattr(settings, "openai_api_key", None)),
    }

# 5) Importa recursos internos **después** (y con try/except para ver errores)
try:
    from godin_app.schemas import ChatRequest, ChatResponse
    from godin_app.faq_store import (
        list_categories, list_questions, get_answer_by_id, fuzzy_find
    )
except Exception as e:
    logger.exception("Error importando schemas/faq_store: %s", e)
    # Endpoints que dependan de esto fallarán con 500 controlado
    ChatRequest = None
    ChatResponse = None
    list_categories = list_questions = get_answer_by_id = fuzzy_find = None

@api.get("/categories")
def categories():
    if not list_categories:
        raise HTTPException(status_code=500, detail="FAQs no disponibles (import fallido)")
    return {"categories": list_categories()}

@api.get("/faqs")
def faqs(category: str = Query(...)):
    if not list_questions:
        raise HTTPException(status_code=500, detail="FAQs no disponibles (import fallido)")
    return {"category": category, "items": list_questions(category)}

@api.post("/faq/answer")
def faq_answer(payload: dict):
    if not get_answer_by_id:
        raise HTTPException(status_code=500, detail="FAQs no disponibles (import fallido)")
    qid = payload.get("id")
    if not qid:
        raise HTTPException(status_code=400, detail="Falta 'id'")
    ans = get_answer_by_id(qid)
    if not ans:
        raise HTTPException(status_code=404, detail="No se encontró la pregunta")
    return {"reply": ans, "source": "faq"}

# 6) OpenAI client: importar de forma perezosa para evitar fallas en import
def _get_openai_client():
    try:
        from godin_app.openai_client import client
        return client
    except Exception as e:
        logger.exception("Error importando openai_client: %s", e)
        raise HTTPException(status_code=500, detail="OpenAI client no disponible")

@api.post("/chat")
def chat(req: "ChatRequest") -> dict:  # type: ignore[name-defined]
    if ChatRequest is None:
        raise HTTPException(status_code=500, detail="Schemas no disponibles (import fallido)")
    if not getattr(settings, "openai_api_key", None):
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY no configurada")

    # 1) match FAQs
    if fuzzy_find:
        match = fuzzy_find(req.message, threshold=0.85)
        if match:
            _, item = match
            text = item["a"]
            return {
                "reply": text,
                "model": getattr(settings, "openai_model", ""),
                "usage_input_tokens": None,
                "usage_output_tokens": None,
            }

    # 2) mensajes
    system_prompt = (
        req.system
        or "Eres Godín, un asistente institucional para estudiantes. Responde breve, claro y útil. "
           "Si una duda requiere trámite oficial, indica el área adecuada y sugiere consultar el sitio oficial. No inventes datos."
    )
    messages = [{"role": "system", "content": system_prompt}]
    for m in req.history:
        if m.role in ("user", "assistant", "system") and m.content:
            messages.append({"role": m.role, "content": m.content})
    messages.append({"role": "user", "content": req.message})

    # 3) invocar OpenAI
    client = _get_openai_client()
    try:
        if hasattr(client, "responses"):
            r = client.responses.create(
                model=getattr(settings, "openai_model", "gpt-4o-mini"),
                input=messages,
                temperature=getattr(req, "temperature", 0.7),
                max_output_tokens=getattr(req, "max_output_tokens", 300),
            )
            text = r.output_text or ""
            usage_in = getattr(getattr(r, "usage", None), "input_tokens", None)
            usage_out = getattr(getattr(r, "usage", None), "output_tokens", None)
        else:
            r = client.chat.completions.create(
                model=getattr(settings, "openai_model", "gpt-4o-mini"),
                messages=messages,
                temperature=getattr(req, "temperature", 0.7),
                max_tokens=getattr(req, "max_output_tokens", 300),
            )
            text = r.choices[0].message.content
            u = getattr(r, "usage", None)
            usage_in = getattr(u, "prompt_tokens", None)
            usage_out = getattr(u, "completion_tokens", None)

        return {
            "reply": text,
            "model": getattr(settings, "openai_model", ""),
            "usage_input_tokens": usage_in,
            "usage_output_tokens": usage_out,
        }
    except Exception as e:
        logger.exception("Error al llamar a OpenAI")
        raise HTTPException(status_code=502, detail=f"Falla al contactar el modelo: {e.__class__.__name__}: {e}")

# 7) Monta router y estáticos
app.include_router(api)
app.mount("/", StaticFiles(directory="Static", html=True), name="static")

