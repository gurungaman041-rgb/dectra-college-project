import io
import cv2
import numpy as np
from PIL import Image
import scipy.fftpack as fftpack
from typing import Dict, Any, Tuple
from app.core.config import settings

class ImageCopyrightDetector:
    @staticmethod
    def _to_grayscale_array(img: Image.Image, size: Tuple[int, int]) -> np.ndarray:
        return np.array(img.convert("L").resize(size, Image.Resampling.LANCZOS), dtype=np.float32)

    @classmethod
    def compute_phash(cls, img: Image.Image, hash_size: int = 8, highfreq_factor: int = 4) -> str:
        """
        Discrete Cosine Transform (DCT) Perceptual Hash.
        Resistant to compression, scaling, watermarks, and gamma shifts.
        """
        img_size = hash_size * highfreq_factor # 32x32
        pixels = cls._to_grayscale_array(img, (img_size, img_size))
        
        # 2D DCT
        dct = fftpack.dct(fftpack.dct(pixels, axis=0, norm='ortho'), axis=1, norm='ortho')
        # Extract low frequencies (top-left hash_size x hash_size)
        dct_lowfreq = dct[:hash_size, :hash_size]
        
        # Median value excluding DC component [0, 0]
        med = np.median(dct_lowfreq.flatten()[1:])
        diff = dct_lowfreq > med
        
        # Convert bool array to 64-bit hex string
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
        # Pack 64 boolean bits into 16-character hexadecimal string
        bit_string = "".join(["1" if b else "0" for b in arr])
        hex_val = hex(int(bit_string, 2))[2:].zfill(16)
        return hex_val

    @staticmethod
    def hamming_distance(hex1: str, hex2: str) -> int:
        """Calculate bitwise Hamming distance between two 64-bit hex strings."""
        try:
            val1 = int(hex1, 16)
            val2 = int(hex2, 16)
            xor_val = val1 ^ val2
            return bin(xor_val).count("1")
        except Exception:
            return 64

    @classmethod
    def generate_all_fingerprints(cls, image_bytes: bytes) -> Dict[str, str]:
        """Generate full suite of perceptual fingerprints."""
        img = Image.open(io.BytesIO(image_bytes))
        return {
            "phash": cls.compute_phash(img),
            "dhash": cls.compute_dhash(img),
            "ahash": cls.compute_ahash(img)
        }

    @classmethod
    def compute_color_histogram_similarity(cls, bytes_a: bytes, bytes_b: bytes) -> float:
        """Compute Bhattacharyya distance / correlation on HSV color histograms."""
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
        ORB (Oriented FAST and Rotated BRIEF) feature matching.
        Detects cropped, rotated, scaled, or filtered copies.
        """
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

            # BFMatcher with Hamming distance for binary descriptors
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des_a, des_b)

            # Sort matches by distance
            good_matches = [m for m in matches if m.distance < 45]
            num_good = len(good_matches)
            
            # Confidence ratio
            match_ratio = min(100.0, (num_good / 30.0) * 100.0)
            return num_good, round(match_ratio, 2)
        except Exception:
            return 0, 0.0

    @classmethod
    def compare_images(
        cls, 
        target_bytes: bytes, 
        ref_bytes: bytes, 
        target_phash: str, 
        ref_phash: str
    ) -> Dict[str, Any]:
        """
        Multi-modal image comparison combining perceptual hashes, 
        color correlation, and feature descriptors.
        """
        phash_dist = cls.hamming_distance(target_phash, ref_phash)
        phash_similarity = max(0.0, round((1.0 - (phash_dist / 64.0)) * 100.0, 2))

        # Color and Feature inspection
        color_sim = cls.compute_color_histogram_similarity(target_bytes, ref_bytes)
        num_orb_matches, orb_score = cls.compute_orb_feature_matches(target_bytes, ref_bytes)

        # Composite score
        # If pHash is very close (dist <= 6), it's virtually an exact or compressed copy
        if phash_dist <= 6:
            overall_score = float(max(90.0, phash_similarity))
            risk_level = "high"
            method_desc = f"Perceptual pHash Match (Hamming distance: {phash_dist}/64)"
        elif phash_dist <= settings.IMAGE_PHASH_MAX_HAMMING:
            overall_score = float(max(70.0, 0.7 * phash_similarity + 0.3 * color_sim))
            risk_level = "high" if overall_score >= 75.0 else "medium"
            method_desc = f"Moderate Perceptual Hash Alignment (Hamming: {phash_dist})"
        elif num_orb_matches >= settings.IMAGE_FEATURE_MIN_MATCHES:
            overall_score = float(max(65.0, orb_score))
            risk_level = "medium"
            method_desc = f"ORB Keypoint Feature Alignment ({num_orb_matches} matched features)"
        else:
            overall_score = float(max(0.0, 0.6 * phash_similarity + 0.4 * color_sim))
            risk_level = "low"
            method_desc = "No significant perceptual or feature overlap"

        overall_score = round(min(100.0, max(0.0, overall_score)), 2)

        return {
            "overall_similarity_score": overall_score,
            "risk_level": risk_level,
            "hamming_distance": phash_dist,
            "phash_similarity": phash_similarity,
            "color_similarity": color_sim,
            "orb_matches_count": num_orb_matches,
            "detection_method": method_desc
        }
