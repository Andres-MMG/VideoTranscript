# VideoTranscript — Instrucciones del Proyecto

## Propósito
Herramienta de OCR en pantalla para **transcribir código fuente** visible en la pantalla.
El usuario navega documentos/código con Page Down / Page Up y la app captura + transcribe automáticamente.

## Caso de uso real
El contenido que se transcribe es **código fuente**, NO texto plano ni datos personales.
Los lenguajes principales son:
- **C#** (.cs) — clases, interfaces, métodos, LINQ, async/await
- **SQL / PL-pgSQL** — select, insert, procedures, triggers, jsonb operators (Supabase/Postgres)
- **HTML** (.html) — tags, atributos, estructura
- **Razor/CSHTML** (.cshtml) — @model, @foreach, @Html helpers, layouts
- **JavaScript** (.js) — funciones, DOM, eventos, fetch, modules
- **CSS** (.css) — selectores, propiedades, media queries
- **JSON** (.json) — configuración, API responses
- **XML** (.xml, .csproj) — configuración de proyectos .NET

## Arquitectura
- `main.py` — Orquestador: hooks de teclado (Page Down/Up), callbacks de captura
- `core/interface.py` — Dashboard Tkinter: botón INICIAR/DETENER, vista previa, visor de texto
- `core/ocr.py` — Motor OCR con EasyOCR, agrupación por líneas con bounding boxes, preserva indentación
- `core/selector.py` — Selector visual de región de pantalla (overlay fullscreen)
- `core/vision.py` — Captura de pantalla con mss (utilidad auxiliar)
- `utils/processor.py` — Deduplicación línea a línea entre capturas consecutivas
- `utils/cleaner.py` — **Post-procesamiento de OCR enfocado en código fuente**

## Restricciones técnicas
- Python 3.11.7 vía `py` launcher (el comando `python` está roto por Microsoft Store alias)
- numpy debe ser `<2.0.0` (incompatibilidad con scikit-image binarios de easyocr)
- opencv-python debe ser `<4.11` (compatibilidad con numpy 1.x)
- `mss` en Windows usa handles GDI thread-local → crear instancia nueva por hilo
- `keyboard` para hooks globales de teclas (requiere privilegios normales en Windows)
- Tkinter para UI — todo update de UI debe hacerse desde el hilo principal via Queue

## Cleaner (utils/cleaner.py) — Principios
El módulo de limpieza está diseñado para errores de OCR **en contexto de código**:
1. **Operadores**: `= =` → `==`, `! =` → `!=`, `= >` → `=>`, `& &` → `&&`, `| |` → `||`
2. **Angle brackets**: `List < string >` → `List<string>`, `< div` → `<div`
3. **Acceso a miembros**: `Console .WriteLine` → `Console.WriteLine`
4. **Namespaces**: `System .Collections .Generic` → `System.Collections.Generic`
5. **Razor**: `@ model` → `@model`, `@ foreach` → `@foreach`
6. **CSS**: `font- size` → `font-size`, `. active {` → `.active {`
7. **String prefixes C#**: `$ "` → `$"`, `@ "` → `@"`
8. **Deduplicación**: elimina líneas consecutivas duplicadas, pero PRESERVA `{`, `}`, `break;` etc.

**NO hace**: corrección ortográfica genérica, corrección de nombres de variables, reemplazo agresivo de caracteres.

## Flujo de ejecución
1. Usuario ejecuta `py main.py`
2. EasyOCR se carga (tarda ~10s en CPU)
3. Dashboard aparece → usuario presiona INICIAR → selecciona región
4. Primera captura automática al confirmar región
5. Se registran hooks de `keyboard` para Page Down / Page Up
6. Al presionar Page Down/Up → debounce 0.5s → captura en hilo separado
7. OCR → cleaner → deduplicación → texto al dashboard + archivo .txt

## Cómo probar
```bash
cd D:\Myl\VideoTranscript
py main.py
```
