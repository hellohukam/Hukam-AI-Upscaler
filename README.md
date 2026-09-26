# ⚡ Hukam AI Upscaler Pro

> **High-Performance AI Image & Video Upscaler for Windows (64-bit)**  
> Powered by **Real-ESRGAN Vulkan NCNN** with hardware acceleration, batch queuing, and crash-resilient resume support.  
> **100% Standalone Executable — No Python, CUDA, or separate model downloads required!**

[![Platform](https://img.shields.io/badge/Platform-Windows%20x64-blue.svg?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/hellohukam/hukam-ai-upscaler)
[![Engine](https://img.shields.io/badge/Engine-Real--ESRGAN%20Vulkan-orange.svg?style=for-the-badge)](https://github.com/hellohukam/hukam-ai-upscaler)
[![Release](https://img.shields.io/badge/Release-v1.0.0-success.svg?style=for-the-badge)](https://github.com/hellohukam/hukam-ai-upscaler/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

---

## ⬇️ Download Standalone Executable

| Package | Type | Size | Download Link |
| :--- | :--- | :--- | :--- |
| **⚡ HukamUpscaler.exe** | **Standalone Portable (.exe)** | ~55 MB | [**📥 Direct Download (v1.0.0)**](https://github.com/hellohukam/hukam-ai-upscaler/releases/download/v1.0.0/HukamUpscaler.exe) |
| **📦 HukamUpscaler x64** | Windows 64-bit Executable | ~55 MB | [**📥 Alternative Mirror**](https://github.com/hellohukam/hukam-ai-upscaler/releases/download/v1.0.0/HukamUpscaler-v1.0.0-windows-x64.exe) |
| **📁 Repository Binary** | Direct Git Tree File | ~55 MB | [**📥 releases/HukamUpscaler.exe**](https://github.com/hellohukam/hukam-ai-upscaler/raw/main/releases/HukamUpscaler.exe) |

> [!TIP]
> **Zero Setup / No Model Downloads Required!**  
> All neural network weights (`realesrgan-x4plus`, `realesrgan-x4plus-anime`, `realesr-animevideov3`) and Vulkan C++ runtime libraries are **pre-bundled directly inside `HukamUpscaler.exe`**. Just download and double-click to launch!

---

## 🌟 Key Features

- 🚀 **Hardware Accelerated**: Leverages Vulkan NCNN to utilize NVIDIA, AMD Radeon, and Intel GPUs without requiring proprietary CUDA installations.
- 🧠 **Embedded Neural Network Models**:
  - `realesrgan-x4plus`: 4x super-resolution tuned for realistic photography, portraits, textures, and real-world scenes.
  - `realesrgan-x4plus-anime`: 4x super-resolution optimized for 2D art, illustrations, anime, manga, and digital graphics.
  - `realesr-animevideov3`: Ultra-fast multi-scale (2x / 3x / 4x) model optimized for animated videos and smooth temporal coherence.
- 🖼️ **Multi-Format Image Upscaling**: Batch enhance `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, and `.tiff` up to 4x resolution with high detail recovery.
- 🎬 **Video Super-Resolution**: Frame-by-frame AI upscaling for `.mp4`, `.mov`, `.mkv`, `.avi`, and `.webm` video streams (automatically uses system FFmpeg).
- ♻️ **Crash-Resilient Resume**: Automatically caches and logs completed items in `upscaler_resume_log.json`. If processing is paused or interrupted, it picks up right where it left off without reprocessing finished files.
- 🧩 **Low-VRAM Tile Splitting**: Built-in tiling controls (`100`–`200`) prevent Out-Of-Memory (OOM) errors when upscaling massive 4K/8K images on low-VRAM laptops or GPUs.
- 💻 **Zero Dependency**: 100% portable. Run directly from a USB drive, Desktop, or Downloads folder.

---

## 🖥️ System Requirements

| Component | Minimum Specification | Recommended |
| :--- | :--- | :--- |
| **Operating System** | Windows 10 (64-bit) | Windows 11 (64-bit) |
| **GPU** | Vulkan 1.1 compatible (NVIDIA, AMD, or Intel) | NVIDIA RTX or AMD Radeon RX Series |
| **System RAM** | 8 GB | 16 GB+ |
| **Storage** | 200 MB free space | 2 GB+ (for video frame caching) |
| **Video Processing** | None (Images only) | [FFmpeg](https://ffmpeg.org/) in PATH (for video upscaling) |

---

## 🚀 How to Use

### 1. Launching the App
1. Download [**`HukamUpscaler.exe`**](https://github.com/hellohukam/hukam-ai-upscaler/releases/download/v1.0.0/HukamUpscaler.exe).
2. Double-click **`HukamUpscaler.exe`**.
3. *(Optional)* Run `releases/Install-Desktop-Shortcut.cmd` if you want a 1-click shortcut installed on your Desktop.

### 2. Operating Interface

```text
+-------------------------------------------------------------------+
|  ⚡ Hukam AI Upscaler (Vulkan Real-ESRGAN)                         |
+-------------------------------------------------------------------+
|  1. Input Selection:  [ (•) Entire Folder (Batch)  ( ) Single File ] |
|     Path: [ C:/Users/Pictures/Samples                     ] [Browse] |
+-------------------------------------------------------------------+
|  2. Output Destination:                                           |
|     Path: [ C:/Users/Pictures/Samples/Upscaled_HQ         ] [Browse] |
+-------------------------------------------------------------------+
|  3. AI Model & Hardware Configuration:                            |
|     Model: [ realesrgan-x4plus-anime  v ]   Tile: [ 0   ]         |
|     GPU Device: [ auto ]   [X] Resume Mode                        |
+-------------------------------------------------------------------+
|  [                     ✨ START AI UPSCALING ✨                   ] |
+-------------------------------------------------------------------+
```

- **Step 1 — Input**: Select an entire folder for batch processing, or a single image/video file.
- **Step 2 — Output**: Choose an output directory (defaults to an `Upscaled_HQ` subfolder).
- **Step 3 — Model**: Select `realesrgan-x4plus` for photos or `realesrgan-x4plus-anime` for artwork.
- **Step 4 — Tile Size**: Leave as `0` (auto). If processing massive 4K+ images on an integrated or low-VRAM GPU, set to `100` or `200`.
- **Step 5 — Start**: Click **✨ START AI UPSCALING ✨** and watch real-time progress and logs.

---

## 🛠️ Developer Setup & Building from Source

If you wish to modify or build the binary yourself:

### 1. Clone Repository
```powershell
git clone https://github.com/hellohukam/hukam-ai-upscaler.git
cd hukam-ai-upscaler
```

### 2. Install Requirements
```powershell
pip install -r requirements.txt
pip install pyinstaller
```

### 3. Run Source Script
```powershell
python src/main.py
```

### 4. Build Standalone Executable
```powershell
pyinstaller HukamUpscaler.spec --clean --noconfirm
```
The compiled self-contained executable will be generated at `dist/HukamUpscaler.exe`.

---

## ⚙️ Pre-bundled AI Model Specifications

| Model Identifier | Native Scale | Domain | Recommended Content |
| :--- | :--- | :--- | :--- |
| `realesrgan-x4plus` | 4x | Real World | Photography, landscapes, product shots, scans |
| `realesrgan-x4plus-anime` | 4x | Digital Art | Anime, manga, vector art, digital illustrations |
| `realesr-animevideov3` | 2x / 3x / 4x | Animated Video | Video animations, rapid frame sequences |

---

## 📜 License

This project is licensed under the [MIT License](LICENSE).  
Copyright (c) 2026 [hellohukam](https://github.com/hellohukam).
