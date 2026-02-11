from difflib import SequenceMatcher
from utils.cleaner import clean_lines

class TextProcessor:
    def __init__(self):
        self.last_lines = []   # Últimas líneas del frame anterior
        self.transcript = []   # Transcripción acumulada (líneas únicas)

    def _normalize(self, line):
        """Normaliza una línea para comparación (minúsculas, sin espacios extra)."""
        return " ".join(line.lower().split())

    def _lines_similar(self, a, b, threshold=0.75):
        """Compara dos líneas considerando errores típicos de OCR."""
        na, nb = self._normalize(a), self._normalize(b)
        if na == nb:
            return True
        if not na or not nb:
            return False
        return SequenceMatcher(None, na, nb).ratio() > threshold

    def extract_new_lines(self, new_lines):
        """
        Compara las líneas del frame actual con las del frame anterior.
        Encuentra el punto de solapamiento y devuelve solo las líneas nuevas.
        
        Ejemplo con scroll:
          Anterior: [A, B, C, D, E]
          Nuevo:    [C, D, E, F, G]
          Overlap:  [C, D, E]  (final del anterior == inicio del nuevo)
          Resultado: [F, G]  (solo lo nuevo)
        """
        if not self.last_lines:
            # Primera captura: todo es nuevo
            self.last_lines = new_lines
            return new_lines
        
        if not new_lines:
            return []

        # Buscar dónde empieza el solapamiento:
        # Intentamos encontrar la primera línea del nuevo que coincida con alguna del anterior
        best_overlap_start = -1
        
        for i, new_line in enumerate(new_lines):
            for j, old_line in enumerate(self.last_lines):
                if self._lines_similar(new_line, old_line):
                    # Verificar que el solapamiento sea consistente (varias líneas seguidas)
                    match_count = 0
                    for k in range(min(len(new_lines) - i, len(self.last_lines) - j)):
                        if self._lines_similar(new_lines[i + k], self.last_lines[j + k]):
                            match_count += 1
                        else:
                            break
                    
                    # Si hay al menos 2 líneas consecutivas que coinciden, es overlap real
                    if match_count >= 2:
                        # Las líneas nuevas son las que vienen después del overlap
                        overlap_end_in_new = i + match_count
                        result = new_lines[overlap_end_in_new:]
                        self.last_lines = new_lines
                        return result
            
            # Si la primera línea nueva no matchea nada, podría ser contenido completamente nuevo
            # Solo buscamos overlap desde las primeras líneas del nuevo frame
            if i > 2:
                break
        
        # Verificar si es repetición total (sin scroll)
        if len(new_lines) > 0 and len(self.last_lines) > 0:
            total_matches = sum(
                1 for nl in new_lines 
                if any(self._lines_similar(nl, ol) for ol in self.last_lines)
            )
            if total_matches >= len(new_lines) * 0.7:
                # Más del 70% ya lo teníamos: es la misma página, no hay texto nuevo
                self.last_lines = new_lines
                return []
        
        # Contenido completamente nuevo (cambio de sección/página)
        self.last_lines = new_lines
        return new_lines

    def add_lines(self, new_lines):
        """
        Procesa las líneas del OCR, limpia errores comunes,
        extrae solo las nuevas, y las agrega a la transcripción.
        Retorna el texto nuevo como string con saltos de línea, o None si no hay nada nuevo.
        """
        if not new_lines:
            return None
        
        # Post-procesamiento inteligente: corregir errores típicos del OCR
        new_lines = clean_lines(new_lines)
        
        only_new = self.extract_new_lines(new_lines)
        
        # Filtrar líneas vacías o basura
        only_new = [l for l in only_new if len(l.strip()) > 2]
        
        if not only_new:
            return None
        
        self.transcript.extend(only_new)
        return "\n".join(only_new)

    def get_full_transcript(self):
        return "\n".join(self.transcript)
