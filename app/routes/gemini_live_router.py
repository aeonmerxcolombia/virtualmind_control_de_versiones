import os
import asyncio
import json
import logging
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status, Query
from google import genai
from google.genai import types

logger = logging.getLogger("GeminiLiveProxy")

router = APIRouter(prefix="/gemini-live", tags=["Gemini Live"])

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    logger.critical("GEMINI_API_KEY not defined")
    raise RuntimeError("MANDATORY: Define GEMINI_API_KEY environment variable")

MAX_CHUNK_BYTES = int(os.getenv("MAX_AUDIO_CHUNK_SIZE_BYTES", 65536))

MODELS = {
    "flash-2.5": "gemini-2.5-flash-native-audio-latest",
    "flash-3.1": "gemini-3.1-flash-live-preview",
    "translate-3.5": "gemini-3.5-live-translate-preview",
}

VOICES = ["Puck", "Charon", "Kore", "Fenrir", "Aoede"]

client = genai.Client(api_key=GEMINI_API_KEY)


def get_live_config(
    voice: str = "Puck",
    system_instruction: Optional[str] = None,
) -> types.LiveConnectConfig:
    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
            )
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                disabled=False,
            ),
        ),
    )
    if system_instruction:
        config.system_instruction = types.Content(
            parts=[types.Part(text=system_instruction)]
        )
    return config


@router.websocket("/ws")
async def gemini_live_proxy(
    websocket: WebSocket,
    model: str = Query(default="flash-3.1", enum=list(MODELS.keys())),
    voice: str = Query(default="Puck", enum=VOICES),
    system: Optional[str] = Query(default=None),
):
    await websocket.accept()
    logger.info(f"Client connected | model={model} voice={voice}")

    model_id = MODELS.get(model, MODELS["flash-2.5"])
    config = get_live_config(voice=voice, system_instruction=system)

    try:
        async with client.aio.live.connect(model=model_id, config=config) as session:
            logger.info(f"Gemini session established: {model_id}")

            async def pipeline_ingest():
                try:
                    while True:
                        message = await websocket.receive()

                        if "bytes" in message:
                            audio_data = message["bytes"]
                            if len(audio_data) > MAX_CHUNK_BYTES:
                                logger.warning(
                                    f"Audio chunk too large ({len(audio_data)}B), discarding"
                                )
                                continue

                            realtime_input = types.LiveClientRealtimeInput(
                                media_chunks=[
                                    types.Blob(
                                        data=audio_data,
                                        mime_type="audio/pcm;rate=16000",
                                    )
                                ]
                            )
                            await session.send(input=realtime_input)

                        elif "text" in message:
                            text = message["text"]
                            try:
                                data = json.loads(text)
                                if data.get("type") == "activity_start":
                                    await session.send(
                                        input=types.LiveClientRealtimeInput(
                                            activity_start=types.ActivityStart()
                                        )
                                    )
                                    logger.debug("Activity start sent to Gemini")
                                elif data.get("type") == "activity_end":
                                    await session.send(
                                        input=types.LiveClientRealtimeInput(
                                            activity_end=types.ActivityEnd()
                                        )
                                    )
                                    logger.debug("Activity end sent to Gemini")
                            except (json.JSONDecodeError, KeyError):
                                logger.info(f"Text instruction: {text[:200]}")
                                await session.send(input=text, end_of_turn=True)

                except WebSocketDisconnect:
                    logger.info("Client disconnected cleanly")
                except Exception as e:
                    logger.error(f"Ingest pipeline error: {e}", exc_info=True)

            async def pipeline_egress():
                try:
                    async for response in session.receive():
                        server_content = response.server_content
                        if server_content is None:
                            continue

                        model_turn = server_content.model_turn
                        if model_turn is not None:
                            for part in model_turn.parts:
                                if part.text is not None:
                                    await websocket.send_json(
                                        {"event": "transcription", "text": part.text}
                                    )
                                if part.inline_data is not None:
                                    await websocket.send_bytes(part.inline_data.data)

                        if server_content.input_transcription is not None:
                            text = server_content.input_transcription.text
                            if text:
                                await websocket.send_json(
                                    {"event": "user_speech", "text": text}
                                )

                        if server_content.output_transcription is not None:
                            text = server_content.output_transcription.text
                            if text:
                                await websocket.send_json(
                                    {"event": "ai_speech", "text": text}
                                )

                        if server_content.turn_complete:
                            await websocket.send_json(
                                {"event": "status", "status": "turn_complete"}
                            )
                            logger.info("Gemini turn complete")

                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    logger.error(f"Egress pipeline error: {e}", exc_info=True)

            await asyncio.gather(pipeline_ingest(), pipeline_egress())

    except Exception as e:
        logger.error(f"Failed to connect to Gemini Live API: {e}", exc_info=True)
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
    finally:
        logger.info("Connection closed, resources freed")


@router.get("/models")
async def list_models():
    return {
        "models": [{"id": k, "model": v} for k, v in MODELS.items()],
        "voices": VOICES,
    }
