# Skill: Testing y Debugging

## Dominio
Estrategias para probar y depurar cada componente del sistema de transcripción sin necesidad de reproducir manualmente las condiciones de pantalla.

## Aplica a
Todos los módulos. Directorio de tests: `tests/`

---

## Conocimiento Clave

### Desafíos de Testing en este Proyecto
1. **Dependencia de pantalla**: La captura requiere una pantalla real (no funciona headless por defecto).
2. **OCR no determinístico**: El mismo frame puede producir texto ligeramente diferente entre ejecuciones.
3. **Timing**: La detección de scroll depende de la secuencia temporal de frames.
4. **UI de selección**: Tkinter requiere interacción humana.

### Estrategia: Testing por Capas
```
Layer 3: Integration Tests   ← Requiere pantalla real (manual o CI con display virtual)
Layer 2: Module Tests         ← Usa imágenes estáticas pregrabadas
Layer 1: Unit Tests           ← Puro lógica, sin dependencias externas
```

---

## Tests por Módulo

### 1. Tests para `TextProcessor` (Layer 1 — Unit)
No requiere ninguna dependencia externa:
```python
# tests/test_processor.py
import pytest
from utils.processor import TextProcessor

class TestTextProcessor:
    def setup_method(self):
        self.tp = TextProcessor()
    
    def test_empty_text_is_duplicate(self):
        assert self.tp.is_duplicate("") == True
        assert self.tp.is_duplicate("   ") == True
    
    def test_first_text_is_not_duplicate(self):
        assert self.tp.is_duplicate("Hola mundo") == False
    
    def test_identical_text_is_duplicate(self):
        self.tp.add_to_history("Hola mundo")
        assert self.tp.is_duplicate("Hola mundo") == True
    
    def test_different_text_is_not_duplicate(self):
        self.tp.add_to_history("Párrafo uno sobre Python")
        assert self.tp.is_duplicate("Párrafo completamente diferente sobre Java") == False
    
    def test_partial_overlap_is_duplicate(self):
        self.tp.add_to_history("Línea A. Línea B. Línea C.")
        # 60%+ similar → duplicado
        assert self.tp.is_duplicate("Línea B. Línea C. Línea D.") == True
    
    def test_history_limit(self):
        for i in range(200):
            self.tp.add_to_history(f"Texto número {i}")
        # El historial no debería crecer indefinidamente
        # (requiere implementar límite)
    
    def test_full_transcript(self):
        self.tp.add_to_history("Primero")
        self.tp.add_to_history("Segundo")
        assert self.tp.get_full_transcript() == "Primero\nSegundo"
```

### 2. Tests para `VisionProcessor` (Layer 2 — Module)
Usa imágenes de prueba pregrabadas:
```python
# tests/test_vision.py
import pytest
import cv2
import numpy as np
from core.vision import VisionProcessor

class TestVisionProcessor:
    def setup_method(self):
        self.vp = VisionProcessor(threshold=5.0)
    
    def _make_frame(self, color=128, width=200, height=200):
        """Crea un frame sintético de un solo color."""
        return np.full((height, width, 3), color, dtype=np.uint8)
    
    def test_first_frame_no_movement(self):
        frame = self._make_frame(128)
        has_movement, score = self.vp.detect_movement(frame)
        assert has_movement == False
        assert score == 0.0
    
    def test_identical_frames_no_movement(self):
        frame = self._make_frame(128)
        self.vp.detect_movement(frame)  # Primer frame
        has_movement, score = self.vp.detect_movement(frame.copy())
        assert has_movement == False
        assert score < 0.1
    
    def test_different_frames_detect_movement(self):
        frame1 = self._make_frame(100)
        frame2 = self._make_frame(200)
        self.vp.detect_movement(frame1)
        has_movement, score = self.vp.detect_movement(frame2)
        assert has_movement == True
        assert score > 50  # Diferencia grande
    
    def test_scroll_simulation(self):
        """Simula un scroll: la mitad superior cambia, la inferior se mantiene."""
        frame1 = self._make_frame(128)
        frame2 = frame1.copy()
        frame2[:100, :, :] = 200  # Cambia la mitad superior
        
        self.vp.detect_movement(frame1)
        has_movement, score = self.vp.detect_movement(frame2)
        assert score > 0  # Detecta algún cambio
    
    def test_threshold_customization(self):
        vp_sensitive = VisionProcessor(threshold=1.0)
        vp_strict = VisionProcessor(threshold=20.0)
        
        frame1 = self._make_frame(128)
        frame2 = self._make_frame(135)  # Cambio sutil
        
        vp_sensitive.detect_movement(frame1)
        vp_strict.detect_movement(frame1.copy())
        
        _, score1 = vp_sensitive.detect_movement(frame2)
        _, score2 = vp_strict.detect_movement(frame2.copy())
        
        assert score1 == score2  # El score es el mismo
        # Pero la interpretación cambia via threshold
```

### 3. Tests para `OCRProcessor` (Layer 2 — Module)
Usa imágenes con texto conocido:
```python
# tests/test_ocr.py
import pytest
import cv2
import numpy as np
from core.ocr import OCRProcessor

# Marcar como lentos (requieren cargar modelo)
@pytest.fixture(scope="module")
def ocr():
    return OCRProcessor(languages=['en'])

class TestOCRProcessor:
    def test_clear_text_image(self, ocr):
        """Crea una imagen con texto claro y verifica que se lee."""
        img = np.full((100, 400, 3), 255, dtype=np.uint8)  # Fondo blanco
        cv2.putText(img, "Hello World", (10, 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 2)
        
        text = ocr.process_frame(img)
        assert "hello" in text.lower() or "world" in text.lower()
    
    def test_empty_image_returns_empty(self, ocr):
        """Una imagen sin texto debe devolver string vacío o muy corto."""
        img = np.full((100, 400, 3), 200, dtype=np.uint8)  # Gris uniforme
        text = ocr.process_frame(img)
        assert len(text.strip()) < 5  # Puede capturar ruido mínimo
    
    def test_from_screenshot_file(self, ocr):
        """Carga un screenshot real de prueba (si existe)."""
        import os
        test_img = "tests/fixtures/sample_screenshot.png"
        if os.path.exists(test_img):
            img = cv2.imread(test_img)
            text = ocr.process_frame(img)
            assert len(text) > 10  # Debería detectar algo
        else:
            pytest.skip("No test fixture available")
```

### 4. Tests de Integración (Layer 3)
```python
# tests/test_integration.py
import pytest
import numpy as np
from core.vision import VisionProcessor
from core.ocr import OCRProcessor
from utils.processor import TextProcessor

@pytest.fixture(scope="module")
def pipeline():
    """Pipeline completo sin captura de pantalla."""
    return {
        'vision': VisionProcessor(threshold=5.0),
        'ocr': OCRProcessor(languages=['en']),
        'text': TextProcessor()
    }

class TestPipeline:
    def test_full_flow_with_synthetic_scroll(self, pipeline):
        """Simula una secuencia de scroll con frames sintéticos."""
        import cv2
        
        vision = pipeline['vision']
        ocr = pipeline['ocr']
        text_handler = pipeline['text']
        
        # Frame 1: Texto "Page 1"
        frame1 = np.full((200, 400, 3), 255, dtype=np.uint8)
        cv2.putText(frame1, "Page One", (10, 100), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 2)
        
        # Frame 2: Texto "Page 2" (simula scroll)
        frame2 = np.full((200, 400, 3), 255, dtype=np.uint8)
        cv2.putText(frame2, "Page Two", (10, 100), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 2)
        
        # Procesar frame 1
        vision.detect_movement(frame1)
        
        # Procesar frame 2 (debe detectar cambio)
        has_movement, score = vision.detect_movement(frame2)
        assert score > 0
        
        # OCR
        text1 = ocr.process_frame(frame1)
        text2 = ocr.process_frame(frame2)
        
        # Deduplicación
        assert not text_handler.is_duplicate(text1)
        text_handler.add_to_history(text1)
        assert not text_handler.is_duplicate(text2)  # Texto diferente
```

---

## Debugging

### Modo Debug Visual
Añadir overlays a la ventana de preview para entender qué está pasando:
```python
def debug_overlay(frame, score, state, text=""):
    """Añade información de debug al frame."""
    debug = frame.copy()
    color = (0, 255, 0) if state == "READY" else (0, 0, 255)
    
    cv2.putText(debug, f"Score: {score:.2f}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    cv2.putText(debug, f"State: {state}", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    
    if text:
        # Mostrar primeros 50 chars del texto OCR
        cv2.putText(debug, text[:50], (10, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
    
    return debug
```

### Logging Estructurado
```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('debug.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('VideoTranscript')

# En el loop:
logger.debug(f"Score: {score:.3f}")
logger.info(f"Texto transcrito: {text[:100]}")
logger.warning(f"Alto consumo de memoria: {get_memory_mb():.0f}MB")
```

### Grabación de sesión para reproducción
```python
class SessionRecorder:
    """Graba frames y scores para reproducir sesiones de debug."""
    
    def __init__(self, output_dir="debug_session"):
        import os
        os.makedirs(output_dir, exist_ok=True)
        self.output_dir = output_dir
        self.frame_count = 0
        self.log = []
    
    def record(self, frame, score, text=""):
        cv2.imwrite(f"{self.output_dir}/frame_{self.frame_count:05d}.png", frame)
        self.log.append({
            'frame': self.frame_count,
            'score': score,
            'text': text,
            'timestamp': time.time()
        })
        self.frame_count += 1
    
    def save_log(self):
        import json
        with open(f"{self.output_dir}/session.json", "w") as f:
            json.dump(self.log, f, indent=2)
```

---

## Errores Comunes y Diagnóstico

| Error | Causa Probable | Solución |
|-------|---------------|----------|
| `ModuleNotFoundError: No module named 'easyocr'` | No se instalaron dependencias | `pip install -r requirements.txt` |
| `CUDA out of memory` | GPU sin suficiente VRAM para EasyOCR | Usar `gpu=False` en EasyOCR |
| `tkinter.TclError: no display` | Ejecutando en servidor headless | No aplica para este proyecto (necesita pantalla) |
| Frame capturado todo negro | ROI fuera del área visible | Verificar coordenadas del ROI vs. resolución de pantalla |
| OCR devuelve basura | Imagen demasiado pequeña o borrosa | Escalar 2x antes del OCR |
| Score siempre 0.0 | `last_frame` no se actualiza | Verificar que `detect_movement` actualiza `self.last_frame` |
| Duplicados excesivos | Umbral de similitud muy bajo | Subir a 0.7 o 0.8 |

---

## Configuración pytest

```ini
# pytest.ini
[pytest]
testpaths = tests
markers =
    slow: Tests que cargan modelos pesados (EasyOCR)
    requires_display: Tests que necesitan pantalla
    
# Ejecutar solo tests rápidos:
# pytest -m "not slow"

# Ejecutar todo:
# pytest -v
```

---

## Reglas para el Agente

- Escribir tests ANTES de implementar nuevas features (TDD cuando sea posible).
- Los tests de Layer 1 (unit) deben poder correr sin GPU, sin pantalla y en < 1 segundo.
- Los tests de Layer 2 (module) pueden tardar más pero deben usar fixtures estáticas, no captura real.
- Crear un directorio `tests/fixtures/` con imágenes de prueba estáticas.
- Marcar tests lentos con `@pytest.mark.slow`.
- Cuando se reporte un bug, PRIMERO escribir un test que lo reproduzca, LUEGO corregirlo.
