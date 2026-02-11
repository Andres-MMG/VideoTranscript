import easyocr
import numpy as np

class OCRProcessor:
    def __init__(self, languages=['es', 'en']):
        print(f"Cargando modelos EasyOCR en local ({', '.join(languages)})...")
        self.reader = easyocr.Reader(languages, gpu=True) # Intenta usar GPU si está disponible

    def process_frame(self, frame):
        """Extrae el texto de un frame."""
        # EasyOCR puede recibir el array de numpy directamente
        results = self.reader.readtext(frame, detail=0)
        return " ".join(results)
