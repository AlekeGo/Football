"""AI video analysis for the Football League project (educational MVP).

Pipeline
    video -> (resize, every Nth frame) -> YOLO (ONNX, onnxruntime) detection
          -> simple centroid tracking (own code, stable Player IDs)
          -> players (class 'person') and ball (class 'sports ball')
          -> estimated speed / distance per player
          -> ball possession -> passes
          -> annotated video + a plain dict with all statistics

Everything is approximate. Speeds are NOT GPS-level measurements.
"""
import math
import os
import shutil
import subprocess
import tempfile
from collections import deque

import numpy as np

# ---- Settings (easy to explain) ---------------------------------------------
MAX_WIDTH = 960            # frames wider than this are shrunk
FRAME_STEP = 2             # analyse every 2nd frame
MAX_SECONDS = 60           # only the first 60 s of a video are analysed
PITCH_WIDTH_M = 50.0       # assumption: frame width ~ 50 m of the pitch
MAX_SPEED_KMH = 36.0       # faster than this is not realistic -> ignored
MIN_MOVE_M = 0.15          # smaller moves per step are treated as jitter
MIN_TRACK_FRAMES = 8       # tracks shorter than this are treated as noise
MAX_GAP_S = 1.0            # do not connect positions further apart in time
POSSESSION_FACTOR = 0.6    # ball must be within 0.6 x player height of feet
MIN_PASS_M = 3.0           # shorter ball movement is not a pass
MAX_PASS_GAP_S = 3.0       # ball must reach next player within 3 s
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.environ.get("FOOTBALL_ONNX_MODEL", os.path.join(HERE, "models", "yolov8n.onnx"))
MODEL_URLS = ()            # optional download links for yolov8n.onnx
PERSON_CLS, BALL_CLS = 0, 32                       # COCO class ids
IMG_SIZE = 640             # inference size
PERSON_CONF, BALL_CONF = 0.35, 0.25
NMS_IOU = 0.5
TRACK_MAX_MISSED = 8       # analysed frames a track may be missing before removal
TRACK_MIN_GATE_PX = 50     # a player cannot jump further than max(this, box height)


class AnalysisError(Exception):
    """Readable error for the interface."""


# ---- Helpers ----------------------------------------------------------------
def yolo_available():
    """True if OpenCV, onnxruntime and the ONNX model file can be used."""
    try:
        import cv2  # noqa: F401
        import onnxruntime  # noqa: F401
    except Exception:
        return False
    return os.path.exists(MODEL_PATH) or bool(MODEL_URLS)


def _ensure_model_file():
    if os.path.exists(MODEL_PATH) and os.path.getsize(MODEL_PATH) > 1_000_000:
        return
    import urllib.request
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    last = None
    for url in MODEL_URLS:
        try:
            tmp = MODEL_PATH + ".part"
            urllib.request.urlretrieve(url, tmp)
            os.replace(tmp, MODEL_PATH)
            return
        except Exception as e:
            last = e
    raise AnalysisError(f"YOLO ONNX model not found at {MODEL_PATH} and download failed ({last}). "
                        "Put a yolov8n.onnx file there.")


class OnnxYolo:
    """Minimal YOLOv8/YOLO11 ONNX detector (COCO): returns persons and one ball."""

    def __init__(self, path):
        import onnxruntime as ort
        providers = [p for p in ("CUDAExecutionProvider",) if p in ort.get_available_providers()]
        with open(path, "rb") as f:          # bytes: safe for non-ASCII folder names
            model_bytes = f.read()
        self.session = ort.InferenceSession(model_bytes, providers=providers + ["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self.fp16 = "float16" in self.session.get_inputs()[0].type
        shape = self.session.get_inputs()[0].shape
        self.size = shape[2] if isinstance(shape[2], int) else IMG_SIZE

    def detect(self, frame):
        """Returns (persons, ball): persons = [(x1,y1,x2,y2,conf)], ball = (x1,y1,x2,y2,conf) or None."""
        import cv2
        h, w = frame.shape[:2]
        r = min(self.size / w, self.size / h)
        nw, nh = int(round(w * r)), int(round(h * r))
        img = np.full((self.size, self.size, 3), 114, dtype=np.uint8)
        px, py = (self.size - nw) // 2, (self.size - nh) // 2
        img[py:py + nh, px:px + nw] = cv2.resize(frame, (nw, nh))
        blob = img[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        if self.fp16:                              # some ONNX files are half precision
            blob = blob.astype(np.float16)
        out = self.session.run(None, {self.input_name: np.ascontiguousarray(blob)})[0][0]
        out = out.astype(np.float32)
        if out.shape[0] < out.shape[1]:          # (84, N) -> (N, 84)
            out = out.T
        boxes, scores = out[:, :4], out[:, 4:]
        persons = self._pick(boxes, scores[:, PERSON_CLS], PERSON_CONF, r, px, py, w, h)
        balls = self._pick(boxes, scores[:, BALL_CLS], BALL_CONF, r, px, py, w, h)
        ball = max(balls, key=lambda b: b[4]) if balls else None
        return persons, ball

    @staticmethod
    def _pick(boxes, conf, thr, r, px, py, w, h):
        import cv2
        keep = conf >= thr
        if not keep.any():
            return []
        b, c = boxes[keep], conf[keep]
        x1 = np.clip((b[:, 0] - b[:, 2] / 2 - px) / r, 0, w - 1)
        y1 = np.clip((b[:, 1] - b[:, 3] / 2 - py) / r, 0, h - 1)
        x2 = np.clip((b[:, 0] + b[:, 2] / 2 - px) / r, 0, w - 1)
        y2 = np.clip((b[:, 1] + b[:, 3] / 2 - py) / r, 0, h - 1)
        rects = [[float(a), float(bb), float(cc - a), float(d - bb)] for a, bb, cc, d in zip(x1, y1, x2, y2)]
        idx = np.array(cv2.dnn.NMSBoxes(rects, [float(v) for v in c], thr, NMS_IOU)).reshape(-1)
        return [(float(x1[i]), float(y1[i]), float(x2[i]), float(y2[i]), float(c[i])) for i in idx]


class CentroidTracker:
    """Very simple tracker: match each detection to the nearest existing track
    (by box centre). A track survives a few missed frames, then is removed."""

    def __init__(self, max_missed=TRACK_MAX_MISSED):
        self.tracks = {}          # id -> {"c": (x, y), "h": box height, "missed": n}
        self.next_id = 1
        self.max_missed = max_missed

    def update(self, boxes):
        """boxes: list of (x1,y1,x2,y2,conf). Returns {track_id: box}."""
        dets = [(_center(b), b) for b in boxes]
        pairs = []
        for ti, tr in self.tracks.items():
            for di, (c, b) in enumerate(dets):
                d = math.hypot(c[0] - tr["c"][0], c[1] - tr["c"][1])
                if d <= max(TRACK_MIN_GATE_PX, tr["h"]):
                    pairs.append((d, ti, di))
        pairs.sort()
        used_t, used_d, result = set(), set(), {}
        for d, ti, di in pairs:
            if ti in used_t or di in used_d:
                continue
            used_t.add(ti)
            used_d.add(di)
            c, b = dets[di]
            self.tracks[ti] = {"c": c, "h": b[3] - b[1], "missed": 0}
            result[ti] = b
        for ti in list(self.tracks):
            if ti not in used_t:
                self.tracks[ti]["missed"] += 1
                if self.tracks[ti]["missed"] > self.max_missed:
                    del self.tracks[ti]
        for di, (c, b) in enumerate(dets):
            if di not in used_d:
                self.tracks[self.next_id] = {"c": c, "h": b[3] - b[1], "missed": 0}
                result[self.next_id] = b
                self.next_id += 1
        return result


def load_model():
    try:
        import onnxruntime  # noqa: F401
    except Exception as e:
        raise AnalysisError("onnxruntime is not installed. Run: pip install onnxruntime") from e
    _ensure_model_file()
    try:
        return OnnxYolo(MODEL_PATH)
    except Exception as e:
        raise AnalysisError(f"Could not load the ONNX model: {e}") from e


def _kmh(dist_m, dt):
    return dist_m / dt * 3.6 if dt > 0 else 0.0


def _foot(box):
    x1, y1, x2, y2 = box[:4]
    return ((x1 + x2) / 2.0, y2)


def _center(box):
    x1, y1, x2, y2 = box[:4]
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


# ---- Per-player statistics --------------------------------------------------
def player_metrics(samples, eff_fps):
    """samples: list of (t_sec, x_m, y_m). Returns avg/max speed and distance."""
    if len(samples) < 2:
        return {"avg_speed_kmh": 0.0, "max_speed_kmh": 0.0, "distance_m": 0.0}

    # smooth positions a little (reduces box jitter)
    sm = [samples[0]]
    for t, x, y in samples[1:]:
        _, px, py = sm[-1]
        sm.append((t, 0.5 * px + 0.5 * x, 0.5 * py + 0.5 * y))

    dist, moving_time, max_speed = 0.0, 0.0, 0.0
    for (t0, x0, y0), (t1, x1, y1) in zip(sm, sm[1:]):
        dt = t1 - t0
        if dt <= 0 or dt > MAX_GAP_S:
            continue
        d = math.hypot(x1 - x0, y1 - y0)
        if d < MIN_MOVE_M:
            d = 0.0
        if _kmh(d, dt) > MAX_SPEED_KMH:      # unrealistic jump -> skip
            continue
        dist += d
        moving_time += dt

    # max speed over a ~0.5 s window (less noisy than frame-to-frame)
    k = max(1, int(round(0.5 * eff_fps)))
    for i in range(k, len(sm)):
        t0, x0, y0 = sm[i - k]
        t1, x1, y1 = sm[i]
        dt = t1 - t0
        if dt <= 0 or dt > MAX_GAP_S + 0.5:
            continue
        v = _kmh(math.hypot(x1 - x0, y1 - y0), dt)
        if v <= MAX_SPEED_KMH:
            max_speed = max(max_speed, v)

    avg = _kmh(dist, moving_time) if moving_time > 0 else 0.0
    return {"avg_speed_kmh": min(avg, MAX_SPEED_KMH),
            "max_speed_kmh": min(max_speed, MAX_SPEED_KMH),
            "distance_m": dist}


# ---- Ball possession and passes ---------------------------------------------
def detect_passes(possession, m_per_px):
    """possession: list of (t, owner_id, ball_x_px, ball_y_px) for frames where
    some player is close to the ball. A pass = confirmed owner changes and the
    ball travelled far enough in a short time."""
    # confirm an owner only after 2 consecutive frames (removes flicker)
    confirmed = []
    run_id, run = None, []
    for item in possession:
        if item[1] == run_id:
            run.append(item)
        else:
            run_id, run = item[1], [item]
        if len(run) == 2:
            confirmed.append(run[0])
        elif len(run) > 2:
            confirmed.append(item)

    passes, last = [], None
    for item in confirmed:
        if last is not None and item[1] != last[1]:
            gap = item[0] - last[0]
            length = math.hypot(item[2] - last[2], item[3] - last[3]) * m_per_px
            if length >= MIN_PASS_M and gap <= MAX_PASS_GAP_S:
                passes.append({"from_id": last[1], "to_id": item[1],
                               "time_s": round(item[0], 2),
                               "length_m": round(length, 1)})
        last = item
    return passes


# ---- Browser-friendly video -------------------------------------------------
def make_browser_playable(src, dst):
    """OpenCV writes mp4v, which many browsers cannot play. If ffmpeg is
    available (imageio-ffmpeg or system), convert to H.264. Returns the path
    of the best available file."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ffmpeg = None
    if not ffmpeg:
        return src
    try:
        subprocess.run([ffmpeg, "-y", "-i", src, "-vcodec", "libx264", "-pix_fmt", "yuv420p",
                        "-preset", "veryfast", "-crf", "26", "-movflags", "+faststart", dst],
                       check=True, capture_output=True, timeout=300)
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            return dst
    except Exception:
        pass
    return src


# ---- Main function ----------------------------------------------------------
def analyze_video(video_path, output_path, progress=None, frame_step=FRAME_STEP,
                  max_width=MAX_WIDTH, max_seconds=MAX_SECONDS, model=None):
    """Analyse a video. Returns a dict with statistics; writes annotated video
    to output_path. progress(fraction, text) is called while working."""
    try:
        import cv2
    except Exception as e:
        raise AnalysisError("OpenCV is not installed. Run: pip install -r requirements_ai.txt") from e

    def report(frac, text):
        if progress:
            progress(min(max(frac, 0.0), 1.0), text)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise AnalysisError("The video file could not be opened. Please upload a valid .mp4 file.")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps != fps or fps < 1 or fps > 240:
        fps = 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    if width <= 0 or height <= 0:
        cap.release()
        raise AnalysisError("The video has no readable frames.")

    scale = min(1.0, max_width / float(width))
    w, h = int(width * scale) // 2 * 2, int(height * scale) // 2 * 2
    m_per_px = PITCH_WIDTH_M / w
    frame_limit = int(max_seconds * fps)
    if total > 0:
        frame_limit = min(frame_limit, total)
    eff_fps = fps / frame_step

    report(0.0, "Loading YOLO model...")
    try:
        model = model or load_model()
    except AnalysisError:
        cap.release()
        raise
    tracker = CentroidTracker()

    tmp_dir = tempfile.mkdtemp(prefix="ai_video_")
    raw_path = os.path.join(tmp_dir, "raw.mp4")
    writer = cv2.VideoWriter(raw_path, cv2.VideoWriter_fourcc(*"mp4v"), eff_fps, (w, h))
    if not writer.isOpened():
        cap.release()
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise AnalysisError("Could not create the output video.")

    samples = {}                  # track_id -> [(t, x_m, y_m)]
    trails = {}                   # track_id -> deque of pixel points
    live_speed = {}               # track_id -> last estimated speed (km/h)
    last_sample = {}              # track_id -> (t, x_m, y_m) for live speed
    ball_path = []                # [(t, x_px, y_px)]
    possession = []               # [(t, owner_id, bx, by)]
    frames_done = frames_with_ball = 0
    idx = 0

    try:
        while idx < frame_limit:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % frame_step != 0:
                idx += 1
                continue
            if scale < 1.0:
                frame = cv2.resize(frame, (w, h))
            t = idx / fps

            try:
                person_boxes, ball_det = model.detect(frame)
            except Exception as e:
                raise AnalysisError(f"YOLO detection failed: {e}") from e
            players = tracker.update(person_boxes)
            ball = (ball_det[:4], ball_det[4]) if ball_det is not None else None

            # player positions (feet) in metres
            for pid, box in players.items():
                fx, fy = _foot(box)
                xm, ym = fx * m_per_px, fy * m_per_px
                samples.setdefault(pid, []).append((t, xm, ym))
                trails.setdefault(pid, deque(maxlen=20)).append((int(fx), int(fy)))
                prev = last_sample.get(pid)
                if prev and 0 < t - prev[0] <= MAX_GAP_S:
                    v = _kmh(math.hypot(xm - prev[1], ym - prev[2]), t - prev[0])
                    if v <= MAX_SPEED_KMH:
                        live_speed[pid] = 0.6 * live_speed.get(pid, v) + 0.4 * v
                last_sample[pid] = (t, xm, ym)

            # ball and possession
            if ball is not None:
                frames_with_ball += 1
                bx, by = _center(ball[0])
                ball_path.append((t, bx, by))
                best, best_d = None, None
                for pid, box in players.items():
                    fx, fy = _foot(box)
                    d = math.hypot(bx - fx, by - fy)
                    limit = POSSESSION_FACTOR * max(box[3] - box[1], 1.0)
                    if d <= limit and (best_d is None or d < best_d):
                        best, best_d = pid, d
                if best is not None:
                    possession.append((t, best, bx, by))

            # drawing
            for pid, box in players.items():
                x1, y1, x2, y2 = [int(v) for v in box[:4]]
                cv2.rectangle(frame, (x1, y1), (x2, y2), (80, 200, 120), 2)
                label = f"ID {pid}"
                if pid in live_speed:
                    label += f"  {live_speed[pid]:.1f} km/h"
                cv2.putText(frame, label, (x1, max(14, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(frame, label, (x1, max(14, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, (30, 120, 60), 1, cv2.LINE_AA)
                pts = list(trails[pid])
                for a, b in zip(pts, pts[1:]):
                    cv2.line(frame, a, b, (0, 200, 255), 2)
            if ball is not None:
                bx1, by1, bx2, by2 = [int(v) for v in ball[0]]
                cv2.rectangle(frame, (bx1, by1), (bx2, by2), (0, 0, 255), 2)
                cv2.circle(frame, (int((bx1 + bx2) / 2), int((by1 + by2) / 2)), 3, (0, 0, 255), -1)
                cv2.putText(frame, "ball", (bx1, max(12, by1 - 4)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.45, (0, 0, 255), 1, cv2.LINE_AA)

            writer.write(frame)
            frames_done += 1
            idx += 1
            if frames_done % 5 == 0:
                report(0.05 + 0.85 * idx / max(frame_limit, 1),
                       f"Analysing frame {idx} of {frame_limit}")
    finally:
        cap.release()
        writer.release()

    if frames_done < 3:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise AnalysisError("The video is too short or unreadable (need at least a few frames).")

    report(0.92, "Calculating statistics...")
    players_out = []
    for pid, sm in samples.items():
        if len(sm) < MIN_TRACK_FRAMES:
            continue
        m = player_metrics(sm, eff_fps)
        xs = [p[1] for p in sm]
        ys = [p[2] for p in sm]
        players_out.append({
            "track_id": pid,
            "avg_speed_kmh": round(m["avg_speed_kmh"], 2),
            "max_speed_kmh": round(m["max_speed_kmh"], 2),
            "distance_m": round(m["distance_m"], 1),
            "frames_tracked": len(sm),
            "mean_x_m": round(float(np.mean(xs)), 1),
            "mean_y_m": round(float(np.mean(ys)), 1),
        })
    players_out.sort(key=lambda p: p["track_id"])

    valid_ids = {p["track_id"] for p in players_out}
    possession = [p for p in possession if p[1] in valid_ids]
    passes = detect_passes(possession, m_per_px)
    lengths = [p["length_m"] for p in passes]

    ball_travel = 0.0
    for a, b in zip(ball_path, ball_path[1:]):
        if 0 < b[0] - a[0] <= MAX_GAP_S:
            ball_travel += math.hypot(b[1] - a[1], b[2] - a[2]) * m_per_px

    xs_all = [p["mean_x_m"] for p in players_out]
    ys_all = [p["mean_y_m"] for p in players_out]
    n_pl = len(players_out)
    summary = {
        "duration_seconds": round(frames_done * frame_step / fps, 2),
        "frames_analyzed": frames_done,
        "players_detected": n_pl,
        "passes_detected": len(passes),
        "avg_speed_kmh": round(float(np.mean([p["avg_speed_kmh"] for p in players_out])), 2) if n_pl else 0.0,
        "max_speed_kmh": round(max([p["max_speed_kmh"] for p in players_out], default=0.0), 2),
        "total_distance_m": round(sum(p["distance_m"] for p in players_out), 1),
        "average_pass_length_m": round(float(np.mean(lengths)), 1) if lengths else 0.0,
        "longest_pass_m": round(max(lengths), 1) if lengths else 0.0,
        "ball_detected_ratio": round(frames_with_ball / frames_done, 2),
        "ball_travel_m": round(ball_travel, 1),
        "spread_x_m": round(float(np.std(xs_all)), 1) if n_pl > 1 else 0.0,
        "spread_y_m": round(float(np.std(ys_all)), 1) if n_pl > 1 else 0.0,
        "frame_width_m": PITCH_WIDTH_M,
        "players": players_out,
        "passes": passes,
    }

    report(0.95, "Preparing the processed video...")
    final_path = make_browser_playable(raw_path, os.path.join(tmp_dir, "h264.mp4"))
    try:
        shutil.copyfile(final_path, output_path)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    report(1.0, "Done")
    return summary
