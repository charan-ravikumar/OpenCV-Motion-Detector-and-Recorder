"""Motion detection by background subtraction, with a recording for each period of movement."""

import datetime
import logging
import os
import time

import cv2

logger = logging.getLogger("MotionDetector")

WARMUP_FRAMES = 5  # the background model knows nothing at first and calls the whole picture foreground
DEFAULT_FPS = 20.0  # used when the source does not report its frame rate (some webcams)


class MotionDetector:
    """
    Watches a camera or a video file and records a clip while something moves.

    A clip starts when a moving region is larger than ``contour_threshold`` pixels and ends after ``inactivity_timeout``
    seconds without such a region. For a video file the seconds are those of the video, not of the clock on the wall:
    a file is read faster (or slower) than it plays.
    """

    def __init__(
        self,
        camera_src=0,
        contour_threshold=10000,
        inactivity_timeout=5.0,
        output_dir="recordings",
        show_preview=True,
    ):
        """
        :param camera_src: ID (int) of the webcam, or path (str) to a video file.
        :param contour_threshold: Minimum area (pixels) of a contour to trigger motion detection.
        :param inactivity_timeout: Duration (seconds) of no motion before stopping a recording.
        :param output_dir: Directory where recorded videos are saved.
        :param show_preview: Whether to show the live video window.
        """
        self.camera_src = camera_src
        self.contour_threshold = contour_threshold
        self.inactivity_timeout = inactivity_timeout
        self.output_dir = output_dir
        self.show_preview = show_preview

        self.is_file = isinstance(camera_src, str) and "://" not in camera_src
        self.fps = DEFAULT_FPS
        self.is_recording = False
        self.writer = None
        self.last_motion_time = None
        self.cap = None
        self.frames_seen = 0
        self.mog = cv2.createBackgroundSubtractorMOG2()
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    # ---- recording ------------------------------------------------------------------------------

    def _clip_path(self):
        """A free file name: two clips can start within the same second when a file is processed."""
        base = os.path.join(self.output_dir, datetime.datetime.now().strftime("Motion_%Y-%m-%d_%H-%M-%S"))
        path, n = f"{base}.mp4", 1
        while os.path.exists(path):
            n += 1
            path = f"{base}_{n}.mp4"
        return path

    def start_recording(self, frame_width, frame_height):
        """Open the video writer and start recording."""
        os.makedirs(self.output_dir, exist_ok=True)
        path = self._clip_path()
        writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), self.fps, (frame_width, frame_height))
        if not writer.isOpened():
            raise RuntimeError(f"Cannot write a video to {path}")
        self.writer = writer
        self.is_recording = True
        logger.info("Motion detected. Recording to %s", path)

    def stop_recording(self):
        """Close the video writer and keep the clip."""
        if self.writer is not None:
            self.writer.release()
            self.writer = None
        self.is_recording = False
        logger.info("Motion stopped. Recording saved.")

    # ---- detection ------------------------------------------------------------------------------

    def find_motion(self, frame):
        """Bounding boxes ``(x, y, w, h)`` of the moving regions larger than the threshold."""
        mask = self.mog.apply(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        mask = cv2.dilate(cv2.erode(mask, self.kernel), self.kernel)  # removes specks, then restores the size
        self.frames_seen += 1
        if self.frames_seen <= WARMUP_FRAMES:
            return []
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) > self.contour_threshold]

    def handle_frame(self, frame, now):
        """Detect, annotate and record one frame. ``now`` is its time in seconds. Returns the annotated frame."""
        height, width = frame.shape[:2]
        boxes = self.find_motion(frame)
        annotated = frame.copy()
        label = f"{now:.1f}s" if self.is_file else datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(annotated, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        for x, y, w, h in boxes:
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 0, 255), 2)

        if boxes:
            self.last_motion_time = now
            if not self.is_recording:
                self.start_recording(width, height)
        if self.is_recording:
            self.writer.write(annotated)
            if now - self.last_motion_time >= self.inactivity_timeout:
                self.stop_recording()
        return annotated

    def run(self):
        """Process the source until it ends, Ctrl+C, or Q in the preview window."""
        self.cap = cv2.VideoCapture(self.camera_src)
        if not self.cap.isOpened():
            raise RuntimeError(f"Failed to open video source: {self.camera_src}")
        reported = self.cap.get(cv2.CAP_PROP_FPS)
        self.fps = reported if 1.0 <= reported <= 240.0 else DEFAULT_FPS
        logger.info("Watching %s (threshold %s px, timeout %s s, %.1f fps)", self.camera_src, self.contour_threshold,
                    self.inactivity_timeout, self.fps)
        if not self.is_file:
            time.sleep(1.0)  # let the camera adjust its exposure

        frames = 0
        try:
            while True:
                ok, frame = self.cap.read()
                if not ok:
                    logger.info("End of the stream.")
                    break
                annotated = self.handle_frame(frame, frames / self.fps if self.is_file else time.monotonic())
                frames += 1
                if self.show_preview:
                    cv2.imshow("Motion Detection (Press Q to Quit)", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
        except KeyboardInterrupt:
            logger.info("Interrupted.")
        finally:
            if self.is_recording:
                self.stop_recording()
            self.cap.release()
            if self.show_preview:  # headless builds of OpenCV have no window functions at all
                cv2.destroyAllWindows()
