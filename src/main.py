"""
Hukam AI Upscaler — Desktop Image & Video Upscaler
==================================================
A high-performance AI-powered desktop application wrapping Real-ESRGAN Vulkan NCNN.
Supports batch upscaling for images (.jpg, .jpeg, .png, .webp) and videos (.mp4, .mov, .mkv, .avi)
with resume capability, multi-model selection, tile size tuning, and hardware acceleration.
"""

import json
import os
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

SUBPROCESS_FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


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


def upscale_image(
    input_path: Path,
    output_path: Path,
    model: str,
    tile: str,
    gpu: str,
    models_dir: Path,
) -> Tuple[bool, str]:
    cmd = [
        str(EXE_PATH),
        "-i", str(input_path),
        "-o", str(output_path),
        "-n", model,
        "-m", str(models_dir),
    ]
    if tile and tile.strip() != "0":
        cmd.extend(["-t", tile.strip()])
    if gpu and gpu.strip() != "auto":
        cmd.extend(["-g", gpu.strip()])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            creationflags=SUBPROCESS_FLAGS,
            check=False,
        )
        return result.returncode == 0, (result.stderr or result.stdout or "")
    except Exception as e:
        return False, str(e)


def upscale_video(
    input_path: Path,
    output_path: Path,
    model: str,
    tile: str,
    gpu: str,
    models_dir: Path,
    log_fn,
) -> Tuple[bool, str]:
    if not FFMPEG_PATH:
        return False, "FFmpeg is required for video upscaling. Please install FFmpeg and add it to PATH."

    work_dir = output_path.parent / f"_frames_{input_path.stem}_{int(time.time())}"
    frames_in = work_dir / "in"
    frames_out = work_dir / "out"
    frames_in.mkdir(parents=True, exist_ok=True)
    frames_out.mkdir(parents=True, exist_ok=True)

    try:
        probe_cmd = [str(FFMPEG_PATH), "-i", str(input_path)]
        probe = subprocess.run(probe_cmd, capture_output=True, text=True, creationflags=SUBPROCESS_FLAGS)
        fps = "30"
        for line in (probe.stderr or "").splitlines():
            if "fps" in line:
                try:
                    candidate = line.split("fps")[0].strip().split(",")[-1].strip()
                    float(candidate)
                    fps = candidate
                except Exception:
                    fps = "30"

        log_fn(f"   [1/3] Extracting frames from {input_path.name}...")
        extract_cmd = [str(FFMPEG_PATH), "-i", str(input_path), str(frames_in / "frame_%06d.png")]
        r1 = subprocess.run(extract_cmd, capture_output=True, text=True, creationflags=SUBPROCESS_FLAGS)
        if r1.returncode != 0:
            return False, f"FFmpeg frame extraction failed: {r1.stderr}"

        log_fn(f"   [2/3] Upscaling frames with Real-ESRGAN...")
        up_cmd = [
            str(EXE_PATH),
            "-i", str(frames_in),
            "-o", str(frames_out),
            "-n", model,
            "-m", str(models_dir),
        ]
        if tile and tile.strip() != "0":
            up_cmd.extend(["-t", tile.strip()])
        if gpu and gpu.strip() != "auto":
            up_cmd.extend(["-g", gpu.strip()])

        r2 = subprocess.run(up_cmd, capture_output=True, text=True, creationflags=SUBPROCESS_FLAGS)
        if r2.returncode != 0:
            return False, f"Frame upscaling failed: {r2.stderr or r2.stdout}"

        log_fn(f"   [3/3] Reassembling video stream...")
        reassemble_cmd = [
            str(FFMPEG_PATH), "-y", "-framerate", fps,
            "-i", str(frames_out / "frame_%06d.png"),
            "-i", str(input_path),
            "-map", "0:v:0", "-map", "1:a:0?",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            str(output_path),
        ]
        r3 = subprocess.run(reassemble_cmd, capture_output=True, text=True, creationflags=SUBPROCESS_FLAGS)
        if r3.returncode != 0:
            return False, f"FFmpeg reassembly failed: {r3.stderr}"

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
        self.resume_enabled = tk.BooleanVar(value=True)
        self.running = False

        self.available_models = discover_available_models(MODELS_DIR)
        self.model = tk.StringVar(
            value="realesrgan-x4plus" if "realesrgan-x4plus" in self.available_models else (self.available_models[0] if self.available_models else DEFAULT_MODELS[0])
        )

        self._build_ui()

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
        ttk.Combobox(r_row1, textvariable=self.model, values=self.available_models, state="readonly", width=28).pack(side="left", padx=(0, 20))

        ttk.Label(r_row1, text="Tile Size:").pack(side="left", padx=(0, 6))
        ttk.Entry(r_row1, textvariable=self.tile, width=6).pack(side="left")
        ttk.Label(r_row1, text="(0 = auto, 100-200 for low VRAM)", foreground="gray").pack(side="left", padx=(6, 0))

        r_row2 = ttk.Frame(f_cfg)
        r_row2.pack(fill="x", pady=3)
        ttk.Label(r_row2, text="GPU Device:").pack(side="left", padx=(0, 6))
        ttk.Entry(r_row2, textvariable=self.gpu, width=8).pack(side="left", padx=(0, 20))

        ttk.Checkbutton(r_row2, text="♻️ Resume Mode (Skip already processed files)", variable=self.resume_enabled).pack(side="left")

        # 4. Action Button
        self.start_btn = tk.Button(
            self,
            text="✨ START AI UPSCALING ✨",
            font=("Segoe UI", 11, "bold"),
            bg="#1b6ca8",
            fg="white",
            activebackground="#145380",
            activeforeground="white",
            pady=6,
            command=self.start_thread,
        )
        self.start_btn.pack(fill="x", pady=10)

        # 5. Progress & Logs
        self.progress = ttk.Progressbar(self, mode="determinate")
        self.progress.pack(fill="x", pady=(0, 8))

        log_frame = ttk.LabelFrame(self, text=" Live Execution Console ")
        log_frame.pack(fill="both", expand=True)

        self.log_box = ScrolledText(log_frame, height=10, state="disabled", bg="#121212", fg="#00ff99", font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

    def log(self, msg: str):
        self.log_box.config(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")
        self.update_idletasks()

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

        threading.Thread(target=self.run_job, daemon=True).start()

    def run_job(self):
        self.running = True
        self.start_btn.config(state="disabled", text="⚡ Processing AI Upscale...", bg="#555")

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
            files = [f for f in input_path.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS | VIDEO_EXTS]
        else:
            files = [input_path]

        if not files:
            self.log("⚠️ No supported image or video files found in selection.")
            self.finish()
            return

        log_data = load_log(output_folder)
        use_resume = self.resume_enabled.get()

        self.progress["maximum"] = len(files)
        self.progress["value"] = 0

        self.log("=" * 60)
        self.log(f"[*] Hukam AI Upscaler Engine Initialized")
        self.log(f"[*] Engine: Real-ESRGAN Vulkan NCNN")
        self.log(f"[*] Model: {self.model.get()} | Tile: {self.tile.get()} | GPU: {self.gpu.get()}")
        self.log(f"[*] Total Files: {len(files)} | Destination: {output_folder}")
        self.log("=" * 60 + "\n")

        done_count = 0
        skip_count = 0
        fail_count = 0

        start_time_all = time.time()

        for idx, f in enumerate(files, start=1):
            key = f.name
            out_file = output_folder / f"{f.stem}_upscaled{f.suffix}"

            if use_resume and key in log_data and log_data[key] == "done" and out_file.exists():
                self.log(f"[{idx}/{len(files)}] [SKIP] {f.name} (already completed)")
                skip_count += 1
                self.progress["value"] += 1
                continue

            self.log(f"[{idx}/{len(files)}] [RUN]  {f.name}...")
            start_item = time.time()

            if f.suffix.lower() in IMAGE_EXTS:
                ok, msg = upscale_image(
                    f, out_file, self.model.get(), self.tile.get(), self.gpu.get(), MODELS_DIR
                )
            elif f.suffix.lower() in VIDEO_EXTS:
                ok, msg = upscale_video(
                    f, out_file, self.model.get(), self.tile.get(), self.gpu.get(), MODELS_DIR, self.log
                )
            else:
                ok, msg = False, "Unsupported extension"

            elapsed = time.time() - start_item

            if ok:
                self.log(f"   ↳ ✅ Done in {elapsed:.2f}s -> {out_file.name}")
                log_data[key] = "done"
                done_count += 1
            else:
                self.log(f"   ↳ ❌ Failed: {msg.strip()[:200]}")
                log_data[key] = "failed"
                fail_count += 1

            save_log(output_folder, log_data)
            self.progress["value"] += 1

        total_elapsed = time.time() - start_time_all
        self.log("\n" + "=" * 60)
        self.log(f"✨ Batch Completed in {total_elapsed:.1f}s!")
        self.log(f"📊 Summary: {done_count} Succeeded, {skip_count} Skipped, {fail_count} Failed.")
        self.log(f"📁 Output Directory: {output_folder}")
        self.log("=" * 60 + "\n")
        self.finish()

    def finish(self):
        self.running = False
        self.start_btn.config(state="normal", text="✨ START AI UPSCALING ✨", bg="#1b6ca8")


if __name__ == "__main__":
    app = UpscalerApp()
    app.mainloop()
