# Skill: Detección de Scroll con OpenCV

## Dominio
Detectar cuándo el usuario está haciendo scroll (movimiento de contenido) dentro del área capturada, usando exclusivamente aritmética de píxeles. Sin modelos de IA.

## Archivo Principal
`core/vision.py` — Clase `VisionProcessor`

## Tecnologías
- **`OpenCV`** (`cv2`): Operaciones de imagen (conversión a escala de grises, diferencia absoluta).
- **`NumPy`**: Cálculo del score de movimiento (media de la diferencia).

---

## Conocimiento Clave

### El Algoritmo de Detección
La detección de scroll NO usa inteligencia artificial. Usa **diferencia de frames**:

```
Frame N-1 (anterior) → convertir a gris
Frame N   (actual)   → convertir a gris
                    ↓
            diff = |Frame_N - Frame_N-1|  (diferencia absoluta píxel a píxel)
                    ↓
            score = promedio(diff)         (un solo número: cuánto cambió)
```

### Interpretación del Score

| Score          | Significado                        | Acción                          |
|----------------|------------------------------------|---------------------------------|
| `0.0`          | Sin cambio alguno                  | No hacer nada (pantalla quieta) |
| `0.0 – 0.2`   | Ruido de sensor / compresión       | Ignorar (falso positivo)        |
| `0.2 – 4.0`   | Cambio menor → scroll se detuvo   | **TRANSCRIBIR** (momento ideal) |
| `4.0 – 15.0`  | Movimiento activo → scrolleando    | Esperar (no transcribir aún)    |
| `> 15.0`       | Cambio masivo (cambió de pestaña)  | Resetear y esperar estabilidad  |

**El rango `0.2–4.0` es el "sweet spot"**: el scroll acaba de parar y el contenido nuevo ya está estable en pantalla.

### Parámetros Configurables

```python
class VisionProcessor:
    def __init__(self, threshold=5.0):
        self.threshold = threshold  # Umbral para considerar "movimiento activo"
```

- `threshold` (default: 5.0): Score por encima del cual se considera que hay scroll activo.
- Los rangos en `main.py` (`0.2 < score < 4.0`) controlan cuándo se activa el OCR.

---

## Patrones de Implementación

### Detección básica (implementación actual)
```python
vision = VisionProcessor(threshold=5.0)

# En el loop principal:
frame_bgr = cv2.cvtColor(frame_bgra, cv2.COLOR_BGRA2BGR)
has_movement, score = vision.detect_movement(frame_bgr)

if 0.2 < score < 4.0:
    # El scroll se detuvo → transcribir
    text = ocr.process_frame(frame_bgr)
```

### Detección con máquina de estados (mejora recomendada)
```python
class ScrollState:
    IDLE = "idle"           # Pantalla quieta, nada que hacer
    SCROLLING = "scrolling" # Usuario está haciendo scroll
    STABILIZING = "stab"    # Scroll se detuvo, esperando confirmación
    READY = "ready"         # Contenido estable → listo para OCR

class SmartVisionProcessor(VisionProcessor):
    def __init__(self, threshold=5.0, stability_frames=3):
        super().__init__(threshold)
        self.state = ScrollState.IDLE
        self.stable_count = 0
        self.stability_frames = stability_frames  # Frames estables necesarios

    def update_state(self, score):
        if score > self.threshold:
            self.state = ScrollState.SCROLLING
            self.stable_count = 0
        elif score > 0.2:
            self.state = ScrollState.STABILIZING
            self.stable_count += 1
            if self.stable_count >= self.stability_frames:
                self.state = ScrollState.READY
                self.stable_count = 0
        else:
            if self.state == ScrollState.SCROLLING:
                self.state = ScrollState.STABILIZING
            elif self.state != ScrollState.STABILIZING:
                self.state = ScrollState.IDLE
```

### Pre-procesamiento para mejorar precisión
```python
def preprocess_for_diff(self, frame):
    """Reduce ruido antes de comparar frames."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Gaussian blur para eliminar ruido de compresión/sensor
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    return blurred
```

---

## Problemas Conocidos y Soluciones

### Problema: Falsos positivos por cursor del mouse
**Síntoma**: Cada vez que el cursor se mueve dentro del ROI, se detecta "scroll".  
**Causa**: Los píxeles del cursor cambian entre frames.  
**Solución 1**: Aplicar una máscara que ignore la zona del cursor.  
**Solución 2**: Subir el umbral mínimo de 0.2 a 1.0.  
**Solución 3**: Requerir cambio en >30% de la zona horizontal (el scroll mueve filas completas, no píxeles aislados):
```python
diff = cv2.absdiff(gray, self.last_frame)
# Ver si el cambio es "horizontal" (scroll típico)
row_changes = np.mean(diff, axis=1)  # Promedio por fila
active_rows = np.sum(row_changes > 2.0) / len(row_changes)
is_scroll = active_rows > 0.3  # Más del 30% de filas cambiaron
```

### Problema: Falsos positivos por video/animación
**Síntoma**: Si el contenido incluye un video o GIF animado, se detecta scroll constantemente.  
**Solución**: Analizar el **patrón** de cambio. El scroll mueve bloques grandes verticalmente; las animaciones cambian zonas localizadas:
```python
# Dividir el frame en franjas verticales y horizontales
# Si el cambio es predominantemente vertical → scroll
# Si es puntual → animación (ignorar)
```

### Problema: El umbral óptimo varía según el contenido
**Síntoma**: En fondos claros el score es menor que en fondos oscuros para el mismo scroll.  
**Solución**: Normalizar el score relativo al rango dinámico de la imagen:
```python
score = np.mean(diff) / (np.std(self.last_frame) + 1e-6)  # Normalizar por contraste
```

---

## Calibración de Umbrales

### Proceso recomendado:
1. Ejecutar en modo debug imprimiendo `score` en cada frame.
2. Hacer scroll lento y anotar los scores típicos.
3. Hacer scroll rápido y anotar los scores.
4. Mover solo el mouse y anotar los scores.
5. Ajustar los rangos en `main.py`:
   - Rango de "transcribir": justo por encima del ruido del mouse, justo por debajo del scroll activo.

### Script de calibración:
```python
# Añadir temporalmente al loop:
print(f"Score: {score:.2f} | Estado: {'SCROLL' if score > 5 else 'QUIET' if score < 0.2 else 'ZONE'}")
```

---

## Reglas para el Agente

- NUNCA usar modelos de IA para detección de movimiento. La aritmética de píxeles es suficiente y ~1000x más rápida.
- El `last_frame` debe actualizarse en CADA ciclo, no solo cuando hay movimiento.
- Convertir siempre a escala de grises antes de comparar (reduce cómputo 3x vs. color).
- El intervalo de captura (actualmente `cv2.waitKey(200)` = 200ms ≈ 5 FPS) es un parámetro crítico:
  - Muy bajo (50ms): Consume más CPU pero detecta scrolls rápidos.
  - Muy alto (500ms): Puede perder contenido si el usuario scrollea rápido.
  - **Recomendado**: 100–200ms (5–10 FPS) es suficiente para scroll humano.
- Considerar implementar la máquina de estados (`ScrollState`) para robustez.
