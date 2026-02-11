# VideoTranscript - Smart Scroll Transcriber

Este proyecto permite transcribir texto de cualquier parte de la pantalla detectando automáticamente el movimiento (scroll). Utiliza modelos de OCR locales para garantizar la privacidad y ahorrar costos de tokens.

## Características
- **Selección de Área**: Elige visualmente qué parte de la pantalla monitorear.
- **Detección de Scroll Inteligente**: Solo procesa el OCR cuando detecta que el contenido ha cambiado y se ha detenido el movimiento.
- **OCR Local**: Utiliza `EasyOCR` (ResNet + LSTM) para procesar texto sin APIs externas.
- **Deduplicación**: Evita repetir fragmentos de texto si el scroll fue parcial.

## Requisitos
- Python 3.8+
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
1. Se abrirá una capa gris sobre tu pantalla. **Dibuja un rectángulo** sobre el área que quieres transcribir.
2. Comienza a hacer scroll en el video o documento que estés viendo.
3. El texto aparecerá en la consola y se guardará automáticamente en `transcripcion.txt`.
4. Pulsa `q` en la ventana de vista previa para detener el proceso.

## Estructura del Proyecto
- `main.py`: Orquestador principal.
- `core/`: Módulos principales (Visión, OCR, Selección).
- `utils/`: Utilidades de procesamiento de texto.
