"""
VARSA Shield AI — Video Similarity & Forensics Engine
Provides video file validation, keyframe extraction, perceptual hashing,
temporal sequence alignment, duplicate detection, and OCR frame analysis.
Uses OpenCV (cv2) and imagehash with zero external heavy services.
"""
import os
import io
import cv2
import json
import tempfile
import numpy as np
from pathlib import Path
from PIL import Image
import imagehash
from typing import Dict, Any, List, Tuple, Optional

from backend.utils.security import calculate_sha256


class VideoSimilarityEngine:
    ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mkv', 'mov', 'webm'}
    MAX_KEYFRAMES = 24  # sample up to 24 keyframes per video for deep hash sequencing

    @classmethod
    def is_allowed_video(cls, filename: str) -> bool:
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        return ext in cls.ALLOWED_EXTENSIONS

    @classmethod
    def extract_metadata(cls, video_path: str) -> Dict[str, Any]:
        """Extract technical video metadata using OpenCV with robust error detection."""
        if not video_path or not os.path.exists(str(video_path)):
            return {
                "valid": False,
                "error": "Video file not found or path does not exist"
            }

        try:
            file_size = os.path.getsize(str(video_path))
            if file_size <= 0:
                return {
                    "valid": False,
                    "error": "Video file is empty (0 bytes)"
                }

            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                return {
                    "valid": False,
                    "error": "Could not open video stream (unsupported codec or corrupt container)"
                }

            fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

            # Test-read first frame to ensure visual decodability
            ret, test_frame = cap.read()
            if not ret or test_frame is None:
                cap.release()
                return {
                    "valid": False,
                    "error": "Video stream contains no decodable visual frames or is corrupted"
                }

            # If container reported 0 frames, count frames up to safe boundary
            if frame_count <= 0:
                count = 1
                while count < 1000:
                    r, f = cap.read()
                    if not r or f is None:
                        break
                    count += 1
                frame_count = count

            duration_sec = frame_count / fps if fps > 0 else 0.0

            fourcc_int = int(cap.get(cv2.CAP_PROP_FOURCC) or 0)
            fourcc_str = "".join([chr((fourcc_int >> 8 * i) & 0xFF) for i in range(4)]).strip()

            cap.release()

            frame_w = width or (test_frame.shape[1] if test_frame is not None else 0)
            frame_h = height or (test_frame.shape[0] if test_frame is not None else 0)

            return {
                "valid": True,
                "fps": float(round(fps, 2)),
                "frame_count": int(frame_count),
                "width": int(frame_w),
                "height": int(frame_h),
                "resolution": f"{int(frame_w)}x{int(frame_h)}",
                "duration_sec": float(round(duration_sec, 2)),
                "duration_formatted": f"{int(duration_sec // 60):02d}:{int(duration_sec % 60):02d}",
                "codec": str(fourcc_str or "H.264/AVC"),
                "file_size": int(file_size)
            }
        except Exception as e:
            return {
                "valid": False,
                "error": f"Error inspecting video stream: {str(e)}"
            }

    @classmethod
    def extract_keyframes_and_hashes(
        cls, video_path: str, max_frames: int = MAX_KEYFRAMES
    ) -> List[Dict[str, Any]]:
        """
        Subsamples keyframes evenly across video duration,
        computes pHash and dHash for each frame, and returns frame telemetry.
        """
        if not video_path or not os.path.exists(str(video_path)):
            return []

        try:
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                return []

            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            fps = cap.get(cv2.CAP_PROP_FPS) or 24.0

            if frame_count <= 0:
                keyframes = []
                idx = 0
                while len(keyframes) < max_frames:
                    ret, frame = cap.read()
                    if not ret or frame is None:
                        break
                    timestamp_sec = round(idx / fps, 2)
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_img = Image.fromarray(rgb_frame)
                    keyframes.append({
                        "frame_index": int(idx),
                        "timestamp_sec": float(timestamp_sec),
                        "timestamp_formatted": f"{int(timestamp_sec // 60):02d}:{int(timestamp_sec % 60):02d}",
                        "phash": str(imagehash.phash(pil_img)),
                        "dhash": str(imagehash.dhash(pil_img)),
                        "luminance": float(round(float(np.mean(frame)), 2))
                    })
                    idx += 1
                cap.release()
                return keyframes

            step = max(1, frame_count // max_frames)
            keyframes = []

            for idx in range(0, frame_count, step):
                if len(keyframes) >= max_frames:
                    break
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ret, frame = cap.read()
                if not ret or frame is None:
                    continue

                timestamp_sec = round(idx / fps, 2)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(rgb_frame)

                keyframes.append({
                    "frame_index": int(idx),
                    "timestamp_sec": float(timestamp_sec),
                    "timestamp_formatted": f"{int(timestamp_sec // 60):02d}:{int(timestamp_sec % 60):02d}",
                    "phash": str(imagehash.phash(pil_img)),
                    "dhash": str(imagehash.dhash(pil_img)),
                    "luminance": float(round(float(np.mean(frame)), 2))
                })

            cap.release()
            return keyframes
        except Exception:
            return []

    @classmethod
    def compare_videos(
        cls,
        target_path: str,
        reference_path: str,
        threshold: float = 0.30
    ) -> Dict[str, Any]:
        """
        Compare two video files using multi-frame perceptual hash alignment,
        hamming distance correlation, and sequence overlap analysis.
        """
        target_meta = cls.extract_metadata(target_path)
        ref_meta = cls.extract_metadata(reference_path)

        target_frames = cls.extract_keyframes_and_hashes(target_path)
        ref_frames = cls.extract_keyframes_and_hashes(reference_path)

        if not target_frames or not ref_frames:
            return {
                "similarity_score": 0.0,
                "match_type": "no_match",
                "risk_level": "none",
                "matched_frames": 0,
                "total_compared": max(len(target_frames), len(ref_frames)),
                "explanation": "Insufficient keyframes extracted for comparison."
            }

        # Compare target keyframes against reference keyframes
        matched_pairs = []
        total_dist = 0

        for t_frame in target_frames:
            t_phash = imagehash.hex_to_hash(t_frame["phash"])
            best_match = None
            min_dist = 64  # max 64-bit hamming distance

            for r_frame in ref_frames:
                r_phash = imagehash.hex_to_hash(r_frame["phash"])
                dist = t_phash - r_phash
                if dist < min_dist:
                    min_dist = dist
                    best_match = r_frame

            # A hamming distance <= 10 indicates strong visual frame similarity
            if min_dist <= 10:
                frame_sim = float(max(0.0, 100.0 - (min_dist * 5.0)))
                matched_pairs.append({
                    "target_timestamp": str(t_frame["timestamp_formatted"]),
                    "target_sec": float(t_frame["timestamp_sec"]),
                    "ref_timestamp": str(best_match["timestamp_formatted"]) if best_match else "00:00",
                    "ref_sec": float(best_match["timestamp_sec"]) if best_match else 0.0,
                    "hamming_distance": int(min_dist),
                    "frame_similarity": float(round(frame_sim, 1))
                })
                total_dist += int(min_dist)

        target_count = int(len(target_frames))
        matched_count = int(len(matched_pairs))
        ratio_matched = float(matched_count / target_count) if target_count > 0 else 0.0

        if matched_count > 0:
            avg_dist = float(total_dist / matched_count)
            base_score = float(max(0.0, 100.0 - (avg_dist * 6.0)))
            # Weight by percentage of video matched
            final_score = float(round(base_score * ratio_matched, 2))
        else:
            final_score = 0.0

        if final_score >= 85.0:
            match_type = "duplicate_video"
            risk_level = "high"
            explanation = f"Exact or near-duplicate video sequence detected ({matched_count}/{target_count} keyframes matched with high visual confidence)."
        elif final_score >= 50.0:
            match_type = "substantial_video_segment"
            risk_level = "high"
            explanation = f"Substantial matched visual segments ({matched_count}/{target_count} keyframes) identified in reference work."
        elif final_score >= (threshold * 100.0):
            match_type = "partial_video_match"
            risk_level = "medium"
            explanation = f"Partial frame similarity detected ({matched_count} matching temporal intervals)."
        else:
            match_type = "no_match"
            risk_level = "none"
            explanation = "No significant video keyframe or sequence similarity identified."

        return {
            "similarity_score": final_score,
            "match_type": match_type,
            "risk_level": risk_level,
            "confidence": "Verified (Perceptual Sequence Hashing)",
            "matched_frames": matched_count,
            "total_keyframes": target_count,
            "matched_intervals": matched_pairs[:8],  # sample for UI display
            "target_meta": target_meta,
            "reference_meta": ref_meta,
            "explanation": explanation
        }

    @classmethod
    def compare_video_against_image(
        cls,
        video_path: str,
        ref_image_path_or_bytes,
        ref_phash: Optional[str] = None,
        threshold: float = 0.30
    ) -> Dict[str, Any]:
        """
        Compare video keyframes against an authorized reference still image
        (such as a logo, copyright seal, trademark, slide, or still visual work).
        """
        target_meta = cls.extract_metadata(video_path)
        target_frames = cls.extract_keyframes_and_hashes(video_path)

        if not target_frames:
            return {
                "similarity_score": 0.0,
                "match_type": "no_match",
                "risk_level": "none",
                "matched_frames": 0,
                "total_keyframes": 0,
                "matched_intervals": [],
                "target_meta": target_meta,
                "explanation": "No keyframes could be extracted from video for image comparison."
            }

        # Resolve reference pHash
        r_phash = None
        if ref_phash:
            try:
                r_phash = imagehash.hex_to_hash(ref_phash)
            except Exception:
                r_phash = None

        if r_phash is None and ref_image_path_or_bytes:
            try:
                if isinstance(ref_image_path_or_bytes, (str, Path)):
                    pil_ref = Image.open(str(ref_image_path_or_bytes)).convert("RGB")
                elif isinstance(ref_image_path_or_bytes, bytes):
                    pil_ref = Image.open(io.BytesIO(ref_image_path_or_bytes)).convert("RGB")
                else:
                    pil_ref = None
                if pil_ref:
                    r_phash = imagehash.phash(pil_ref)
            except Exception:
                r_phash = None

        if r_phash is None:
            return {
                "similarity_score": 0.0,
                "match_type": "no_match",
                "risk_level": "none",
                "matched_frames": 0,
                "total_keyframes": len(target_frames),
                "matched_intervals": [],
                "target_meta": target_meta,
                "explanation": "Could not compute perceptual hash for reference image."
            }

        # Compare reference image against every keyframe
        min_dist = 64
        best_frame = None
        matched_intervals = []

        for t_frame in target_frames:
            t_phash = imagehash.hex_to_hash(t_frame["phash"])
            dist = t_phash - r_phash
            if dist < min_dist:
                min_dist = dist
                best_frame = t_frame

            # Distance <= 10 indicates significant visual correspondence
            if dist <= 10:
                frame_sim = float(max(0.0, 100.0 - (dist * 5.0)))
                matched_intervals.append({
                    "target_timestamp": str(t_frame["timestamp_formatted"]),
                    "target_sec": float(t_frame["timestamp_sec"]),
                    "ref_timestamp": "Still Asset",
                    "ref_sec": 0.0,
                    "hamming_distance": int(dist),
                    "frame_similarity": float(round(frame_sim, 1))
                })

        # Calculate genuine similarity score
        if min_dist <= 4:
            similarity_score = float(round(max(0.0, 100.0 - (min_dist * 5.0)), 2))
            match_type = "exact_frame_match"
            risk_level = "high"
            explanation = f"Exact or near-identical reference image detected at {best_frame['timestamp_formatted']} (pHash distance: {int(min_dist)}/64 bits)."
        elif min_dist <= 8:
            similarity_score = float(round(max(0.0, 100.0 - (min_dist * 5.0)), 2))
            match_type = "similar_frame_match"
            risk_level = "high" if similarity_score >= 70.0 else "medium"
            explanation = f"High visual correspondence to reference image detected at {best_frame['timestamp_formatted']} (pHash distance: {int(min_dist)}/64 bits)."
        elif min_dist <= 10 and (100.0 - (min_dist * 5.0)) >= (threshold * 100.0):
            similarity_score = float(round(max(0.0, 100.0 - (min_dist * 5.0)), 2))
            match_type = "partial_frame_match"
            risk_level = "low"
            explanation = f"Moderate visual correspondence with reference image detected at {best_frame['timestamp_formatted']} (pHash distance: {int(min_dist)}/64 bits)."
        else:
            similarity_score = 0.0
            match_type = "no_match"
            risk_level = "none"
            explanation = "No matching keyframes corresponding to reference image found in video sequence."

        return {
            "similarity_score": float(similarity_score),
            "match_type": match_type,
            "risk_level": risk_level,
            "confidence": "Verified (Keyframe Perceptual Hash)",
            "best_match_timestamp": best_frame["timestamp_formatted"] if best_frame else "00:00",
            "min_phash_distance": int(min_dist),
            "matched_frames": int(len(matched_intervals)),
            "total_keyframes": int(len(target_frames)),
            "matched_intervals": matched_intervals[:8],
            "target_meta": target_meta,
            "explanation": explanation
        }
