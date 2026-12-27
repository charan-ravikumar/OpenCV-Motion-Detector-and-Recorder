"""The detector on synthetic videos with known motion. No camera and no window."""

import cv2
import numpy as np
import pytest

from motion_detector import MotionDetector

FPS = 30.0


def make_video(path, seconds, events, fps=FPS):
    """A grey video in which a white square crosses the picture during each ``(start, end)`` event."""
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (640, 480))
    for i in range(int(seconds * fps)):
        frame, t = np.full((480, 640, 3), 40, np.uint8), i / fps
        for start, end in events:
            if start <= t < end:
                x = int((t - start) * 200)
                cv2.rectangle(frame, (x, 100), (x + 200, 300), (255, 255, 255), -1)
        writer.write(frame)
    writer.release()
    return str(path)


def clips(folder):
    out = []
    for p in sorted(folder.glob("*.mp4")):
        cap = cv2.VideoCapture(str(p))
        out.append((cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)))
    return out


def record(tmp_path, video, **options):
    out = tmp_path / "clips"
    MotionDetector(camera_src=video, output_dir=str(out), show_preview=False, **options).run()
    return clips(out)


def test_two_separate_events_give_two_clips_timed_by_the_video(tmp_path):
    """Regression: the timeout used the wall clock, so a file read faster than real time became one clip."""
    found = record(tmp_path, make_video(tmp_path / "in.mp4", 24, [(2, 4), (14, 16)]), inactivity_timeout=3.0)
    assert len(found) == 2
    for fps, seconds in found:
        assert fps == pytest.approx(FPS) and 4.5 < seconds < 6.0  # 2 s of motion + 3 s timeout, at the source's frame rate


def test_a_still_video_records_nothing(tmp_path):
    assert record(tmp_path, make_video(tmp_path / "in.mp4", 3, [])) == []


def test_motion_below_the_threshold_is_ignored(tmp_path):
    assert record(tmp_path, make_video(tmp_path / "in.mp4", 5, [(1, 3)]), contour_threshold=200_000) == []


def test_a_source_that_cannot_be_opened_is_an_error():
    with pytest.raises(RuntimeError, match="Failed to open"):
        MotionDetector(camera_src="no/such/file.mp4", show_preview=False).run()
