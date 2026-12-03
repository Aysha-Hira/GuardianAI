from __future__ import annotations
from urllib.parse import quote

import dataclasses
import logging
import os
from pathlib import Path
from typing import Any, Sequence

import cv2
import numpy as np
from ultralytics import YOLO

from inference_device import resolve_inference_device

logger = logging.getLogger("guardian.detection")

BACKEND_DIR = "/backend"
PROJECT_ROOT = "../../GuardianAI"

DEFAULT_WEIGHTS = "yolo11n.pt"
JPEG_QUALITY = 82

# Class ids. In COCO and in the CrowdHuman fine-tune (0 = person, 1 = head) person is 0.
PERSON_CLASS_ID = 0

YOLO_CONF = float(os.getenv("GUARDIAN_YOLO_CONF", "0.396"))
YOLO_IMGSZ = int(os.getenv("GUARDIAN_YOLO_IMGSZ", "640"))
USE_CLAHE = os.getenv("GUARDIAN_USE_CLAHE", "0") == "1"
HEAD_CLASS_ID = int(os.getenv("GUARDIAN_HEAD_CLASS", "1"))
BODY_CLASS_ID = int(os.getenv("GUARDIAN_BODY_CLASS", "0"))
DETECT_VEHICLES = 0
is_plausible_vehicle_box = 0
vehicle_boxes_duplicate = 0

Detection = tuple[int, int, int, int, float, str]


# --------------------------------------------------------------------------- model


def yolo_inference_device() -> str:
    """Device string for Ultralytics predict(device=...)."""
    device = resolve_inference_device()
    return "cuda:0" if device == "cuda" else device


def load_model() -> YOLO:
    """Load YOLO once and move it to the best available device."""
    return YOLO("./models/yolo11m_crowdhuman.pt")


def preprocess_for_detection(frame: np.ndarray) -> np.ndarray:
    """CLAHE contrast boost on the lightness channel; helps dark or washed-out footage."""
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return cv2.cvtColor(
        cv2.merge((clahe.apply(l_chan), a_chan, b_chan)), cv2.COLOR_LAB2BGR
    )


def detect_objects(model, frame, *, conf=None, imgsz=None):
    source = preprocess_for_detection(frame) if USE_CLAHE else frame
    results = model(
        source,
        classes=[HEAD_CLASS_ID, BODY_CLASS_ID],
        conf=YOLO_CONF if conf is None else conf,
        imgsz=YOLO_IMGSZ if imgsz is None else imgsz,
        device=yolo_inference_device(),
        verbose=False,
    )
    bodies, heads = [], []
    for result in results:
        if result.boxes is None:
            continue
        for box in result.boxes:
            left, top, right, bottom = (int(coord)
                                        for coord in box.xyxy[0].tolist())
            class_id = int(box.cls[0])
            detection = (left, top, right, bottom,
                         float(box.conf[0]), "person")
            (bodies if class_id == BODY_CLASS_ID else heads).append(detection)

    # ---- everything below runs once, after all boxes are collected ----
    frame_height, frame_width = frame.shape[:2]
    orphan_heads = [
        estimate_body_bbox_from_head(head, frame_width, frame_height)
        for head in heads
        if not any(is_head_associated_with_body(head, body) for body in bodies)
    ]
    return bodies + orphan_heads


def estimate_body_bbox_from_head(head, frame_width, frame_height):
    left, top, right, bottom, confidence, label = head
    head_width, head_height = right - left, bottom - top
    center_x = (left + right) // 2
    body_width = int(head_width * 2.2)
    return (
        max(0, center_x - body_width // 2),
        max(0, top),
        min(frame_width - 1, center_x + body_width // 2),
        min(frame_height - 1, top + int(head_height * 7)),
        confidence * 0.8,  # lower confidence since the body is estimated
        label,
    )


def is_head_associated_with_body(head, body):
    head_center_x = (head[0] + head[2]) / 2
    head_center_y = (head[1] + head[3]) / 2
    body_height = body[3] - body[1]
    head_height = head[3] - head[1]
    is_within_body_width = body[0] <= head_center_x <= body[2]
    is_in_top_of_body = (
        body[1] - 0.1 * body_height <= head_center_y <= body[1] +
        0.35 * body_height
    )  # top third of body
    is_small_enough = head_height <= 0.4 * \
        body_height  # head much smaller than body
    return is_within_body_width and is_in_top_of_body and is_small_enough


def open_webcam(
    index: int = 0, width: int = 1280, height: int = 720
) -> cv2.VideoCapture:
    """Open camera `index` and confirm it returns a frame. Raises RuntimeError on failure.

    camera_service.py tries several indices and treats an exception as "this index is
    unavailable", so failing loudly here is intentional.
    """
    if os.name == "nt":
        backends: Sequence[int] = (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY)
    else:
        backends = (cv2.CAP_ANY,)
    for backend in backends:
        capture = cv2.VideoCapture(index, backend)
        if not capture.isOpened():
            capture.release()
            continue
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        frame_read_ok, _ = capture.read()
        if frame_read_ok:
            return capture
        capture.release()
    raise RuntimeError(f"Could not open camera index {index}")


os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"


def open_rtsp_camera(
    ip: str,
    code: str,
    stream: str = "h264/ch1/sub/av_stream",
    timeout_ms: int = 5000,
) -> cv2.VideoCapture:
    """Open an EZVIZ RTSP camera and confirm it returns a frame."""
    url = f"rtsp://admin:{quote(code, safe='')}@{ip}:554/{stream}"

    capture = cv2.VideoCapture(
        url,
        cv2.CAP_FFMPEG,
        [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout_ms,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC, timeout_ms,
        ],
    )

    if not capture.isOpened():
        capture.release()
        raise RuntimeError(f"Could not connect to RTSP camera: {ip}")

    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    frame_read_ok, _ = capture.read()
    if not frame_read_ok:
        capture.release()
        raise RuntimeError(
            f"RTSP camera connected but returned no frames: {ip}")

    return capture
# --------------------------------------------------------------------------- boxes


def bbox_iou(box_a: Sequence[float], box_b: Sequence[float]) -> float:
    """Intersection-over-union of two (left, top, right, bottom) boxes."""
    inter_left, inter_top = max(box_a[0], box_b[0]), max(box_a[1], box_b[1])
    inter_right, inter_bottom = min(
        box_a[2], box_b[2]), min(box_a[3], box_b[3])
    inter_width = max(0.0, inter_right - inter_left)
    inter_height = max(0.0, inter_bottom - inter_top)
    intersection = inter_width * inter_height
    if intersection <= 0:
        return 0.0
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - intersection
    return intersection / union if union > 0 else 0.0


def is_plausible_person_box(
    left: int, top: int, right: int, bottom: int,
    frame_width: int, frame_height: int, confidence: float = 1.0
) -> bool:
    """Reject boxes that are too small, too thin/wide or too low-confidence to be a person."""
    box_width, box_height = right - left, bottom - top
    if box_width <= 0 or box_height <= 0 or frame_width <= 0 or frame_height <= 0:
        return False
    if confidence < 0.2:
        return False
    if (box_height / frame_height < 0.04
            or (box_width * box_height) / (frame_width * frame_height) < 0.0008):
        return False
    if box_height < 24 or box_width < 10:
        return False
    aspect_ratio = box_height / max(box_width, 1)
    if (
        aspect_ratio < 0.7 or aspect_ratio > 6.5
    ):  # people sitting can be wider than tall; keep a margin
        return False
    return True


def scale_tracks_for_display(tracks: Sequence[Any], scale: float) -> list[Any]:
    """Return copies of tracks with boxes/centres/trails multiplied by `scale`."""
    if not tracks or abs(scale - 1.0) < 1e-6:
        return list(tracks)

    def scale_point(point: tuple[int, int]) -> tuple[int, int]:
        return int(point[0] * scale), int(point[1] * scale)

    scaled_tracks = []
    for track in tracks:
        left, top, right, bottom = track.bbox
        scaled_tracks.append(
            dataclasses.replace(
                track,
                bbox=(
                    int(left * scale),
                    int(top * scale),
                    int(right * scale),
                    int(bottom * scale),
                ),
                center=scale_point(track.center),
                bottom_center=scale_point(track.bottom_center),
                trail=[scale_point(point) for point in track.trail],
            )
        )
    return scaled_tracks
