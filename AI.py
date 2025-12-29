# AI.py - Módulo principal para análisis de videos en YouTube
# Versión final: Usa Whisper local para transcripción y Ollama para resumen/insights (IA gratuita local)

import os
import json
import time  # Para timestamps en nombres de archivos
from googleapiclient.discovery import build
from pytubefix import YouTube
import whisper  # Para transcripción local con Whisper
import ollama  # Para resumen/insights con modelo local (e.g., llama3)

# NOTA: Asegúrate de tener instalados:
# - pip install openai-whisper pytubefix google-api-python-client ollama
# - Instala Ollama desde https://ollama.com/ y descarga un modelo, e.g., ollama pull llama3
# - También necesitas ffmpeg instalado para Whisper[](https://ffmpeg.org/download.html)
# - Cargar API key de YouTube desde variable de entorno
YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY")

# Inicializar cliente de YouTube
youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)

# Modelo de Whisper a usar (elige según tu hardware: tiny, base, small, medium, large)
WHISPER_MODEL = "base"  # Cambia a "medium" o "large" para mejor precisión, pero más lento

# Modelo de Ollama para resumen (debe estar descargado)
OLLAMA_MODEL = "llama3"  # O cualquier otro modelo disponible en Ollama


# ---------------------------
# 1. Obtener videos de un canal
# ---------------------------
def get_videos_from_channel(channel_id, max_results=5):
    """
    Obtiene los videos más recientes de un canal de YouTube usando la API de YouTube Data.

    Args:
        channel_id (str): El ID del canal de YouTube.
        max_results (int): Número máximo de videos a retornar (default: 5).

    Returns:
        list: Lista de diccionarios con video_id y title.
    """
    try:
        response = youtube.search().list(
            part="snippet",
            channelId=channel_id,
            maxResults=max_results,
            order="date"
        ).execute()

        videos = []
        for item in response.get("items", []):
            if item["id"]["kind"] == "youtube#video":
                videos.append({
                    "video_id": item["id"]["videoId"],
                    "title": item["snippet"]["title"]
                })
        return videos
    except Exception as e:
        print(f"Error al obtener videos: {e}")
        return []


# ---------------------------
# Nueva función: Obtener título de un video por ID
# ---------------------------
def get_video_title(video_id):
    """
    Obtiene el título de un video usando pytubefix.

    Args:
        video_id (str): El ID del video.

    Returns:
        str: El título del video, o "Video sin título" si falla.
    """
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        yt = YouTube(url)
        return yt.title
    except Exception as e:
        print(f"Error al obtener título: {e}")
        return "Video sin título"


# ---------------------------
# 2. Descargar audio del video
# ---------------------------
def download_audio(video_id, output=None):
    """
    Descarga el stream de audio de un video de YouTube usando pytubefix.

    Args:
        video_id (str): El ID del video de YouTube.
        output (str): Nombre del archivo de audio descargado (default: genera uno con timestamp).

    Returns:
        str: Ruta al archivo de audio descargado.
    """
    if output is None:
        timestamp = int(time.time())
        output = f"audio_{timestamp}.mp3"

    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        yt = YouTube(url)
        stream = yt.streams.filter(only_audio=True).first()
        stream.download(filename=output)
        return output
    except Exception as e:
        print(f"Error al descargar audio: {e}")
        return None


# ---------------------------
# 3. Transcribir audio usando Whisper local
# ---------------------------
def transcribe_audio(file_path):
    """
    Transcribe el archivo de audio usando el modelo Whisper local.

    Args:
        file_path (str): Ruta al archivo de audio.

    Returns:
        str: El texto transcrito.
    """
    try:
        model = whisper.load_model(WHISPER_MODEL)
        result = model.transcribe(file_path)
        return result["text"]
    except Exception as e:
        print(f"Error al transcribir audio: {e}")
        return ""


# ---------------------------
# 4. Extraer insights de trading usando Ollama (IA local gratuita)
# ---------------------------
def extract_trading_insights(text, language="es"):
    """
    Usa Ollama para extraer insights de trading del texto transcrito.

    Args:
        text (str): El texto transcrito del video.
        language (str): Idioma del prompt (default: "es" para español).

    Returns:
        dict: Diccionario estructurado en JSON con los insights extraídos.
    """
    if language == "es":
        prompt = f"""
        A partir de la siguiente transcripción de un vídeo, genera un resumen detallado y coherente del video, dividido en secciones claras (usa headings como ## Introducción, ## Temática Principal, ## Enseñanzas Clave, ## Creatividad e Innovación, ## Conclusiones - cada sección un párrafo detallado explicando la temática general, enseñanzas o lecciones aprendidas, elementos creativos o innovadores, y takeaways principales).

        Transcripción: {text}

        Devuélvelo SOLO en JSON estructurado, SIN NINGÚN TEXTO ADICIONAL antes o después. Usa clave como: 
        "resumen_detallado".
        "resumen_detallado" debe ser un string con el resumen completo dividido en secciones con headings (##).
        Comienza directamente con {{ y termina con }}.
        Ejemplo: {{"resumen_detallado": "## Introducción\\nTexto intro...\\n## Temática Principal\\nTexto..."}}
        Only respond with valid JSON and nothing else.
        """
    else:
        # Versión en inglés como fallback
        prompt = f"""
        From the following transcription of a video, generate a detailed and coherent summary of the video, divided into clear sections (use headings like ## Introduction, ## Main Theme, ## Key Teachings, ## Creativity and Innovation, ## Conclusions - each section a detailed paragraph explaining the general theme, key teachings or lessons learned, creative or innovative elements, and main takeaways).

        Transcription: {text}

        Return ONLY structured JSON, with NO ADDITIONAL TEXT before or after. Keys like: 
        "detailed_summary".
        "detailed_summary" should be a string with the full summary divided into sections with headings (##).
        Start directly with {{ and end with }}.
        Example: {{"detailed_summary": "## Introduction\\nIntro text...\\n## Main Theme\\nText..."}}
        Only respond with valid JSON and nothing else.
        """

    try:
        response = ollama.generate(
            model=OLLAMA_MODEL,
            prompt=prompt,
            format="json",  # Fuerza output JSON
            options={"temperature": 0}  # Determinístico para JSON puro
        )
        # Ollama devuelve texto, así que parseamos el JSON
        insights_text = response['response'].strip()
        insights = json.loads(insights_text)
        return insights
    except json.JSONDecodeError as e:
        # Fallback: Si falla JSON, usa el texto crudo como resumen
        print(f"Error en JSON de Ollama: {e}. Usando response crudo como resumen.")
        return {"resumen_detallado": insights_text}
    except Exception as e:
        print(f"Error al extraer insights: {e}")
        return {}


# ---------------------------
# Nueva función: Formatear insights como texto bonito (solo resumen detallado)
# ---------------------------
def format_insights_as_text(insights):
    """Convierte el dict de insights a texto formateado bonito, con resumen detallado dividido en partes."""
    formatted = ""
    # Agrega el resumen detallado si existe
    if "resumen_detallado" in insights:
        formatted += "Resumen Detallado:\n\n"
        formatted += f"{insights['resumen_detallado'].strip()}\n\n"
    elif "detailed_summary" in insights:  # Para inglés
        formatted += "Detailed Summary:\n\n"
        formatted += f"{insights['detailed_summary'].strip()}\n\n"

    return formatted


# ---------------------------
# 5. Pipeline completo para analizar un video
# ---------------------------
def analyze_video(video_id):
    """
    Ejecuta el pipeline completo: descarga audio, transcribe y extrae insights.

    Args:
        video_id (str): El ID del video de YouTube.

    Returns:
        dict: Los insights de trading extraídos.
    """
    audio_path = download_audio(video_id)
    if not audio_path:
        return {}

    transcribed_text = transcribe_audio(audio_path)
    if not transcribed_text:
        return {}

    insights = extract_trading_insights(transcribed_text)

    # Limpieza: Eliminar archivos temporales
    try:
        os.remove(audio_path)
    except Exception as e:
        print(f"Error al limpiar archivos: {e}")

    return insights


# ---------------------------
# Ejemplo de uso (bloque principal) - Opcional, para pruebas sin GUI
# ---------------------------
if __name__ == "__main__":
    # Ejemplo: ID de un canal de trading (reemplaza con uno real)
    channel_id = "UCloDddRq6DTgvp8Jqlc06Vw"
    videos = get_videos_from_channel(channel_id, max_results=1)
    if videos:
        video_id = videos[0]["video_id"]
        print(f"Analizando video: {videos[0]['title']}")
        insights = analyze_video(video_id)
        print(format_insights_as_text(insights))  # Usa el formato bonito
    else:
        print("No se encontraron videos.")