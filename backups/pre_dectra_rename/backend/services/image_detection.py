"""
VARSA Shield AI — Image Copyright Detection Service
Multi-Modal Visual Forensic Engine:
1. 2D Discrete Cosine Transform Perceptual Hashing (pHash)
2. Difference Hashing (dHash) & Average Hashing (aHash)
3. HSV Color Histogram Correlation
4. ORB (Oriented FAST and Rotated BRIEF) Feature Keypoint Matching
5. Resizing, Compression, and Rotation Tolerance
"""
import io
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import numpy as np
from PIL import Image
import scipy.fftpack as fftpack

try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False


class ImageSimilarityEngine:
    @staticmethod
    def _to_grayscale_array(img: Image.Image, size: Tuple[int, int]) -> np.ndarray:
        """Resize and convert image to grayscale float32 array."""
        return np.array(img.convert("L").resize(size, Image.Resampling.LANCZOS), dtype=np.float32)

    @classmethod
    def compute_phash(cls, img: Image.Image, hash_size: int = 8, highfreq_factor: int = 4) -> str:
        """
        2D Discrete Cosine Transform (DCT) Perceptual Hash.
        Resistant to compression, scaling, watermarks, and gamma shifts.
        """
        img_size = hash_size * highfreq_factor  # 32x32
        pixels = cls._to_grayscale_array(img, (img_size, img_size))

        # 2D DCT
        dct = fftpack.dct(fftpack.dct(pixels, axis=0, norm='ortho'), axis=1, norm='ortho')
        # Extract low frequencies (top-left 8x8)
        dct_lowfreq = dct[:hash_size, :hash_size]

        # Median value excluding DC component [0, 0]
        med = np.median(dct_lowfreq.flatten()[1:])
        diff = dct_lowfreq > med

        return cls._bool_array_to_hex(diff.flatten())

    @classmethod
    def compute_dhash(cls, img: Image.Image, hash_size: int = 8) -> str:
        """Difference hash based on adjacent horizontal luminance gradients."""
        pixels = cls._to_grayscale_array(img, (hash_size + 1, hash_size))
        diff = pixels[:, 1:] > pixels[:, :-1]
        return cls._bool_array_to_hex(diff.flatten())

    @classmethod
    def compute_ahash(cls, img: Image.Image, hash_size: int = 8) -> str:
        """Average hash based on mean intensity comparison."""
        pixels = cls._to_grayscale_array(img, (hash_size, hash_size))
        avg = np.mean(pixels)
        diff = pixels > avg
        return cls._bool_array_to_hex(diff.flatten())

    @staticmethod
    def _bool_array_to_hex(arr: np.ndarray) -> str:
        """Pack boolean bit array into 16-character hexadecimal string."""
        bit_string = "".join(["1" if b else "0" for b in arr])
        return hex(int(bit_string, 2))[2:].zfill(16)

    @staticmethod
    def hamming_distance(hex1: str, hex2: str) -> int:
        """Bitwise Hamming distance between two 64-bit hex strings."""
        try:
            val1 = int(hex1, 16)
            val2 = int(hex2, 16)
            xor_val = val1 ^ val2
            return bin(xor_val).count("1")
        except Exception:
            return 64

    @classmethod
    def generate_fingerprints_from_path(cls, file_path: str) -> Dict[str, str]:
        """Generate perceptual hashes for an image file."""
        with Image.open(file_path) as img:
            return {
                "phash": cls.compute_phash(img),
                "dhash": cls.compute_dhash(img),
                "ahash": cls.compute_ahash(img)
            }

    @classmethod
    def generate_fingerprints_from_bytes(cls, img_bytes: bytes) -> Dict[str, str]:
        """Generate perceptual hashes from raw bytes."""
        with Image.open(io.BytesIO(img_bytes)) as img:
            return {
                "phash": cls.compute_phash(img),
                "dhash": cls.compute_dhash(img),
                "ahash": cls.compute_ahash(img)
            }

    @classmethod
    def compute_color_histogram_similarity(cls, bytes_a: bytes, bytes_b: bytes) -> float:
        """Compute correlation on HSV color histograms."""
        if not HAS_OPENCV:
            return 0.0
        try:
            arr_a = np.frombuffer(bytes_a, dtype=np.uint8)
            arr_b = np.frombuffer(bytes_b, dtype=np.uint8)
            img_a = cv2.imdecode(arr_a, cv2.IMREAD_COLOR)
            img_b = cv2.imdecode(arr_b, cv2.IMREAD_COLOR)

            if img_a is None or img_b is None:
                return 0.0

            hsv_a = cv2.cvtColor(img_a, cv2.COLOR_BGR2HSV)
            hsv_b = cv2.cvtColor(img_b, cv2.COLOR_BGR2HSV)

            hist_a = cv2.calcHist([hsv_a], [0, 1], None, [50, 60], [0, 180, 0, 256])
            hist_b = cv2.calcHist([hsv_b], [0, 1], None, [50, 60], [0, 180, 0, 256])

            cv2.normalize(hist_a, hist_a, 0, 1, cv2.NORM_MINMAX)
            cv2.normalize(hist_b, hist_b, 0, 1, cv2.NORM_MINMAX)

            correlation = float(cv2.compareHist(hist_a, hist_b, cv2.HISTCMP_CORREL))
            return max(0.0, round(correlation * 100.0, 2))
        except Exception:
            return 0.0

    @classmethod
    def compute_orb_feature_matches(cls, bytes_a: bytes, bytes_b: bytes) -> Tuple[int, float]:
        """
        ORB feature keypoint matching for transformed/cropped variant detection.
        """
        if not HAS_OPENCV:
            return 0, 0.0
        try:
            arr_a = np.frombuffer(bytes_a, dtype=np.uint8)
            arr_b = np.frombuffer(bytes_b, dtype=np.uint8)
            img_a = cv2.imdecode(arr_a, cv2.IMREAD_GRAYSCALE)
            img_b = cv2.imdecode(arr_b, cv2.IMREAD_GRAYSCALE)

            if img_a is None or img_b is None:
                return 0, 0.0

            orb = cv2.ORB_create(nfeatures=500)
            kp_a, des_a = orb.detectAndCompute(img_a, None)
            kp_b, des_b = orb.detectAndCompute(img_b, None)

            if des_a is None or des_b is None or len(des_a) < 10 or len(des_b) < 10:
                return 0, 0.0

            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des_a, des_b)

            good_matches = [m for m in matches if m.distance < 45]
            num_good = len(good_matches)
            match_ratio = min(100.0, (num_good / 30.0) * 100.0)

            return num_good, round(match_ratio, 2)
        except Exception:
            return 0, 0.0

    @classmethod
    def compare_images(
        cls,
        target_path_or_bytes,
        ref_path_or_bytes,
        target_phash: Optional[str] = None,
        ref_phash: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Multi-modal image comparison combining perceptual hashes,
        color correlation, and feature descriptors.
        """
        # Load bytes
        if isinstance(target_path_or_bytes, (str, Path)):
            with open(target_path_or_bytes, 'rb') as f:
                target_bytes = f.read()
        else:
            target_bytes = target_path_or_bytes

        if isinstance(ref_path_or_bytes, (str, Path)):
            with open(ref_path_or_bytes, 'rb') as f:
                ref_bytes = f.read()
        else:
            ref_bytes = ref_path_or_bytes

        # Compute hashes if not provided
        if not target_phash:
            t_fps = cls.generate_fingerprints_from_bytes(target_bytes)
            target_phash = t_fps["phash"]
        if not ref_phash:
            r_fps = cls.generate_fingerprints_from_bytes(ref_bytes)
            ref_phash = r_fps["phash"]

        # 1. pHash Hamming Distance (0..64)
        phash_dist = cls.hamming_distance(target_phash, ref_phash)
        phash_score = max(0.0, (1.0 - (phash_dist / 64.0)) * 100.0)

        # 2. HSV Color Histogram
        color_score = cls.compute_color_histogram_similarity(target_bytes, ref_bytes)

        # 3. ORB Features
        orb_good, orb_score = cls.compute_orb_feature_matches(target_bytes, ref_bytes)

        # Weighted composite score
        # Bitwise pHash Hamming distance is the primary metric for perceptual identity:
        # 0-6 bits: Identical or compressed/resized copy
        # 7-12 bits: High visual similarity / derivative
        # >15 bits: Substantially distinct imagery
        if phash_dist <= 6:
            composite = max(85.0, 100.0 - (phash_dist * 2.5))
        elif phash_dist <= 12:
            base_sim = (1.0 - (phash_dist / 64.0)) * 100.0
            composite = max(base_sim * 0.85, 0.60 * phash_score + 0.20 * color_score + 0.20 * orb_score)
        else:
            composite = 0.50 * phash_score + 0.25 * color_score + 0.25 * orb_score

        final_score = round(min(100.0, max(0.0, composite)), 2)

        # Risk classification
        if final_score >= 80.0 or phash_dist <= 8:
            risk_level = "high"
            match_type = "perceptual_duplicate" if phash_dist <= 5 else "high_similarity"
        elif final_score >= 45.0 or phash_dist <= 16:
            risk_level = "medium"
            match_type = "partial_derivative"
        elif final_score >= 20.0:
            risk_level = "low"
            match_type = "low_similarity"
        else:
            risk_level = "none"
            match_type = "no_match"

        return {
            "similarity_score": final_score,
            "risk_level": risk_level,
            "match_type": match_type,
            "phash_distance": phash_dist,
            "phash_score": round(phash_score, 2),
            "color_score": color_score,
            "orb_matches": orb_good,
            "orb_score": orb_score
        }
