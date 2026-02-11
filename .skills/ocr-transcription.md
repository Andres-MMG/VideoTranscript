# Skill: Transcripción OCR Local

## Dominio
Extracción de texto a partir de imágenes (frames de pantalla) usando modelos OCR pre-entrenados que corren completamente en local. Cero tokens, cero APIs externas.

## Archivo Principal
`core/ocr.py` — Clase `OCRProcessor`

## Tecnologías
- **`EasyOCR`**: Motor OCR principal. Usa ResNet para detección de texto + LSTM para reconocimiento.
- **`PyTorch`**: Backend de inferencia para EasyOCR.
- **CUDA** (opcional): Aceleración GPU para inferencia.

---

## Conocimiento Clave

### Motores OCR Locales Disponibles

| Motor       | Velocidad | Precisión | GPU  | Instalación | Mejor para                   |
|-------------|-----------|-----------|------|-------------|------------------------------|
| EasyOCR     | Media     | Alta      | Sí   | `pip`       | Texto general, multi-idioma  |
| PaddleOCR   | Rápida    | Muy Alta  | Sí   | `pip`       | Documentos estructurados     |
| Tesseract   | Rápida    | Media     | No   | Sistema     | Texto limpio, fuentes claras |
| TrOCR       | Lenta     | Muy Alta  | Sí   | HuggingFace | Manuscrito, casos difíciles  |

**Elección actual**: EasyOCR por balance entre precisión, facilidad de instalación y soporte multi-idioma.

### Flujo de EasyOCR

```
Frame (numpy array BGR)
    ↓
[Detección de texto] — ResNet backbone → encuentra DÓNDE hay texto (bounding boxes)
    ↓
[Reconocimiento] — LSTM/Transformer → lee QUÉ dice cada caja de texto
    ↓
Lista de resultados: [(bbox, texto, confianza), ...]
```

### Modos de salida
```python
# Con detalle completo (posición + confianza)
results = reader.readtext(frame, detail=1)
# results = [([[x1,y1],[x2,y2],[x3,y3],[x4,y4]], "texto leído", 0.95), ...]

# Solo texto (más rápido para nuestro caso)
results = reader.readtext(frame, detail=0)
# results = ["texto leído", "más texto", ...]
```

### Idiomas soportados
EasyOCR soporta 80+ idiomas. Los más relevantes para este proyecto:
```python
reader = easyocr.Reader(['es'])          # Solo español
reader = easyocr.Reader(['es', 'en'])    # Español + Inglés (recomendado)
reader = easyocr.Reader(['es', 'en', 'fr', 'de'])  # Multi-idioma
```
**Nota**: Más idiomas = más RAM y más lento en la primera carga.

---

## Patrones de Implementación

### Uso básico (implementación actual)
```python
from core.ocr import OCRProcessor

ocr = OCRProcessor(languages=['es', 'en'])
text = ocr.process_frame(frame_bgr)  # Devuelve string con todo el texto
```

### Pre-procesamiento para mejorar OCR
```python
import cv2

def preprocess_for_ocr(frame):
    """Mejora la imagen antes de pasarla al OCR."""
    # 1. Convertir a escala de grises
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # 2. Binarización adaptativa (muy efectiva para texto en pantalla)
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=11,
        C=2
    )
    
    # 3. Escalado 2x (EasyOCR funciona mejor con texto grande)
    scaled = cv2.resize(binary, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    
    return scaled
```

### OCR con filtro de confianza
```python
def process_frame_with_confidence(self, frame, min_confidence=0.5):
    """Solo devuelve texto con confianza > umbral."""
    results = self.reader.readtext(frame, detail=1)
    filtered = [text for (bbox, text, conf) in results if conf > min_confidence]
    return " ".join(filtered)
```

### OCR con orden de lectura
```python
def process_frame_ordered(self, frame):
    """Devuelve texto ordenado de arriba a abajo, izquierda a derecha."""
    results = self.reader.readtext(frame, detail=1)
    # Ordenar por posición Y (arriba→abajo), luego X (izq→der)
    sorted_results = sorted(results, key=lambda r: (r[0][0][1], r[0][0][0]))
    return " ".join([text for (bbox, text, conf) in sorted_results])
```

---

## Problemas Conocidos y Soluciones

### Problema: Primera ejecución muy lenta
**Síntoma**: La primera vez que se ejecuta, tarda 30–60 segundos.  
**Causa**: EasyOCR descarga los modelos (~100MB por idioma) la primera vez.  
**Solución**: Pre-descargar modelos:
```python
# Ejecutar una vez para descargar:
import easyocr
reader = easyocr.Reader(['es', 'en'], download_enabled=True)
```
Los modelos se guardan en `~/.EasyOCR/model/`.

### Problema: Texto borroso o pixelado no se reconoce
**Síntoma**: El OCR devuelve cadenas vacías o basura para texto pequeño.  
**Causa**: EasyOCR necesita texto de al menos ~20px de altura.  
**Solución**: Escalar la imagen antes del OCR:
```python
# Escalar 2x o 3x
scaled = cv2.resize(frame, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
text = ocr.process_frame(scaled)
```

### Problema: Caracteres especiales o acentos incorrectos
**Síntoma**: "á" se lee como "a", "ñ" como "n".  
**Causa**: El modelo no soporta bien el idioma o la fuente es inusual.  
**Solución**: Asegurar que el idioma español esté incluido y usar `allowlist` si se conoce el conjunto de caracteres:
```python
results = reader.readtext(frame, detail=0, 
    allowlist='abcdefghijklmnñopqrstuvwxyzáéíóúüABCDEFGHIJKLMNÑOPQRSTUVWXYZÁÉÍÓÚÜ0123456789 .,;:!?()-')
```

### Problema: El OCR lee texto de menús/barras de herramientas
**Síntoma**: Además del contenido deseado, el OCR captura texto de la interfaz del programa.  
**Causa**: El ROI incluye zonas de UI que no son contenido scrolleable.  
**Solución 1**: Pedir al usuario que seleccione un área más precisa.  
**Solución 2**: Implementar zonas de exclusión dentro del ROI.  
**Solución futura**: Usar YOLO para detectar solo los párrafos de contenido.

### Problema: Alto consumo de GPU/RAM
**Síntoma**: EasyOCR consume 1–2GB de VRAM.  
**Solución**: Forzar CPU si la GPU no es necesaria:
```python
reader = easyocr.Reader(['es', 'en'], gpu=False)  # Forzar CPU
```

---

## Benchmarks de Referencia

| Escenario                     | GPU (RTX 3060) | CPU (i7-12700) |
|-------------------------------|----------------|----------------|
| Frame 1920x1080, texto denso  | ~200ms         | ~800ms         |
| Frame 800x600, texto normal   | ~100ms         | ~400ms         |
| Frame 400x300, poco texto     | ~50ms          | ~200ms         |

**Conclusión**: Para un uso interactivo a 5 FPS, el OCR debe completarse en <200ms. Si no hay GPU, reducir la resolución del frame antes de procesar o reducir los FPS.

---

## Alternativa: PaddleOCR

Si EasyOCR no cumple expectativas, PaddleOCR es la alternativa principal:
```python
# pip install paddleocr paddlepaddle
from paddleocr import PaddleOCR

ocr = PaddleOCR(use_angle_cls=True, lang='es', use_gpu=True)
result = ocr.ocr(frame, cls=True)
# Extraer texto:
texts = [line[1][0] for block in result for line in block]
```

**Ventajas sobre EasyOCR**: Más rápido, mejor precisión en documentos estructurados.  
**Desventajas**: Instalación más compleja (PaddlePaddle), menos idiomas.

---

## Reglas para el Agente

- El OCR SOLO se ejecuta cuando la detección de scroll indica contenido estable. NUNCA en cada frame.
- Usar `detail=0` por defecto para velocidad. Usar `detail=1` solo cuando se necesiten coordenadas.
- El `Reader` se inicializa UNA sola vez y se reutiliza. Crear una instancia nueva por frame es prohibitivo.
- Siempre validar que el texto devuelto no esté vacío antes de guardarlo.
- Pre-procesar la imagen (escala de grises, binarización, escalado) MEJORA significativamente la precisión.
- Si la precisión es crítica, considerar ejecutar el OCR dos veces con diferentes parámetros y cruzar resultados.
