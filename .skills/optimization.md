# Skill: Optimización y Rendimiento

## Dominio
Garantizar que el sistema consume el mínimo de CPU, GPU y RAM posible mientras mantiene la calidad de transcripción.

## Aplica a
Todos los archivos del proyecto. Este skill es transversal.

---

## Conocimiento Clave

### Perfil de Consumo por Componente

| Componente           | CPU        | GPU        | RAM        | Frecuencia        |
|---------------------|------------|------------|------------|-------------------|
| `mss.grab()`        | ~1%        | 0%         | ~5MB       | Cada 200ms        |
| `cv2.absdiff()`     | ~0.5%      | 0%         | ~2MB       | Cada 200ms        |
| `cv2.cvtColor()`    | ~0.5%      | 0%         | ~5MB       | Cada 200ms        |
| `easyocr.readtext()`| ~30–60%    | ~50–80%    | ~500MB–1.5GB | Solo al transcribir|
| `SequenceMatcher`   | ~1%        | 0%         | ~1MB       | Solo al transcribir|
| **Total (idle)**    | **~2%**    | **0%**     | **~12MB**  | -                 |
| **Total (OCR)**     | **~35–65%**| **~50–80%**| **~500MB+**| -                 |

**Conclusión**: El 95% del consumo está en EasyOCR. Optimizar el OCR tiene el mayor impacto.

### Los 3 Cuellos de Botella Principales

1. **Frecuencia de OCR**: Cada ejecución del OCR cuesta 100–800ms. Reducir ejecuciones innecesarias es lo más efectivo.
2. **Tamaño del frame**: A mayor resolución, más tarda el OCR. Reducir resolución es ganancia directa.
3. **Carga del modelo**: EasyOCR carga ~500MB a RAM/VRAM al iniciar. Esto es fijo y no optimizable (solo ocurre una vez).

---

## Técnicas de Optimización

### 1. Debounce del OCR (Impacto: ALTO)
No ejecutar OCR cada vez que el score cae en rango. Esperar N frames estables:
```python
class DebouncedOCR:
    def __init__(self, min_stable_frames=3):
        self.stable_count = 0
        self.min_stable = min_stable_frames
        self.last_ocr_time = 0
        self.cooldown = 2.0  # Segundos entre ejecuciones del OCR
    
    def should_run_ocr(self, score, current_time):
        if 0.2 < score < 4.0:
            self.stable_count += 1
        else:
            self.stable_count = 0
        
        time_ok = (current_time - self.last_ocr_time) > self.cooldown
        frames_ok = self.stable_count >= self.min_stable
        
        if time_ok and frames_ok:
            self.last_ocr_time = current_time
            self.stable_count = 0
            return True
        return False
```

### 2. Reducir resolución antes del OCR (Impacto: ALTO)
El OCR no necesita la resolución nativa de pantalla:
```python
def downscale_for_ocr(frame, max_width=1280):
    """Reduce la resolución manteniendo la legibilidad."""
    h, w = frame.shape[:2]
    if w <= max_width:
        return frame
    scale = max_width / w
    new_size = (int(w * scale), int(h * scale))
    return cv2.resize(frame, new_size, interpolation=cv2.INTER_AREA)
```

### 3. Cache de frames idénticos (Impacto: MEDIO)
Si el frame no cambió, no re-procesar:
```python
import hashlib

class FrameCache:
    def __init__(self):
        self.last_hash = None
    
    def is_same_frame(self, frame):
        """Compara hash rápido del frame."""
        # Redimensionar a thumbnail para hash rápido
        small = cv2.resize(frame, (64, 64))
        frame_hash = hashlib.md5(small.tobytes()).hexdigest()
        
        if frame_hash == self.last_hash:
            return True
        
        self.last_hash = frame_hash
        return False
```

### 4. Threading: Captura y OCR en paralelo (Impacto: MEDIO)
La captura no debe esperar al OCR:
```python
import threading
import queue

class AsyncOCR:
    def __init__(self, ocr_processor):
        self.ocr = ocr_processor
        self.queue = queue.Queue(maxsize=2)  # Buffer de frames
        self.results = queue.Queue()
        self.running = True
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()
    
    def _worker(self):
        while self.running:
            try:
                frame = self.queue.get(timeout=1)
                text = self.ocr.process_frame(frame)
                self.results.put(text)
            except queue.Empty:
                continue
    
    def submit(self, frame):
        """Envía un frame para OCR asíncrono."""
        if not self.queue.full():
            self.queue.put(frame)
    
    def get_result(self):
        """Obtiene el resultado si está listo (no bloqueante)."""
        try:
            return self.results.get_nowait()
        except queue.Empty:
            return None
    
    def stop(self):
        self.running = False
        self.thread.join()
```

### 5. Procesamiento por zonas (Impacto: MEDIO-BAJO)
Solo procesar las zonas del frame que cambiaron:
```python
def get_changed_regions(prev_frame, curr_frame, min_area=1000):
    """Encuentra rectángulos donde hubo cambio."""
    diff = cv2.absdiff(prev_frame, curr_frame)
    _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    regions = []
    for contour in contours:
        if cv2.contourArea(contour) > min_area:
            x, y, w, h = cv2.boundingRect(contour)
            regions.append((x, y, w, h))
    
    return regions
```

---

## Métricas y Profiling

### Cómo medir rendimiento
```python
import time

class Profiler:
    def __init__(self):
        self.timings = {}
    
    def start(self, label):
        self.timings[label] = time.perf_counter()
    
    def stop(self, label):
        elapsed = time.perf_counter() - self.timings[label]
        print(f"[PERF] {label}: {elapsed*1000:.1f}ms")
        return elapsed

# Uso:
prof = Profiler()
prof.start("capture")
frame = vision.capture_roi(sct, roi)
prof.stop("capture")

prof.start("ocr")
text = ocr.process_frame(frame)
prof.stop("ocr")
```

### Presupuesto de tiempo por ciclo
| Operación        | Presupuesto | Real (típico) |
|------------------|-------------|---------------|
| Captura (mss)    | < 10ms      | ~5ms          |
| Conversión color | < 5ms       | ~2ms          |
| Detección scroll | < 5ms       | ~1ms          |
| OCR (cuando aplica)| < 500ms  | 100–400ms     |
| Deduplicación    | < 10ms      | ~1ms          |
| **Total sin OCR**| **< 20ms**  | **~8ms**      |
| **Total con OCR**| **< 520ms** | **~410ms**    |

---

## Gestión de Memoria

### Limitar historial
```python
# En TextProcessor:
MAX_HISTORY = 100

def add_to_history(self, text):
    self.history.append(text)
    if len(self.history) > MAX_HISTORY:
        self.history = self.history[-MAX_HISTORY//2:]  # Cortar a la mitad
```

### Liberar frames
```python
# En el loop principal, no acumular frames:
frame = vision.capture_roi(sct, roi)  # Sobrescribe el anterior
# NumPy reutiliza la memoria si el shape es igual
```

### Monitoreo de RAM
```python
import psutil
import os

def get_memory_usage_mb():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024

# Periodic check:
if get_memory_usage_mb() > 500:
    print("[WARN] Alto consumo de RAM. Limpiando historial...")
    text_handler.history = text_handler.history[-20:]
```

---

## Configuración Recomendada por Hardware

### PC Gaming (RTX 3060+, 16GB RAM)
```python
ocr = OCRProcessor(languages=['es', 'en'])  # GPU activada
# FPS: 10, OCR en GPU, resolución nativa
```

### Laptop típica (iGPU, 8GB RAM)
```python
reader = easyocr.Reader(['es', 'en'], gpu=False)  # Forzar CPU
# FPS: 5, reducir resolución a 1280px, cooldown OCR: 3s
```

### PC viejo (4GB RAM, sin GPU dedicada)
```python
reader = easyocr.Reader(['es'], gpu=False)  # Solo un idioma, CPU
# FPS: 3, resolución 800px, cooldown OCR: 5s
# Considerar Tesseract en lugar de EasyOCR
```

---

## Reglas para el Agente

- Medir ANTES de optimizar. No asumir dónde está el cuello de botella.
- El OCR es siempre el cuello de botella. Reducir sus ejecuciones es la optimización #1.
- El loop de captura debe ser < 20ms sin OCR para mantener detección de scroll responsiva.
- NUNCA almacenar todos los frames capturados. Solo el actual y el anterior.
- Threading solo si el OCR toma > 300ms. De lo contrario, la complejidad no vale la pena.
- Si el usuario reporta "lag", primero verificar: (1) frecuencia de OCR, (2) resolución del frame, (3) GPU activa.
