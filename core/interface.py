import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import cv2
import queue


class MainDashboard:
    """Dashboard principal. Escucha Page Down / Page Up globalmente para capturar."""

    def __init__(self, on_start_callback=None, on_stop_callback=None, on_capture_callback=None):
        self.root = tk.Tk()
        self.root.title("VideoTranscript - Dashboard")
        self.root.geometry("950x620")
        self.root.attributes('-topmost', True)

        self.stopped = False
        self.scanning = False
        self.file_path = "transcripcion.txt"
        self._on_start = on_start_callback
        self._on_stop = on_stop_callback
        self._on_capture = on_capture_callback   # se llama para la primera captura automática
        self._page_count = 0

        # Cola unificada de eventos thread-safe
        # Tipos: ('text', str), ('preview', frame_bgr), ('status', str, color), ('page',), ('ai_text', str)
        self._event_queue = queue.Queue()

        # --- Layout ---
        self.left_panel = tk.Frame(self.root, width=380, padx=10, pady=10)
        self.left_panel.pack(side="left", fill="y")

        self.right_panel = tk.Frame(self.root, padx=10, pady=10)
        self.right_panel.pack(side="right", expand=True, fill="both")

        # --- PANEL IZQUIERDO ---
        self.status_label = tk.Label(
            self.left_panel, text="ESTADO: ESPERANDO",
            font=("Arial", 12, "bold"), fg="gray"
        )
        self.status_label.pack(pady=5)

        # Botón INICIAR
        self.start_btn = tk.Button(
            self.left_panel, text="\u25B6  INICIAR", command=self._on_start_click,
            width=28, height=2, bg="#4CAF50", fg="white", font=("Arial", 11, "bold")
        )
        self.start_btn.pack(pady=5)

        # Vista previa
        self.preview_label = tk.Label(
            self.left_panel, text="Sin captura aún",
            bg="#222", fg="#888", width=46, height=10, font=("Arial", 10)
        )
        self.preview_label.pack(pady=5)

        # --- Info de captura automática ---
        info_frame = tk.LabelFrame(
            self.left_panel, text="Captura Automática",
            padx=10, pady=10, font=("Arial", 9, "bold")
        )
        info_frame.pack(pady=5, fill="x")

        self.keys_label = tk.Label(
            info_frame,
            text="\u2328  Presiona Page Down o Page Up\npara capturar automáticamente",
            font=("Arial", 10), fg="#888", justify="center"
        )
        self.keys_label.pack(pady=5)

        self.page_label = tk.Label(
            info_frame, text="Páginas capturadas: 0",
            font=("Arial", 10, "bold"), fg="gray"
        )
        self.page_label.pack(pady=2)

        # --- Archivo destino ---
        file_frame = tk.Frame(self.left_panel)
        file_frame.pack(pady=5, fill="x")

        self.file_btn = tk.Button(
            file_frame, text="\U0001F4C1 Cambiar Destino", command=self.change_file
        )
        self.file_btn.pack(side="left")

        self.current_file_label = tk.Label(
            file_frame, text=f" {self.file_path}",
            font=("Arial", 8), fg="gray"
        )
        self.current_file_label.pack(side="left")

        # --- PANEL DERECHO (Texto) ---
        self.notebook = tk.LabelFrame(
            self.right_panel, text="CONTENIDO TRANSCRITO",
            font=("Arial", 10, "bold")
        )
        self.notebook.pack(expand=True, fill="both")

        # Layout con dos áreas de texto
        text_container = tk.PanedWindow(self.notebook, orient="vertical")
        text_container.pack(expand=True, fill="both", pady=5)

        # Área OCR
        ocr_container = tk.Frame(text_container)
        tk.Label(ocr_container, text="OCR (EasyOCR)", font=("Arial", 8, "italic")).pack(anchor="w")
        self.text_area = tk.Text(
            ocr_container, wrap="none", font=("Consolas", 10),
            bg="#1e1e1e", fg="#d4d4d4", height=15
        )
        self.text_area.pack(expand=True, fill="both", side="left")
        
        # Scrollbars para OCR
        yscroll_ocr = tk.Scrollbar(ocr_container, command=self.text_area.yview)
        yscroll_ocr.pack(side="right", fill="y")
        self.text_area.config(yscrollcommand=yscroll_ocr.set)
        
        text_container.add(ocr_container)

        # Área IA
        ai_container = tk.Frame(text_container)
        tk.Label(ai_container, text="Vision IA (Gemini)", font=("Arial", 8, "italic"), fg="blue").pack(anchor="w")
        self.ai_text_area = tk.Text(
            ai_container, wrap="none", font=("Consolas", 10),
            bg="#1e222e", fg="#e0e0e0", height=10
        )
        self.ai_text_area.pack(expand=True, fill="both", side="left")
        
        # Scrollbars para IA
        yscroll_ai = tk.Scrollbar(ai_container, command=self.ai_text_area.yview)
        yscroll_ai.pack(side="right", fill="y")
        self.ai_text_area.config(yscrollcommand=yscroll_ai.set)

        text_container.add(ai_container)

        self.root.protocol("WM_DELETE_WINDOW", self.close)

    # ── Callbacks ──────────────────────────────────────────────

    def _on_start_click(self):
        """Alterna entre INICIAR y DETENER."""
        if self.scanning:
            # --- DETENER ---
            self.scanning = False
            if self._on_stop:
                self._on_stop()
            self.start_btn.config(
                text="\u25B6  INICIAR", bg="#4CAF50"
            )
            self.status_label.config(text="ESTADO: DETENIDO", fg="gray")
            self.keys_label.config(fg="#888")
            return

        # --- INICIAR ---
        if self._on_start:
            self.start_btn.config(state="disabled", text="Seleccionando...")
            self.root.withdraw()
            self.root.update()

            success = self._on_start()

            self.root.deiconify()

            if success:
                self.scanning = True
                self.start_btn.config(
                    text="\u23F9  DETENER", state="normal", bg="#f44336"
                )
                self.status_label.config(text="ESTADO: ESCUCHANDO TECLAS", fg="green")
                self.keys_label.config(fg="#2196F3")
                # Primera captura automática al seleccionar área
                if self._on_capture:
                    self.root.after(500, self._on_capture)
            else:
                self.start_btn.config(
                    state="normal", text="\u25B6  INICIAR", bg="#4CAF50"
                )
                messagebox.showwarning("Selección", "No se seleccionó un área válida.")

    # ── Métodos thread-safe (llamados desde hilos de captura) ──

    def update_preview(self, frame_bgr):
        """Thread-safe: encola frame para vista previa."""
        self._event_queue.put(('preview', frame_bgr))

    def log_text(self, text):
        """Thread-safe: encola texto transcrito por OCR."""
        self._event_queue.put(('text', text))

    def log_ai_text(self, text):
        """Thread-safe: encola texto procesado por IA."""
        self._event_queue.put(('ai_text', text))

    def set_status(self, text, color="green"):
        """Thread-safe: cambia el estado mostrado."""
        self._event_queue.put(('status', text, color))

    def increment_page(self):
        """Thread-safe: incrementa contador de páginas."""
        self._event_queue.put(('page',))

    # ── Procesamiento de cola en hilo principal ───────────────

    def _process_events(self):
        """Procesa todos los eventos pendientes de la cola (hilo principal)."""
        while not self._event_queue.empty():
            try:
                event = self._event_queue.get_nowait()

                if event[0] == 'text':
                    self.text_area.insert(tk.END, event[1] + "\n")
                    self.text_area.see(tk.END)

                elif event[0] == 'ai_text':
                    self.ai_text_area.insert(tk.END, f"--- CAPTURA ---\n{event[1]}\n\n")
                    self.ai_text_area.see(tk.END)

                elif event[0] == 'preview':
                    self._render_preview(event[1])

                elif event[0] == 'status':
                    self.status_label.config(
                        text=f"ESTADO: {event[1]}", fg=event[2]
                    )

                elif event[0] == 'page':
                    self._page_count += 1
                    self.page_label.config(
                        text=f"Páginas capturadas: {self._page_count}"
                    )

            except queue.Empty:
                break

    def _render_preview(self, frame_bgr):
        """Renderiza un frame BGR en el label de vista previa (hilo principal)."""
        try:
            frame_resized = cv2.resize(frame_bgr, (340, 180))
            frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            imgtk = ImageTk.PhotoImage(image=img)
            self.preview_label.imgtk = imgtk
            self.preview_label.configure(image=imgtk, text="")
        except Exception:
            pass

    # ── Utilidades ────────────────────────────────────────────

    def change_file(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", title="Seleccionar destino"
        )
        if path:
            self.file_path = path
            self.current_file_label.config(text=f" {path}")

    def update(self):
        try:
            self._process_events()
            self.root.update()
        except tk.TclError:
            self.stopped = True

    def close(self):
        self.stopped = True
        try:
            self.root.destroy()
        except Exception:
            pass
