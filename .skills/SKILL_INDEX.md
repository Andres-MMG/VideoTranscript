# Índice de Skills — VideoTranscript

## Uso Rápido
Cuando trabajes en este proyecto, **consulta el skill correcto** antes de implementar cambios. Cada skill contiene: reglas, patrones de código probados, problemas conocidos y soluciones.

---

## Mapa de Skills por Módulo

| Archivo del Proyecto     | Skill a Consultar                                    | Agente Responsable       |
|--------------------------|------------------------------------------------------|--------------------------|
| `core/selector.py`       | [screen-capture.md](screen-capture.md)               | Ag.2 Ingeniero de Visión |
| `core/vision.py`         | [scroll-detection.md](scroll-detection.md)           | Ag.2 Ingeniero de Visión |
| `core/ocr.py`            | [ocr-transcription.md](ocr-transcription.md)         | Ag.3 Especialista OCR    |
| `utils/processor.py`     | [text-deduplication.md](text-deduplication.md)        | Ag.4 Procesador Texto    |
| `main.py`                | [optimization.md](optimization.md)                    | Ag.5 Rendimiento         |
| `tests/`                 | [testing-debugging.md](testing-debugging.md)          | Ag.6 QA                  |

---

## Mapa de Skills por Tarea

### "Necesito..."

| Tarea                                          | Skill                     |
|------------------------------------------------|---------------------------|
| Entender cómo funciona la selección de área     | `screen-capture.md`       |
| Arreglar un bug con coordenadas de ROI          | `screen-capture.md`       |
| Calibrar la detección de scroll                 | `scroll-detection.md`     |
| Eliminar falsos positivos de movimiento         | `scroll-detection.md`     |
| Mejorar la precisión del texto extraído         | `ocr-transcription.md`    |
| Cambiar el motor de OCR                         | `ocr-transcription.md`    |
| Arreglar texto duplicado en la transcripción    | `text-deduplication.md`   |
| Exportar a subtítulos .srt                      | `text-deduplication.md`   |
| Reducir uso de CPU/RAM                          | `optimization.md`         |
| Implementar OCR asíncrono                       | `optimization.md`         |
| Escribir tests para un módulo                   | `testing-debugging.md`    |
| Depurar por qué no detecta scroll              | `testing-debugging.md`    |
| Añadir soporte multi-monitor                    | `screen-capture.md`       |
| Implementar máquina de estados para scroll     | `scroll-detection.md`     |

---

## Contenido de cada Skill

### `screen-capture.md`
- Formato del ROI (dict `{top, left, width, height}`)
- Uso de `mss` para captura
- Solución al problema de DPI en Windows
- Manejo de multi-monitor
- Fullscreen overlay con Tkinter

### `scroll-detection.md`
- Algoritmo de diferencia de frames (sin IA)
- Tabla de interpretación del score
- Máquina de estados `IDLE → SCROLLING → STABILIZING → READY`
- Cómo filtrar falsos positivos (cursor, animaciones)
- Proceso de calibración de umbrales

### `ocr-transcription.md`
- Comparativa: EasyOCR vs PaddleOCR vs Tesseract
- Pre-procesamiento de imagen para OCR
- Filtro por confianza y orden de lectura
- Benchmarks de velocidad por hardware
- Solución para problemas con acentos/ñ

### `text-deduplication.md`
- Cómo funciona `SequenceMatcher`
- Tabla de umbrales de similitud
- Merge de texto superpuesto (scroll parcial)
- Deduplicación por líneas
- Formatos de exportación: `.txt`, `.md`, `.srt`

### `optimization.md`
- Perfil de consumo por componente
- Debounce del OCR
- Cache de frames
- Threading captura+OCR
- Configuración por tipo de hardware

### `testing-debugging.md`
- Tests por capas (unit → module → integration)
- Tests con frames sintéticos
- Modo debug visual con overlays
- Logging estructurado
- Grabación de sesiones para reproducción
- Tabla de errores comunes

---

## Sistema de Agentes

La definición completa de los 6 agentes, sus responsabilidades y restricciones está en:
**[../.agents/AGENTS.md](../.agents/AGENTS.md)**

### Resumen rápido:
1. **Arquitecto** — Decisiones de alto nivel, estructura del proyecto
2. **Ingeniero de Visión** — Captura, selección de área, detección de scroll
3. **Especialista OCR** — Motor OCR, idiomas, precisión
4. **Procesador de Texto** — Deduplicación, limpieza, exportación
5. **Ingeniero de Rendimiento** — CPU, GPU, RAM, profiling
6. **QA y Testing** — Tests, debugging, validación
