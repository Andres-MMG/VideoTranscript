import tkinter as tk

class AreaSelector:
    def __init__(self):
        self.roi = None
        self.start_x = None
        self.start_y = None
        self.rect = None

    def select(self):
        """Crea una ventana transparente para que el usuario seleccione el área."""
        # Usar Toplevel si ya hay un root Tk activo, sino crear uno nuevo
        try:
            existing = tk._default_root
        except:
            existing = None
        
        if existing:
            overlay = tk.Toplevel()
        else:
            overlay = tk.Tk()
        
        overlay.attributes('-alpha', 0.3)
        overlay.attributes('-topmost', True)
        overlay.attributes("-fullscreen", True)
        overlay.config(cursor="cross")
        overlay.focus_force()
        
        canvas = tk.Canvas(overlay, cursor="cross", bg="grey")
        canvas.pack(fill="both", expand=True)
        
        done = [False]  # Bandera para saber cuándo cerrar

        def on_button_press(event):
            self.start_x = event.x
            self.start_y = event.y
            self.rect = canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, outline='red', width=2)

        def on_move_press(event):
            canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)

        def on_button_release(event):
            left = min(self.start_x, event.x)
            top = min(self.start_y, event.y)
            width = abs(event.x - self.start_x)
            height = abs(event.y - self.start_y)
            
            self.roi = {
                'top': top,
                'left': left,
                'width': width,
                'height': height
            }
            done[0] = True
            overlay.destroy()

        canvas.bind("<ButtonPress-1>", on_button_press)
        canvas.bind("<B1-Motion>", on_move_press)
        canvas.bind("<ButtonRelease-1>", on_button_release)
        
        # Permitir cerrar con Escape
        overlay.bind("<Escape>", lambda e: (setattr(self, 'roi', None), overlay.destroy()))
        
        # Si hay root existente, usamos wait_window en vez de mainloop
        if existing:
            overlay.grab_set()
            overlay.wait_window()
        else:
            overlay.mainloop()
        
        return self.roi
