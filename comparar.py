"""
comparar.py
-----------
Script principal. Ejecuta el metodo OCR y el metodo LLM sobre el mismo
documento y compara los resultados en cuatro dimensiones:

  1. Texto extraido
  2. Campos clave (proveedor, fecha, total, rfc/nit)
  3. Tiempo y costo
  4. Precision (si existe un archivo de respuestas correctas / ground truth)

Uso:
    python comparar.py documentos/factura.png
    python comparar.py documentos/factura.png --solo-ocr     (no llama al LLM)
    python comparar.py documentos/factura.png --gt documentos/factura.json

Resultado: imprime una tabla en consola y guarda resultados/reporte.json
"""

import argparse
import json
import os
import sys
from datetime import datetime

import metodo_ocr


def cargar_ground_truth(ruta_gt, ruta_imagen):
    """Carga el JSON de respuestas correctas si existe."""
    if ruta_gt is None:
        # busca automaticamente un .json con el mismo nombre que la imagen
        base = os.path.splitext(ruta_imagen)[0]
        candidato = base + ".json"
        ruta_gt = candidato if os.path.exists(candidato) else None
    if ruta_gt and os.path.exists(ruta_gt):
        with open(ruta_gt, encoding="utf-8") as f:
            return json.load(f)
    return None


def normalizar(valor):
    if valor is None:
        return ""
    return "".join(str(valor).lower().split()).replace("$", "").replace(",", "")


def calcular_precision(campos, ground_truth):
    """Compara campos extraidos vs correctos. Devuelve aciertos por campo."""
    if not ground_truth:
        return None
    resultado = {}
    for clave in ["proveedor", "fecha", "total", "rfc_nit"]:
        esperado = normalizar(ground_truth.get(clave))
        obtenido = normalizar(campos.get(clave))
        if not esperado:
            resultado[clave] = "sin referencia"
        elif esperado == obtenido or (esperado in obtenido and obtenido):
            resultado[clave] = "correcto"
        else:
            resultado[clave] = "incorrecto"
    return resultado


def porcentaje_aciertos(precision):
    if not precision:
        return None
    evaluables = [v for v in precision.values() if v != "sin referencia"]
    if not evaluables:
        return None
    correctos = sum(1 for v in evaluables if v == "correcto")
    return round(100 * correctos / len(evaluables), 1)


def imprimir_comparacion(res_ocr, res_llm, gt):
    print("\n" + "=" * 70)
    print("  COMPARACION OCR vs LLM")
    print("=" * 70)

    # --- Campos clave ---
    print("\n[ CAMPOS CLAVE ]\n")
    encabezado = f"{'Campo':<12}{'OCR':<22}{'LLM':<22}{'Correcto':<14}"
    print(encabezado)
    print("-" * len(encabezado))
    for clave in ["proveedor", "fecha", "total", "rfc_nit"]:
        v_ocr = str(res_ocr["campos"].get(clave) or "-")[:20]
        v_llm = str(res_llm["campos"].get(clave) or "-")[:20] if res_llm else "-"
        v_gt = str((gt or {}).get(clave) or "-")[:12]
        print(f"{clave:<12}{v_ocr:<22}{v_llm:<22}{v_gt:<14}")

    # --- Tiempo y costo ---
    print("\n[ TIEMPO Y COSTO ]\n")
    print(f"{'Metrica':<16}{'OCR':<18}{'LLM':<18}")
    print("-" * 52)
    print(f"{'Tiempo (s)':<16}{res_ocr['tiempo_seg']:<18}"
          f"{res_llm['tiempo_seg'] if res_llm else '-':<18}")
    print(f"{'Costo (USD)':<16}{res_ocr['costo_usd']:<18}"
          f"{res_llm['costo_usd'] if res_llm else '-':<18}")

    # --- Precision ---
    if gt:
        print("\n[ PRECISION vs GROUND TRUTH ]\n")
        prec_ocr = calcular_precision(res_ocr["campos"], gt)
        print(f"OCR: {porcentaje_aciertos(prec_ocr)}% de aciertos -> {prec_ocr}")
        if res_llm:
            prec_llm = calcular_precision(res_llm["campos"], gt)
            print(f"LLM: {porcentaje_aciertos(prec_llm)}% de aciertos -> {prec_llm}")

    print("\n" + "=" * 70 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Compara OCR vs LLM en un documento.")
    parser.add_argument("imagen", help="Ruta de la imagen del documento")
    parser.add_argument("--solo-ocr", action="store_true", help="No llamar al LLM")
    parser.add_argument("--gt", help="Ruta del JSON con respuestas correctas")
    parser.add_argument("--idioma", default="spa", help="Idioma OCR (spa/eng)")
    args = parser.parse_args()

    if not os.path.exists(args.imagen):
        print(f"No se encontro la imagen: {args.imagen}")
        sys.exit(1)

    gt = cargar_ground_truth(args.gt, args.imagen)

    print(f"\nAnalizando: {args.imagen}")

    print("-> Ejecutando OCR (Tesseract)...")
    res_ocr = metodo_ocr.analizar(args.imagen, idioma=args.idioma)

    res_llm = None
    if not args.solo_ocr:
        try:
            import metodo_llm
            print("-> Ejecutando LLM (puede tardar unos segundos)...")
            res_llm = metodo_llm.analizar(args.imagen)
        except Exception as e:
            print(f"   [Aviso] No se pudo ejecutar el LLM: {e}")
            print("   Revisa tu API key en el archivo .env, o usa --solo-ocr")

    imprimir_comparacion(res_ocr, res_llm, gt)

    # Guardar reporte
    os.makedirs("resultados", exist_ok=True)
    reporte = {
        "fecha_analisis": datetime.now().isoformat(timespec="seconds"),
        "documento": args.imagen,
        "ocr": res_ocr,
        "llm": res_llm,
        "ground_truth": gt,
    }
    salida = os.path.join("resultados", "reporte.json")
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(reporte, f, ensure_ascii=False, indent=2)
    print(f"Reporte guardado en: {salida}\n")


if __name__ == "__main__":
    main()
