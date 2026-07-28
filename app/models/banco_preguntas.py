from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Boolean
from sqlalchemy.sql import func
from app.database.db import Base


class Pregunta(Base):
    __tablename__ = "banco_preguntas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titulo = Column(String(500), nullable=False)
    pregunta = Column(Text, nullable=False)
    tipo = Column(
        String(50), nullable=False, default="opcion_multiple"
    )  # opcion_multiple, abierta, verdadero_falso, relacionar, completar
    dificultad = Column(
        String(20), nullable=True, default="media"
    )  # facil, media, dificil
    categoria = Column(String(100), nullable=True, index=True)
    materia = Column(String(100), nullable=True, index=True)
    opciones = Column(
        JSON, nullable=True
    )  # Para opción múltiple: [{"texto": "...", "correcta": true/false}]
    respuesta_correcta = Column(Text, nullable=True)  # Para preguntas abiertas o V/F
    explicacion = Column(Text, nullable=True)
    puntos = Column(Integer, nullable=True, default=1)
    tags = Column(JSON, nullable=True)
    imagen_url = Column(String(500), nullable=True)
    estado = Column(String(50), nullable=True, default="activo")
    creado_por = Column(String(255), nullable=True)
    fecha_creacion = Column(DateTime, server_default=func.now())
    fecha_actualizacion = Column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class ColeccionPreguntas(Base):
    __tablename__ = "colecciones_preguntas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(200), nullable=False)
    descripcion = Column(Text, nullable=True)
    categoria = Column(String(100), nullable=True)
    materia = Column(String(100), nullable=True)
    pregunta_ids = Column(JSON, nullable=True)  # Lista de IDs de preguntas
    es_publica = Column(Boolean, default=True)
    creado_por = Column(String(255), nullable=True)
    fecha_creacion = Column(DateTime, server_default=func.now())
