import tkinter as tk

class AreaSelector:
    def __init__(self):
        self.roi = None
        self.start_x = None
        self.start_y = None
        self.rect = None

    def select(self):
        """Crea una ventana transparente para que el usuario seleccione el área."""
        root = tk.Tk()
        root.attributes('-alpha', 0.3)
        root.attributes('-topmost', True)
        root.attributes("-fullscreen", True)
        root.config(cursor="cross")
        
        canvas = tk.Canvas(root, cursor="cross", bg="grey")
        canvas.pack(fill="both", expand=True)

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
            root.destroy()

        canvas.bind("<ButtonPress-1>", on_button_press)
        canvas.bind("<B1-Motion>", on_move_press)
        canvas.bind("<ButtonRelease-1>", on_button_release)
        
        # Permitir cerrar con Escape
        root.bind("<Escape>", lambda e: root.destroy())
        
        root.mainloop()
        return self.roi
