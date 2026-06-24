"""
comparar_lote.py
----------------
Procesa TODAS las imagenes de una carpeta con OCR y con el LLM, y exporta
un Excel consolidado (una fila por documento) ademas de un resumen en consola.

Pensado para analizar muchas facturas de una sola vez.

Uso:
    python comparar_lote.py documentos
    python comparar_lote.py "C:\\Users\\ACER\\Desktop\\facturas"
    python comparar_lote.py documentos --solo-ocr        (sin LLM)
    python comparar_lote.py documentos --pausa 8         (segundos entre llamadas LLM)

Notas:
- La capa gratuita de Gemini tiene limite de solicitudes por minuto. Por eso
  el script espera unos segundos entre cada imagen (configurable con --pausa).
- Si una imagen falla (p. ej. cuota agotada), se registra el error y el script
  continua con las demas.

Salida:
    resultados/comparacion_lote.xlsx   (si esta instalado openpyxl)
    resultados/comparacion_lote.csv    (siempre)
"""

import argparse
import csv
import os
import sys
import time

import metodo_ocr

EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")


def listar_imagenes(carpeta):
    archivos = []
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.lower().endswith(EXTS):
            archivos.append(os.path.join(carpeta, nombre))
    return archivos


def fila_vacia():
    return {"proveedor": "", "fecha": "", "total": "", "rfc_nit": "",
            "tiempo_seg": "", "error": ""}


def procesar(carpeta, usar_llm=True, pausa=6, idioma="spa"):
    imagenes = listar_imagenes(carpeta)
    if not imagenes:
        print(f"No se encontraron imagenes en: {carpeta}")
        sys.exit(1)

    print(f"\nSe encontraron {len(imagenes)} imagenes en '{carpeta}'.\n")
    filas = []

    if usar_llm:
        try:
            import metodo_llm
        except Exception as e:
            print(f"[Aviso] No se pudo cargar el modulo LLM: {e}. Se hara solo OCR.")
            usar_llm = False

    for i, ruta in enumerate(imagenes, start=1):
        nombre = os.path.basename(ruta)
        print(f"[{i}/{len(imagenes)}] {nombre}")

        # --- OCR ---
        ocr = fila_vacia()
        try:
            r = metodo_ocr.analizar(ruta, idioma=idioma)
            ocr.update(r["campos"])
            ocr["tiempo_seg"] = r["tiempo_seg"]
            print(f"    OCR  -> proveedor: {r['campos'].get('proveedor') or '-'} | "
                  f"total: {r['campos'].get('total') or '-'}")
        except Exception as e:
            ocr["error"] = str(e)
            print(f"    OCR  -> ERROR: {e}")

        # --- LLM ---
        llm = fila_vacia()
        if usar_llm:
            try:
                r = metodo_llm.analizar(ruta)
                llm.update(r["campos"])
                llm["tiempo_seg"] = r["tiempo_seg"]
                print(f"    LLM  -> proveedor: {r['campos'].get('proveedor') or '-'} | "
                      f"total: {r['campos'].get('total') or '-'}")
            except Exception as e:
                llm["error"] = str(e)
                print(f"    LLM  -> ERROR: {e}")
            # pausa para respetar el limite de la capa gratuita
            if i < len(imagenes):
                time.sleep(pausa)

        filas.append({"documento": nombre, "ocr": ocr, "llm": llm})
        print()

    return filas


COLUMNAS = [
    "documento",
    "ocr_proveedor", "ocr_fecha", "ocr_total", "ocr_rfc_nit", "ocr_tiempo_seg", "ocr_error",
    "llm_proveedor", "llm_fecha", "llm_total", "llm_rfc_nit", "llm_tiempo_seg", "llm_error",
]


def aplanar(fila):
    o, l = fila["ocr"], fila["llm"]
    return {
        "documento": fila["documento"],
        "ocr_proveedor": o.get("proveedor", ""), "ocr_fecha": o.get("fecha", ""),
        "ocr_total": o.get("total", ""), "ocr_rfc_nit": o.get("rfc_nit", ""),
        "ocr_tiempo_seg": o.get("tiempo_seg", ""), "ocr_error": o.get("error", ""),
        "llm_proveedor": l.get("proveedor", ""), "llm_fecha": l.get("fecha", ""),
        "llm_total": l.get("total", ""), "llm_rfc_nit": l.get("rfc_nit", ""),
        "llm_tiempo_seg": l.get("tiempo_seg", ""), "llm_error": l.get("error", ""),
    }


def guardar_csv(filas, ruta):
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        for fila in filas:
            w.writerow(aplanar(fila))


def guardar_xlsx(filas, ruta):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        return False

    wb = Workbook()
    ws = wb.active
    ws.title = "Comparacion"

    encabezado = ["Documento",
                  "OCR Proveedor", "OCR Fecha", "OCR Total", "OCR RUC/RFC", "OCR Tiempo(s)", "OCR Error",
                  "LLM Proveedor", "LLM Fecha", "LLM Total", "LLM RUC/RFC", "LLM Tiempo(s)", "LLM Error"]
    ws.append(encabezado)

    azul = PatternFill("solid", fgColor="1F4E79")
    blanco = Font(color="FFFFFF", bold=True)
    for c in ws[1]:
        c.fill = azul
        c.font = blanco
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for fila in filas:
        d = aplanar(fila)
        ws.append([d[k] for k in COLUMNAS])

    anchos = [22, 22, 14, 14, 14, 11, 20, 22, 14, 14, 14, 11, 20]
    for i, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[chr(64 + i)].width = ancho
    ws.freeze_panes = "A2"

    wb.save(ruta)
    return True


def main():
    parser = argparse.ArgumentParser(description="Procesa una carpeta de imagenes (OCR vs LLM).")
    parser.add_argument("carpeta", help="Carpeta con las imagenes a procesar")
    parser.add_argument("--solo-ocr", action="store_true", help="No usar el LLM")
    parser.add_argument("--pausa", type=float, default=6, help="Segundos de pausa entre llamadas al LLM")
    parser.add_argument("--idioma", default="spa", help="Idioma OCR (spa/eng)")
    args = parser.parse_args()

    if not os.path.isdir(args.carpeta):
        print(f"No es una carpeta valida: {args.carpeta}")
        sys.exit(1)

    filas = procesar(args.carpeta, usar_llm=not args.solo_ocr,
                     pausa=args.pausa, idioma=args.idioma)

    os.makedirs("resultados", exist_ok=True)
    ruta_csv = os.path.join("resultados", "comparacion_lote.csv")
    guardar_csv(filas, ruta_csv)
    print(f"CSV guardado en: {ruta_csv}")

    ruta_xlsx = os.path.join("resultados", "comparacion_lote.xlsx")
    if guardar_xlsx(filas, ruta_xlsx):
        print(f"Excel guardado en: {ruta_xlsx}")
    else:
        print("(Para generar el Excel instala: python -m pip install openpyxl)")

    print(f"\nListo. Se procesaron {len(filas)} documentos.\n")


if __name__ == "__main__":
    main()
