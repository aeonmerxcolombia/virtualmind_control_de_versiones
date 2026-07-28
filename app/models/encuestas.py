from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Text,
    JSON,
    Boolean,
    ForeignKey,
)
from sqlalchemy.sql import func
from app.database.db import Base


class Encuesta(Base):
    __tablename__ = "encuestas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titulo = Column(String(500), nullable=False)
    descripcion = Column(Text, nullable=True)
    categoria = Column(String(100), nullable=True, index=True)
    estado = Column(
        String(50), nullable=True, default="borrador"
    )  # borrador, publicada, cerrada
    fecha_inicio = Column(DateTime, nullable=True)
    fecha_fin = Column(DateTime, nullable=True)
    es_anonima = Column(Boolean, default=False)
    requiere_login = Column(Boolean, default=True)
    configuracion = Column(JSON, nullable=True)
    creado_por = Column(String(255), nullable=True)
    fecha_creacion = Column(DateTime, server_default=func.now())
    fecha_actualizacion = Column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class PreguntaEncuesta(Base):
    __tablename__ = "preguntas_encuestas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    encuesta_id = Column(
        Integer, ForeignKey("encuestas.id"), nullable=False, index=True
    )
    orden = Column(Integer, nullable=False, default=0)
    texto = Column(Text, nullable=False)
    tipo = Column(
        String(50), nullable=False
    )  # opcion_multiple, multiple_select, texto, numero, escala, fecha
    opciones = Column(JSON, nullable=True)
    requerida = Column(Boolean, default=True)
    validacion = Column(JSON, nullable=True)


class RespuestaEncuesta(Base):
    __tablename__ = "respuestas_encuestas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    encuesta_id = Column(
        Integer, ForeignKey("encuestas.id"), nullable=False, index=True
    )
    usuario_id = Column(String(255), nullable=True)
    fecha_respuesta = Column(DateTime, server_default=func.now())
    ip_address = Column(String(50), nullable=True)
    estado = Column(String(50), default="completada")


class RespuestaPregunta(Base):
    __tablename__ = "respuestas_preguntas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    respuesta_encuesta_id = Column(
        Integer, ForeignKey("respuestas_encuestas.id"), nullable=False, index=True
    )
    pregunta_id = Column(Integer, ForeignKey("preguntas_encuestas.id"), nullable=False)
    valor = Column(Text, nullable=True)
    valor_json = Column(JSON, nullable=True)
