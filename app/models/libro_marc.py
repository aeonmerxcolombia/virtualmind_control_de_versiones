from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Float
from sqlalchemy.sql import func
from app.database.db import Base


class LibroMARC(Base):
    __tablename__ = "libros_marc"

    id = Column(Integer, primary_key=True, autoincrement=True)
    isbn = Column(String(20), nullable=True, index=True)
    titulo = Column(String(500), nullable=False)
    subtitulo = Column(String(500), nullable=True)
    autor = Column(String(300), nullable=True, index=True)
    edicion = Column(String(200), nullable=True)
    publicacion = Column(String(500), nullable=True)
    descripcion_fisica = Column(String(300), nullable=True)
    materias = Column(JSON, nullable=True)
    nota_bibliografica = Column(Text, nullable=True)
    cover_url = Column(String(500), nullable=True)
    resumen = Column(Text, nullable=True)
    idioma = Column(String(50), nullable=True, default="es")
    year_publicacion = Column(Integer, nullable=True)
    categoria = Column(String(100), nullable=True, index=True)
    estado = Column(String(50), nullable=True, default="activo")
    marc_raw = Column(JSON, nullable=True)
    archivo_libro = Column(String(500), nullable=True)
    archivo_nombre = Column(String(300), nullable=True)
    archivo_tipo = Column(String(100), nullable=True)
    creado_por = Column(String(255), nullable=True)
    fecha_creacion = Column(DateTime, server_default=func.now())
    fecha_actualizacion = Column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class LibroEjemplar(Base):
    __tablename__ = "libros_ejemplares"

    id = Column(Integer, primary_key=True, autoincrement=True)
    libro_id = Column(Integer, nullable=False, index=True)
    codigo_barras = Column(String(100), nullable=True, unique=True)
    ubicacion = Column(String(200), nullable=True)
    estado = Column(String(50), nullable=True, default="disponible")
    condicion = Column(String(100), nullable=True)
    notas = Column(Text, nullable=True)
    prestado_a = Column(String(255), nullable=True)
    fecha_prestamo = Column(DateTime, nullable=True)
    fecha_devolucion_esperada = Column(DateTime, nullable=True)
    fecha_creacion = Column(DateTime, server_default=func.now())
