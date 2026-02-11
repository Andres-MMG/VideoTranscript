from difflib import SequenceMatcher

class TextProcessor:
    def __init__(self):
        self.history = []

    def is_duplicate(self, new_text, threshold=0.6):
        """
        Compara el texto nuevo con los últimos registros para evitar duplicados por scroll parcial.
        """
        if not new_text.strip():
            return True
        
        for old_text in self.history[-3:]: # Compara con los últimos 3 bloques
            similarity = SequenceMatcher(None, new_text, old_text).ratio()
            if similarity > threshold:
                return True
        
        return False

    def add_to_history(self, text):
        if text.strip():
            self.history.append(text)
            
    def get_full_transcript(self):
        return "\n".join(self.history)
