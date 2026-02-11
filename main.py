import cv2
import mss
import time
from core.selector import AreaSelector
from core.vision import VisionProcessor
from core.ocr import OCRProcessor
from utils.processor import TextProcessor

def main():
    # 1. Selección de área
    print("Por favor, selecciona el área de la pantalla que deseas monitorear.")
    selector = AreaSelector()
    roi = selector.select()
    
    if not roi or roi['width'] < 10 or roi['height'] < 10:
        print("Selección inválida. Saliendo...")
        return

    print(f"Área seleccionada: {roi}")

    # 2. Inicialización de componentes
    vision = VisionProcessor(threshold=5.0)
    ocr = OCRProcessor()
    text_handler = TextProcessor()
    
    print("\n--- Iniciando Monitoreo ---")
    print("Detección de scroll activa. Presiona 'q' en la ventana de vista previa para salir.")

    with mss.mss() as sct:
        try:
            while True:
                # Capturar frame
                frame = vision.capture_roi(sct, roi)
                # Convertir de BGRA a BGR (OpenCV estándar)
                frame_bgr = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                
                # Detectar movimiento
                has_movement, score = vision.detect_movement(frame_bgr)
                
                # Lógica: Si hay movimiento, estamos haciendo scroll.
                # Si el movimiento se detiene (score bajo pero > 0.1 para evitar ruido), transcribimos.
                if 0.2 < score < 4.0:
                    print("Cambio detectado. Transcribiendo...")
                    text = ocr.process_frame(frame_bgr)
                    
                    if not text_handler.is_duplicate(text):
                        print(f"\n[NUEVO TEXTO]: {text}\n")
                        text_handler.add_to_history(text)
                        # Guardar progreso
                        with open("transcripcion.txt", "a", encoding="utf-8") as f:
                            f.write(text + "\n")
                
                # Mostrar vista previa (opcional)
                cv2.imshow("Monitoreo - 'q' para salir", frame_bgr)
                
                if cv2.waitKey(200) & 0xFF == ord('q'):
                    break
                    
        except KeyboardInterrupt:
            print("\nInterrumpido por el usuario.")
        finally:
            cv2.destroyAllWindows()
            print("\nProceso finalizado. Transcripción guardada en 'transcripcion.txt'.")

if __name__ == "__main__":
    main()
