from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class PreguntaEncuestaCreate(BaseModel):
    texto: str
    tipo: str
    opciones: Optional[List[str]] = None
    requerida: Optional[bool] = True
    orden: Optional[int] = 0
    validacion: Optional[Dict[str, Any]] = None


class PreguntaEncuestaOut(BaseModel):
    id: int
    encuesta_id: int
    orden: int
    texto: str
    tipo: str
    opciones: Optional[List[str]] = None
    requerida: Optional[bool] = None
    validacion: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class EncuestaCreate(BaseModel):
    titulo: str
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    estado: Optional[str] = "borrador"
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    es_anonima: Optional[bool] = False
    requiere_login: Optional[bool] = True
    configuracion: Optional[Dict[str, Any]] = None
    preguntas: Optional[List[PreguntaEncuestaCreate]] = None


class EncuestaUpdate(BaseModel):
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    estado: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    es_anonima: Optional[bool] = None
    requiere_login: Optional[bool] = None
    configuracion: Optional[Dict[str, Any]] = None


class EncuestaOut(BaseModel):
    id: int
    titulo: str
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    estado: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    es_anonima: Optional[bool] = None
    requiere_login: Optional[bool] = None
    configuracion: Optional[Dict[str, Any]] = None
    creado_por: Optional[str] = None
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None
    preguntas: Optional[List[PreguntaEncuestaOut]] = None
    total_respuestas: Optional[int] = 0

    class Config:
        from_attributes = True


class RespuestaEncuestaCreate(BaseModel):
    respuestas: List[Dict[str, Any]]


class RespuestaEncuestaOut(BaseModel):
    id: int
    encuesta_id: int
    usuario_id: Optional[str] = None
    fecha_respuesta: Optional[datetime] = None
    estado: Optional[str] = None

    class Config:
        from_attributes = True
