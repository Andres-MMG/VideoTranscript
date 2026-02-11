# Skill: Deduplicación de Texto

## Dominio
Evitar que el texto transcrito contenga repeticiones causadas por scroll parcial (donde parte del texto anterior sigue visible en pantalla).

## Archivo Principal
`utils/processor.py` — Clase `TextProcessor`

## Tecnologías
- **`difflib.SequenceMatcher`**: Comparación de similitud de strings incluida en la stdlib de Python.

---

## Conocimiento Clave

### El Problema del Scroll Parcial
Cuando el usuario hace scroll, el nuevo frame puede contener:

```
Frame N-1 (antes del scroll):          Frame N (después del scroll):
┌──────────────────────┐               ┌──────────────────────┐
│ Párrafo A            │               │ ...mitad de B...     │  ← Repetido parcial
│ Párrafo B            │  ──scroll──>  │ Párrafo C            │  ← Nuevo
│ Párrafo C (parcial)  │               │ Párrafo D            │  ← Nuevo
└──────────────────────┘               └──────────────────────┘
```

Si transcribimos ambos frames sin deduplicar, el resultado tendrá:
```
Párrafo A Párrafo B Párrafo C  ← Frame N-1
...mitad de B... Párrafo C Párrafo D  ← Frame N (¡B y C repetidos!)
```

### Estrategia Actual: Similitud Global
Comparar el bloque de texto completo contra los últimos 3 bloques:
```python
from difflib import SequenceMatcher
similarity = SequenceMatcher(None, new_text, old_text).ratio()
# similarity: 0.0 (completamente diferente) → 1.0 (idéntico)
# Umbral actual: 0.6 (si >60% similar, se considera duplicado)
```

### Tabla de Umbrales de Similitud

| Umbral   | Comportamiento                          | Riesgo                        |
|----------|-----------------------------------------|-------------------------------|
| `0.3`    | Muy permisivo, casi todo pasa           | Muchos duplicados             |
| `0.5`    | Permisivo, permite solapamiento alto    | Algunos duplicados            |
| `0.6`    | **Balance (actual)** — filtra duplicados parciales | Puede perder texto similar legítimo |
| `0.8`    | Estricto, solo filtra casi-idénticos    | Muchos duplicados pasan       |
| `0.95`   | Muy estricto, solo filtra copias exactas| No resuelve scroll parcial    |

---

## Patrones de Implementación

### Deduplicación básica (implementación actual)
```python
text_handler = TextProcessor()

# En el loop:
text = ocr.process_frame(frame)
if not text_handler.is_duplicate(text):
    text_handler.add_to_history(text)
    save_to_file(text)
```

### Deduplicación con merge de texto superpuesto (mejora recomendada)
En lugar de descartar el duplicado, **extraer solo la parte nueva**:
```python
def extract_new_content(self, new_text, threshold=0.3):
    """
    Compara con el último texto y devuelve solo los fragmentos nuevos.
    Usa la alineación de SequenceMatcher para encontrar dónde termina la superposición.
    """
    if not self.history:
        return new_text
    
    last = self.history[-1]
    matcher = SequenceMatcher(None, last, new_text)
    
    # Encontrar bloques comunes
    blocks = matcher.get_matching_blocks()
    
    if not blocks or blocks[0].size < len(last) * threshold:
        return new_text  # No hay superposición significativa
    
    # El último bloque que coincide con el final del texto anterior
    # es donde empieza el contenido nuevo
    last_match = blocks[-2]  # -2 porque -1 es siempre el sentinel (0,0,0)
    new_start = last_match.b + last_match.size
    
    new_content = new_text[new_start:].strip()
    return new_content if new_content else None
```

### Deduplicación por líneas (alternativa más precisa)
```python
def deduplicate_by_lines(self, new_text):
    """
    Divide el texto en líneas y compara línea por línea.
    Solo devuelve las líneas que no aparecen en el texto anterior.
    """
    if not self.history:
        return new_text
    
    last_lines = set(self.history[-1].split())  # Palabras del bloque anterior
    new_lines = new_text.split('\n')
    
    unique_lines = []
    for line in new_lines:
        line_words = set(line.split())
        if not line_words:
            continue
        # Si menos del 50% de las palabras aparecían antes, es nueva
        overlap = len(line_words & last_lines) / max(len(line_words), 1)
        if overlap < 0.5:
            unique_lines.append(line)
    
    return '\n'.join(unique_lines) if unique_lines else None
```

### Deduplicación con ventana deslizante (para scrolls muy lentos)
```python
def is_duplicate_sliding(self, new_text, window=5):
    """
    Compara contra los últimos N bloques de texto.
    Útil cuando el scroll es muy lento y genera muchos frames similares.
    """
    if not new_text.strip():
        return True
    
    for old_text in self.history[-window:]:
        # Comparar substrings: si el nuevo texto es substring del viejo (o viceversa)
        if new_text in old_text or old_text in new_text:
            return True
        
        similarity = SequenceMatcher(None, new_text, old_text).ratio()
        if similarity > 0.6:
            return True
    
    return False
```

---

## Problemas Conocidos y Soluciones

### Problema: El OCR produce texto ligeramente diferente cada vez
**Síntoma**: El mismo contenido en pantalla genera texto con pequeñas variaciones ("Hello" vs "HeIlo").  
**Causa**: Variaciones en el renderizado del OCR entre frames.  
**Solución**: Normalizar el texto antes de comparar:
```python
def normalize(text):
    """Normaliza texto para comparación (no para almacenamiento)."""
    import re
    text = text.lower()
    text = re.sub(r'\s+', ' ', text)  # Colapsar espacios
    text = re.sub(r'[^\w\s]', '', text)  # Quitar puntuación
    return text.strip()
```

### Problema: Se pierde texto legítimo que es similar al anterior
**Síntoma**: En documentos con párrafos repetitivos (listas, código), la deduplicación descarta contenido válido.  
**Solución**: Bajar el umbral a 0.5 O usar deduplicación por posición en lugar de por contenido:
```python
# Si el texto es 100% idéntico → duplicado seguro
# Si es 60-99% similar → verificar si la posición del texto cambió
```

### Problema: El historial crece sin límite
**Síntoma**: Después de horas de uso, el historial consume mucha RAM.  
**Solución**: Limitar el tamaño del historial:
```python
def add_to_history(self, text):
    if text.strip():
        self.history.append(text)
        if len(self.history) > 100:  # Mantener solo los últimos 100
            self.history = self.history[-50:]
```

---

## Formato de Salida y Exportación

### Texto plano (actual)
```python
with open("transcripcion.txt", "a", encoding="utf-8") as f:
    f.write(text + "\n")
```

### Markdown (recomendado para legibilidad)
```python
import time
with open("transcripcion.md", "a", encoding="utf-8") as f:
    timestamp = time.strftime("%H:%M:%S")
    f.write(f"\n---\n**[{timestamp}]**\n\n{text}\n")
```

### SRT (subtítulos — útil para video)
```python
def save_as_srt(self, output_path="transcripcion.srt"):
    with open(output_path, "w", encoding="utf-8") as f:
        for i, (timestamp, text) in enumerate(self.timed_history, 1):
            start = format_srt_time(timestamp)
            end = format_srt_time(timestamp + 3)  # 3 segundos por bloque
            f.write(f"{i}\n{start} --> {end}\n{text}\n\n")
```

---

## Reglas para el Agente

- Es preferible dejar pasar un duplicado que PERDER texto nuevo. Ante la duda, NO marcar como duplicado.
- El texto vacío o con solo espacios SIEMPRE es duplicado.
- La normalización se usa para COMPARAR, no para ALMACENAR. El texto guardado debe mantener formato original.
- Limitar el historial en memoria a un máximo razonable (50–100 bloques).
- Cuando se implemente el merge de texto superpuesto, asegurarse de que las uniones no generen frases incoherentes.
- La comparación `SequenceMatcher` es O(n*m), donde n y m son las longitudes de los strings. Para textos muy largos, considerar técnicas de hash (fingerprinting).
