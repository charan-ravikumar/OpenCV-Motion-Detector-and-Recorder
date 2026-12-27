# OpenCV motion detector and recorder

[![CI](https://github.com/charan-ravikumar/OpenCV-Motion-Detector-and-Recorder/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/charan-ravikumar/OpenCV-Motion-Detector-and-Recorder/actions/workflows/ci.yml)

Watches a webcam or a video file and saves a clip for each period of movement, with the moving regions outlined. It started as a sleep-movement monitor.

It uses classical computer vision (background subtraction), so it runs on a CPU without a model. It cannot tell what moved.

## Run it

```bash
git clone https://github.com/charan-ravikumar/OpenCV-Motion-Detector-and-Recorder.git
cd OpenCV-Motion-Detector-and-Recorder
python3 -m venv .venv && source .venv/bin/activate
pip install .

motion-detector                                        # the first webcam, with a preview window (Q quits)
motion-detector -c night.mp4 --no-preview -o clips     # a video file, no window
```

| Option | Default | Meaning |
|---|---|---|
| `-c`, `--camera` | `0` | camera index or path to a video file |
| `-t`, `--threshold` | `10000` | smallest moving region that counts, in pixels |
| `-i`, `--timeout` | `5.0` | seconds without motion before a clip ends |
| `-o`, `--output` | `recordings` | folder for the clips |
| `--no-preview` | off | run without a window, for servers |

From Python:

```python
from motion_detector import MotionDetector

MotionDetector(camera_src="night.mp4", contour_threshold=8000, show_preview=False).run()
```

## How it works

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Recording: region above the threshold
    Recording --> Recording: more motion resets the timeout
    Recording --> Idle: no motion for the whole timeout, clip saved
```

Each frame is compared with a learned background (OpenCV's MOG2). Erosion and dilation remove specks, and the remaining regions are measured.

Three details that are easy to get wrong, each covered by a test:

- **Time in a file is not time on the clock.** A file is read faster than it plays, so the timeout counts video seconds. With the wall clock, two events ten seconds apart became one clip.
- **The first frames look like motion.** The background model is empty at first and marks the whole picture. A short warm-up avoids a false clip at every start.
- **Clips keep the source's frame rate,** so they play at the right speed.

## Tests

```bash
pip install pytest && pytest -q     # synthetic videos with known motion; no camera needed
```

## Limitations

- Sudden lighting changes count as motion.
- The threshold is in pixels, so it depends on the resolution and the distance to the camera.
- Moving shadows can be included in a region.

`Sleep Motion Detection.ipynb` is the original notebook.

## License

MIT, see [LICENSE](LICENSE).
