from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query,
    Form,
    UploadFile,
    File,
)
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import requests
import os
import shutil

from app.database.db import SessionLocal
from app.auth.jwt_handler import verify_token
from app.models.libro_marc import LibroMARC, LibroEjemplar
from app.schemas.libro_marc_schema import (
    LibroMARCCreate,
    LibroMARCUpdate,
    LibroMARCOut,
    MARCParseRequest,
    MARCParseResponse,
    LibroEjemplarCreate,
    LibroEjemplarOut,
)
from app.services.marc import MARCProcessor, MARCValidationError
from app.services.ai.gemini_pool import get_gemini_key

router = APIRouter(prefix="/banco-libros", tags=["Banco de Libros MARC 21"])

GEMINI_MODEL = "gemini-2.5-flash"
LIBROS_DIR = "/home/ubuntu/backend.staging/documentos/libros"
os.makedirs(LIBROS_DIR, exist_ok=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/parse-marc", response_model=MARCParseResponse)
def parse_marc_registro(
    request: MARCParseRequest,
    token_data: dict = Depends(verify_token),
):
    try:
        record = MARCProcessor.parse_from_string_list(request.lines)
        MARCProcessor.validate(record)
        clean_data = MARCProcessor.serialize_clean(record)

        return MARCParseResponse(
            isbn=clean_data.get("isbn"),
            autor=clean_data.get("autor"),
            titulo=clean_data.get("titulo"),
            subtitulo=clean_data.get("subtitulo"),
            edicion=clean_data.get("edicion"),
            publicacion=clean_data.get("publicacion"),
            descripcion_fisica=clean_data.get("descripcion_fisica"),
            materias=clean_data.get("materias"),
            valid=True,
            errors=[],
        )
    except MARCValidationError as e:
        return MARCParseResponse(
            valid=False,
            errors=[str(e)],
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error al parsear: {str(e)}")


@router.post("/", response_model=LibroMARCOut)
def crear_libro(
    libro: LibroMARCCreate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    user_id = token_data.get("user_id", "")

    db_libro = LibroMARC(
        isbn=libro.isbn,
        titulo=libro.titulo,
        subtitulo=libro.subtitulo,
        autor=libro.autor,
        edicion=libro.edicion,
        publicacion=libro.publicacion,
        descripcion_fisica=libro.descripcion_fisica,
        materias=libro.materias,
        nota_bibliografica=libro.nota_bibliografica,
        cover_url=libro.cover_url,
        resumen=libro.resumen,
        idioma=libro.idioma,
        year_publicacion=libro.year_publicacion,
        categoria=libro.categoria,
        marc_raw=libro.marc_raw,
        creado_por=user_id,
    )
    db.add(db_libro)
    db.commit()
    db.refresh(db_libro)
    return db_libro


@router.post("/from-marc", response_model=LibroMARCOut)
def crear_libro_desde_marc(
    request: MARCParseRequest,
    categoria: Optional[str] = Form(None),
    cover_url: Optional[str] = Form(None),
    resumen: Optional[str] = Form(None),
    idioma: Optional[str] = Form("es"),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    try:
        record = MARCProcessor.parse_from_string_list(request.lines)
        MARCProcessor.validate(record)
        clean_data = MARCProcessor.serialize_clean(record)

        user_id = token_data.get("user_id", "")

        year = None
        if clean_data.get("publicacion"):
            import re

            match = re.search(r"\b(19|20)\d{2}\b", clean_data["publicacion"])
            if match:
                year = int(match.group())

        db_libro = LibroMARC(
            isbn=clean_data.get("isbn"),
            titulo=clean_data.get("titulo", "Sin título"),
            subtitulo=clean_data.get("subtitulo"),
            autor=clean_data.get("autor"),
            edicion=clean_data.get("edicion"),
            publicacion=clean_data.get("publicacion"),
            descripcion_fisica=clean_data.get("descripcion_fisica"),
            materias=clean_data.get("materias"),
            cover_url=cover_url,
            resumen=resumen,
            idioma=idioma,
            year_publicacion=year,
            categoria=categoria,
            marc_raw={"lines": request.lines, "parsed": clean_data},
            creado_por=user_id,
        )
        db.add(db_libro)
        db.commit()
        db.refresh(db_libro)
        return db_libro

    except MARCValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error: {str(e)}")


@router.get("/", response_model=List[LibroMARCOut])
def listar_libros(
    q: Optional[str] = Query(None),
    categoria: Optional[str] = Query(None),
    idioma: Optional[str] = Query(None),
    autor: Optional[str] = Query(None),
    materia: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    query = db.query(LibroMARC).filter(LibroMARC.estado == "activo")

    if q:
        f = f"%{q}%"
        query = query.filter(
            LibroMARC.titulo.ilike(f)
            | LibroMARC.autor.ilike(f)
            | LibroMARC.isbn.ilike(f)
            | LibroMARC.descripcion_fisica.ilike(f)
        )
    if categoria:
        query = query.filter(LibroMARC.categoria == categoria)
    if idioma:
        query = query.filter(LibroMARC.idioma == idioma)
    if autor:
        query = query.filter(LibroMARC.autor.ilike(f"%{autor}%"))
    if materia:
        query = query.filter(LibroMARC.materias.any(materia))

    return query.order_by(LibroMARC.fecha_creacion.desc()).all()


@router.get("/{libro_id}", response_model=LibroMARCOut)
def obtener_libro(
    libro_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return libro


@router.put("/{libro_id}", response_model=LibroMARCOut)
def actualizar_libro(
    libro_id: int,
    libro_update: LibroMARCUpdate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    update_data = libro_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(libro, field, value)

    db.commit()
    db.refresh(libro)
    return libro


@router.delete("/{libro_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_libro(
    libro_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    roles = token_data.get("roles", [])
    if "superadmin" not in roles and "admin" not in roles:
        raise HTTPException(status_code=403, detail="No tienes permiso para eliminar")

    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    libro.estado = "eliminado"
    db.commit()
    return None


@router.get("/categorias/listar")
def listar_categorias(
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libros = (
        db.query(LibroMARC.categoria)
        .filter(LibroMARC.estado == "activo", LibroMARC.categoria.isnot(None))
        .distinct()
        .all()
    )
    return [l[0] for l in libros if l[0]]


@router.get("/materias/listar")
def listar_materias(
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libros = (
        db.query(LibroMARC.materias)
        .filter(LibroMARC.estado == "activo", LibroMARC.materias.isnot(None))
        .all()
    )

    todas_materias = set()
    for libro in libros:
        if libro[0] and isinstance(libro[0], list):
            todas_materias.update(libro[0])

    return sorted(list(todas_materias))


@router.post("/{libro_id}/ejemplares", response_model=LibroEjemplarOut)
def agregar_ejemplar(
    libro_id: int,
    ejemplar: LibroEjemplarCreate,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    db_ejemplar = LibroEjemplar(
        libro_id=libro_id,
        codigo_barras=ejemplar.codigo_barras,
        ubicacion=ejemplar.ubicacion,
        estado=ejemplar.estado,
        condicion=ejemplar.condicion,
        notas=ejemplar.notas,
    )
    db.add(db_ejemplar)
    db.commit()
    db.refresh(db_ejemplar)
    return db_ejemplar


@router.delete("/{libro_id}/archivo")
def eliminar_archivo_libro(
    libro_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    if libro.archivo_libro and os.path.exists(libro.archivo_libro):
        try:
            os.remove(libro.archivo_libro)
        except Exception as e:
            print(f"[DEBUG] Error eliminando archivo: {e}")

    libro.archivo_libro = None
    libro.archivo_nombre = None
    libro.archivo_tipo = None
    db.commit()

    return {"ok": True, "mensaje": "Archivo eliminado"}


@router.get("/{libro_id}/ejemplares", response_model=List[LibroEjemplarOut])
def listar_ejemplares(
    libro_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    return db.query(LibroEjemplar).filter(LibroEjemplar.libro_id == libro_id).all()


@router.post("/ia/perfeccionar-marc")
def perfeccionar_marc_con_ia(
    request: MARCParseRequest,
    token_data: dict = Depends(verify_token),
):
    try:
        marc_text = "\n".join(request.lines)

        prompt = f"""Eres un experto bibliotecario especializado en el estándar MARC 21. 
Analiza el siguiente registro MARC y perfecciónalo:

1. Corrige cualquier error de formato
2. Completa campos faltantes si puedes inferirlos (edición, descripción física, etc.)
3. Sugiere materias (650) más precisas y completas
4. Asegúrate de que los indicadores sean correctos
5. Si falta el ISBN, sugiere uno plausible si conoces el libro

Registro MARC actual:
{marc_text}

Responde SOLO con el registro MARC perfeccionado, una línea por campo, en el mismo formato."""

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={get_gemini_key()}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(url, json=body, timeout=30)
        data = resp.json()

        result_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        lines_mejoradas = [l.strip() for l in result_text.split("\n") if l.strip()]

        record = MARCProcessor.parse_from_string_list(lines_mejoradas)
        try:
            MARCProcessor.validate(record)
            valid = True
            errores = []
        except MARCValidationError as e:
            valid = False
            errores = [str(e)]

        clean_data = MARCProcessor.serialize_clean(record)

        return {
            "lines_mejoradas": lines_mejoradas,
            "valid": valid,
            "errores": errores,
            "datos": clean_data,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error con IA: {str(e)}")


@router.post("/ia/generar-resumen")
def generar_resumen_ia(
    titulo: str = Form(...),
    autor: Optional[str] = Form(None),
    token_data: dict = Depends(verify_token),
):
    try:
        prompt = f"""Genera un resumen conciso (3-4 oraciones) del siguiente libro:

Título: {titulo}
{f"Autor: {autor}" if autor else ""}

Responde SOLO con el resumen, sin explicaciones adicionales."""

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={get_gemini_key()}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(url, json=body, timeout=30)
        data = resp.json()

        resumen = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        return {"resumen": resumen}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error con IA: {str(e)}")


@router.post("/ia/sugerir-materias")
def sugerir_materias_ia(
    titulo: str = Form(...),
    autor: Optional[str] = Form(None),
    token_data: dict = Depends(verify_token),
):
    try:
        prompt = f"""Eres un bibliotecario experto. Sugiere 5-8 materias/temas apropiados para clasificar el siguiente libro según el estándar MARC 21 (campo 650).

Título: {titulo}
{f"Autor: {autor}" if autor else ""}

Responde SOLO con una lista de materias separadas por comas, sin explicaciones.
Ejemplo: Literatura latinoamericana, Novela, Realismo mágico, Cultura colombiana"""

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={get_gemini_key()}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(url, json=body, timeout=30)
        data = resp.json()

        materias_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        materias = [m.strip() for m in materias_text.split(",") if m.strip()]

        return {"materias": materias}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error con IA: {str(e)}")


@router.post("/ia/sugerir-categoria")
def sugerir_categoria_ia(
    titulo: str = Form(...),
    autor: Optional[str] = Form(None),
    materias: Optional[str] = Form(None),
    token_data: dict = Depends(verify_token),
):
    try:
        prompt = f"""Sugiere UNA categoría principal para clasificar este libro en una biblioteca.

Título: {titulo}
{f"Autor: {autor}" if autor else ""}
{f"Materias: {materias}" if materias else ""}

Responde SOLO con el nombre de la categoría, sin explicaciones.
Ejemplos: Literatura, Ciencias, Historia, Filosofía, Arte, Tecnología, Educación, Economía"""

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={get_gemini_key()}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(url, json=body, timeout=30)
        data = resp.json()

        categoria = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        return {"categoria": categoria}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error con IA: {str(e)}")


@router.post("/{libro_id}/ia/mejorar")
def mejorar_libro_con_ia(
    libro_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    try:
        prompt = f"""Eres un bibliotecario experto. Analiza este libro y genera:
1. Un resumen profesional (3-4 oraciones)
2. 5-8 materias apropiadas (separadas por comas)
3. Una categoría principal

Título: {libro.titulo}
Autor: {libro.autor or "Desconocido"}
ISBN: {libro.isbn or "N/A"}
Publicación: {libro.publicacion or "N/A"}

Responde en formato JSON con las claves: resumen, materias (array), categoria"""

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={get_gemini_key()}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(url, json=body, timeout=30)
        data = resp.json()

        result_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        import json

        try:
            resultado = json.loads(result_text)
        except:
            resultado = {"resumen": result_text, "materias": [], "categoria": "General"}

        if resultado.get("resumen"):
            libro.resumen = resultado["resumen"]
        if resultado.get("materias"):
            libro.materias = resultado["materias"]
        if resultado.get("categoria"):
            libro.categoria = resultado["categoria"]

        db.commit()
        db.refresh(libro)

        return {
            "ok": True,
            "resumen": libro.resumen,
            "materias": libro.materias,
            "categoria": libro.categoria,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error con IA: {str(e)}")


def extraer_texto_libro(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    try:
        if ext == ".pdf":
            import pdfplumber

            with pdfplumber.open(filepath) as pdf:
                pages_to_read = min(40, len(pdf.pages))
                text = "\n".join(
                    page.extract_text() or "" for page in pdf.pages[:pages_to_read]
                )
            return text
        elif ext == ".docx":
            import docx

            doc = docx.Document(filepath)
            text = "\n".join([p.text for p in doc.paragraphs[:200]])
            return text
        elif ext == ".txt":
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()[:100000]
        else:
            return f"Formato no soportado: {ext}"
    except Exception as e:
        return f"Error al extraer texto: {str(e)}"


def parsear_libro_con_gemini(texto: str) -> dict:
    api_key = get_gemini_key()
    print(
        f"[DEBUG] API Key obtenida: {'SI (' + api_key[:20] + '...)' if api_key else 'NO'}"
    )

    if not api_key:
        return {"error": "No hay API key de Gemini configurada"}

    prompt = f"""Eres un bibliotecario experto en el estándar MARC 21 y metadatos bibliográficos.
Analiza el siguiente texto extraído de un libro (primeras 40 páginas) y extrae TODOS los metadatos posibles.

INSTRUCCIONES CLAVE:
- Busca el ISBN en páginas de créditos, contraportada o página legal
- El autor va en formato "Apellido, Nombre" (ej: "García Márquez, Gabriel")
- Si no encuentras ISBN, déjalo null
- Para materias, identifica al menos 5-8 temas relevantes del contenido
- Para categoría, elige UNA de: Literatura, Ciencias, Historia, Filosofía, Arte, Tecnología, Educación, Economía, Psicología, Religión, Derecho, Medicina, Ingeniería, Matemáticas, Biografía, Infantil, Poesía, Teatro, Ensayo, Autoayuda, Negocios, Política, Sociología, Esoterismo, Otros
- El idioma detecta del texto (es/en/fr/pt/de/it)
- Si el año no aparece explícitamente, estima basado en contexto o déjalo null
- El resumen debe ser de 3-5 oraciones descriptivas del contenido

TEXTO DEL LIBRO:
---
{texto[:25000]}
---

Responde ÚNICAMENTE con JSON válido en este formato exacto (sin markdown, sin explicaciones):
{{
    "titulo": "Título completo",
    "subtitulo": "Subtítulo o null",
    "autor": "Apellido, Nombre",
    "isbn": "ISBN sin guiones o null",
    "edicion": "Edición o null",
    "publicacion": "Ciudad : Editorial, Año o null",
    "descripcion_fisica": "Páginas ; cm o null",
    "materias": ["materia1", "materia2", "materia3", "materia4", "materia5"],
    "categoria": "Categoría principal",
    "idioma": "es",
    "year_publicacion": 2023,
    "resumen": "Resumen de 3-5 oraciones"
}}"""

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={api_key}"
        body = {"contents": [{"parts": [{"text": prompt}]}]}

        print(f"[DEBUG] Llamando a Gemini API...")
        resp = requests.post(url, json=body, timeout=90)
        print(f"[DEBUG] Respuesta de Gemini status: {resp.status_code}")

        data = resp.json()
        print(f"[DEBUG] Respuesta completa: {str(data)[:500]}")

        if resp.status_code != 200:
            error_msg = data.get("error", {}).get(
                "message", "Error desconocido de Gemini"
            )
            print(f"[DEBUG] Error de Gemini: {error_msg}")
            return {"error": f"Gemini API error: {error_msg}"}

        result_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        print(f"[DEBUG] Texto resultado: {result_text[:500]}")

        if not result_text:
            return {"error": "Gemini no devolvió texto"}

        import json

        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
            result_text = result_text.strip()

        try:
            resultado = json.loads(result_text)
            return resultado
        except Exception as e:
            print(f"[DEBUG] Error parseando JSON: {e}")
            return {"error": f"No se pudo parsear la respuesta de IA: {str(e)}"}
    except Exception as e:
        print(f"[DEBUG] Error llamando a Gemini: {e}")
        return {"error": str(e)}


@router.post("/subir-libro")
async def subir_libro_con_archivo(
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    ext = os.path.splitext(archivo.filename)[1].lower()
    if ext not in (".pdf", ".docx", ".txt"):
        raise HTTPException(status_code=400, detail="Solo se aceptan PDF, DOCX o TXT")

    user_id = token_data.get("user_id", "")
    filename = f"libro_{user_id}_{datetime.now().timestamp()}_{archivo.filename}"
    filepath = os.path.join(LIBROS_DIR, filename)

    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)

    texto_extraido = extraer_texto_libro(filepath)

    print(f"[DEBUG] Texto extraído del PDF: {len(texto_extraido)} caracteres")
    print(f"[DEBUG] Primeros 500 chars: {texto_extraido[:500]}")

    datos_parseados = parsear_libro_con_gemini(texto_extraido)
    print(f"[DEBUG] Datos parseados: {datos_parseados}")

    libro = LibroMARC(
        titulo=datos_parseados.get("titulo")
        or archivo.filename.replace(".pdf", "")
        .replace(".docx", "")
        .replace(".txt", ""),
        subtitulo=datos_parseados.get("subtitulo"),
        autor=datos_parseados.get("autor"),
        isbn=datos_parseados.get("isbn"),
        edicion=datos_parseados.get("edicion"),
        publicacion=datos_parseados.get("publicacion"),
        descripcion_fisica=datos_parseados.get("descripcion_fisica"),
        materias=datos_parseados.get("materias", []),
        categoria=datos_parseados.get("categoria"),
        idioma=datos_parseados.get("idioma", "es"),
        year_publicacion=datos_parseados.get("year_publicacion"),
        resumen=datos_parseados.get("resumen"),
        archivo_libro=filepath,
        archivo_nombre=archivo.filename,
        archivo_tipo=ext,
        creado_por=user_id,
    )

    db.add(libro)
    db.commit()
    db.refresh(libro)

    if "error" in datos_parseados:
        return {
            "mensaje": "Archivo subido pero no se pudo parsear automáticamente. Puedes intentar extraer metadatos manualmente.",
            "libro_id": libro.id,
            "archivo": filename,
            "error_parse": datos_parseados.get("error"),
            "datos": {
                "titulo": libro.titulo,
            },
        }

    return {
        "mensaje": "Libro subido y parseado exitosamente",
        "libro_id": libro.id,
        "datos": {
            "titulo": libro.titulo,
            "autor": libro.autor,
            "isbn": libro.isbn,
            "materias": libro.materias,
            "categoria": libro.categoria,
        },
    }

    libro = LibroMARC(
        titulo=datos_parseados.get("titulo", "Sin título"),
        subtitulo=datos_parseados.get("subtitulo"),
        autor=datos_parseados.get("autor"),
        isbn=datos_parseados.get("isbn"),
        edicion=datos_parseados.get("edicion"),
        publicacion=datos_parseados.get("publicacion"),
        descripcion_fisica=datos_parseados.get("descripcion_fisica"),
        materias=datos_parseados.get("materias", []),
        categoria=datos_parseados.get("categoria"),
        idioma=datos_parseados.get("idioma", "es"),
        year_publicacion=datos_parseados.get("year_publicacion"),
        resumen=datos_parseados.get("resumen"),
        archivo_libro=filepath,
        archivo_nombre=archivo.filename,
        archivo_tipo=ext,
        creado_por=user_id,
    )

    db.add(libro)
    db.commit()
    db.refresh(libro)

    return {
        "mensaje": "Libro subido y parseado exitosamente",
        "libro_id": libro.id,
        "datos": {
            "titulo": libro.titulo,
            "autor": libro.autor,
            "isbn": libro.isbn,
            "materias": libro.materias,
            "categoria": libro.categoria,
        },
    }


@router.post("/{libro_id}/subir-archivo")
async def subir_archivo_a_libro(
    libro_id: int,
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    ext = os.path.splitext(archivo.filename)[1].lower()
    if ext not in (".pdf", ".docx", ".txt"):
        raise HTTPException(status_code=400, detail="Solo se aceptan PDF, DOCX o TXT")

    user_id = token_data.get("user_id", "")
    filename = f"libro_{libro_id}_{datetime.now().timestamp()}_{archivo.filename}"
    filepath = os.path.join(LIBROS_DIR, filename)

    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)

    libro.archivo_libro = filepath
    libro.archivo_nombre = archivo.filename
    libro.archivo_tipo = ext
    db.commit()

    return {"ok": True, "archivo": archivo.filename}


@router.get("/{libro_id}/descargar")
def descargar_libro(
    libro_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    if not libro.archivo_libro or not os.path.exists(libro.archivo_libro):
        raise HTTPException(status_code=404, detail="Archivo no encontrado")

    from fastapi.responses import FileResponse

    return FileResponse(
        libro.archivo_libro,
        filename=libro.archivo_nombre or "libro",
        media_type="application/octet-stream",
    )


@router.post("/{libro_id}/extraer-metadatos")
def extraer_metadatos_ia(
    libro_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    libro = db.query(LibroMARC).filter(LibroMARC.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    if not libro.archivo_libro or not os.path.exists(libro.archivo_libro):
        raise HTTPException(
            status_code=400, detail="El libro no tiene archivo asociado"
        )

    texto_extraido = extraer_texto_libro(libro.archivo_libro)
    datos_parseados = parsear_libro_con_gemini(texto_extraido)

    if "error" in datos_parseados:
        return {
            "ok": False,
            "mensaje": "No se pudieron extraer metadatos con IA",
            "error": datos_parseados["error"],
            "sugerencia": "Intenta de nuevo en unos momentos o verifica que el archivo tenga texto legible",
        }

    for key, value in datos_parseados.items():
        if value and hasattr(libro, key):
            setattr(libro, key, value)

    db.commit()
    db.refresh(libro)

    return {
        "ok": True,
        "mensaje": "Metadatos extraídos y actualizados",
        "datos": datos_parseados,
    }
