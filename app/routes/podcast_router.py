# app/routes/podcast_router.py

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Form,
    Body,
)
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import uuid
import asyncio
import edge_tts
from pydub import AudioSegment

from app.database.db import SessionLocal
from app.auth.jwt_handler import verify_token
from app.models.podcast import Podcast
from app.schemas.podcast_schema import PodcastOut
from app.services.log_service import registrar_log
from app.routes.tts_router import _fmt_rate, _fmt_pitch

router = APIRouter(prefix="/podcasts", tags=["Podcasts"])

PODCAST_DIR = "/home/ubuntu/backend/static/podcasts"
BACKGROUND_DIR = "/home/ubuntu/backend/static/podcasts/backgrounds"
os.makedirs(PODCAST_DIR, exist_ok=True)
os.makedirs(BACKGROUND_DIR, exist_ok=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Subir audio de fondo (background music library)
@router.post("/backgrounds", status_code=status.HTTP_201_CREATED)
async def upload_background(
    file: UploadFile = File(...),
    token_data: dict = Depends(verify_token),
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".mp3", ".wav", ".ogg", ".m4a", ".flac"]:
        raise HTTPException(
            status_code=400,
            detail="Formato no soportado. Usa MP3, WAV, OGG, M4A o FLAC",
        )
    name = file.filename
    filename = f"bg_{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(BACKGROUND_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(await file.read())
    url = f"https://gestordecursos.pegui.edu.co:8000/static/podcasts/backgrounds/{filename}"
    return {"filename": name, "url": url, "id": filename}


@router.get("/backgrounds")
async def list_backgrounds(token_data: dict = Depends(verify_token)):
    files = []
    for f in os.listdir(BACKGROUND_DIR):
        if os.path.isfile(os.path.join(BACKGROUND_DIR, f)):
            files.append(
                {
                    "id": f,
                    "url": f"https://gestordecursos.pegui.edu.co:8000/static/podcasts/backgrounds/{f}",
                    "filename": f,
                }
            )
    return sorted(files, key=lambda x: x["filename"])


@router.delete("/backgrounds/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_background(file_id: str, token_data: dict = Depends(verify_token)):
    filepath = os.path.join(BACKGROUND_DIR, file_id)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    os.remove(filepath)


# Subir podcast con archivo (mp3, wav) y metadata
@router.post("/", response_model=PodcastOut, status_code=status.HTTP_201_CREATED)
async def upload_podcast(
    titulo: str = Form(...),
    descripcion: Optional[str] = Form(None),
    duracion_segundos: Optional[int] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    UPLOAD_DIR = "/home/ubuntu/backend/static/podcasts"
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".mp3", ".wav", ".webm", ".ogg"]:
        raise HTTPException(status_code=400, detail="Formato no soportado")
    filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(UPLOAD_DIR, filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    url = f"https://gestordecursos.pegui.edu.co:8000/static/podcasts/{filename}"

    uid = token_data["user_id"]

    podcast = Podcast(
        titulo=titulo,
        descripcion=descripcion,
        archivo_url=url,
        tipo=file.content_type,
        subido_por=uid,
        duracion_segundos=duracion_segundos,
    )
    db.add(podcast)
    db.commit()
    db.refresh(podcast)

    registrar_log(
        db=db,
        usuario_id=uid,
        tipo_evento="podcast_subido",
        descripcion=f"Podcast '{titulo}' subido por usuario ID {uid}",
    )
    return podcast


@router.post("/generar", response_model=PodcastOut, status_code=status.HTTP_201_CREATED)
async def generate_podcast(
    titulo: str = Form(...),
    descripcion: Optional[str] = Form(None),
    texto: str = Form(...),
    voz: str = Form("es-CO-SalomeNeural"),
    rate: str = Form("0"),
    pitch: str = Form("0"),
    usar_clonacion: bool = Form(False),
    background_url: Optional[str] = Form(None),
    background_volume: float = Form(0.3),
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    uid = token_data["user_id"]
    voice_file = None

    # 1. Generate TTS / voice audio
    if usar_clonacion:
        voice_filename = f"podcast_clon_{uuid.uuid4().hex}.wav"
        voice_file = os.path.join(PODCAST_DIR, voice_filename)
        try:
            from app.routes.clonar_voz_router import _get_model

            model = _get_model()
            model.tts_to_file(text=texto, file_path=voice_file, language="es")
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error en clonación de voz: {str(e)}"
            )
    else:
        voice_filename = f"podcast_tts_{uuid.uuid4().hex}.mp3"
        voice_file = os.path.join(PODCAST_DIR, voice_filename)
        try:
            communicate = edge_tts.Communicate(
                texto, voz, rate=_fmt_rate(rate), pitch=_fmt_pitch(pitch)
            )
            await communicate.save(voice_file)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error en TTS: {str(e)}")

    # 2. Mix with background if provided
    if background_url and background_url.strip():
        try:
            voice_audio = AudioSegment.from_file(voice_file)
            bg_path = None

            # background_url can be a URL or an id (filename)
            local_bg = os.path.join(
                BACKGROUND_DIR, os.path.basename(background_url.rstrip("/"))
            )
            if os.path.exists(local_bg):
                bg_path = local_bg
            else:
                # Try downloading from URL
                import httpx

                bg_filename = f"bg_tmp_{uuid.uuid4().hex}.mp3"
                bg_path = os.path.join(PODCAST_DIR, bg_filename)
                async with httpx.AsyncClient() as client:
                    resp = await client.get(background_url)
                    resp.raise_for_status()
                    with open(bg_path, "wb") as f:
                        f.write(resp.content)

            bg_audio = AudioSegment.from_file(bg_path)

            # Loop background if shorter than voice
            if len(bg_audio) < len(voice_audio):
                repeats = (len(voice_audio) // len(bg_audio)) + 1
                bg_audio = bg_audio * repeats

            # Trim background to match voice length
            bg_audio = bg_audio[: len(voice_audio)]

            # Reduce background volume
            bg_audio = bg_audio - abs(
                background_volume * 20
            )  # convert 0-1 to dB reduction

            # Overlay: voice over background
            mixed = bg_audio.overlay(voice_audio)

            # Export mixed file
            mixed_filename = f"podcast_mixed_{uuid.uuid4().hex}.mp3"
            mixed_path = os.path.join(PODCAST_DIR, mixed_filename)
            mixed.export(mixed_path, format="mp3", bitrate="192k")

            # Remove temp voice file
            if os.path.exists(voice_file):
                os.remove(voice_file)

            # Clean up temp bg download
            if (
                bg_path
                and "bg_tmp_" in os.path.basename(bg_path)
                and os.path.exists(bg_path)
            ):
                os.remove(bg_path)

            voice_file = mixed_path
            voice_filename = mixed_filename
        except Exception as e:
            pass

    url = f"https://gestordecursos.pegui.edu.co:8000/static/podcasts/{voice_filename}"

    podcast = Podcast(
        titulo=titulo,
        descripcion=descripcion,
        archivo_url=url,
        tipo="audio/mpeg",
        subido_por=uid,
        duracion_segundos=None,
    )
    db.add(podcast)
    db.commit()
    db.refresh(podcast)

    registrar_log(
        db=db,
        usuario_id=uid,
        tipo_evento="podcast_generado_ia",
        descripcion=f"Podcast '{titulo}' generado con IA por usuario ID {uid}",
    )
    return podcast


# Listar todos los podcasts (sin filtros)
@router.get("/", response_model=List[PodcastOut])
def list_podcasts(
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    return db.query(Podcast).order_by(Podcast.fecha_creacion.desc()).all()


# Obtener podcast individual
@router.get("/{podcast_id}", response_model=PodcastOut)
def get_podcast(
    podcast_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    podcast = db.query(Podcast).filter(Podcast.id == podcast_id).first()
    if not podcast:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Podcast no encontrado")
    return podcast


# Eliminar podcast
@router.delete("/{podcast_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_podcast(
    podcast_id: int,
    db: Session = Depends(get_db),
    token_data: dict = Depends(verify_token),
):
    podcast = db.query(Podcast).filter(Podcast.id == podcast_id).first()
    if not podcast:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Podcast no encontrado")
    registrar_log(
        db=db,
        usuario_id=token_data["user_id"],
        tipo_evento="podcast_eliminado",
        descripcion=f"Podcast '{podcast.titulo}' (ID {podcast_id}) eliminado por usuario ID {token_data['user_id']}",
    )
    db.delete(podcast)
    db.commit()
