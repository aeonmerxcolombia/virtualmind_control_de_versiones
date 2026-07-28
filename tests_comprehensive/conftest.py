import sqlite3
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.db import Base, get_db
from app.auth.hashing import Hash
from app.auth.jwt_handler import create_access_token

SQLALCHEMY_DATABASE_URL = "sqlite://"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def _register_collation(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        dbapi_connection.create_collation("utf8mb4_unicode_ci", lambda a, b: 0)


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    return TestClient(app)


# --- Role Fixtures ---


@pytest.fixture
def role_superadmin(db):
    from app.models.role import Role

    r = Role(id=1, name="superadmin")
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@pytest.fixture
def role_admin(db):
    from app.models.role import Role

    r = Role(id=2, name="admin")
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@pytest.fixture
def role_abogado(db):
    from app.models.role import Role

    r = Role(id=3, name="abogado")
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@pytest.fixture
def role_cliente(db):
    from app.models.role import Role

    r = Role(id=4, name="cliente")
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


# --- User Fixtures ---


@pytest.fixture
def user_superadmin(db, role_superadmin):
    from app.models.user import User

    u = User(
        uid="uid-sa-001",
        nombre="Admin Principal",
        tipo_documento="CC",
        documento="1000000001",
        email="admin@test.com",
        password=Hash.encrypt("Admin123!"),
        estado=True,
    )
    u.roles.append(role_superadmin)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture
def user_regular(db, role_abogado):
    from app.models.user import User

    u = User(
        uid="uid-reg-002",
        nombre="Usuario Regular",
        tipo_documento="CC",
        documento="1000000002",
        email="regular@test.com",
        password=Hash.encrypt("User123!"),
        estado=True,
    )
    u.roles.append(role_abogado)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture
def user_inactive(db, role_admin):
    from app.models.user import User

    u = User(
        uid="uid-inac-003",
        nombre="Usuario Inactivo",
        tipo_documento="CC",
        documento="1000000003",
        email="inactive@test.com",
        password=Hash.encrypt("Inactive123!"),
        estado=False,
    )
    u.roles.append(role_admin)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture
def user_cliente(db, role_cliente):
    from app.models.user import User

    u = User(
        uid="uid-cli-004",
        nombre="Cliente Test",
        tipo_documento="NIT",
        documento="900000004",
        email="cliente@test.com",
        password=Hash.encrypt("Cliente123!"),
        estado=True,
    )
    u.roles.append(role_cliente)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# --- Auth Token Fixtures ---


@pytest.fixture
def token_sa(user_superadmin):
    return create_access_token(
        {
            "user_id": user_superadmin.uid,
            "email": user_superadmin.email,
            "roles": ["superadmin"],
            "nombre": user_superadmin.nombre,
        }
    )


@pytest.fixture
def headers_sa(token_sa):
    return {"Authorization": f"Bearer {token_sa}"}


@pytest.fixture
def token_regular(user_regular):
    return create_access_token(
        {
            "user_id": user_regular.uid,
            "email": user_regular.email,
            "roles": ["abogado"],
            "nombre": user_regular.nombre,
        }
    )


@pytest.fixture
def headers_regular(token_regular):
    return {"Authorization": f"Bearer {token_regular}"}


@pytest.fixture
def token_cliente(user_cliente):
    return create_access_token(
        {
            "user_id": user_cliente.uid,
            "email": user_cliente.email,
            "roles": ["cliente"],
            "nombre": user_cliente.nombre,
        }
    )


@pytest.fixture
def headers_cliente(token_cliente):
    return {"Authorization": f"Bearer {token_cliente}"}


@pytest.fixture
def token_inactive(user_inactive):
    return create_access_token(
        {
            "user_id": user_inactive.uid,
            "email": user_inactive.email,
            "roles": ["admin"],
            "nombre": user_inactive.nombre,
        }
    )


# --- Domain Fixtures ---


@pytest.fixture
def project(db, user_superadmin):
    from app.models.project import Project

    p = Project(
        name="Proyecto de Prueba",
        client_id=user_superadmin.uid,
        codigo_referencia="PRY-001",
        estado="activo",
        description="Proyecto para testing",
        tipo_proyecto="curso_virtual",
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@pytest.fixture
def project_inactive(db, user_superadmin):
    from app.models.project import Project

    p = Project(
        name="Proyecto Inactivo",
        client_id=user_superadmin.uid,
        codigo_referencia="PRY-002",
        estado="inactivo",
        description="Inactivo",
        tipo_proyecto="capacitacion",
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@pytest.fixture
def fase(db, project):
    from app.models.fase import Fase

    f = Fase(nombre="Fase de Prueba", project_id=project.id, orden=1)
    db.add(f)
    db.commit()
    db.refresh(f)
    return f


@pytest.fixture
def etapa(db, fase):
    from app.models.etapa import Etapa

    e = Etapa(nombre="Etapa de Prueba", fase_id=fase.id, orden=1)
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


@pytest.fixture
def tarea(db, project, etapa, user_superadmin):
    from app.models.tarea import Tarea

    t = Tarea(
        titulo="Tarea de Prueba",
        descripcion="Desc",
        project_id=project.id,
        etapa_id=etapa.id,
        asignado_a=user_superadmin.uid,
        estado="pendiente",
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@pytest.fixture
def permission(db):
    from app.models.permission import Permission

    p = Permission(name="users.read", description="Leer usuarios")
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@pytest.fixture
def cronograma(db, project):
    from app.models.cronograma import Cronograma
    from datetime import date, timedelta

    c = Cronograma(
        project_id=project.id,
        fecha_inicio=date.today(),
        fecha_fin=date.today() + timedelta(days=30),
        estado="activo",
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture
def cliente_profile(db, user_cliente):
    from app.models.client_profile import ClientProfile

    cp = ClientProfile(
        user_id=user_cliente.uid,
        nombre_empresa="Empresa Test SAS",
        email_contacto="contacto@empresatest.com",
        telefono="3001234567",
        tipo="empresa",
        estado="activo",
    )
    db.add(cp)
    db.commit()
    db.refresh(cp)
    return cp
