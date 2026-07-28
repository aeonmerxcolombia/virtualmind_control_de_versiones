from fastapi import APIRouter, Depends, HTTPException, status, Query, Form, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import requests
import json

from app.database.db import SessionLocal
from app.auth.jwt_handler import verify_token
from app.models.encuestas import (
    Encuesta,
    PreguntaEncuesta,
    RespuestaEncuesta,
    RespuestaPregunta,
)
from app.schemas.encuestas_schema import (
    EncuestaCreate,
    EncuestaUpdate,
    EncuestaOut,
    PreguntaEncuestaOut,
    RespuestaEncuestaCreate,
    RespuestaEncuestaOut,
)
from app.services.ai.gemini_pool import get_gemini_key

router = APIRouter(prefix="/encuestas", tags=["Encuestas"])

GEMINI_MODEL = "gemini-2.0-flash"


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=List[EncuestaOut])
def listar_encuestas(
    q: Optional[str] = Query(None),
    estado: Optional[str] = Query(None),
    categoria: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    query = db.query(Encuesta)

    if q:
        f = f"%{q}%"
        query = query.filter(Encuesta.titulo.ilike(f) | Encuesta.descripcion.ilike(f))
    if estado:
        query = query.filter(Encuesta.estado == estado)
    if categoria:
        query = query.filter(Encuesta.categoria == categoria)

    encuestas = query.order_by(Encuesta.fecha_creacion.desc()).all()

    resultado = []
    for enc in encuestas:
        enc_dict = {
            "id": enc.id,
            "titulo": enc.titulo,
            "descripcion": enc.descripcion,
            "categoria": enc.categoria,
            "estado": enc.estado,
            "fecha_inicio": enc.fecha_inicio,
            "fecha_fin": enc.fecha_fin,
            "es_anonima": enc.es_anonima,
            "requiere_login": enc.requiere_login,
            "configuracion": enc.configuracion,
            "creado_por": enc.creado_por,
            "fecha_creacion": enc.fecha_creacion,
            "fecha_actualizacion": enc.fecha_actualizacion,
            "total_respuestas": db.query(RespuestaEncuesta)
            .filter(RespuestaEncuesta.encuesta_id == enc.id)
            .count(),
        }
        resultado.append(EncuestaOut(**enc_dict))

    return resultado


@router.get("/{encuesta_id}", response_model=EncuestaOut)
def obtener_encuesta(
    encuesta_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    encuesta = db.query(Encuesta).filter(Encuesta.id == encuesta_id).first()
    if not encuesta:
        raise HTTPException(status_code=404, detail="Encuesta no encontrada")

    preguntas = (
        db.query(PreguntaEncuesta)
        .filter(PreguntaEncuesta.encuesta_id == encuesta_id)
        .order_by(PreguntaEncuesta.orden)
        .all()
    )
    total_respuestas = (
        db.query(RespuestaEncuesta)
        .filter(RespuestaEncuesta.encuesta_id == encuesta_id)
        .count()
    )

    return EncuestaOut(
        id=encuesta.id,
        titulo=encuesta.titulo,
        descripcion=encuesta.descripcion,
        categoria=encuesta.categoria,
        estado=encuesta.estado,
        fecha_inicio=encuesta.fecha_inicio,
        fecha_fin=encuesta.fecha_fin,
        es_anonima=encuesta.es_anonima,
        requiere_login=encuesta.requiere_login,
        configuracion=encuesta.configuracion,
        creado_por=encuesta.creado_por,
        fecha_creacion=encuesta.fecha_creacion,
        fecha_actualizacion=encuesta.fecha_actualizacion,
        preguntas=[PreguntaEncuestaOut.from_orm(p) for p in preguntas],
        total_respuestas=total_respuestas,
    )


@router.post("/", response_model=EncuestaOut)
def crear_encuesta(
    encuesta: EncuestaCreate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    user_id = token_data.get("user_id", "")

    db_encuesta = Encuesta(
        titulo=encuesta.titulo,
        descripcion=encuesta.descripcion,
        categoria=encuesta.categoria,
        estado=encuesta.estado,
        fecha_inicio=encuesta.fecha_inicio,
        fecha_fin=encuesta.fecha_fin,
        es_anonima=encuesta.es_anonima,
        requiere_login=encuesta.requiere_login,
        configuracion=encuesta.configuracion,
        creado_por=user_id,
    )
    db.add(db_encuesta)
    db.flush()

    if encuesta.preguntas:
        for i, preg in enumerate(encuesta.preguntas):
            db_pregunta = PreguntaEncuesta(
                encuesta_id=db_encuesta.id,
                orden=i,
                texto=preg.texto,
                tipo=preg.tipo,
                opciones=preg.opciones,
                requerida=preg.requerida,
                validacion=preg.validacion,
            )
            db.add(db_pregunta)

    db.commit()
    db.refresh(db_encuesta)

    preguntas = (
        db.query(PreguntaEncuesta)
        .filter(PreguntaEncuesta.encuesta_id == db_encuesta.id)
        .order_by(PreguntaEncuesta.orden)
        .all()
    )

    return EncuestaOut(
        id=db_encuesta.id,
        titulo=db_encuesta.titulo,
        descripcion=db_encuesta.descripcion,
        categoria=db_encuesta.categoria,
        estado=db_encuesta.estado,
        fecha_inicio=db_encuesta.fecha_inicio,
        fecha_fin=db_encuesta.fecha_fin,
        es_anonima=db_encuesta.es_anonima,
        requiere_login=db_encuesta.requiere_login,
        configuracion=db_encuesta.configuracion,
        creado_por=db_encuesta.creado_por,
        fecha_creacion=db_encuesta.fecha_creacion,
        fecha_actualizacion=db_encuesta.fecha_actualizacion,
        preguntas=[PreguntaEncuestaOut.from_orm(p) for p in preguntas],
        total_respuestas=0,
    )


@router.put("/{encuesta_id}", response_model=EncuestaOut)
def actualizar_encuesta(
    encuesta_id: int,
    encuesta_update: EncuestaUpdate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    encuesta = db.query(Encuesta).filter(Encuesta.id == encuesta_id).first()
    if not encuesta:
        raise HTTPException(status_code=404, detail="Encuesta no encontrada")

    update_data = encuesta_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(encuesta, field, value)

    db.commit()
    db.refresh(encuesta)

    preguntas = (
        db.query(PreguntaEncuesta)
        .filter(PreguntaEncuesta.encuesta_id == encuesta_id)
        .order_by(PreguntaEncuesta.orden)
        .all()
    )
    total_respuestas = (
        db.query(RespuestaEncuesta)
        .filter(RespuestaEncuesta.encuesta_id == encuesta_id)
        .count()
    )

    return EncuestaOut(
        id=encuesta.id,
        titulo=encuesta.titulo,
        descripcion=encuesta.descripcion,
        categoria=encuesta.categoria,
        estado=encuesta.estado,
        fecha_inicio=encuesta.fecha_inicio,
        fecha_fin=encuesta.fecha_fin,
        es_anonima=encuesta.es_anonima,
        requiere_login=encuesta.requiere_login,
        configuracion=encuesta.configuracion,
        creado_por=encuesta.creado_por,
        fecha_creacion=encuesta.fecha_creacion,
        fecha_actualizacion=encuesta.fecha_actualizacion,
        preguntas=[PreguntaEncuestaOut.from_orm(p) for p in preguntas],
        total_respuestas=total_respuestas,
    )


@router.delete("/{encuesta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_encuesta(
    encuesta_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    encuesta = db.query(Encuesta).filter(Encuesta.id == encuesta_id).first()
    if not encuesta:
        raise HTTPException(status_code=404, detail="Encuesta no encontrada")

    db.query(PreguntaEncuesta).filter(
        PreguntaEncuesta.encuesta_id == encuesta_id
    ).delete()
    db.query(RespuestaPregunta).filter(
        RespuestaPregunta.respuesta_encuesta_id.in_(
            db.query(RespuestaEncuesta.id).filter(
                RespuestaEncuesta.encuesta_id == encuesta_id
            )
        )
    ).delete(synchronize_session=False)
    db.query(RespuestaEncuesta).filter(
        RespuestaEncuesta.encuesta_id == encuesta_id
    ).delete()
    db.delete(encuesta)
    db.commit()
    return None


@router.post("/{encuesta_id}/responder")
def responder_encuesta(
    encuesta_id: int,
    respuesta: RespuestaEncuestaCreate,
    request: Request,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    encuesta = db.query(Encuesta).filter(Encuesta.id == encuesta_id).first()
    if not encuesta:
        raise HTTPException(status_code=404, detail="Encuesta no encontrada")

    if encuesta.estado != "publicada":
        raise HTTPException(status_code=400, detail="La encuesta no está publicada")

    user_id = token_data.get("user_id") if encuesta.requiere_login else None
    ip_address = request.client.host if request.client else None

    db_respuesta = RespuestaEncuesta(
        encuesta_id=encuesta_id,
        usuario_id=user_id,
        ip_address=ip_address,
    )
    db.add(db_respuesta)
    db.flush()

    for resp in respuesta.respuestas:
        db_resp_pregunta = RespuestaPregunta(
            respuesta_encuesta_id=db_respuesta.id,
            pregunta_id=resp["pregunta_id"],
            valor=resp.get("valor"),
            valor_json=resp.get("valor_json"),
        )
        db.add(db_resp_pregunta)

    db.commit()

    return {"ok": True, "mensaje": "Respuesta guardada exitosamente"}


@router.get("/{encuesta_id}/resultados")
def ver_resultados(
    encuesta_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    encuesta = db.query(Encuesta).filter(Encuesta.id == encuesta_id).first()
    if not encuesta:
        raise HTTPException(status_code=404, detail="Encuesta no encontrada")

    preguntas = (
        db.query(PreguntaEncuesta)
        .filter(PreguntaEncuesta.encuesta_id == encuesta_id)
        .order_by(PreguntaEncuesta.orden)
        .all()
    )
    respuestas = (
        db.query(RespuestaEncuesta)
        .filter(RespuestaEncuesta.encuesta_id == encuesta_id)
        .all()
    )

    resultados = []
    for preg in preguntas:
        resp_pregs = (
            db.query(RespuestaPregunta)
            .filter(RespuestaPregunta.pregunta_id == preg.id)
            .all()
        )

        resultado_pregunta = {
            "pregunta_id": preg.id,
            "texto": preg.texto,
            "tipo": preg.tipo,
            "total_respuestas": len(resp_pregs),
            "respuestas": [],
        }

        if preg.tipo in ["opcion_multiple", "multiple_select"]:
            conteo = {}
            for rp in resp_pregs:
                if rp.valor_json:
                    for val in (
                        rp.valor_json
                        if isinstance(rp.valor_json, list)
                        else [rp.valor_json]
                    ):
                        conteo[val] = conteo.get(val, 0) + 1
            resultado_pregunta["opciones_contéo"] = conteo
        else:
            resultado_pregunta["respuestas"] = [
                rp.valor for rp in resp_pregs if rp.valor
            ]

        resultados.append(resultado_pregunta)

    return {
        "encuesta_id": encuesta_id,
        "titulo": encuesta.titulo,
        "total_participantes": len(respuestas),
        "resultados": resultados,
    }


@router.get("/categorias/listar")
def listar_categorias_encuestas(
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    encuestas = (
        db.query(Encuesta.categoria)
        .filter(Encuesta.categoria.isnot(None))
        .distinct()
        .all()
    )
    return [e[0] for e in encuestas if e[0]]


@router.post("/generar-ia")
def generar_encuesta_ia(
    tema: str = Form(...),
    tipo: Optional[str] = Form("satisfaccion"),
    cantidad_preguntas: Optional[int] = Form(10),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    api_key = get_gemini_key()
    if not api_key:
        raise HTTPException(status_code=500, detail="API key no configurada")

    prompt = f"""Eres un experto en diseño de encuestas y recolección de datos. Genera una encuesta profesional de tipo "{tipo}" sobre el tema: {tema}

REQUISITOS:
- Total de preguntas: {cantidad_preguntas}
- Varía los tipos de preguntas para mantener el interés
- Incluye al menos 2 preguntas abiertas para comentarios
- Las preguntas deben ser claras, neutrales y sin sesgo
- Las opciones deben cubrir todo el espectro de respuestas posibles
- Marca como requeridas solo las preguntas esenciales

FORMATO JSON:
{{
    "titulo": "Título claro y profesional de la encuesta",
    "descripcion": "Descripción breve del propósito de la encuesta (2-3 oraciones)",
    "categoria": "{tema}",
    "preguntas": [
        {{
            "texto": "¿Qué tan satisfecho estás con...?",
            "tipo": "opcion_multiple",
            "opciones": ["Muy insatisfecho", "Insatisfecho", "Neutral", "Satisfecho", "Muy satisfecho"],
            "requerida": true
        }},
        {{
            "texto": "Selecciona las áreas que más te interesan",
            "tipo": "multiple_select",
            "opciones": ["Área 1", "Área 2", "Área 3", "Área 4"],
            "requerida": false
        }},
        {{
            "texto": "¿Tienes algún comentario adicional?",
            "tipo": "texto",
            "requerida": false
        }},
        {{
            "texto": "Califica del 1 al 10",
            "tipo": "numero",
            "requerida": true
        }},
        {{
            "texto": "¿Cuál es tu nivel de acuerdo?",
            "tipo": "escala",
            "opciones": ["1", "2", "3", "4", "5"],
            "requerida": true
        }}
    ]
}}

TIPOS DISPONIBLES:
- opcion_multiple: Una sola opción (radio buttons)
- multiple_select: Múltiples opciones (checkboxes)
- texto: Respuesta abierta (textarea)
- numero: Respuesta numérica
- escala: Escala de valores (1-5, 1-10)
- fecha: Selección de fecha

Devuelve SOLO el JSON completo de la encuesta, sin texto adicional."""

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

        encuesta_data = json.loads(result_text)

        user_id = token_data.get("user_id", "")

        preguntas_create = []
        for preg in encuesta_data.get("preguntas", []):
            preguntas_create.append(
                {
                    "texto": preg.get("texto", ""),
                    "tipo": preg.get("tipo", "texto"),
                    "opciones": preg.get("opciones"),
                    "requerida": preg.get("requerida", True),
                }
            )

        db_encuesta = Encuesta(
            titulo=encuesta_data.get("titulo", "Encuesta generada"),
            descripcion=encuesta_data.get("descripcion"),
            categoria=encuesta_data.get("categoria", tema),
            estado="borrador",
            creado_por=user_id,
        )
        db.add(db_encuesta)
        db.flush()

        for i, preg in enumerate(preguntas_create):
            db_pregunta = PreguntaEncuesta(
                encuesta_id=db_encuesta.id,
                orden=i,
                texto=preg["texto"],
                tipo=preg["tipo"],
                opciones=preg.get("opciones"),
                requerida=preg.get("requerida", True),
            )
            db.add(db_pregunta)

        db.commit()
        db.refresh(db_encuesta)

        return {
            "ok": True,
            "encuesta_id": db_encuesta.id,
            "titulo": db_encuesta.titulo,
            "cantidad_preguntas": len(preguntas_create),
            "mensaje": "Encuesta generada exitosamente",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generando encuesta: {str(e)}"
        )
