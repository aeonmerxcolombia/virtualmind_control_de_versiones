from fastapi import APIRouter, Depends, HTTPException, status, Query, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import requests
import json

from app.database.db import SessionLocal
from app.auth.jwt_handler import verify_token
from app.models.banco_preguntas import Pregunta, ColeccionPreguntas
from app.schemas.banco_preguntas_schema import (
    PreguntaCreate,
    PreguntaUpdate,
    PreguntaOut,
    ColeccionCreate,
    ColeccionOut,
)
from app.services.ai.gemini_pool import get_gemini_key

router = APIRouter(prefix="/banco-preguntas", tags=["Banco de Preguntas"])

GEMINI_MODEL = "gemini-2.0-flash"


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=List[PreguntaOut])
def listar_preguntas(
    q: Optional[str] = Query(None),
    tipo: Optional[str] = Query(None),
    dificultad: Optional[str] = Query(None),
    categoria: Optional[str] = Query(None),
    materia: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    query = db.query(Pregunta).filter(Pregunta.estado == "activo")

    if q:
        f = f"%{q}%"
        query = query.filter(Pregunta.titulo.ilike(f) | Pregunta.pregunta.ilike(f))
    if tipo:
        query = query.filter(Pregunta.tipo == tipo)
    if dificultad:
        query = query.filter(Pregunta.dificultad == dificultad)
    if categoria:
        query = query.filter(Pregunta.categoria == categoria)
    if materia:
        query = query.filter(Pregunta.materia == materia)

    return query.order_by(Pregunta.fecha_creacion.desc()).all()


@router.get("/{pregunta_id}", response_model=PreguntaOut)
def obtener_pregunta(
    pregunta_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    pregunta = db.query(Pregunta).filter(Pregunta.id == pregunta_id).first()
    if not pregunta:
        raise HTTPException(status_code=404, detail="Pregunta no encontrada")
    return pregunta


@router.post("/", response_model=PreguntaOut)
def crear_pregunta(
    pregunta: PreguntaCreate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    user_id = token_data.get("user_id", "")

    db_pregunta = Pregunta(
        titulo=pregunta.titulo,
        pregunta=pregunta.pregunta,
        tipo=pregunta.tipo,
        dificultad=pregunta.dificultad,
        categoria=pregunta.categoria,
        materia=pregunta.materia,
        opciones=pregunta.opciones,
        respuesta_correcta=pregunta.respuesta_correcta,
        explicacion=pregunta.explicacion,
        puntos=pregunta.puntos,
        tags=pregunta.tags,
        imagen_url=pregunta.imagen_url,
        creado_por=user_id,
    )
    db.add(db_pregunta)
    db.commit()
    db.refresh(db_pregunta)
    return db_pregunta


@router.put("/{pregunta_id}", response_model=PreguntaOut)
def actualizar_pregunta(
    pregunta_id: int,
    pregunta_update: PreguntaUpdate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    pregunta = db.query(Pregunta).filter(Pregunta.id == pregunta_id).first()
    if not pregunta:
        raise HTTPException(status_code=404, detail="Pregunta no encontrada")

    update_data = pregunta_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(pregunta, field, value)

    db.commit()
    db.refresh(pregunta)
    return pregunta


@router.delete("/{pregunta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_pregunta(
    pregunta_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    pregunta = db.query(Pregunta).filter(Pregunta.id == pregunta_id).first()
    if not pregunta:
        raise HTTPException(status_code=404, detail="Pregunta no encontrada")

    pregunta.estado = "eliminado"
    db.commit()
    return None


@router.get("/categorias/listar")
def listar_categorias_preguntas(
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    preguntas = (
        db.query(Pregunta.categoria)
        .filter(Pregunta.estado == "activo", Pregunta.categoria.isnot(None))
        .distinct()
        .all()
    )
    return [p[0] for p in preguntas if p[0]]


@router.get("/materias/listar")
def listar_materias_preguntas(
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    preguntas = (
        db.query(Pregunta.materia)
        .filter(Pregunta.estado == "activo", Pregunta.materia.isnot(None))
        .distinct()
        .all()
    )
    return [p[0] for p in preguntas if p[0]]


@router.post("/generar-ia")
def generar_preguntas_ia(
    tema: str = Form(...),
    materia: Optional[str] = Form(None),
    dificultad: Optional[str] = Form("media"),
    cantidad: Optional[int] = Form(5),
    tipo: Optional[str] = Form("opcion_multiple"),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    api_key = get_gemini_key()
    if not api_key:
        raise HTTPException(status_code=500, detail="API key no configurada")

    prompt = f"""Eres un experto en educación y diseño de evaluaciones. Genera {cantidad} preguntas de alta calidad sobre el tema: {tema}

{f"Materia específica: {materia}" if materia else ""}
Nivel de dificultad: {dificultad}
Tipo de pregunta: {tipo}

REQUISITOS DE CALIDAD:
- Las preguntas deben ser claras, concisas y sin ambigüedad
- Las opciones incorrectas deben ser plausibles pero claramente incorrectas
- La explicación debe ser educativa y ayudar a entender el concepto
- Los tags deben ser relevantes para clasificación y búsqueda
- Varía el formato de las preguntas (no todas empiecen igual)

FORMATO JSON para cada pregunta:
{{
    "titulo": "Título corto y descriptivo (máx 60 caracteres)",
    "pregunta": "Texto completo de la pregunta (claro y directo)",
    "tipo": "{tipo}",
    "dificultad": "{dificultad}",
    "categoria": "{materia or tema}",
    "materia": "{materia or "General"}",
    "opciones": [
        {{"texto": "Opción correcta", "correcta": true}},
        {{"texto": "Opción incorrecta 1", "correcta": false}},
        {{"texto": "Opción incorrecta 2", "correcta": false}},
        {{"texto": "Opción incorrecta 3", "correcta": false}}
    ],
    "respuesta_correcta": "Explicación breve de por qué es correcta",
    "explicacion": "Explicación educativa detallada (2-3 oraciones)",
    "puntos": 1,
    "tags": ["tag1", "tag2", "tag3"]
}}

Para tipo "verdadero_falso", usa solo 2 opciones: Verdadero y Falso.
Para tipo "abierta", deja opciones como null.

Devuelve SOLO un array JSON con las {cantidad} preguntas, sin texto adicional."""

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={api_key}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(url, json=body, timeout=60)
        data = resp.json()

        result_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        preguntas_data = json.loads(result_text)

        user_id = token_data.get("user_id", "")
        preguntas_creadas = []

        for p in preguntas_data:
            db_pregunta = Pregunta(
                titulo=p.get("titulo", "Sin título"),
                pregunta=p.get("pregunta", ""),
                tipo=p.get("tipo", tipo),
                dificultad=p.get("dificultad", dificultad),
                categoria=p.get("categoria", materia or tema),
                materia=p.get("materia", materia or "General"),
                opciones=p.get("opciones"),
                respuesta_correcta=p.get("respuesta_correcta"),
                explicacion=p.get("explicacion"),
                puntos=p.get("puntos", 1),
                tags=p.get("tags", []),
                creado_por=user_id,
            )
            db.add(db_pregunta)
            db.flush()
            preguntas_creadas.append(db_pregunta.id)

        db.commit()

        return {
            "ok": True,
            "cantidad": len(preguntas_creadas),
            "pregunta_ids": preguntas_creadas,
            "mensaje": f"{len(preguntas_creadas)} preguntas generadas y guardadas",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generando preguntas: {str(e)}"
        )


@router.post("/colecciones/", response_model=ColeccionOut)
def crear_coleccion(
    coleccion: ColeccionCreate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    user_id = token_data.get("user_id", "")

    db_coleccion = ColeccionPreguntas(
        nombre=coleccion.nombre,
        descripcion=coleccion.descripcion,
        categoria=coleccion.categoria,
        materia=coleccion.materia,
        pregunta_ids=coleccion.pregunta_ids,
        es_publica=coleccion.es_publica,
        creado_por=user_id,
    )
    db.add(db_coleccion)
    db.commit()
    db.refresh(db_coleccion)
    return db_coleccion


@router.get("/colecciones/", response_model=List[ColeccionOut])
def listar_colecciones(
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    return (
        db.query(ColeccionPreguntas)
        .order_by(ColeccionPreguntas.fecha_creacion.desc())
        .all()
    )
