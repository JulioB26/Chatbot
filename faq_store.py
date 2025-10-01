# godin_app/faq_store.py
from __future__ import annotations
from pathlib import Path
import json
import difflib
from typing import Dict, List, Optional, Tuple

_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "faqs.json"
_FAQS: Dict[str, List[Dict[str, str]]] = {}
_LOADED = False

def _ensure_loaded() -> None:
    global _LOADED, _FAQS
    if _LOADED:
        return
    _DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not _DATA_PATH.exists():
        seed = {
            "Asesorías": [
                {"id": "ase-1", "q": "¿Cómo solicito asesorías académicas?", "a":
                 "Puedes solicitar asesorías contactando a tu coordinación académica."}
            ],
            "Inscripciones": [{"id": "ins-1", "q": "¿Cuándo son las inscripciones?", "a":
                 "Consulta el calendario escolar en el sitio institucional."}],
            "Movimientos Académicos": [],
            "Internacional": [],
            "Salones": [],
            "Exámenes Finales": [],
            "Calificaciones": [],
            "Otra cosa": []
        }
        _DATA_PATH.write_text(json.dumps(seed, ensure_ascii=False, indent=2), encoding="utf-8")
        _FAQS = seed
        _LOADED = True
        return
    _FAQS = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    _LOADED = True

def list_categories() -> List[str]:
    _ensure_loaded()
    return list(_FAQS.keys())

def list_questions(category: str) -> List[Dict[str, str]]:
    _ensure_loaded()
    return _FAQS.get(category, [])

def get_answer_by_id(qid: str) -> Optional[str]:
    _ensure_loaded()
    for items in _FAQS.values():
        for it in items:
            if it.get("id") == qid:
                return it.get("a")
    return None

def fuzzy_find(question_text: str, threshold: float = 0.8) -> Optional[Tuple[str, Dict[str, str]]]:
    _ensure_loaded()
    corpus = []
    for cat, items in _FAQS.items():
        for it in items:
            corpus.append((cat, it, it["q"]))
    if not corpus:
        return None
    texts = [t for _, _, t in corpus]
    best = difflib.get_close_matches(question_text, texts, n=1, cutoff=threshold)
    if not best:
        return None
    bt = best[0]
    for cat, it, t in corpus:
        if t == bt:
            return (cat, it)
    return None
