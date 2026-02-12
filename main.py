import cv2
import mss
import time
import threading
import numpy as np
import keyboard
from core.selector import AreaSelector
from core.ocr import OCRProcessor
from core.ai_vision import GeminiProcessor
from core.interface import MainDashboard
from utils.processor import TextProcessor

# Estado compartido
roi = None
ocr_proc = None
ai_proc = None
text_handler = None
dashboard = None
_capturing = False          # Evita capturas simultáneas
_last_key_time = 0          # Para debounce de teclas repetidas
_hooks_active = False


def select_region():
    """Callback: el usuario selecciona la región a capturar."""
    global roi
    selector = AreaSelector()
    roi = selector.select()

    if not roi or roi['width'] < 10 or roi['height'] < 10:
        roi = None
        return False

    print(f"Área seleccionada: {roi}")
    _start_listening()
    return True


def stop_scanning():
    """Callback: detiene la escucha de teclas."""
    global roi
    _stop_listening()
    roi = None
    print("Captura detenida.")


def _start_listening():
    """Registra los hooks de teclado para Page Down / Page Up."""
    global _hooks_active
    if _hooks_active:
        return
    keyboard.on_press_key('page down', on_page_key, suppress=False)
    keyboard.on_press_key('page up', on_page_key, suppress=False)
    _hooks_active = True
    print("Escuchando Page Down / Page Up...")


def _stop_listening():
    """Elimina los hooks de teclado."""
    global _hooks_active
    if not _hooks_active:
        return
    keyboard.unhook_all()
    _hooks_active = False


def capture_page():
    """Captura el frame actual de la región y lo transcribe con OCR e IA.
    Crea su propia instancia de mss (thread-safe en Windows)."""
    global roi, ocr_proc, ai_proc, text_handler, dashboard, _capturing

    if _capturing or roi is None or dashboard is None:
        return
    _capturing = True
    dashboard.set_status("CAPTURANDO...", "blue")

    try:
        # mss usa handles GDI thread-local en Windows,
        # por eso creamos una instancia nueva en cada hilo.
        with mss.mss() as sct:
            screenshot = sct.grab(roi)

        frame = np.array(screenshot)
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

        # Vista previa única
        dashboard.update_preview(frame_bgr)

        # ── Función interna para OCR ──
        def run_ocr(img):
            lines = ocr_proc.process_frame(img)
            new_content = text_handler.add_lines(lines)
            if new_content:
                dashboard.log_text(new_content)
                try:
                    with open(dashboard.file_path, "a", encoding="utf-8") as f:
                        f.write(new_content + "\n")
                except Exception as e:
                    print(f"Error guardando OCR: {e}")
            else:
                print("[OCR: Sin contenido nuevo]")

        # ── Función interna para Gemini ──
        def run_ai(img):
            ai_text = ai_proc.process_frame(img)
            dashboard.log_ai_text(ai_text)
            # También guardamos el resultado de la IA en un archivo aparte
            try:
                ai_file = dashboard.file_path.replace(".txt", "_ai.txt")
                with open(ai_file, "a", encoding="utf-8") as f:
                    f.write(f"--- CAPTURA ---\n{ai_text}\n\n")
            except Exception as e:
                print(f"Error guardando IA: {e}")

        # Ejecutamos ambos en paralelo
        ocr_thread = threading.Thread(target=run_ocr, args=(frame_bgr,))
        ai_thread = threading.Thread(target=run_ai, args=(frame_bgr,))
        
        ocr_thread.start()
        ai_thread.start()
        
        # Incrementamos página (asumiendo que al menos uno hará algo)
        dashboard.increment_page()

        # Esperamos a que terminen para liberar _capturing
        ocr_thread.join()
        ai_thread.join()

        dashboard.set_status("ESCUCHANDO TECLAS", "green")

    except Exception as e:
        print(f"Error en captura: {e}")
        dashboard.set_status("ERROR", "red")
    finally:
        _capturing = False


def on_page_key(event):
    """Se dispara al presionar Page Down o Page Up.
    Usa debounce para ignorar repeticiones rápidas."""
    global _last_key_time

    if not dashboard or not dashboard.scanning:
        return

    now = time.time()
    _last_key_time = now

    def delayed_capture():
        # Esperar a que la aplicación destino renderice la nueva página
        time.sleep(0.5)
        # Solo capturar si no hubo otra pulsación durante la espera (debounce)
        if _last_key_time == now:
            capture_page()

    threading.Thread(target=delayed_capture, daemon=True).start()


def first_capture():
    """Primera captura inmediata (se lanza en hilo)."""
    time.sleep(0.3)  # Dar tiempo a que el dashboard reaparezca
    capture_page()


def main():
    global roi, ocr_proc, ai_proc, text_handler, dashboard

    print("Inicializando motores de transcripción...")
    ocr_proc = OCRProcessor()
    ai_proc = GeminiProcessor()
    text_handler = TextProcessor()

    # Crear dashboard con callbacks
    dashboard = MainDashboard(
        on_start_callback=select_region,
        on_stop_callback=stop_scanning,
        on_capture_callback=lambda: threading.Thread(
            target=first_capture, daemon=True
        ).start()
    )

    print("Dashboard listo. Presiona INICIAR para seleccionar el área.")
    print("Luego navega con Page Down / Page Up para capturar automáticamente.")

    try:
        while not dashboard.stopped:
            dashboard.update()
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        _stop_listening()
        dashboard.close()


if __name__ == "__main__":
    main()
