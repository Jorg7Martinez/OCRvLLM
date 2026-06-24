# Comparación OCR vs LLM para análisis de documentos

Proyecto sencillo para tesis. Analiza un documento (factura, recibo, etc.)
con **dos enfoques distintos** y compara sus resultados:

| Enfoque | Cómo funciona | Idea clave |
|---|---|---|
| **OCR (Tesseract)** | Reconoce caracteres en la imagen y luego busca campos con reglas (regex). | Reconoce texto, pero **no entiende** el documento. |
| **LLM (Claude / OpenAI)** | Un modelo de visión "lee" la imagen y devuelve los campos interpretados en JSON. | **Entiende** el contexto aunque cambie el formato. |

Se comparan cuatro dimensiones: **texto extraído**, **campos clave**,
**tiempo y costo**, y **precisión** contra respuestas correctas (ground truth).

---

## Instalación

1. Instalar **Tesseract** (el motor de OCR):
   - Windows: descargar de https://github.com/UB-Mannheim/tesseract/wiki
     e instalarlo. Si no queda en el PATH, abre `metodo_ocr.py` y descomenta
     la línea `pytesseract.pytesseract.tesseract_cmd = ...` ajustando la ruta.
   - (Opcional) instalar el paquete de idioma español.

2. Instalar las dependencias de Python:
   ```
   pip install -r requirements.txt
   ```

3. Configurar tu API key del LLM:
   - Renombra `.env.example` a `.env`
   - Pega tu API key real (de Anthropic u OpenAI)
   - Elige el proveedor en `LLM_PROVIDER` (`claude` u `openai`)

---

## Uso

Comparar OCR vs LLM en el documento de ejemplo:
```
python comparar.py documentos/factura_ejemplo.png
```

Solo OCR (sin gastar API, útil para probar rápido):
```
python comparar.py documentos/factura_ejemplo.png --solo-ocr
```

Con tu propio documento y tus respuestas correctas:
```
python comparar.py mi_factura.png --gt mi_factura.json
```

Opciones:
- `--solo-ocr` : no llama al LLM (no usa API key).
- `--gt ARCHIVO.json` : archivo con las respuestas correctas para medir precisión.
- `--idioma spa|eng` : idioma del OCR (por defecto `spa`).

> El script busca automáticamente un `.json` con el mismo nombre que la imagen
> como ground truth. Por eso `documentos/factura_ejemplo.json` ya está incluido.

---

## Resultado

El script imprime una tabla comparativa en la consola y guarda un reporte
completo en `resultados/reporte.json` (texto crudo, campos, tiempos, costos
y precisión) — útil para citar datos en tu tesis.

---

## Estructura

```
Proyecto OCR vs LLM/
├── comparar.py            <- Script principal (ejecuta este)
├── metodo_ocr.py          <- Enfoque OCR con Tesseract
├── metodo_llm.py          <- Enfoque LLM (Claude / OpenAI)
├── requirements.txt       <- Dependencias de Python
├── .env.example           <- Plantilla para tu API key
├── documentos/
│   ├── factura_ejemplo.png    <- Factura de prueba
│   └── factura_ejemplo.json   <- Respuestas correctas (ground truth)
└── resultados/            <- Aquí se guardan los reportes
```

---

## Qué observar para la tesis

- **El OCR es gratis e instantáneo, pero frágil.** En el ejemplo confunde el
  *subtotal* ($1600) con el *total* ($1856) porque sus reglas no entienden la
  factura. Falla si cambia el formato, hay ruido o el escaneo está torcido.
- **El LLM entiende el contexto** y se adapta a formatos distintos sin
  reprogramar reglas, pero tiene **costo por documento** y depende de internet
  y de la API.
- Un punto interesante a discutir: muchos sistemas reales **combinan ambos**
  (OCR para el texto crudo + LLM para interpretar los campos).
```
```
