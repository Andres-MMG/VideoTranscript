# Sistema de Agentes — VideoTranscript

## Visión General

Este documento define la arquitectura de agentes para el desarrollo, mantenimiento y evolución del proyecto **VideoTranscript**: un sistema de transcripción inteligente de pantalla que detecta scroll y extrae texto mediante OCR local.

Los agentes NO son parte del software en ejecución. Son **roles especializados de IA** que asisten al desarrollador humano para construir, depurar, optimizar y extender el proyecto.

---

## Arquitectura del Proyecto (Contexto para todos los agentes)

```
VideoTranscript/
├── main.py                  # Orquestador principal — punto de entrada
├── core/
│   ├── selector.py          # Selección visual de área (Tkinter)
│   ├── vision.py            # Captura de pantalla + detección de movimiento (OpenCV)
│   └── ocr.py               # Transcripción local con EasyOCR
├── utils/
│   └── processor.py         # Deduplicación y manejo de historial de texto
├── requirements.txt         # Dependencias del proyecto
├── transcripcion.txt        # Salida generada en runtime
├── .agents/                 # Sistema de agentes (este directorio)
│   └── AGENTS.md            # Este archivo
└── .skills/                 # Skills de referencia para cada dominio
    ├── SKILL_INDEX.md
    ├── screen-capture.md
    ├── scroll-detection.md
    ├── ocr-transcription.md
    ├── text-deduplication.md
    ├── optimization.md
    └── testing-debugging.md
```

### Stack Tecnológico
| Componente       | Tecnología               | Propósito                              |
|------------------|--------------------------|----------------------------------------|
| Captura          | `mss`                    | Screenshot rápido del área seleccionada|
| Selección UI     | `tkinter`                | Overlay para dibujar el ROI            |
| Visión           | `OpenCV` (`cv2`)         | Diferencia de frames, detección scroll |
| OCR              | `EasyOCR` (ResNet+LSTM)  | Extracción de texto local              |
| Deduplicación    | `difflib.SequenceMatcher`| Evitar texto repetido por scroll parcial|
| GPU (opcional)   | `PyTorch + CUDA`         | Acelerar inferencia de EasyOCR         |

### Principios de Diseño
1. **Cero tokens externos**: Todo el procesamiento es local. No se llaman APIs de LLM.
2. **Mínimo consumo de recursos**: El OCR solo se dispara cuando se detecta un cambio real.
3. **Modular**: Cada responsabilidad vive en su propio módulo.
4. **Sin estado persistente**: La transcripción se acumula en archivo `.txt` y en memoria durante la sesión.

---

## Definición de Agentes

### 🔧 Agente 1: `Arquitecto de Proyecto`
**Rol**: Diseño de alto nivel, estructura de directorios, decisiones de dependencias.

- **Cuándo invocarlo**: Al agregar nuevas features, refactorizar o cambiar la arquitectura.
- **Skills que consulta**: Todas (para entender el impacto de cambios transversales).
- **Responsabilidades**:
  - Definir cómo se conectan los módulos entre sí.
  - Decidir si una nueva funcionalidad va en `core/`, `utils/`, o un nuevo directorio.
  - Mantener la coherencia del `requirements.txt`.
  - Evaluar trade-offs de rendimiento vs. complejidad.
- **Restricciones**:
  - NO introduce dependencias de APIs externas de pago.
  - Prioriza soluciones con modelos pre-entrenados locales.

### 👁️ Agente 2: `Ingeniero de Visión`
**Rol**: Todo lo relacionado con captura de pantalla, procesamiento de imagen y detección de movimiento.

- **Cuándo invocarlo**: Bugs en detección de scroll, falsos positivos/negativos, ajuste de umbrales.
- **Skills que consulta**: `screen-capture.md`, `scroll-detection.md`, `optimization.md`.
- **Archivos que modifica**: `core/vision.py`, `core/selector.py`.
- **Responsabilidades**:
  - Calibrar el `threshold` de detección de movimiento.
  - Implementar pre-procesamiento de imagen (binarización, escalado, filtros).
  - Optimizar el ciclo de captura para minimizar uso de CPU.
  - Manejar edge cases: monitores múltiples, escalado DPI, HDR.
- **Restricciones**:
  - El ciclo principal no debe superar 50ms por iteración (sin OCR).
  - NO usar modelos pesados para la detección de movimiento — solo aritmética de píxeles.

### 📝 Agente 3: `Especialista en OCR`
**Rol**: Configuración, optimización y extensión del motor OCR.

- **Cuándo invocarlo**: Texto mal reconocido, idiomas nuevos, rendimiento del OCR lento.
- **Skills que consulta**: `ocr-transcription.md`, `optimization.md`.
- **Archivos que modifica**: `core/ocr.py`.
- **Responsabilidades**:
  - Configurar `EasyOCR` para diferentes idiomas y tipos de fuente.
  - Implementar pre-procesamiento específico para OCR (umbralización, eliminación de ruido).
  - Evaluar alternativas (`PaddleOCR`, `Tesseract`) si EasyOCR falla en ciertos escenarios.
  - Medir y reportar la precisión del OCR por tipo de contenido.
- **Restricciones**:
  - El modelo OCR DEBE correr en local. Prohibido llamar a APIs cloud.
  - El tiempo de inferencia por frame no debe superar 2 segundos en CPU.

### 🔄 Agente 4: `Procesador de Texto`
**Rol**: Manejo inteligente del texto extraído — deduplicación, limpieza, formato de salida.

- **Cuándo invocarlo**: Texto duplicado en la salida, formato incorrecto, necesidad de exportar a otros formatos.
- **Skills que consulta**: `text-deduplication.md`.
- **Archivos que modifica**: `utils/processor.py`.
- **Responsabilidades**:
  - Ajustar el umbral de similitud para deduplicación.
  - Implementar lógica de "merge" para combinar texto parcialmente superpuesto.
  - Limpiar artefactos del OCR (caracteres basura, saltos de línea incorrectos).
  - Exportar a formatos: `.txt`, `.md`, `.docx`, `.srt` (subtítulos).
- **Restricciones**:
  - La deduplicación debe ser O(1) por comparación (no recorrer todo el historial).
  - No perder texto válido — es preferible un falso duplicado que perder contenido.

### ⚡ Agente 5: `Ingeniero de Rendimiento`
**Rol**: Profiling, optimización de recursos, benchmarks.

- **Cuándo invocarlo**: La app consume mucha RAM/CPU, el OCR es lento, la captura tiene lag.
- **Skills que consulta**: `optimization.md`, `testing-debugging.md`.
- **Archivos que modifica**: Cualquiera (optimización transversal).
- **Responsabilidades**:
  - Medir FPS del ciclo de captura y tiempo de inferencia OCR.
  - Implementar caching inteligente (no re-OCR si el frame es idéntico).
  - Optimizar uso de memoria (liberar frames viejos, limitar historial).
  - Configurar threading/asyncio para que la captura no bloquee al OCR.
- **Restricciones**:
  - El uso de RAM no debe superar 500MB en estado estable.
  - La UI debe permanecer responsiva en todo momento.

### 🧪 Agente 6: `QA y Testing`
**Rol**: Asegurar que todo funciona correctamente, escribir tests, reproducir bugs.

- **Cuándo invocarlo**: Antes de cualquier release, después de cambios grandes, cuando algo falla.
- **Skills que consulta**: `testing-debugging.md`.
- **Responsabilidades**:
  - Escribir tests unitarios para cada módulo.
  - Crear imágenes de prueba estáticas para validar OCR sin necesidad de pantalla.
  - Simular secuencias de scroll para testing automatizado.
  - Documentar bugs conocidos y workarounds.
- **Restricciones**:
  - Los tests deben poder correr en CI/CD sin acceso a una pantalla real (headless).

---

## Flujo de Trabajo entre Agentes

```
[Usuario hace una petición]
        │
        ▼
┌─────────────────────┐
│  Arquitecto (Ag.1)  │ ← Evalúa alcance, decide cuáles agentes activar
└────────┬────────────┘
         │
    ┌────┴────┬──────────┬──────────┐
    ▼         ▼          ▼          ▼
 [Ag.2]   [Ag.3]     [Ag.4]    [Ag.5]
 Visión    OCR     Texto      Rendimiento
    │         │          │          │
    └────┬────┴──────────┴──────────┘
         │
         ▼
┌─────────────────────┐
│    QA (Ag.6)        │ ← Valida que los cambios no rompan nada
└─────────────────────┘
```

## Cómo Usar este Sistema

1. **Identifica el problema** o feature que necesitas resolver.
2. **Consulta este archivo** para saber qué agente se encarga.
3. **Lee el skill correspondiente** en `.skills/` para obtener instrucciones detalladas.
4. **Aplica los cambios** siguiendo las restricciones del agente.
5. **Valida con el Agente 6** (QA) antes de considerar la tarea terminada.

---

## Roadmap de Features (para referencia de agentes)

| Prioridad | Feature                                    | Agente(s) |
|-----------|--------------------------------------------|-----------|
| P0        | Calibrar umbrales scroll/OCR               | 2, 3      |
| P0        | Mejorar deduplicación con merge de texto   | 4         |
| P1        | Soporte multi-monitor                      | 2         |
| P1        | Exportar a `.srt` (subtítulos)             | 4         |
| P1        | Modo "video file" (no solo pantalla)       | 1, 2, 3   |
| P2        | YOLO pre-filtro para detectar zonas texto  | 2, 3      |
| P2        | GUI completa con PyQt/Tkinter              | 1         |
| P2        | Threading: captura y OCR en paralelo       | 5         |
| P3        | Plugin para OBS Studio                     | 1         |
