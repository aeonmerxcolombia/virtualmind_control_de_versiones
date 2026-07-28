from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class PreguntaCreate(BaseModel):
    titulo: str
    pregunta: str
    tipo: str = "opcion_multiple"
    dificultad: Optional[str] = "media"
    categoria: Optional[str] = None
    materia: Optional[str] = None
    opciones: Optional[List[Dict[str, Any]]] = None
    respuesta_correcta: Optional[str] = None
    explicacion: Optional[str] = None
    puntos: Optional[int] = 1
    tags: Optional[List[str]] = None
    imagen_url: Optional[str] = None


class PreguntaUpdate(BaseModel):
    titulo: Optional[str] = None
    pregunta: Optional[str] = None
    tipo: Optional[str] = None
    dificultad: Optional[str] = None
    categoria: Optional[str] = None
    materia: Optional[str] = None
    opciones: Optional[List[Dict[str, Any]]] = None
    respuesta_correcta: Optional[str] = None
    explicacion: Optional[str] = None
    puntos: Optional[int] = None
    tags: Optional[List[str]] = None
    imagen_url: Optional[str] = None
    estado: Optional[str] = None


class PreguntaOut(BaseModel):
    id: int
    titulo: str
    pregunta: str
    tipo: str
    dificultad: Optional[str] = None
    categoria: Optional[str] = None
    materia: Optional[str] = None
    opciones: Optional[List[Dict[str, Any]]] = None
    respuesta_correcta: Optional[str] = None
    explicacion: Optional[str] = None
    puntos: Optional[int] = None
    tags: Optional[List[str]] = None
    imagen_url: Optional[str] = None
    estado: Optional[str] = None
    creado_por: Optional[str] = None
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None

    class Config:
        from_attributes = True


class ColeccionCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    materia: Optional[str] = None
    pregunta_ids: Optional[List[int]] = None
    es_publica: Optional[bool] = True


class ColeccionOut(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    materia: Optional[str] = None
    pregunta_ids: Optional[List[int]] = None
    es_publica: Optional[bool] = None
    creado_por: Optional[str] = None
    fecha_creacion: Optional[datetime] = None

    class Config:
        from_attributes = True
