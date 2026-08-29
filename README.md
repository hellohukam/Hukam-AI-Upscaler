# ⚡ Hukam AI Upscaler Pro

> **High-Performance AI Image & Video Upscaler for Windows**  
> Powered by **Real-ESRGAN Vulkan NCNN** with hardware acceleration, batch queuing, and crash-resilient resume support.

[![Platform](https://img.shields.io/badge/platform-Windows%20x64-blue.svg)](https://github.com)
[![Engine](https://img.shields.io/badge/Engine-Real--ESRGAN%20Vulkan-orange.svg)](https://github.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## 🌟 Key Features

- **🚀 Hardware Accelerated**: Utilizes Vulkan NCNN to leverage NVIDIA, AMD, and Intel GPUs.
- **🖼️ Multi-Format Image Support**: Upscale `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, and `.tiff` up to 4x resolution with crystal clarity.
- **🎬 Video Upscaling**: Frame-by-frame super-resolution for `.mp4`, `.mov`, `.mkv`, `.avi`, and `.webm` video streams (requires FFmpeg).
- **🧠 Pre-trained Neural Models**:
  - `realesrgan-x4plus`: Best for realistic photos, portraits, and natural scenes.
  - `realesrgan-x4plus-anime`: Tuned specifically for illustrations, anime, manga, and digital 2D art.
  - `realesr-animevideov3`: Ultra-fast model optimized for animated video sequences and smooth temporal coherence.
- **♻️ Crash Recovery & Resume**: Smart caching logs completed files; restart anytime without repeating completed work.
- **🧩 Low VRAM Tile Splitting**: Configure tile sizes (`100`–`200`) to process massive 4K/8K images even on low-memory GPUs.

---

## 🖥️ System Requirements

| Component | Minimum | Recommended |
| :--- | :--- | :--- |
| **Operating System** | Windows 10 (64-bit) | Windows 11 (64-bit) |
| **GPU** | Vulkan 1.1 compatible (NVIDIA / AMD / Intel) | NVIDIA RTX or AMD Radeon RX Series |
| **RAM** | 8 GB | 16 GB+ |
| **Disk Space** | 200 MB free space | 1 GB+ (for video frame buffering) |
| **Dependencies** | None (Standalone binary) | [FFmpeg](https://ffmpeg.org/) (for video processing) |

---

## 🚀 Step-by-Step "How to Use" Guide

### 1. Download & Installation

1. Navigate to the [Releases](https://github.com) section of this repository.
2. Download `HukamUpscaler.exe`.
3. *(Optional)* Download the pre-trained `models.zip` archive and extract the `models/` folder into the same directory as `HukamUpscaler.exe`.
4. Double-click `HukamUpscaler.exe` to start the application.

```text
Directory Structure:
📂 Your-Upscaler-Folder/
├── 📄 HukamUpscaler.exe
├── 📂 models/
│   ├── realesrgan-x4plus.bin
│   ├── realesrgan-x4plus.param
│   ├── realesrgan-x4plus-anime.bin
│   └── realesr-animevideov3-x2.bin (.param)
└── 📄 realesrgan-ncnn-vulkan.exe (Optional if bundled)
```

---

### 2. Operating the Application

```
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

#### Step 1: Select Your Input
- **Entire Folder (Batch)**: Select a folder containing multiple images or video clips.
- **Single File**: Select an individual image or video.

#### Step 2: Choose Output Destination
- Specify a custom destination folder, or leave it blank to automatically output to an `Upscaled_HQ` subfolder inside the source directory.

#### Step 3: Configure Settings
- **AI Model**: Choose `realesrgan-x4plus` for photos or `realesrgan-x4plus-anime` for anime/graphics.
- **Tile Size**: Default is `0` (auto). If you encounter `out of memory` or display driver errors on large images, set Tile Size to `100` or `200`.
- **GPU Device**: Default is `auto` (or `0` for primary GPU, `1` for secondary GPU).
- **Resume Mode**: Keep checked to automatically skip previously upscaled files if processing is interrupted.

#### Step 4: Run
- Click **✨ START AI UPSCALING ✨**.
- Watch real-time execution logs and progress in the console window.

---

## 🛠️ Developer Setup & Rebuilding

To run or rebuild the project from source:

### Prerequisites
- Python 3.10+
- PyInstaller: `pip install pyinstaller`

### Running from Source
```powershell
python src/main.py
```

### Compiling Standalone Executable (.exe)
```powershell
pyinstaller HukamUpscaler.spec --clean --noconfirm
```
The resulting executable will be generated at `dist/HukamUpscaler.exe`.

---

## ⚙️ Model Information

| Model Identifier | Scale | Type | Best Used For |
| :--- | :--- | :--- | :--- |
| `realesrgan-x4plus` | 4x | Real World | Photography, textures, renders |
| `realesrgan-x4plus-anime` | 4x | Anime/2D | Anime art, digital paintings, comics |
| `realesr-animevideov3` | 2x / 3x / 4x | Video Anime | Video frames, fast rendering |

---

## 📜 License

This project is licensed under the MIT License.
