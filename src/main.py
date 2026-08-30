"""
Hukam AI Upscaler — Desktop Image & Video Upscaler
==================================================
A high-performance AI-powered desktop application wrapping Real-ESRGAN Vulkan NCNN.
Supports batch upscaling for images (.jpg, .jpeg, .png, .webp) and videos (.mp4, .mov, .mkv, .avi)
with resume capability, multi-model selection, tile size tuning, and hardware acceleration.
"""

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText


def resolve_app_directories() -> Tuple[Path, Path, Optional[Path]]:
    """
    Intelligently discovers application root, binary executables, and model directories
    supporting both PyInstaller frozen environments (onefile & onedir) and source script runs.
    """
    candidates = []
    if getattr(sys, "frozen", False):
        if hasattr(sys, "_MEIPASS"):
            candidates.append(Path(sys._MEIPASS))
        candidates.append(Path(sys.executable).resolve().parent)
    candidates.append(Path(__file__).resolve().parent.parent)
    candidates.append(Path.cwd())

    # Find Real-ESRGAN executable
    exe_path = None
    for base in candidates:
        candidate_exe = base / "realesrgan-ncnn-vulkan.exe"
        if candidate_exe.exists():
            exe_path = candidate_exe
            break

    # Find models directory
    models_dir = None
    for base in candidates:
        candidate_models = base / "models"
        if candidate_models.exists() and candidate_models.is_dir():
            models_dir = candidate_models
            break

    # Find FFmpeg executable if present locally or in system PATH
    ffmpeg_path = None
    for base in candidates:
        candidate_ffmpeg = base / "ffmpeg.exe"
        if candidate_ffmpeg.exists():
            ffmpeg_path = candidate_ffmpeg
            break
    if not ffmpeg_path:
        system_ffmpeg = shutil.which("ffmpeg")
        if system_ffmpeg:
            ffmpeg_path = Path(system_ffmpeg)

    app_dir = candidates[0]
    return exe_path or (app_dir / "realesrgan-ncnn-vulkan.exe"), models_dir or (app_dir / "models"), ffmpeg_path


EXE_PATH, MODELS_DIR, FFMPEG_PATH = resolve_app_directories()

DEFAULT_MODELS = [
    "realesrgan-x4plus",
    "realesrgan-x4plus-anime",
    "realesr-animevideov3",
]
DEFAULT_TILE = "0"
DEFAULT_GPU = "auto"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
LOG_FILENAME = "upscaler_resume_log.json"

# realesrgan-ncnn-vulkan only writes these container formats. Anything else must
# be normalised to .png or the binary aborts with "invalid outputpath extension".
NCNN_OUTPUT_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

# Only the animevideov3 family ships per-scale weights (-x2/-x3/-x4). Every other
# model has a single fixed native scale, so forcing -s on them corrupts geometry.
MULTI_SCALE_MODELS = {"realesr-animevideov3"}

SUBPROCESS_FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

FPS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*fps")


def normalize_output_suffix(suffix: str) -> str:
    """Maps an input extension onto one the NCNN binary can actually encode."""
    return suffix if suffix.lower() in NCNN_OUTPUT_EXTS else ".png"


def detect_fps(ffmpeg_path: Path, input_path: Path) -> str:
    """
    Reads the source frame rate. Prefers ffprobe (machine readable), and falls back
    to scraping ffmpeg's stream banner. Returns a plain string ffmpeg accepts.
    """
    ffprobe = ffmpeg_path.with_name("ffprobe.exe" if sys.platform == "win32" else "ffprobe")
    if not ffprobe.exists():
        located = shutil.which("ffprobe")
        ffprobe = Path(located) if located else None

    if ffprobe:
        try:
            probe = subprocess.run(
                [str(ffprobe), "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", str(input_path)],
                capture_output=True, text=True, creationflags=SUBPROCESS_FLAGS,
            )
            raw = (probe.stdout or "").strip()
            if "/" in raw:
                num, den = raw.split("/", 1)
                if float(den) != 0:
                    return f"{float(num) / float(den):.6g}"
            elif raw:
                return f"{float(raw):.6g}"
        except Exception:
            pass

    try:
        banner = subprocess.run(
            [str(ffmpeg_path), "-i", str(input_path)],
            capture_output=True, text=True, creationflags=SUBPROCESS_FLAGS,
        )
        for line in (banner.stderr or "").splitlines():
            if "Stream" in line and "Video:" in line:
                match = FPS_RE.search(line)
                if match:
                    return match.group(1)
    except Exception:
        pass

    return "30"


def discover_available_models(models_folder: Path) -> List[str]:
    """Scans models folder and lists all available model identifiers (.param files)."""
    if not models_folder.exists():
        return DEFAULT_MODELS
    found = set()
    for param_file in models_folder.glob("*.param"):
        stem = param_file.stem
        if stem.startswith("realesr-animevideov3"):
            found.add("realesr-animevideov3")
        else:
            found.add(stem)
    return sorted(list(found)) if found else DEFAULT_MODELS


def load_log(output_folder: Path) -> Dict[str, str]:
    log_path = output_folder / LOG_FILENAME
    if log_path.exists():
        try:
            return json.loads(log_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_log(output_folder: Path, log_data: Dict[str, str]):
    log_path = output_folder / LOG_FILENAME
    try:
        log_path.write_text(json.dumps(log_data, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[!] Log save error: {e}")


def run_process(cmd: List[str], cancel_event: Optional[threading.Event] = None) -> Tuple[int, str]:
    """
    Runs a child process while staying interruptible. Returns (returncode, output).
    A cancelled job terminates the child instead of leaving it orphaned.
    """
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            creationflags=SUBPROCESS_FLAGS,
        )
    except Exception as exc:
        return 1, str(exc)

    while True:
        try:
            output, _ = proc.communicate(timeout=0.5)
            return proc.returncode, output or ""
        except subprocess.TimeoutExpired:
            if cancel_event is not None and cancel_event.is_set():
                proc.kill()
                proc.communicate()
                return 130, "Cancelled by user."


def upscale_image(
    input_path: Path,
    output_path: Path,
    model: str,
    tile: str,
    gpu: str,
    models_dir: Path,
    scale: str = "4",
    cancel_event: Optional[threading.Event] = None,
) -> Tuple[bool, str]:
    cmd = [
        str(EXE_PATH),
        "-i", str(input_path),
        "-o", str(output_path),
        "-n", model,
        "-m", str(models_dir),
    ]
    if model in MULTI_SCALE_MODELS and scale:
        cmd.extend(["-s", scale])
    if tile and tile.strip() != "0":
        cmd.extend(["-t", tile.strip()])
    if gpu and gpu.strip() != "auto":
        cmd.extend(["-g", gpu.strip()])

    code, output = run_process(cmd, cancel_event)
    return code == 0, output


def upscale_video(
    input_path: Path,
    output_path: Path,
    model: str,
    tile: str,
    gpu: str,
    models_dir: Path,
    log_fn,
    scale: str = "4",
    cancel_event: Optional[threading.Event] = None,
) -> Tuple[bool, str]:
    if not FFMPEG_PATH:
        return False, "FFmpeg is required for video upscaling. Please install FFmpeg and add it to PATH."

    work_dir = output_path.parent / f"_frames_{input_path.stem}_{int(time.time())}"
    frames_in = work_dir / "in"
    frames_out = work_dir / "out"
    frames_in.mkdir(parents=True, exist_ok=True)
    frames_out.mkdir(parents=True, exist_ok=True)

    def cancelled() -> bool:
        return cancel_event is not None and cancel_event.is_set()

    try:
        fps = detect_fps(FFMPEG_PATH, input_path)
        log_fn(f"   [1/3] Extracting frames from {input_path.name} (source {fps} fps)...")

        extract_cmd = [str(FFMPEG_PATH), "-y", "-i", str(input_path), str(frames_in / "frame_%06d.png")]
        code, out = run_process(extract_cmd, cancel_event)
        if cancelled():
            return False, "Cancelled by user."
        if code != 0:
            return False, f"FFmpeg frame extraction failed: {out[-400:]}"

        log_fn("   [2/3] Upscaling frames with Real-ESRGAN...")
        up_cmd = [
            str(EXE_PATH),
            "-i", str(frames_in),
            "-o", str(frames_out),
            "-n", model,
            "-m", str(models_dir),
        ]
        if model in MULTI_SCALE_MODELS and scale:
            up_cmd.extend(["-s", scale])
        if tile and tile.strip() != "0":
            up_cmd.extend(["-t", tile.strip()])
        if gpu and gpu.strip() != "auto":
            up_cmd.extend(["-g", gpu.strip()])

        code, out = run_process(up_cmd, cancel_event)
        if cancelled():
            return False, "Cancelled by user."
        if code != 0:
            return False, f"Frame upscaling failed: {out[-400:]}"

        log_fn("   [3/3] Reassembling video stream...")
        reassemble_cmd = [
            str(FFMPEG_PATH), "-y", "-framerate", fps,
            "-i", str(frames_out / "frame_%06d.png"),
            "-i", str(input_path),
            "-map", "0:v:0", "-map", "1:a:0?",
            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
            # Re-encode audio to AAC: a straight copy breaks whenever the source
            # codec is not legal inside the destination container (e.g. mkv -> mp4).
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(output_path),
        ]
        code, out = run_process(reassemble_cmd, cancel_event)
        if cancelled():
            return False, "Cancelled by user."
        if code != 0:
            return False, f"FFmpeg reassembly failed: {out[-400:]}"

        return True, "OK"
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


class UpscalerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hukam AI Upscaler Pro")
        self.geometry("740x660")
        self.minsize(680, 580)
        self.configure(padx=16, pady=14)

        self.input_path = tk.StringVar()
        self.input_is_folder = tk.BooleanVar(value=True)
        self.output_folder = tk.StringVar()
        self.tile = tk.StringVar(value=DEFAULT_TILE)
        self.gpu = tk.StringVar(value=DEFAULT_GPU)
        self.scale = tk.StringVar(value="4")
        self.resume_enabled = tk.BooleanVar(value=True)
        self.running = False

        # Tkinter may only be touched from the thread that owns the event loop.
        # Worker threads publish here and the pump below applies them on the main thread.
        self.ui_queue: "queue.Queue[Tuple[str, object]]" = queue.Queue()
        self.cancel_event = threading.Event()

        self.available_models = discover_available_models(MODELS_DIR)
        self.model = tk.StringVar(
            value="realesrgan-x4plus" if "realesrgan-x4plus" in self.available_models else (self.available_models[0] if self.available_models else DEFAULT_MODELS[0])
        )

        self._build_ui()
        self._sync_scale_state()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(80, self._pump_ui_queue)

    # ---------------------------------------------------------------- UI plumbing

    def _pump_ui_queue(self):
        """Drains worker-thread messages and applies them on the Tk main thread."""
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "log":
                    self.log_box.config(state="normal")
                    self.log_box.insert("end", str(payload) + "\n")
                    self.log_box.see("end")
                    self.log_box.config(state="disabled")
                elif kind == "progress_max":
                    self.progress["maximum"] = payload
                elif kind == "progress":
                    self.progress["value"] = payload
                elif kind == "finish":
                    self._apply_idle_state()
        except queue.Empty:
            pass
        self.after(80, self._pump_ui_queue)

    def on_close(self):
        self.cancel_event.set()
        self.destroy()

    def _sync_scale_state(self, *_args):
        """Scale is only meaningful for models that ship per-scale weight files."""
        if self.model.get() in MULTI_SCALE_MODELS:
            self.scale_combo.configure(state="readonly")
        else:
            self.scale.set("4")
            self.scale_combo.configure(state="disabled")

    def _build_ui(self):
        style = ttk.Style()
        style.configure("TButton", padding=5, font=("Segoe UI", 9))
        style.configure("TLabelframe", padding=10)
        style.configure("Header.TLabel", font=("Segoe UI", 15, "bold"))

        # Header Title
        ttk.Label(self, text="⚡ Hukam AI Upscaler (Vulkan Real-ESRGAN)", style="Header.TLabel").pack(anchor="w", pady=(0, 10))

        # 1. Input Selection
        f_input = ttk.LabelFrame(self, text=" 1. Input Selection ")
        f_input.pack(fill="x", pady=5)

        r_mode = ttk.Frame(f_input)
        r_mode.pack(fill="x", pady=2)
        ttk.Radiobutton(r_mode, text="📁 Entire Folder (Batch)", variable=self.input_is_folder, value=True).pack(side="left", padx=5)
        ttk.Radiobutton(r_mode, text="📄 Single File (Image/Video)", variable=self.input_is_folder, value=False).pack(side="left", padx=15)

        r_path = ttk.Frame(f_input)
        r_path.pack(fill="x", pady=4)
        ttk.Entry(r_path, textvariable=self.input_path).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(r_path, text="Browse...", command=self.browse_input, width=12).pack(side="left")

        # 2. Output Destination
        f_out = ttk.LabelFrame(self, text=" 2. Output Destination ")
        f_out.pack(fill="x", pady=5)
        r_out = ttk.Frame(f_out)
        r_out.pack(fill="x", pady=4)
        ttk.Entry(r_out, textvariable=self.output_folder).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(r_out, text="Browse...", command=self.browse_output, width=12).pack(side="left")
        ttk.Label(f_out, text="💡 Leave blank to automatically save into an 'Upscaled_HQ' subfolder.", foreground="gray").pack(anchor="w", pady=(2, 0))

        # 3. Model & Hardware Settings
        f_cfg = ttk.LabelFrame(self, text=" 3. AI Model & Hardware Configuration ")
        f_cfg.pack(fill="x", pady=5)

        r_row1 = ttk.Frame(f_cfg)
        r_row1.pack(fill="x", pady=3)
        ttk.Label(r_row1, text="AI Model:").pack(side="left", padx=(0, 8))
        model_combo = ttk.Combobox(r_row1, textvariable=self.model, values=self.available_models, state="readonly", width=26)
        model_combo.pack(side="left", padx=(0, 18))
        model_combo.bind("<<ComboboxSelected>>", self._sync_scale_state)

        ttk.Label(r_row1, text="Scale:").pack(side="left", padx=(0, 6))
        self.scale_combo = ttk.Combobox(r_row1, textvariable=self.scale, values=["2", "3", "4"], state="readonly", width=4)
        self.scale_combo.pack(side="left", padx=(0, 18))

        ttk.Label(r_row1, text="Tile Size:").pack(side="left", padx=(0, 6))
        ttk.Entry(r_row1, textvariable=self.tile, width=6).pack(side="left")
        ttk.Label(r_row1, text="(0 = auto, 100-200 for low VRAM)", foreground="gray").pack(side="left", padx=(6, 0))

        r_row2 = ttk.Frame(f_cfg)
        r_row2.pack(fill="x", pady=3)
        ttk.Label(r_row2, text="GPU Device:").pack(side="left", padx=(0, 6))
        ttk.Entry(r_row2, textvariable=self.gpu, width=8).pack(side="left", padx=(0, 20))

        ttk.Checkbutton(r_row2, text="♻️ Resume Mode (Skip already processed files)", variable=self.resume_enabled).pack(side="left")

        # 4. Action Buttons
        action_row = ttk.Frame(self)
        action_row.pack(fill="x", pady=10)

        self.start_btn = tk.Button(
            action_row,
            text="✨ START AI UPSCALING ✨",
            font=("Segoe UI", 11, "bold"),
            bg="#1b6ca8",
            fg="white",
            activebackground="#145380",
            activeforeground="white",
            pady=6,
            command=self.start_thread,
        )
        self.start_btn.pack(side="left", fill="x", expand=True)

        self.cancel_btn = tk.Button(
            action_row,
            text="■ STOP",
            font=("Segoe UI", 11, "bold"),
            bg="#b71c1c",
            fg="white",
            activebackground="#7f0000",
            activeforeground="white",
            pady=6,
            width=12,
            state="disabled",
            command=self.request_cancel,
        )
        self.cancel_btn.pack(side="left", padx=(8, 0))

        # 5. Progress & Logs
        self.progress = ttk.Progressbar(self, mode="determinate")
        self.progress.pack(fill="x", pady=(0, 8))

        log_frame = ttk.LabelFrame(self, text=" Live Execution Console ")
        log_frame.pack(fill="both", expand=True)

        self.log_box = ScrolledText(log_frame, height=10, state="disabled", bg="#121212", fg="#00ff99", font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

    def log(self, msg: str):
        """Safe to call from any thread; rendering happens in _pump_ui_queue."""
        self.ui_queue.put(("log", msg))

    def request_cancel(self):
        if self.running:
            self.cancel_event.set()
            self.log("\n⏹️  Stop requested — finishing current step then halting...")
            self.cancel_btn.config(state="disabled", text="stopping...")

    def browse_input(self):
        if self.input_is_folder.get():
            path = filedialog.askdirectory(title="Select Input Folder Containing Images/Videos")
        else:
            path = filedialog.askopenfilename(
                title="Select Image or Video File",
                filetypes=[("Media Files", "*.jpg *.jpeg *.png *.webp *.mp4 *.mov *.mkv *.avi *.bmp *.tiff"), ("All Files", "*.*")],
            )
        if path:
            self.input_path.set(path)

    def browse_output(self):
        path = filedialog.askdirectory(title="Select Destination Output Folder")
        if path:
            self.output_folder.set(path)

    def start_thread(self):
        if self.running:
            return
        if not self.input_path.get().strip():
            messagebox.showwarning("Missing Input", "Please select an input file or folder first.")
            return
        if not EXE_PATH.exists():
            messagebox.showerror(
                "Missing Real-ESRGAN Executable",
                f"Cannot find 'realesrgan-ncnn-vulkan.exe' at:\n{EXE_PATH}\n\nPlease place it in the application folder.",
            )
            return
        if not MODELS_DIR.exists():
            messagebox.showerror(
                "Missing Models Folder",
                f"Cannot find 'models' folder at:\n{MODELS_DIR}\n\nPlease ensure model files are downloaded.",
            )
            return

        self.running = True
        self.cancel_event.clear()
        self.start_btn.config(state="disabled", text="⚡ Processing AI Upscale...", bg="#555")
        self.cancel_btn.config(state="normal", text="■ STOP")
        threading.Thread(target=self.run_job, daemon=True).start()

    def run_job(self):
        input_path = Path(self.input_path.get().strip())
        if not input_path.exists():
            self.log(f"❌ Error: Input path does not exist: {input_path}")
            self.finish()
            return

        custom_out = self.output_folder.get().strip()
        if custom_out:
            output_folder = Path(custom_out)
        else:
            if input_path.is_dir():
                output_folder = input_path / "Upscaled_HQ"
            else:
                output_folder = input_path.parent / "Upscaled_HQ"

        output_folder.mkdir(parents=True, exist_ok=True)

        if input_path.is_dir():
            files = [
                f for f in input_path.iterdir()
                if f.is_file()
                and f.suffix.lower() in IMAGE_EXTS | VIDEO_EXTS
                # Skip our own results so re-running on the same folder is idempotent
                # even when the user points the output back at the input directory.
                and not f.stem.endswith("_upscaled")
            ]
            files.sort(key=lambda p: p.name.lower())
        else:
            files = [input_path]

        if not files:
            self.log("⚠️ No supported image or video files found in selection.")
            self.finish()
            return

        log_data = load_log(output_folder)
        use_resume = self.resume_enabled.get()

        self.ui_queue.put(("progress_max", len(files)))
        self.ui_queue.put(("progress", 0))

        self.log("=" * 60)
        self.log("[*] Hukam AI Upscaler Engine Initialized")
        self.log("[*] Engine: Real-ESRGAN Vulkan NCNN")
        self.log(f"[*] Model: {self.model.get()} | Scale: x{self.scale.get()} | Tile: {self.tile.get()} | GPU: {self.gpu.get()}")
        self.log(f"[*] Total Files: {len(files)} | Destination: {output_folder}")
        self.log("=" * 60 + "\n")

        done_count = 0
        skip_count = 0
        fail_count = 0
        cancelled = False

        start_time_all = time.time()
        processed = 0

        for idx, f in enumerate(files, start=1):
            if self.cancel_event.is_set():
                cancelled = True
                break

            key = f.name
            out_file = output_folder / f"{f.stem}_upscaled{normalize_output_suffix(f.suffix)}"

            if use_resume and log_data.get(key) == "done" and out_file.exists():
                self.log(f"[{idx}/{len(files)}] [SKIP] {f.name} (already completed)")
                skip_count += 1
                processed += 1
                self.ui_queue.put(("progress", processed))
                continue

            self.log(f"[{idx}/{len(files)}] [RUN]  {f.name}...")
            start_item = time.time()

            if f.suffix.lower() in IMAGE_EXTS:
                ok, msg = upscale_image(
                    f, out_file, self.model.get(), self.tile.get(), self.gpu.get(),
                    MODELS_DIR, self.scale.get(), self.cancel_event,
                )
            elif f.suffix.lower() in VIDEO_EXTS:
                ok, msg = upscale_video(
                    f, out_file, self.model.get(), self.tile.get(), self.gpu.get(),
                    MODELS_DIR, self.log, self.scale.get(), self.cancel_event,
                )
            else:
                ok, msg = False, "Unsupported extension"

            elapsed = time.time() - start_item

            if self.cancel_event.is_set():
                cancelled = True
                self.log(f"   ↳ ⏹️  Stopped during {f.name}")
                break

            if ok:
                self.log(f"   ↳ ✅ Done in {elapsed:.2f}s -> {out_file.name}")
                log_data[key] = "done"
                done_count += 1
            else:
                self.log(f"   ↳ ❌ Failed: {(msg or '').strip()[:200]}")
                log_data[key] = "failed"
                fail_count += 1

            save_log(output_folder, log_data)
            processed += 1
            self.ui_queue.put(("progress", processed))

        save_log(output_folder, log_data)
        total_elapsed = time.time() - start_time_all
        self.log("\n" + "=" * 60)
        self.log(f"{'⏹️  Batch stopped' if cancelled else '✨ Batch Completed'} after {total_elapsed:.1f}s!")
        self.log(f"📊 Summary: {done_count} Succeeded, {skip_count} Skipped, {fail_count} Failed.")
        self.log(f"📁 Output Directory: {output_folder}")
        self.log("=" * 60 + "\n")
        self.finish()

    def finish(self):
        self.ui_queue.put(("finish", None))

    def _apply_idle_state(self):
        self.running = False
        self.cancel_event.clear()
        self.start_btn.config(state="normal", text="✨ START AI UPSCALING ✨", bg="#1b6ca8")
        self.cancel_btn.config(state="disabled", text="■ STOP")


if __name__ == "__main__":
    app = UpscalerApp()
    app.mainloop()
