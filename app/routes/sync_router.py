"""
Sync Router - Endpoints para PWA offline con SQLite
Fase 1: schema, init, push, pull
"""

import json
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text, inspect
from sqlalchemy.orm import Session
from app.database.db import get_db, engine

router = APIRouter(prefix="/sync", tags=["sync"])

# Tablas críticas para funcionamiento offline
OFFLINE_TABLES = [
    "usuarios",
    "projects",
    "tareas",
    "modules",
    "units",
    "learning_activities",
    "folders",
    "archivos",
    "cronogramas",
    "clientes",
    "documentos",
    "biblioteca",
    "encuestas",
    "banco_preguntas",
    "libros_marc",
]

MAX_ROWS_PER_TABLE = 500


@router.get("/schema")
async def get_schema(db: Session = Depends(get_db)):
    """Devuelve el esquema DDL de las tablas offline"""
    inspector = inspect(engine)
    tables = []

    all_tables = inspector.get_table_names()
    offline = [t for t in all_tables if t in OFFLINE_TABLES]

    for table_name in offline:
        columns = inspector.get_columns(table_name)
        pks = inspector.get_pk_constraint(table_name).get("constrained_columns", [])

        col_defs = []
        for col in columns:
            col_type = str(col["type"]).upper()
            nullable = "" if col.get("nullable", True) else " NOT NULL"
            default = ""
            if col.get("default"):
                default = f" DEFAULT {col['default']}"
            pk = " PRIMARY KEY" if col["name"] in pks else ""
            col_defs.append(f"{col['name']} {col_type}{nullable}{default}{pk}")

        ddl = f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(col_defs)})"

        tables.append(
            {
                "name": table_name,
                "columns": [
                    {"name": c["name"], "type": str(c["type"])} for c in columns
                ],
                "primary_keys": pks,
                "ddl": ddl,
            }
        )

    return {"tables": tables, "count": len(tables)}


@router.post("/init")
async def sync_init(request: Request, db: Session = Depends(get_db)):
    """Vuelca datos iniciales para tablas offline"""
    body = await request.json()
    requested = body.get("tables", [])

    tables_to_sync = requested if requested else OFFLINE_TABLES
    inspector = inspect(engine)
    all_tables = inspector.get_table_names()
    tables_to_sync = [t for t in tables_to_sync if t in all_tables]

    data = {}
    for table_name in tables_to_sync:
        try:
            rows = db.execute(
                text(f"SELECT * FROM {table_name} LIMIT :limit"),
                {"limit": MAX_ROWS_PER_TABLE},
            ).fetchall()

            cols = rows[0]._fields if rows else []
            data[table_name] = [dict(zip(cols, row)) for row in rows]
        except Exception as e:
            data[table_name] = []
            print(f"[Sync] Error reading {table_name}: {e}")

    row_count = sum(len(v) for v in data.values())
    return {
        "data": data,
        "tables": len(data),
        "rows": row_count,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.post("/push")
async def sync_push(request: Request, db: Session = Depends(get_db)):
    """Recibe cambios del cliente local y los aplica al backend"""
    body = await request.json()
    changes = body.get("changes", [])

    results = {"applied": 0, "failed": 0, "errors": []}

    for change in changes:
        table = change.get("table")
        operation = change.get("operation")
        data_json = change.get("data", {})

        if not table or not operation:
            results["failed"] += 1
            continue

        try:
            if operation == "INSERT":
                cols = ", ".join(data_json.keys())
                vals = ", ".join([f":{k}" for k in data_json.keys()])
                db.execute(
                    text(f"INSERT INTO {table} ({cols}) VALUES ({vals})"), data_json
                )
                results["applied"] += 1

            elif operation == "UPDATE":
                pk = change.get("row_id")
                if not pk:
                    results["failed"] += 1
                    continue
                sets = ", ".join([f"{k} = :{k}" for k in data_json.keys()])
                data_json["_pk"] = pk
                db.execute(
                    text(f"UPDATE {table} SET {sets} WHERE id = :_pk"), data_json
                )
                results["applied"] += 1

            elif operation == "DELETE":
                pk = change.get("row_id")
                if not pk:
                    results["failed"] += 1
                    continue
                db.execute(text(f"DELETE FROM {table} WHERE id = :pk"), {"pk": pk})
                results["applied"] += 1

        except Exception as e:
            results["failed"] += 1
            results["errors"].append({"table": table, "error": str(e)})

    db.commit()
    return results


@router.post("/pull")
async def sync_pull(request: Request, db: Session = Depends(get_db)):
    """Devuelve cambios remotos desde un timestamp"""
    body = await request.json()
    since = body.get("since")
    tables = body.get("tables", OFFLINE_TABLES)

    if not since:
        return {"changes": [], "message": "No timestamp provided"}

    inspector = inspect(engine)
    all_tables = inspector.get_table_names()
    tables_to_check = [t for t in tables if t in all_tables]

    changes = {}
    for table_name in tables_to_check:
        try:
            cols = [c["name"] for c in inspector.get_columns(table_name)]
            if "updated_at" not in cols and "created_at" not in cols:
                continue

            ts_col = "updated_at" if "updated_at" in cols else "created_at"
            rows = db.execute(
                text(
                    f"SELECT * FROM {table_name} WHERE {ts_col} >= :since LIMIT :limit"
                ),
                {"since": since, "limit": 200},
            ).fetchall()

            if rows:
                col_names = rows[0]._fields
                changes[table_name] = [dict(zip(col_names, row)) for row in rows]
        except Exception as e:
            print(f"[Sync] Error pulling {table_name}: {e}")

    total = sum(len(v) for v in changes.values())
    return {
        "changes": changes,
        "total": total,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/status")
async def sync_status(db: Session = Depends(get_db)):
    """Estado de la sincronización - info para el cliente"""
    inspector = inspect(engine)
    all_tables = inspector.get_table_names()
    offline = [t for t in all_tables if t in OFFLINE_TABLES]

    stats = {}
    for table_name in offline:
        try:
            count = db.execute(
                text(f"SELECT COUNT(*) as cnt FROM {table_name}")
            ).scalar()
            stats[table_name] = count
        except:
            stats[table_name] = -1

    return {
        "offline_tables": OFFLINE_TABLES,
        "available_tables": offline,
        "stats": stats,
        "max_rows_per_table": MAX_ROWS_PER_TABLE,
    }
