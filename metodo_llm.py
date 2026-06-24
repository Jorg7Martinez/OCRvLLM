"""
metodo_llm.py
-------------
Extraccion de informacion de un documento usando un LLM con vision
(Claude de Anthropic u OpenAI GPT-4o).

A diferencia del OCR, el LLM "lee y entiende" el documento: le pedimos
directamente los campos en formato JSON y el modelo los interpreta,
aunque el formato del documento varie.
"""

import base64
import json
import os
import time

from dotenv import load_dotenv

load_dotenv()

# Instruccion que le damos al modelo
PROMPT = """Eres un asistente experto en analisis de documentos.
Analiza esta imagen de un documento (factura, recibo o similar) y devuelve
UNICAMENTE un objeto JSON valido con esta estructura exacta:

{
  "proveedor": "nombre del emisor o empresa",
  "fecha": "fecha del documento",
  "total": "monto total (solo el numero)",
  "rfc_nit": "RFC, NIT o identificacion fiscal si existe, si no null",
  "texto_completo": "todo el texto que puedas leer del documento"
}

No agregues explicaciones ni texto fuera del JSON."""


def _imagen_a_base64(ruta_imagen):
    with open(ruta_imagen, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


def _tipo_media(ruta_imagen):
    ext = ruta_imagen.lower().rsplit(".", 1)[-1]
    return {"jpg": "image/jpeg", "jpeg": "image/jpeg",
            "png": "image/png", "webp": "image/webp"}.get(ext, "image/png")


def _parsear_json(texto):
    """Extrae el JSON de la respuesta del modelo de forma robusta."""
    texto = texto.strip()
    inicio = texto.find("{")
    fin = texto.rfind("}")
    if inicio != -1 and fin != -1:
        try:
            return json.loads(texto[inicio:fin + 1])
        except json.JSONDecodeError:
            pass
    return {"error": "No se pudo parsear JSON", "respuesta_cruda": texto}


# -------- Proveedor: Claude (Anthropic) --------
def _analizar_claude(ruta_imagen):
    import anthropic

    cliente = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    modelo = "claude-sonnet-4-6"

    respuesta = cliente.messages.create(
        model=modelo,
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {
                    "type": "base64",
                    "media_type": _tipo_media(ruta_imagen),
                    "data": _imagen_a_base64(ruta_imagen),
                }},
                {"type": "text", "text": PROMPT},
            ],
        }],
    )
    texto = respuesta.content[0].text
    uso = respuesta.usage
    # Precio aprox. Sonnet: $3 / millon entrada, $15 / millon salida
    costo = (uso.input_tokens / 1e6) * 3 + (uso.output_tokens / 1e6) * 15
    return texto, costo


# -------- Proveedor: OpenAI --------
def _analizar_openai(ruta_imagen):
    from openai import OpenAI

    cliente = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    modelo = "gpt-4o"
    data_url = f"data:{_tipo_media(ruta_imagen)};base64,{_imagen_a_base64(ruta_imagen)}"

    respuesta = cliente.chat.completions.create(
        model=modelo,
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": PROMPT},
                {"type": "image_url", "image_url": {"url": data_url}},
            ],
        }],
    )
    texto = respuesta.choices[0].message.content
    uso = respuesta.usage
    # Precio aprox. gpt-4o: $2.5 / millon entrada, $10 / millon salida
    costo = (uso.prompt_tokens / 1e6) * 2.5 + (uso.completion_tokens / 1e6) * 10
    return texto, costo


# -------- Proveedor: Google Gemini (capa gratuita) --------
def _analizar_gemini(ruta_imagen):
    from google import genai
    from google.genai import types

    cliente = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    # Modelo configurable desde .env (GEMINI_MODEL). Por defecto gemini-2.5-flash.
    modelo = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    respuesta = cliente.models.generate_content(
        model=modelo,
        contents=[
            types.Part.from_bytes(
                data=open(ruta_imagen, "rb").read(),
                mime_type=_tipo_media(ruta_imagen),
            ),
            PROMPT,
        ],
    )
    texto = respuesta.text
    # La capa gratuita de Gemini no tiene costo
    costo = 0.0
    return texto, costo


def analizar(ruta_imagen):
    """
    Ejecuta el metodo LLM completo y mide tiempo y costo.
    Devuelve un diccionario con texto, campos y metricas.
    """
    proveedor = os.getenv("LLM_PROVIDER", "claude").lower()

    inicio = time.perf_counter()
    if proveedor == "openai":
        texto_resp, costo = _analizar_openai(ruta_imagen)
    elif proveedor == "gemini":
        texto_resp, costo = _analizar_gemini(ruta_imagen)
    else:
        texto_resp, costo = _analizar_claude(ruta_imagen)
    duracion = time.perf_counter() - inicio

    datos = _parsear_json(texto_resp)
    campos = {
        "proveedor": datos.get("proveedor"),
        "fecha": datos.get("fecha"),
        "total": str(datos.get("total")) if datos.get("total") is not None else None,
        "rfc_nit": datos.get("rfc_nit"),
    }

    return {
        "metodo": f"LLM ({proveedor})",
        "texto": datos.get("texto_completo", ""),
        "campos": campos,
        "tiempo_seg": round(duracion, 3),
        "costo_usd": round(costo, 6),
    }
