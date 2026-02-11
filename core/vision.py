import cv2
import numpy as np
import mss

class VisionProcessor:
    def __init__(self, threshold=5.0):
        self.threshold = threshold
        self.last_frame = None

    def detect_movement(self, frame):
        """
        Detecta si hay movimiento significativo en comparación con el frame anterior.
        Devuelve (tiene_movimiento, score)
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        if self.last_frame is None:
            self.last_frame = gray
            return False, 0.0

        # Calcular diferencia absoluta
        diff = cv2.absdiff(gray, self.last_frame)
        score = np.mean(diff)
        
        # Guardar para el siguiente ciclo
        self.last_frame = gray
        
        has_movement = score > self.threshold
        return has_movement, score

    def capture_roi(self, sct, roi):
        """Captura el área seleccionada y la convierte a formato OpenCV."""
        screenshot = sct.grab(roi)
        return np.array(screenshot)
