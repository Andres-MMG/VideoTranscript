import easyocr
import numpy as np
import torch
import cv2

class OCRProcessor:
    def __init__(self, languages=['es', 'en']):
        use_gpu = torch.cuda.is_available()
        device_name = "GPU" if use_gpu else "CPU"
        print(f"Cargando modelos EasyOCR en local ({', '.join(languages)}) usando {device_name}...")
        self.reader = easyocr.Reader(languages, gpu=use_gpu) 

    def _preprocess(self, frame):
        """Preprocesamiento básico para mejorar la detección de OCR."""
        # Convertir a escala de grises si no lo está
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame

        # Redimensionar (upscale) si la imagen es muy pequeña (opcional)
        # height, width = gray.shape
        # if height < 300:
        #     gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)

        # Aplicar un umbral adaptativo para resaltar el texto
        # thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        
        return gray

    def process_frame(self, frame):
        """Extrae el texto de un frame preservando saltos de línea e indentación."""
        processed = self._preprocess(frame)
        # detail=1 devuelve (bbox, text, confidence)
        results = self.reader.readtext(processed, detail=1)
        
        if not results:
            return []
        
        # Filtrar por confianza y extraer posición
        detections = []
        for bbox, text, conf in results:
            if conf < 0.3:
                continue
            x_left = bbox[0][0]   # Coordenada X izquierda
            y_center = (bbox[0][1] + bbox[2][1]) / 2
            x_right = bbox[1][0]  # Coordenada X derecha
            detections.append((y_center, x_left, x_right, text.strip()))
        
        # Ordenar por posición vertical, luego horizontal
        detections.sort(key=lambda d: (d[0], d[1]))
        
        if not detections:
            return []
        
        # Agrupar por líneas (Y similar)
        LINE_THRESHOLD = 15
        rows = []
        current_row = [detections[0]]
        current_y = detections[0][0]
        
        for det in detections[1:]:
            if abs(det[0] - current_y) < LINE_THRESHOLD:
                current_row.append(det)
            else:
                rows.append(current_row)
                current_row = [det]
                current_y = det[0]
        rows.append(current_row)
        
        # Construir líneas respetando espaciado horizontal
        # Calculamos un "ancho de carácter promedio" para estimar espacios
        all_widths = []
        for det in detections:
            char_count = len(det[3])
            if char_count > 0:
                all_widths.append((det[2] - det[1]) / char_count)
        avg_char_w = sum(all_widths) / len(all_widths) if all_widths else 8
        
        grouped = []
        min_x_global = min(d[1] for d in detections) if detections else 0
        
        for row in rows:
            row.sort(key=lambda d: d[1])  # Ordenar por X dentro de la fila
            
            # Calcular indentación inicial (espacios desde el margen izquierdo)
            indent_px = row[0][1] - min_x_global
            indent_spaces = max(0, int(indent_px / avg_char_w))
            
            parts = []
            for i, (_, x_left, x_right, text) in enumerate(row):
                if i > 0:
                    # Calcular espacio entre este fragmento y el anterior
                    prev_x_right = row[i-1][2]
                    gap_px = x_left - prev_x_right
                    gap_chars = max(1, int(gap_px / avg_char_w))
                    parts.append(" " * gap_chars)
                parts.append(text)
            
            line = " " * indent_spaces + "".join(parts)
            grouped.append(line)
        
        return grouped
