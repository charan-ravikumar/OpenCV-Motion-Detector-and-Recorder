# 📹 OpenCV Motion Detector & Recorder

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.5%2B-green.svg)](https://opencv.org/)

A highly efficient, modular, and professional Python utility that utilizes computer vision to detect motion from camera feeds or video streams and automatically record high-quality security clips of any movement events.

Designed for home security, pet monitoring, or sleep motion tracking, this tool operates a robust state machine that eliminates noise, aggregates movement areas, and handles automatic recording start/cooldown periods seamlessly.

---

## ✨ Features

- **🧠 Background Subtraction (MOG2):** Leverages OpenCV's Gaussian Mixture-based Background/Foreground Segmentation algorithm to isolate moving objects from static scenes.
- **🧹 Morphological Noise Filtering:** Filters out high-frequency noise (such as lighting shifts or camera jitter) using structuring erosion and dilation passes.
- **⏱️ Smart Recording & Cooldown Cooldown:** Automatically names, formats, and saves recordings when significant motion triggers, and waits for a customizable inactivity timeout before closing clips.
- **🎛️ Fully Configurable CLI:** Fine-tune motion detection thresholds, device source, timeouts, and preview modes directly from the terminal.
- **👤 Headless Mode support:** Run without a GUI preview window (`--no-preview`) — perfect for deployment on headless Linux servers, Raspberry Pis, or background services.
- **🧩 Reusable API:** Package architecture enables import as a standard library in other Python applications.

---

## 🛠️ Installation

### 1. Prerequisites
Ensure you have Python 3.8+ installed on your system.

### 2. Clone the Repository
```bash
git clone https://github.com/charan-ravikumar/Motion-Detection.git
cd Motion-Detection
```

### 3. Setup Virtual Environment (Recommended)
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install Dependencies
Install dependencies directly:
```bash
pip install -r requirements.txt
```

Alternatively, install the package locally in editable developer mode:
```bash
pip install -e .
```

---

## 🚀 Usage Guide

### Command Line Interface

You can run the script via `main.py` or the globally registered command `motion-detector` (if installed via pip).

```bash
python main.py [OPTIONS]
```

#### CLI Options:
| Flag | Long Option | Type | Default | Description |
|---|---|---|---|---|
| `-c` | `--camera` | `str`/`int` | `0` | Camera index (e.g. `0`, `1`) or path to a local video file. |
| `-t` | `--threshold` | `int` | `10000` | Minimum contour pixel area to trigger motion detection. |
| `-i` | `--timeout` | `float` | `5.0` | Inactivity cooldown window (seconds) before stopping recording. |
| `-o` | `--output` | `str` | `recordings` | Directory where recorded video segments will be saved. |
| | `--no-preview` | `flag` | `False` | Run in headless mode without showing the GUI window. |

---

### Command Examples

#### 1. Standard Run (Default settings, opening webcam)
```bash
python main.py
```

#### 2. Sensitivity Tuning (Detect smaller motions)
Lowering the threshold value makes detection more sensitive:
```bash
python main.py --threshold 5000 --timeout 3.0
```

#### 3. Run on a Video File (Testing or Post-processing)
Instead of a webcam stream, process a local pre-recorded video:
```bash
python main.py --camera /path/to/test_video.mp4
```

#### 4. Headless Server Mode
Record silently in the background:
```bash
python main.py --no-preview --output /var/security/recordings
```

---

## 📦 Python API Usage

You can easily integrate the `MotionDetector` into your own custom scripts or applications:

```python
from motion_detector import MotionDetector

# Initialize the detector
detector = MotionDetector(
    camera_src=0,
    contour_threshold=8000,
    inactivity_timeout=4.5,
    output_dir="my_recordings",
    show_preview=True
)

# Start the detection loop
detector.run()
```

---

## 📂 Output File Structure

Recorded violation clips are saved using standard naming convention:
```text
recordings/
└── Violation_YYYY-MM-DD_HH-MM-SS.mp4
```
Each recording captures:
- The full duration of the motion event.
- Visual overlays highlighting bounding boxes of active motion contours.
- Live timestamp headers for reference.

---

## 🏗️ Technical Details

1. **Grayscale conversion & Gaussian MOG2 Subtraction:** Captures difference profiles between frames and a moving average background.
2. **Morphological Ellipse Erosion/Dilation:** Eliminates tiny dust/artifact noise and merges adjacent motion shapes.
3. **State Machine:**
```mermaid
stateDiagram-v2
    [*] --> Idle: Initialize Capture
    Idle --> Recording: Max Contour Area > Threshold
    Recording --> Recording: Motion continues / Updates Timestamp
    Recording --> Cooldown: Max Area < Threshold
    Cooldown --> Recording: Motion detected again
    Cooldown --> SaveFile: Inactivity Timeout reached (> 5s)
    SaveFile --> Idle: Video file released
```

---

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
