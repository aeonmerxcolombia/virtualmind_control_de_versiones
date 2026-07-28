from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class LibroMARCCreate(BaseModel):
    isbn: Optional[str] = None
    titulo: str
    subtitulo: Optional[str] = None
    autor: Optional[str] = None
    edicion: Optional[str] = None
    publicacion: Optional[str] = None
    descripcion_fisica: Optional[str] = None
    materias: Optional[List[str]] = None
    nota_bibliografica: Optional[str] = None
    cover_url: Optional[str] = None
    resumen: Optional[str] = None
    idioma: Optional[str] = "es"
    year_publicacion: Optional[int] = None
    categoria: Optional[str] = None
    marc_raw: Optional[dict] = None


class LibroMARCUpdate(BaseModel):
    isbn: Optional[str] = None
    titulo: Optional[str] = None
    subtitulo: Optional[str] = None
    autor: Optional[str] = None
    edicion: Optional[str] = None
    publicacion: Optional[str] = None
    descripcion_fisica: Optional[str] = None
    materias: Optional[List[str]] = None
    nota_bibliografica: Optional[str] = None
    cover_url: Optional[str] = None
    resumen: Optional[str] = None
    idioma: Optional[str] = None
    year_publicacion: Optional[int] = None
    categoria: Optional[str] = None
    estado: Optional[str] = None
    marc_raw: Optional[dict] = None


class LibroMARCOut(BaseModel):
    id: int
    isbn: Optional[str] = None
    titulo: str
    subtitulo: Optional[str] = None
    autor: Optional[str] = None
    edicion: Optional[str] = None
    publicacion: Optional[str] = None
    descripcion_fisica: Optional[str] = None
    materias: Optional[List[str]] = None
    nota_bibliografica: Optional[str] = None
    cover_url: Optional[str] = None
    resumen: Optional[str] = None
    idioma: Optional[str] = None
    year_publicacion: Optional[int] = None
    categoria: Optional[str] = None
    estado: Optional[str] = None
    marc_raw: Optional[dict] = None
    archivo_libro: Optional[str] = None
    archivo_nombre: Optional[str] = None
    archivo_tipo: Optional[str] = None
    creado_por: Optional[str] = None
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None

    class Config:
        from_attributes = True


class MARCParseRequest(BaseModel):
    lines: List[str]


class MARCParseResponse(BaseModel):
    isbn: Optional[str] = None
    autor: Optional[str] = None
    titulo: Optional[str] = None
    subtitulo: Optional[str] = None
    edicion: Optional[str] = None
    publicacion: Optional[str] = None
    descripcion_fisica: Optional[str] = None
    materias: Optional[List[str]] = None
    valid: bool
    errors: List[str] = []


class LibroEjemplarCreate(BaseModel):
    libro_id: int
    codigo_barras: Optional[str] = None
    ubicacion: Optional[str] = None
    estado: Optional[str] = "disponible"
    condicion: Optional[str] = None
    notas: Optional[str] = None


class LibroEjemplarOut(BaseModel):
    id: int
    libro_id: int
    codigo_barras: Optional[str] = None
    ubicacion: Optional[str] = None
    estado: Optional[str] = None
    condicion: Optional[str] = None
    notas: Optional[str] = None
    prestado_a: Optional[str] = None
    fecha_prestamo: Optional[datetime] = None
    fecha_devolucion_esperada: Optional[datetime] = None
    fecha_creacion: Optional[datetime] = None

    class Config:
        from_attributes = True
