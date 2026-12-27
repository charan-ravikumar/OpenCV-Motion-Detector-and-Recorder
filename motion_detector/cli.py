"""Command line of the motion detector (``motion-detector`` after ``pip install``, or ``python main.py``)."""

import argparse
import logging
import sys

from motion_detector.detector import MotionDetector

def parse_args():
    parser = argparse.ArgumentParser(
        description="Record a clip whenever something moves in a camera feed or a video file."
    )
    parser.add_argument(
        "-c", "--camera",
        type=str,
        default="0",
        help="Camera device index (e.g. 0 for built-in webcam) or path to a video file."
    )
    parser.add_argument(
        "-t", "--threshold",
        type=int,
        default=10000,
        help="Minimum contour area size in pixels to trigger motion detection. Default: 10000"
    )
    parser.add_argument(
        "-i", "--timeout",
        type=float,
        default=5.0,
        help="Inactivity timeout in seconds before stopping recording. Default: 5.0"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="recordings",
        help="Directory to save the recorded video clips. Default: 'recordings'"
    )
    parser.add_argument(
        "--no-preview",
        action="store_true",
        help="Run without opening the GUI preview window (headless mode)."
    )
    
    return parser.parse_args()

def main():
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    # Try parsing the camera parameter to an integer if possible (device index)
    try:
        camera_src = int(args.camera)
    except ValueError:
        camera_src = args.camera  # keep it as a string path if it's a file path

    # Initialize and run the detector
    detector = MotionDetector(
        camera_src=camera_src,
        contour_threshold=args.threshold,
        inactivity_timeout=args.timeout,
        output_dir=args.output,
        show_preview=not args.no_preview
    )

    try:
        detector.run()
    except Exception as e:
        print(f"Error executing motion detector: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
