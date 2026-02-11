import cv2
import mss
import time
import threading
import numpy as np
import pyautogui
from core.selector import AreaSelector
from core.ocr import OCRProcessor
from core.interface import MainDashboard
from utils.processor import TextProcessor

# Estado compartido
roi = None
sct = None
ocr_proc = None
text_handler = None

def select_region():
    """Callback: el usuario selecciona la región a capturar."""
    global roi
    selector = AreaSelector()
    roi = selector.select()
    
    if not roi or roi['width'] < 10 or roi['height'] < 10:
        roi = None
        return False
    
    print(f"Área seleccionada: {roi}")
    return True

def capture_and_process(dashboard, advance=False):
    """Captura la página actual, la transcribe, y opcionalmente avanza."""
    global roi, sct, ocr_proc, text_handler
    
    if roi is None or sct is None:
        return
    
    # 1. Capturar el frame actual (rápido, síncrono)
    screenshot = sct.grab(roi)
    frame = np.array(screenshot)
    frame_bgr = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
    
    # 2. Actualizar vista previa
    dashboard.update_preview(frame_bgr)
    
    # 3. Si se pidió avanzar, enviar Page Down inmediatamente
    #    (el frame ya fue capturado, avanzar no afecta el OCR)
    if advance:
        pyautogui.press('pagedown')
    
    # 4. OCR en hilo separado para no congelar la UI
    def do_ocr():
        lines = ocr_proc.process_frame(frame_bgr)
        new_content = text_handler.add_lines(lines)
        
        if new_content:
            print(f"[Página {dashboard._page_count}]: {new_content[:80]}...")
            dashboard.log_text(new_content)
            
            try:
                with open(dashboard.file_path, "a", encoding="utf-8") as f:
                    f.write(new_content + "\n")
            except Exception as e:
                print(f"Error guardando: {e}")
        else:
            print("[Sin contenido nuevo en esta página]")
    
    ocr_thread = threading.Thread(target=do_ocr, daemon=True)
    ocr_thread.start()

def main():
    global roi, sct, ocr_proc, text_handler
    
    print("Inicializando motor OCR...")
    ocr_proc = OCRProcessor()
    text_handler = TextProcessor()
    
    # Crear dashboard con callbacks
    dashboard = MainDashboard(
        on_start_callback=select_region,
        on_capture_callback=lambda advance: capture_and_process(dashboard, advance)
    )
    
    print("Dashboard listo. Presiona INICIAR para seleccionar el área.")
    
    sct = mss.mss()
    
    try:
        while not dashboard.stopped:
            dashboard.update()
            
            # Actualizar vista previa periódicamente si hay región activa
            if dashboard.scanning and roi is not None:
                try:
                    screenshot = sct.grab(roi)
                    frame = np.array(screenshot)
                    frame_bgr = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                    dashboard.update_preview(frame_bgr)
                except:
                    pass
            
            time.sleep(0.1)
                
    except KeyboardInterrupt:
        pass
    finally:
        dashboard.close()
        sct.close()

if __name__ == "__main__":
    main()
