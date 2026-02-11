import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import cv2
import queue

class MainDashboard:
    def __init__(self, on_start_callback=None, on_capture_callback=None):
        self.root = tk.Tk()
        self.root.title("VideoTranscript - Dashboard")
        self.root.geometry("950x620")
        self.root.attributes('-topmost', True)
        
        self.stopped = False
        self.scanning = False
        self.file_path = "transcripcion.txt"
        self._text_queue = queue.Queue()
        self._on_start = on_start_callback
        self._on_capture = on_capture_callback
        self._page_count = 0
        
        # --- Layout Principal ---
        self.left_panel = tk.Frame(self.root, width=380, padx=10, pady=10)
        self.left_panel.pack(side="left", fill="y")
        
        self.right_panel = tk.Frame(self.root, padx=10, pady=10)
        self.right_panel.pack(side="right", expand=True, fill="both")

        # --- PANEL IZQUIERDO ---
        self.status_label = tk.Label(self.left_panel, text="ESTADO: ESPERANDO", font=("Arial", 12, "bold"), fg="gray")
        self.status_label.pack(pady=5)
        
        # Botón INICIAR / Seleccionar Área
        self.start_btn = tk.Button(
            self.left_panel, text="\u25B6  INICIAR", command=self._on_start_click,
            width=28, height=2, bg="#4CAF50", fg="white", font=("Arial", 11, "bold")
        )
        self.start_btn.pack(pady=5)
        
        # Vista Previa Embebida
        self.preview_label = tk.Label(self.left_panel, text="Sin captura aún", bg="#222", fg="#888", width=46, height=10, font=("Arial", 10))
        self.preview_label.pack(pady=5)
        
        # --- Botones de Paginación ---
        nav_frame = tk.LabelFrame(self.left_panel, text="Paginación", padx=10, pady=10, font=("Arial", 9, "bold"))
        nav_frame.pack(pady=5, fill="x")
        
        self.capture_btn = tk.Button(
            nav_frame, text="📷  Capturar Página Actual", command=self._capture_current,
            width=28, height=2, bg="#2196F3", fg="white", font=("Arial", 10, "bold"),
            state="disabled"
        )
        self.capture_btn.pack(pady=3)
        
        btn_row = tk.Frame(nav_frame)
        btn_row.pack(pady=3)
        
        self.next_btn = tk.Button(
            btn_row, text="Capturar + Avanzar Página  ⏩", command=self._capture_and_next,
            width=28, height=2, bg="#FF9800", fg="white", font=("Arial", 10, "bold"),
            state="disabled"
        )
        self.next_btn.pack()
        
        self.page_label = tk.Label(nav_frame, text="Páginas capturadas: 0", font=("Arial", 9), fg="gray")
        self.page_label.pack(pady=2)
        
        # Atajos de teclado (info)
        tk.Label(nav_frame, text="Atajos: Space=Capturar+Avanzar | C=Solo Capturar", font=("Arial", 7), fg="#888").pack()
        
        # --- Archivo Destino ---
        file_frame = tk.Frame(self.left_panel)
        file_frame.pack(pady=5, fill="x")
        
        self.file_btn = tk.Button(file_frame, text="📁 Cambiar Destino", command=self.change_file)
        self.file_btn.pack(side="left")
        
        self.current_file_label = tk.Label(file_frame, text=f" {self.file_path}", font=("Arial", 8), fg="gray")
        self.current_file_label.pack(side="left")

        # --- PANEL DERECHO (Texto) ---
        tk.Label(self.right_panel, text="CONTENIDO TRANSCRITO", font=("Arial", 10, "bold")).pack(anchor="w")
        
        text_frame = tk.Frame(self.right_panel)
        text_frame.pack(expand=True, fill="both", pady=5)
        
        self.text_area = tk.Text(text_frame, wrap="none", font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4", insertbackground="white")
        
        yscroll = tk.Scrollbar(text_frame, command=self.text_area.yview)
        yscroll.pack(side="right", fill="y")
        
        xscroll = tk.Scrollbar(text_frame, orient="horizontal", command=self.text_area.xview)
        xscroll.pack(side="bottom", fill="x")
        
        self.text_area.pack(expand=True, fill="both", side="left")
        self.text_area.config(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        
        # Atajos de teclado globales
        self.root.bind("<space>", lambda e: self._capture_and_next())
        self.root.bind("c", lambda e: self._capture_current())
        self.root.bind("C", lambda e: self._capture_current())
        
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _on_start_click(self):
        """Seleccionar región."""
        if self._on_start:
            self.start_btn.config(state="disabled", text="Seleccionando...")
            self.root.withdraw()
            self.root.update()
            
            success = self._on_start()
            
            self.root.deiconify()
            
            if success:
                self.scanning = True
                self.start_btn.config(text="🔄  Cambiar Área", state="normal", bg="#2196F3")
                self.capture_btn.config(state="normal")
                self.next_btn.config(state="normal")
                self.status_label.config(text="ESTADO: LISTO", fg="green")
                # Capturar la primera página automáticamente
                self.root.after(500, self._capture_current)
            else:
                self.start_btn.config(state="normal", text="\u25B6  INICIAR", bg="#4CAF50")
                messagebox.showwarning("Selección", "No se seleccionó un área válida.")

    def _capture_current(self):
        """Captura y transcribe la página actual sin avanzar."""
        if self.scanning and self._on_capture:
            self.status_label.config(text="ESTADO: TRANSCRIBIENDO...", fg="blue")
            self.root.update()
            self._on_capture(advance=False)
            self._page_count += 1
            self.page_label.config(text=f"Páginas capturadas: {self._page_count}")
            self.status_label.config(text="ESTADO: LISTO", fg="green")

    def _capture_and_next(self):
        """Captura la página actual y luego avanza (Page Down)."""
        if self.scanning and self._on_capture:
            self.status_label.config(text="ESTADO: TRANSCRIBIENDO...", fg="blue")
            self.root.update()
            self._on_capture(advance=True)
            self._page_count += 1
            self.page_label.config(text=f"Páginas capturadas: {self._page_count}")
            self.status_label.config(text="ESTADO: LISTO", fg="green")

    def update_preview(self, frame_bgr):
        """Muestra el frame de OpenCV dentro del label de Tkinter."""
        try:
            frame_resized = cv2.resize(frame_bgr, (340, 180))
            frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            imgtk = ImageTk.PhotoImage(image=img)
            self.preview_label.imgtk = imgtk
            self.preview_label.configure(image=imgtk, text="")
        except Exception:
            pass

    def log_text(self, text):
        """Encola texto para mostrarlo desde el hilo principal (thread-safe)."""
        self._text_queue.put(text)

    def _process_text_queue(self):
        """Procesa la cola de textos pendientes."""
        while not self._text_queue.empty():
            try:
                text = self._text_queue.get_nowait()
                self.text_area.insert(tk.END, text + "\n")
                self.text_area.see(tk.END)
            except queue.Empty:
                break

    def change_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", title="Seleccionar destino")
        if path:
            self.file_path = path
            self.current_file_label.config(text=f" {path}")

    def update(self):
        try:
            self._process_text_queue()
            self.root.update()
        except tk.TclError:
            self.stopped = True

    def close(self):
        self.stopped = True
        try:
            self.root.destroy()
        except:
            pass
