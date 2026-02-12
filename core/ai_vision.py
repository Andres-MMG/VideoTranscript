import google.generativeai as genai
import os
import cv2
from PIL import Image
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

class GeminiProcessor:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            print("ADVERTENCIA: No se encontró GEMINI_API_KEY en el entorno.")
            self.model = None
            return

        genai.configure(api_key=self.api_key)
        # Usamos gemini-1.5-flash (Gemini 3 Flash es conceptualmente 1.5 Flash en términos de API)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        self.prompt = (
            "Eres un experto en transcripción de código fuente. "
            "Se te proporciona una captura de pantalla de un editor de código. "
            "Tu tarea es extraer ÚNICAMENTE el código fuente visible, preservando "
            "exactamente la indentación, comentarios y estructura. "
            "No añadas explicaciones ni bloques de markdown (como ```csharp), "
            "solo devuelve el texto crudo del código."
        )

    def process_frame(self, frame_bgr):
        """
        Envía un frame a Gemini para reconocimiento de visión.
        """
        if not self.model:
            return "Error: Gemini API Key no configurada."

        try:
            # Convertir BGR (OpenCV) a RGB (PIL)
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)

            # Llamada a la API
            response = self.model.generate_content([self.prompt, img])
            
            if response and response.text:
                return response.text.strip()
            return "[Gemini no devolvió texto]"
            
        except Exception as e:
            return f"Error en Gemini: {str(e)}"
