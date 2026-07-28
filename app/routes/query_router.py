"""
Ejemplo de implementación de filtros avanzados con método QUERY (RFC 10008)
Como FastAPI aún no soporta QUERY nativamente, usamos POST con semántica segura
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

from app.database.db import get_db
from app.models.project import Project
from app.models.user import User

router = APIRouter(prefix="/query", tags=["Query Method RFC 10008"])


class FilterCondition(BaseModel):
    """Condición de filtro individual"""

    field: str
    operator: str  # eq, ne, gt, gte, lt, lte, in, like, between
    value: Any


class QueryRequest(BaseModel):
    """Request body para método QUERY"""

    filters: Optional[List[FilterCondition]] = []
    sort: Optional[str] = None  # Ej: "-created_at" (desc) o "name" (asc)
    limit: Optional[int] = 100
    offset: Optional[int] = 0
    select: Optional[List[str]] = None  # Campos específicos a retornar


class QueryResponse(BaseModel):
    """Response estándar para QUERY"""

    data: List[Dict[str, Any]]
    total: int
    limit: int
    offset: int
    cached: bool = False
    query_id: Optional[str] = None  # Para GET posterior (Location)


# Mapeo de operadores
OPERATORS = {
    "eq": lambda field, val: field == val,
    "ne": lambda field, val: field != val,
    "gt": lambda field, val: field > val,
    "gte": lambda field, val: field >= val,
    "lt": lambda field, val: field < val,
    "lte": lambda field, val: field <= val,
    "in": lambda field, val: field.in_(val),
    "like": lambda field, val: field.ilike(f"%{val}%"),
    "between": lambda field, val: field.between(val[0], val[1]),
}


def apply_filters(query, model, filters: List[FilterCondition]):
    """Aplica filtros dinámicos a la query"""
    for f in filters:
        if not hasattr(model, f.field):
            continue

        field = getattr(model, f.field)
        operator_func = OPERATORS.get(f.operator)

        if operator_func:
            query = query.filter(operator_func(field, f.value))

    return query


def apply_sort(query, model, sort: str):
    """Aplica ordenamiento"""
    if not sort:
        return query

    descending = sort.startswith("-")
    field_name = sort[1:] if descending else sort

    if hasattr(model, field_name):
        field = getattr(model, field_name)
        query = query.order_by(field.desc() if descending else field.asc())

    return query


@router.post("/projects", response_model=QueryResponse)
async def query_projects(
    request: QueryRequest = Body(...), db: Session = Depends(get_db)
):
    """
    QUERY method para proyectos con filtros avanzados

    Ejemplo de request:
    {
        "filters": [
            {"field": "status", "operator": "eq", "value": "activo"},
            {"field": "created_at", "operator": "gte", "value": "2026-01-01"},
            {"field": "client_id", "operator": "in", "value": ["123", "456"]}
        ],
        "sort": "-created_at",
        "limit": 50,
        "offset": 0,
        "select": ["id", "name", "status", "created_at"]
    }
    """

    # Construir query base
    query = db.query(Project)

    # Aplicar filtros
    if request.filters:
        query = apply_filters(query, Project, request.filters)

    # Aplicar ordenamiento
    if request.sort:
        query = apply_sort(query, Project, request.sort)

    # Contar total antes de paginar
    total = query.count()

    # Aplicar paginación
    query = query.offset(request.offset).limit(request.limit)

    # Ejecutar query
    projects = query.all()

    # Seleccionar campos si se especificaron
    if request.select:
        data = [
            {field: getattr(p, field) for field in request.select if hasattr(p, field)}
            for p in projects
        ]
    else:
        data = [
            {
                "id": p.id,
                "name": p.name,
                "status": p.status,
                "client_id": p.client_id,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None,
            }
            for p in projects
        ]

    # Generar query_id para cache (puedes usar Redis aquí)
    query_id = f"query_projects_{hash(str(request.dict()))}"

    return QueryResponse(
        data=data,
        total=total,
        limit=request.limit,
        offset=request.offset,
        cached=False,
        query_id=query_id,
    )


@router.get("/projects/{query_id}", response_model=QueryResponse)
async def get_cached_query(query_id: str):
    """
    GET para recuperar resultado cacheado de QUERY previo
    (Equivalente a Content-Location del RFC 10008)
    """
    # Aquí implementarías la recuperación desde cache (Redis, DB, etc.)
    # Por ahora retornamos un placeholder

    raise HTTPException(status_code=404, detail="Query cache not implemented yet")


@router.post("/users", response_model=QueryResponse)
async def query_users(request: QueryRequest = Body(...), db: Session = Depends(get_db)):
    """
    QUERY method para usuarios con filtros avanzados

    Ejemplo de request:
    {
        "filters": [
            {"field": "role", "operator": "eq", "value": "admin"},
            {"field": "active", "operator": "eq", "value": true},
            {"field": "email", "operator": "like", "value": "@gmail.com"}
        ],
        "sort": "email",
        "limit": 20
    }
    """

    query = db.query(User)

    if request.filters:
        query = apply_filters(query, User, request.filters)

    if request.sort:
        query = apply_sort(query, User, request.sort)

    total = query.count()
    query = query.offset(request.offset).limit(request.limit)
    users = query.all()

    data = [
        {
            "id": u.id,
            "email": u.email,
            "name": u.name,
            "role": u.role,
            "active": u.active,
        }
        for u in users
    ]

    return QueryResponse(
        data=data, total=total, limit=request.limit, offset=request.offset, cached=False
    )


@router.options("/projects")
async def options_projects():
    """
    OPTIONS para descubrir soporte de QUERY (RFC 10008 Section A.2)
    """
    return {"Allow": "POST, OPTIONS, HEAD", "Accept-Query": "application/json"}


@router.head("/projects")
async def head_projects():
    """
    HEAD para descubrir formatos de QUERY soportados (RFC 10008 Section A.3)
    """
    return {"Accept-Query": "application/json", "Content-Type": "application/json"}
