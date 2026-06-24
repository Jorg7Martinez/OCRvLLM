"""
metodo_ocr.py
-------------
Extraccion de informacion de un documento (factura, recibo, etc.)
usando OCR clasico con Tesseract.

El OCR convierte la imagen en texto crudo. Despues intentamos
encontrar los campos clave con expresiones regulares (reglas fijas).
Esto muestra la principal limitacion del OCR: no "entiende" el
documento, solo reconoce caracteres.
"""

import re
import time

import pytesseract
from PIL import Image

# Si estas en Windows y Tesseract no esta en el PATH, descomenta y ajusta:
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def extraer_texto(ruta_imagen, idioma="spa"):
    """Devuelve el texto crudo que Tesseract reconoce en la imagen."""
    imagen = Image.open(ruta_imagen)
    # idioma="spa" requiere el paquete de idioma espanol de Tesseract.
    # Si no lo tienes, usa idioma="eng".
    try:
        return pytesseract.image_to_string(imagen, lang=idioma)
    except pytesseract.TesseractError:
        return pytesseract.image_to_string(imagen, lang="eng")


def extraer_campos(texto):
    """
    Intenta sacar campos clave del texto con reglas (regex).
    Esta es la parte "fragil" del OCR: depende mucho del formato.
    """
    campos = {
        "proveedor": None,
        "fecha": None,
        "total": None,
        "rfc_nit": None,
    }

    # Total: busca una linea con "total" y un numero
    m = re.search(r"total\s*[:$]?\s*\$?\s*([\d.,]+)", texto, re.IGNORECASE)
    if m:
        campos["total"] = m.group(1).strip()

    # Fecha: formatos dd/mm/aaaa o aaaa-mm-dd
    m = re.search(r"(\d{2}[/-]\d{2}[/-]\d{2,4}|\d{4}[/-]\d{2}[/-]\d{2})", texto)
    if m:
        campos["fecha"] = m.group(1)

    # RFC (Mexico) o NIT: secuencia alfanumerica tipica
    m = re.search(r"\b([A-Z&Ñ]{3,4}\d{6}[A-Z0-9]{3})\b", texto)
    if m:
        campos["rfc_nit"] = m.group(1)

    # Proveedor: heuristica simple -> primera linea no vacia
    for linea in texto.splitlines():
        if linea.strip():
            campos["proveedor"] = linea.strip()
            break

    return campos


def analizar(ruta_imagen, idioma="spa"):
    """
    Ejecuta el metodo OCR completo y mide el tiempo.
    Devuelve un diccionario con texto, campos y metricas.
    """
    inicio = time.perf_counter()
    texto = extraer_texto(ruta_imagen, idioma=idioma)
    campos = extraer_campos(texto)
    duracion = time.perf_counter() - inicio

    return {
        "metodo": "OCR (Tesseract)",
        "texto": texto,
        "campos": campos,
        "tiempo_seg": round(duracion, 3),
        "costo_usd": 0.0,  # Tesseract es gratuito y local
    }
