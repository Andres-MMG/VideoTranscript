# Skill: Captura y Selección de Pantalla

## Dominio
Captura de screenshots en tiempo real y selección interactiva del área de interés (ROI) por parte del usuario.

## Archivo Principal
`core/selector.py` — Clase `AreaSelector`

## Tecnologías
- **`mss`**: Captura de pantalla multiplataforma, extremadamente rápida (~30ms por screenshot).
- **`tkinter`**: Overlay transparente para que el usuario dibuje el rectángulo de selección.

---

## Conocimiento Clave

### Formato ROI (Region of Interest)
El ROI se define como un diccionario compatible con `mss`:
```python
roi = {
    'top': int,    # Coordenada Y superior (píxeles desde la esquina superior izquierda)
    'left': int,   # Coordenada X izquierda
    'width': int,  # Ancho del área en píxeles
    'height': int  # Alto del área en píxeles
}
```

### Cómo funciona la selección
1. Se crea una ventana Tkinter **fullscreen** con opacidad 0.3 (semitransparente).
2. El cursor cambia a `cross` (cruceta).
3. El usuario hace clic y arrastra → se dibuja un rectángulo rojo.
4. Al soltar el botón, se calculan las coordenadas y se destruye la ventana.
5. Se devuelve el `roi` al llamador.

### Conversión de coordenadas
- `event.x` / `event.y` son coordenadas **relativas a la ventana Tkinter**.
- Como la ventana es fullscreen, estas coordenadas coinciden con las **coordenadas absolutas de pantalla**.
- En sistemas con escalado DPI (125%, 150%), puede haber desfase. Ver sección de problemas.

---

## Patrones de Implementación

### Selección básica (implementación actual)
```python
selector = AreaSelector()
roi = selector.select()  # Bloquea hasta que el usuario dibuje el rectángulo
if roi and roi['width'] > 10 and roi['height'] > 10:
    # ROI válido, proceder con captura
```

### Captura de un frame con mss
```python
import mss
import numpy as np

with mss.mss() as sct:
    screenshot = sct.grab(roi)       # Devuelve un objeto ScreenShot
    frame = np.array(screenshot)      # Convierte a array NumPy (BGRA)
    # frame.shape = (height, width, 4) — 4 canales: B, G, R, Alpha
```

### Multi-monitor
`mss` puede capturar monitores individuales:
```python
with mss.mss() as sct:
    # sct.monitors[0] = todos los monitores combinados
    # sct.monitors[1] = monitor primario
    # sct.monitors[2] = segundo monitor, etc.
    for monitor in sct.monitors[1:]:
        print(monitor)  # {'top': 0, 'left': 0, 'width': 1920, 'height': 1080}
```

---

## Problemas Conocidos y Soluciones

### Problema: Escalado DPI en Windows
**Síntoma**: El ROI seleccionado no coincide con lo que se captura. La imagen está desplazada o es más grande/pequeña.  
**Causa**: Windows escala la UI a 125% o 150%, pero `mss` captura en píxeles reales.  
**Solución**:
```python
import ctypes
# Hacer que Python sea DPI-aware
ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
```
Llamar esto **antes** de crear la ventana Tkinter.

### Problema: La ventana Tkinter no cubre toda la pantalla
**Síntoma**: En monitores 4K o multi-monitor, el overlay no cubre todo.  
**Solución**: Obtener geometría real del sistema:
```python
root = tk.Tk()
root.attributes("-fullscreen", True)
# O usar geometry explícita:
screen_w = root.winfo_screenwidth()
screen_h = root.winfo_screenheight()
root.geometry(f"{screen_w}x{screen_h}+0+0")
```

### Problema: El usuario cierra sin seleccionar
**Síntoma**: `roi` es `None`, el programa crashea.  
**Solución**: Siempre validar:
```python
roi = selector.select()
if not roi or roi['width'] < 10 or roi['height'] < 10:
    print("Selección inválida")
    return
```

---

## Mejoras Futuras

1. **Previsualización en vivo**: Mostrar lo que se está capturando mientras se selecciona.
2. **Redimensionar ROI**: Permitir ajustar el área después de la selección inicial.
3. **Guardar/cargar ROI**: Serializar la posición para no tener que redibujar cada vez.
4. **Selección por nombre de ventana**: En lugar de coordenadas, capturar una ventana específica por su título (`win32gui.FindWindow`).

---

## Reglas para el Agente

- Siempre llamar a `SetProcessDpiAwareness` al inicio del programa en Windows.
- Validar que `roi['width']` y `roi['height']` sean > 0 antes de pasar a `mss.grab()`.
- No mantener la ventana Tkinter abierta más tiempo del necesario — interfiere con la captura.
- El formato de salida de `mss.grab()` es **BGRA** (4 canales), no BGR. Convertir con `cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)`.
