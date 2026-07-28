# app/models/fase.py
from sqlalchemy import Column, BigInteger, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.database.db import Base


class Fase(Base):
    __tablename__ = "fases"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    nombre = Column(String(255), nullable=False)
    descripcion = Column(String(500), nullable=True)
    orden = Column(Integer, nullable=False, default=0)
    project_id = Column(
        BigInteger, ForeignKey("projects.id"), nullable=False, index=True
    )

    etapas = relationship(
        "Etapa",
        back_populates="fase",
        cascade="all, delete-orphan",
        order_by="Etapa.orden",
    )

    project = relationship("Project", back_populates="fases", foreign_keys=[project_id])

    tareas = relationship("Tarea", back_populates="fase", cascade="all, delete-orphan")
