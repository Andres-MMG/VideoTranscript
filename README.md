# VideoTranscript - Page-Based Code Transcriber

Transcribe **código fuente** visible en pantalla de forma automática mientras navegas con **Page Down / Page Up**. Optimizado para C#, HTML, CSHTML (Razor), JavaScript, CSS, JSON y XML. Usa OCR local — sin APIs externas, sin costos de tokens, privacidad total.

## Características
- **Selección de Área Visual**: Dibuja un rectángulo sobre la zona de pantalla a monitorear.
- **Captura Automática por Teclado**: Detecta globalmente las teclas Page Down y Page Up; al paginar, captura y transcribe automáticamente con debounce de 0.5s.
- **OCR Local con Preservación de Formato**: Utiliza EasyOCR (ResNet + LSTM) con análisis espacial de bounding boxes para respetar saltos de línea e indentación del código.
- **Post-Procesamiento Inteligente para Código**: Corrige errores típicos del OCR en contexto de programación — operadores (`==`, `!=`, `=>`), genéricos (`List<string>`), Razor (`@model`, `@foreach`), namespaces (`System.Collections.Generic`), CSS (`font-size`), y más.
- **Deduplicación Inteligente**: Compara línea a línea entre páginas consecutivas para no repetir código solapado.
- **Dashboard Integrado**: Una sola ventana con vista previa, contador de páginas, visor de texto transcrito y selector de archivo destino.
- **Botón INICIAR / DETENER**: Controla fácilmente cuándo la app escucha las teclas de paginación.

## Requisitos
- Python 3.8+
- Windows (la captura de pantalla usa `mss` y la detección de teclas usa `keyboard`)
- Una GPU compatible con CUDA es recomendada pero no obligatoria (EasyOCR la usará si está disponible).

## Instalación
```bash
pip install -r requirements.txt
```

## Uso
Ejecuta el script principal:
```bash
python main.py
```
1. Se abre el **Dashboard**. Haz clic en **▶ INICIAR**.
2. Se mostrará una capa gris sobre la pantalla. **Dibuja un rectángulo** sobre el área que quieres transcribir.
3. La primera página se captura automáticamente.
4. Navega en tu documento o PDF con **Page Down** y **Page Up** — cada vez que pagines, el texto se transcribe al instante.
5. El texto aparece en el panel derecho del dashboard y se guarda en `transcripcion.txt` (configurable).
6. Haz clic en **⏹ DETENER** para pausar/finalizar la escucha de teclas.

## Estructura del Proyecto
- `main.py`: Orquestador principal, hooks de teclado y lógica de captura.
- `core/interface.py`: Dashboard Tkinter (controles, vista previa, visor de texto).
- `core/ocr.py`: Motor OCR con EasyOCR, agrupación por líneas y preservación de espaciado.
- `core/selector.py`: Selector visual de área de pantalla (overlay fullscreen).
- `core/vision.py`: Captura de pantalla con `mss` (utilidad auxiliar).
- `utils/processor.py`: Deduplicación de texto línea a línea entre capturas consecutivas.
- `utils/cleaner.py`: Post-procesamiento OCR enfocado en código fuente (operadores, brackets, Razor, CSS, etc.).

## Lenguajes Soportados (para post-procesamiento)
| Lenguaje | Extensión | Correcciones específicas |
|---|---|---|
| C# | `.cs` | Operadores, genéricos, string interpolation, namespaces, acceso a miembros |
| SQL / PL-pgSQL | `.sql` | Procedimientos, SELECT/INSERT, operadores JSONB, fix underscores |
| HTML | `.html` | Tags, angle brackets, atributos |
| Razor/CSHTML | `.cshtml` | `@model`, `@foreach`, `@Html` helpers, layouts |
| JavaScript | `.js` | Funciones, arrow functions, template literals |
| CSS | `.css` | Selectores, propiedades con guión, media queries |
| JSON | `.json` | Llaves, comillas, estructura |
| XML | `.xml` | Tags, atributos, cierre de elementos |
