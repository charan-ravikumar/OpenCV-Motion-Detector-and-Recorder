import os
import datetime
import time
import logging
import cv2
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("MotionDetector")

class MotionDetector:
    """
    A professional, object-oriented Motion Detector using OpenCV.
    Detects movement using background subtraction, draws bounding boxes,
    and automatically records video clips when movement is detected.
    """
    def __init__(
        self,
        camera_src=0,
        contour_threshold=10000,
        inactivity_timeout=5.0,
        output_dir="recordings",
        show_preview=True
    ):
        """
        Initialize the motion detector.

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

        # Motion and recording state variables
        self.is_recording = False
        self.writer = None
        self.last_motion_time = None
        self.cap = None

        # OpenCV Background Subtractor
        self.mog = cv2.createBackgroundSubtractorMOG2()

    def start_recording(self, frame_width, frame_height):
        """Initialize the video writer and start recording."""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            logger.info(f"Created recordings directory: {self.output_dir}")

        now = datetime.datetime.now()
        timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")
        video_filename = f"Violation_{timestamp}.mp4"
        video_path = os.path.join(self.output_dir, video_filename)

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.writer = cv2.VideoWriter(
            video_path,
            fourcc,
            20.0, # FPS
            (frame_width, frame_height)
        )
        self.is_recording = True
        logger.info(f"🔴 Motion detected! Started recording: {video_path}")

    def stop_recording(self):
        """Stop the video writer and save the recording."""
        if self.writer is not None:
            self.writer.release()
            self.writer = None
        self.is_recording = False
        logger.info("🟢 Motion stopped. Recording saved and released.")

    def run(self):
        """Run the main motion detection loop."""
        logger.info(f"Starting Motion Detector (Camera source: {self.camera_src})")
        logger.info(f"Settings - Threshold: {self.contour_threshold}px, Inactivity Timeout: {self.inactivity_timeout}s")

        self.cap = cv2.VideoCapture(self.camera_src)

        if not self.cap.isOpened():
            logger.error(f"Failed to open video source: {self.camera_src}")
            return

        # Give camera some time to warm up
        time.sleep(1.0)

        font = cv2.FONT_HERSHEY_SIMPLEX

        try:
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    logger.warning("Failed to grab frame or end of video stream.")
                    break

                # Store shape for video writer
                frame_height, frame_width, _ = frame.shape

                # Get current date and time
                now = datetime.datetime.now()
                timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")

                # Process frame for background subtraction
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                fgmask = self.mog.apply(gray)

                # Perform morphological operations to filter out noise
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
                fgmask = cv2.erode(fgmask, kernel, iterations=1)
                fgmask = cv2.dilate(fgmask, kernel, iterations=1)

                # Find contours in the foreground mask
                contours, _ = cv2.findContours(
                    fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
                )

                # Determine if motion is active in the current frame
                motion_detected_in_frame = False
                max_contour_area = 0

                # We copy the frame for drawing so we don't accidentally corrupt original if needed,
                # though modifying in-place is fine. We will annotate in-place as in original code.
                annotated_frame = frame.copy()

                # Add timestamp overlay to the frame
                cv2.putText(
                    annotated_frame,
                    timestamp_str,
                    (10, 30),
                    font,
                    0.8,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA
                )

                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area > max_contour_area:
                        max_contour_area = area

                    if area > self.contour_threshold:
                        motion_detected_in_frame = True
                        # Draw bounding box around significant motion contours
                        x, y, w, h = cv2.boundingRect(contour)
                        cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), (0, 0, 255), 2)

                current_time = time.time()

                # State Machine logic
                if motion_detected_in_frame:
                    self.last_motion_time = current_time
                    if not self.is_recording:
                        self.start_recording(frame_width, frame_height)

                # If recording, write the annotated frame
                if self.is_recording:
                    self.writer.write(annotated_frame)

                    # Check for inactivity timeout
                    if not motion_detected_in_frame:
                        time_since_last_motion = current_time - self.last_motion_time
                        if time_since_last_motion >= self.inactivity_timeout:
                            self.stop_recording()

                # Display preview window
                if self.show_preview:
                    cv2.imshow('Motion Detection (Press Q to Quit)', annotated_frame)
                    # Break loop if 'q' is pressed
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        logger.info("Quit command received.")
                        break

        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received. Exiting...")
        finally:
            # Clean up and release all resources
            if self.is_recording:
                self.stop_recording()
            if self.cap is not None:
                self.cap.release()
            cv2.destroyAllWindows()
            logger.info("Resources released. Motion detector stopped.")

if __name__ == "__main__":
    # Test execution
    detector = MotionDetector(show_preview=True)
    detector.run()
