# VideoTranscript - Page-Based Screen Transcriber

Transcribe texto de cualquier parte de la pantalla de forma automática mientras navegas un documento con **Page Down / Page Up**. Usa OCR local para garantizar privacidad total — sin APIs externas ni costos de tokens.

## Características
- **Selección de Área Visual**: Dibuja un rectángulo sobre la zona de pantalla a monitorear.
- **Captura Automática por Teclado**: Detecta globalmente las teclas Page Down y Page Up; al paginar, captura y transcribe automáticamente.
- **OCR Local con Preservación de Formato**: Utiliza EasyOCR (ResNet + LSTM) con análisis espacial de bounding boxes para respetar saltos de línea e indentación.
- **Deduplicación Inteligente**: Compara línea a línea entre páginas consecutivas para no repetir texto solapado.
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
