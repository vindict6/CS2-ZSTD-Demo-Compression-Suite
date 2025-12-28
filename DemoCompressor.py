import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import zstandard as zstd
import os
import pathlib
import time
import threading

COLOR_BG = "#121212"
COLOR_SURFACE = "#1E1E1E"
COLOR_ACCENT = "#00FFE5"
COLOR_ACCENT_HOVER = "#6effff"
COLOR_TEXT_PRIM = "#FFFFFF"
COLOR_TEXT_SEC = "#B0B0B0"
COLOR_DISABLED = "#3A3A3A"
COLOR_TITLE_BAR = "#121212"
COLOR_CLOSE_HOVER = "#E81123"
COLOR_MIN_HOVER = "#3A3A3A"

class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, width=180, height=32, corner_radius=15, bg=COLOR_ACCENT, fg="#000000"):
        super().__init__(parent, borderwidth=0, relief="flat", highlightthickness=0, bg=COLOR_BG, width=width, height=height)
        self.command = command
        self.text = text
        self.bg_color = bg
        self.fg_color = fg
        self.radius = corner_radius
        self.state = "normal"
        
        self.id_rect = self.round_rectangle(0, 0, width, height, radius=corner_radius, fill=bg)
        self.id_text = self.create_text(width/2, height/2, text=text, fill=fg, font=("Segoe UI", 9, "bold"))
        
        self.bind("<Button-1>", self.on_click)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def round_rectangle(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1,
                  x1+radius, y1,
                  x2-radius, y1,
                  x2-radius, y1,
                  x2, y1,
                  x2, y1+radius,
                  x2, y1+radius,
                  x2, y2-radius,
                  x2, y2-radius,
                  x2, y2,
                  x2-radius, y2,
                  x2-radius, y2,
                  x1+radius, y2,
                  x1+radius, y2,
                  x1, y2,
                  x1, y2-radius,
                  x1, y2-radius,
                  x1, y1+radius,
                  x1, y1+radius,
                  x1, y1]
        return self.create_polygon(points, **kwargs, smooth=True)

    def on_click(self, event):
        if self.state == "normal" and self.command:
            self.command()

    def on_enter(self, event):
        if self.state == "normal":
            self.itemconfigure(self.id_rect, fill=COLOR_ACCENT_HOVER)
            self.config(cursor="hand2")

    def on_leave(self, event):
        if self.state == "normal":
            self.itemconfigure(self.id_rect, fill=self.bg_color)
            self.config(cursor="")

    def set_state(self, state):
        self.state = state
        if state == "disabled":
            self.itemconfigure(self.id_rect, fill=COLOR_DISABLED)
            self.itemconfigure(self.id_text, fill="#777777")
            self.config(cursor="")
        else:
            self.itemconfigure(self.id_rect, fill=self.bg_color)
            self.itemconfigure(self.id_text, fill=self.fg_color)

class TitleButton(tk.Label):
    def __init__(self, parent, text, command, hover_color, text_color="#FFFFFF"):
        super().__init__(parent, text=text, bg=COLOR_TITLE_BAR, fg=text_color, 
                         font=("Segoe UI", 10), width=5, height=2, cursor="hand2")
        self.command = command
        self.hover_color = hover_color
        self.default_bg = COLOR_TITLE_BAR
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)

    def on_enter(self, event):
        self.configure(bg=self.hover_color)
    def on_leave(self, event):
        self.configure(bg=self.default_bg)
    def on_click(self, event):
        if self.command: self.command()

class BonesCompressorApp:
    def __init__(self, root):
        self.root = root
        self.width = 600
        self.height = 420 
        
        self.root.overrideredirect(True)
        self.transparent_color = "#000001"
        self.root.configure(bg=self.transparent_color)
        self.root.wm_attributes("-transparentcolor", self.transparent_color)
        
        self.center_window(self.width, self.height)

        self.level_var = tk.IntVar(value=16)
        self.status_var = tk.StringVar(value="Ready to process")
        self.progress_var = tk.DoubleVar()
        self.folder_mode = tk.BooleanVar(value=False)
        self.recursive_mode = tk.BooleanVar(value=False)
        self.current_stage = 0

        self.setup_styles()
        self.build_rounded_container()
        self.build_title_bar()
        self.build_ui()

    def center_window(self, width, height):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Card.TFrame", background=COLOR_SURFACE, borderwidth=0)
        style.configure("Horizontal.TProgressbar", troughcolor=COLOR_SURFACE, background=COLOR_ACCENT, thickness=6, borderwidth=0)
        style.configure("Modern.Horizontal.TScale", background=COLOR_SURFACE, troughcolor="#333333", sliderthickness=18, sliderrelief="flat")
        
        style.configure("Dark.TCheckbutton", background=COLOR_BG, foreground=COLOR_TEXT_SEC, font=("Segoe UI", 9))
        style.map("Dark.TCheckbutton",
                  background=[('active', COLOR_BG)],
                  foreground=[('active', COLOR_ACCENT)])

    def build_rounded_container(self):
        self.body = tk.Canvas(self.root, width=self.width, height=self.height, bg=self.transparent_color, highlightthickness=0)
        self.body.pack(fill="both", expand=True)
        self.round_rectangle(self.body, 0, 0, self.width, self.height, radius=20, fill=COLOR_BG)
        self.main_frame = tk.Frame(self.body, bg=COLOR_BG)
        self.main_frame.place(x=10, y=10, width=self.width-20, height=self.height-20)

    def round_rectangle(self, canvas, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1, x2, y1, x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius, x2, y2, x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2, x1, y2, x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return canvas.create_polygon(points, **kwargs, smooth=True)

    def build_title_bar(self):
        title_bar = tk.Frame(self.main_frame, bg=COLOR_TITLE_BAR, height=35)
        title_bar.pack(side="top", fill="x")
        title_bar.pack_propagate(False)
        title_bar.bind("<Button-1>", self.start_move)
        title_bar.bind("<B1-Motion>", self.do_move)

        lbl_header = tk.Label(title_bar, text="Bone's CS2 Demo Compressor", bg=COLOR_TITLE_BAR, fg="#777777", font=("Segoe UI", 9))
        lbl_header.pack(side="left", padx=10)
        lbl_header.bind("<Button-1>", self.start_move)
        lbl_header.bind("<B1-Motion>", self.do_move)

        TitleButton(title_bar, "×", self.close_app, COLOR_CLOSE_HOVER).pack(side="right")
        TitleButton(title_bar, "—", self.minimize_app, COLOR_MIN_HOVER).pack(side="right")

    def start_move(self, event):
        self.x = event.x
        self.y = event.y

    def do_move(self, event):
        x = self.root.winfo_x() + (event.x - self.x)
        y = self.root.winfo_y() + (event.y - self.y)
        self.root.geometry(f"+{x}+{y}")

    def close_app(self):
        self.root.destroy()
        os._exit(0)

    def minimize_app(self):
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("<Map>", self.restore_borders)

    def restore_borders(self, event):
        if self.root.state() == "normal":
            self.root.overrideredirect(True)
            self.root.unbind("<Map>")

    def build_ui(self):
        content_container = tk.Frame(self.main_frame, bg=COLOR_BG)
        content_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        lbl_copyright = tk.Label(content_container, text="Copyright 2026 BONE", font=("Segoe UI", 7), bg=COLOR_BG, fg="#555555")
        lbl_copyright.pack(side="bottom", anchor="e", padx=10, pady=(0, 5))

        controls_frame = tk.Frame(content_container, bg=COLOR_BG)
        controls_frame.pack(side="bottom", pady=(0, 10), fill="x")

        opts_frame = tk.Frame(controls_frame, bg=COLOR_BG)
        opts_frame.pack(side="top", pady=(0, 10))
        
        chk_folder = tk.Checkbutton(opts_frame, text="Folder Mode", variable=self.folder_mode, 
                                    bg=COLOR_BG, fg=COLOR_TEXT_SEC, selectcolor=COLOR_BG, 
                                    activebackground=COLOR_BG, activeforeground=COLOR_ACCENT,
                                    font=("Segoe UI", 9))
        chk_folder.pack(side="left", padx=10)

        chk_recur = tk.Checkbutton(opts_frame, text="Recursive", variable=self.recursive_mode, 
                                   bg=COLOR_BG, fg=COLOR_TEXT_SEC, selectcolor=COLOR_BG,
                                   activebackground=COLOR_BG, activeforeground=COLOR_ACCENT,
                                   font=("Segoe UI", 9))
        chk_recur.pack(side="left", padx=10)

        btn_container = tk.Frame(controls_frame, bg=COLOR_BG)
        btn_container.pack(side="top", expand=True)

        self.btn_compress = RoundedButton(btn_container, text="COMPRESS", command=self.start_compress)
        self.btn_compress.pack(side="left", padx=10)

        self.btn_decompress = RoundedButton(btn_container, text="DECOMPRESS", command=self.start_decompress)
        self.btn_decompress.pack(side="left", padx=10)

        self.stage_canvas = tk.Canvas(content_container, width=500, height=60, bg=COLOR_BG, highlightthickness=0)
        self.stage_canvas.pack(side="top", pady=(10, 5)) 
        self.draw_stages(0)

        card_frame = ttk.Frame(content_container, style="Card.TFrame", padding=15)
        card_frame.pack(side="top", fill="x", padx=10, pady=5)

        lbl_slider = tk.Label(card_frame, text="COMPRESSION LEVEL", font=("Segoe UI", 8, "bold"), bg=COLOR_SURFACE, fg=COLOR_ACCENT)
        lbl_slider.pack(anchor="w")

        slider_container = tk.Frame(card_frame, bg=COLOR_SURFACE)
        slider_container.pack(fill="x", pady=(5, 0))

        self.scale = ttk.Scale(slider_container, from_=1, to=22, variable=self.level_var, orient="horizontal", style="Modern.Horizontal.TScale", command=self.on_slider_move)
        self.scale.pack(side="left", fill="x", expand=True, padx=(0, 15))
        
        self.lbl_level_val = tk.Label(slider_container, text="LEVEL 16", font=("Segoe UI", 12, "bold"), bg=COLOR_SURFACE, fg=COLOR_TEXT_PRIM, width=8)
        self.lbl_level_val.pack(side="right")

        ttk.Separator(card_frame, orient="horizontal").pack(fill="x", pady=15)

        self.status_label = tk.Label(card_frame, textvariable=self.status_var, font=("Consolas", 9), bg=COLOR_SURFACE, fg=COLOR_TEXT_SEC, anchor="w")
        self.status_label.pack(fill="x", pady=(0, 8))

        self.progress = ttk.Progressbar(card_frame, orient="horizontal", mode="determinate", variable=self.progress_var, style="Horizontal.TProgressbar")
        self.progress.pack(fill="x")

    def draw_stages(self, active_stage):
        self.stage_canvas.delete("all")
        steps = ["PREPARE", "PROCESS", "FINISH"]
        coords = [80, 250, 420]
        y_center = 25
        radius = 8
        self.stage_canvas.create_line(coords[0], y_center, coords[-1], y_center, fill="#333333", width=2)
        if active_stage > 1:
            end_idx = min(active_stage - 1, 2)
            self.stage_canvas.create_line(coords[0], y_center, coords[end_idx], y_center, fill=COLOR_ACCENT, width=2)
        for i, text in enumerate(steps):
            cx = coords[i]
            if i + 1 < active_stage:
                fill_col = COLOR_ACCENT; outline_col = COLOR_ACCENT; text_col = COLOR_ACCENT
            elif i + 1 == active_stage:
                fill_col = COLOR_BG; outline_col = COLOR_ACCENT; text_col = COLOR_TEXT_PRIM
            else:
                fill_col = COLOR_BG; outline_col = "#444444"; text_col = "#444444"
            self.stage_canvas.create_oval(cx-radius, y_center-radius, cx+radius, y_center+radius, fill=fill_col, outline=outline_col, width=2)
            self.stage_canvas.create_text(cx, y_center + 25, text=text, fill=text_col, font=("Segoe UI", 8, "bold"))

    def on_slider_move(self, val):
        self.lbl_level_val.config(text=f"LEVEL {int(float(val))}")

    def set_stage(self, stage_num):
        self.current_stage = stage_num
        self.draw_stages(stage_num)

    def toggle_ui(self, state):
        s = "disabled" if state == "disabled" else "normal"
        self.btn_compress.set_state(s)
        self.btn_decompress.set_state(s)
        self.scale.config(state=s)

    def gather_files(self, mode, extension):
        file_list = [] 
        
        if self.folder_mode.get():
            src_dir = filedialog.askdirectory(title=f"Select Folder to {mode.title()}")
            if not src_dir: return None
            
            dest_dir = filedialog.askdirectory(title="Select Output Folder")
            if not dest_dir: return None
            
            for root, dirs, files in os.walk(src_dir):
                if not self.recursive_mode.get() and root != src_dir:
                    continue
                
                for file in files:
                    if file.lower().endswith(extension):
                        full_src = os.path.join(root, file)
                        rel_path = os.path.relpath(full_src, src_dir)
                        
                        if mode == "compress":
                            dest_name = file + ".b0n"
                            full_dest = os.path.join(dest_dir, os.path.dirname(rel_path), dest_name)
                        else:
                            stem = pathlib.Path(file).stem if file.lower().endswith(".b0n") else file + ".dem"
                            full_dest = os.path.join(dest_dir, os.path.dirname(rel_path), stem)
                            
                        file_list.append((full_src, full_dest))
        else:
            if mode == "compress":
                src = filedialog.askopenfilename(title="Select File", filetypes=[("CS2 Demos", "*.dem"), ("All", "*.*")])
                if not src: return None
                dest = filedialog.asksaveasfilename(title="Save As", initialfile=pathlib.Path(src).name + ".b0n", defaultextension=".b0n")
                if not dest: return None
            else:
                src = filedialog.askopenfilename(title="Select File", filetypes=[("Compressed", "*.b0n"), ("All", "*.*")])
                if not src: return None
                p = pathlib.Path(src)
                default_out = p.stem if p.suffix == ".b0n" else p.name + ".dem"
                dest = filedialog.asksaveasfilename(title="Save As", initialfile=default_out, defaultextension=".dem")
                if not dest: return None
            
            file_list.append((src, dest))
            
        return file_list

    def start_compress(self):
        files = self.gather_files("compress", ".dem")
        if not files: return
        level = self.level_var.get()
        threading.Thread(target=self.run_batch_compression, args=(files, level), daemon=True).start()

    def start_decompress(self):
        files = self.gather_files("decompress", ".b0n")
        if not files: return
        threading.Thread(target=self.run_batch_decompression, args=(files,), daemon=True).start()

    def run_batch_compression(self, file_pairs, level):
        self.toggle_ui("disabled")
        self.set_stage(1)
        self.progress_var.set(0)
        
        total_bytes = sum(os.path.getsize(src) for src, dest in file_pairs)
        processed_bytes = 0
        
        self.set_stage(2)
        cctx = zstd.ZstdCompressor(level=level, threads=-1)
        
        try:
            start_time = time.time()
            for idx, (src, dest) in enumerate(file_pairs):
                fname = os.path.basename(src)
                self.status_var.set(f"[{idx+1}/{len(file_pairs)}] Compressing: {fname}")
                
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                
                f_size = os.path.getsize(src)
                
                with open(src, 'rb') as source, open(dest, 'wb') as destination:
                    destination.write(level.to_bytes(1, byteorder='big'))
                    destination.write(f_size.to_bytes(8, byteorder='big'))
                    
                    compressor = cctx.stream_writer(destination)
                    chunk_size = 1024 * 1024
                    while True:
                        chunk = source.read(chunk_size)
                        if not chunk: break
                        compressor.write(chunk)
                        processed_bytes += len(chunk)
                        
                        if total_bytes > 0:
                            self.progress_var.set((processed_bytes / total_bytes) * 100)
                    compressor.close()
            
            self.set_stage(3)
            self.status_var.set("COMPLETE")
            duration = time.time() - start_time
            messagebox.showinfo("Done", f"Processed {len(file_pairs)} files in {duration:.2f}s")
            
        except Exception as e:
            self.status_var.set(f"Error: {str(e)}")
            messagebox.showerror("Error", str(e))
        finally:
            self.toggle_ui("normal")

    def run_batch_decompression(self, file_pairs):
        self.toggle_ui("disabled")
        self.set_stage(1)
        self.progress_var.set(0)
        
        total_input_size = sum(os.path.getsize(src) for src, dest in file_pairs)
        processed_input = 0
        
        dctx = zstd.ZstdDecompressor()
        self.set_stage(2)
        
        try:
            for idx, (src, dest) in enumerate(file_pairs):
                fname = os.path.basename(src)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                
                with open(src, 'rb') as source, open(dest, 'wb') as destination:
                    level_byte = source.read(1)
                    detected_level = int.from_bytes(level_byte, byteorder='big') if level_byte else "?"
                    
                    size_bytes = source.read(8)
                    orig_size = int.from_bytes(size_bytes, byteorder='big') if size_bytes else 0
                    
                    self.status_var.set(f"[{idx+1}/{len(file_pairs)}] Restoring (Lvl {detected_level}): {fname}")
                    
                    decompressor = dctx.stream_writer(destination)
                    chunk_size = 1024 * 1024
                    
                    file_input_read = 9 
                    
                    while True:
                        chunk = source.read(chunk_size)
                        if not chunk: break
                        decompressor.write(chunk)
                        file_input_read += len(chunk)
                        
                        current_total = processed_input + file_input_read
                        if total_input_size > 0:
                            self.progress_var.set((current_total / total_input_size) * 100)
                            
                    decompressor.close()
                    processed_input += os.path.getsize(src) 

            self.set_stage(3)
            self.status_var.set("COMPLETE")
            messagebox.showinfo("Done", f"Restored {len(file_pairs)} files.")
            
        except Exception as e:
            self.status_var.set(f"Error: {str(e)}")
            messagebox.showerror("Error", str(e))
        finally:
            self.toggle_ui("normal")

if __name__ == "__main__":
    root = tk.Tk()
    app = BonesCompressorApp(root)
    root.mainloop()
