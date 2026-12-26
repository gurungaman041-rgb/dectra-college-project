"""
VARSA Shield AI — Text Copyright Detection Service
Combines Lexical Alignment, N-Gram Shingling, TF-IDF Cosine Similarity, and Sentence Matching.
"""
import re
import difflib
from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class TextSimilarityEngine:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            sublinear_tf=True
        )

    @staticmethod
    def normalize_text(text: str) -> str:
        """Clean and normalize text for invariant matching."""
        if not text:
            return ""
        # Normalize whitespace and strip invisible unicode
        text = re.sub(r'[\r\n\t]+', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    @staticmethod
    def extract_paragraphs(text: str, min_length: int = 30) -> List[str]:
        """Split text into coherent paragraphs or logical blocks."""
        raw_chunks = re.split(r'\n\s*\n', text)
        paragraphs = []
        for chunk in raw_chunks:
            cleaned = " ".join(chunk.split())
            if len(cleaned) >= min_length:
                paragraphs.append(cleaned)

        if not paragraphs and len(text.strip()) >= min_length:
            sentences = re.split(r'(?<=[.!?])\s+', text.strip())
            current = []
            for s in sentences:
                current.append(s)
                if sum(len(x) for x in current) > 120:
                    paragraphs.append(" ".join(current))
                    current = []
            if current:
                paragraphs.append(" ".join(current))

        return paragraphs if paragraphs else ([text.strip()] if text.strip() else [])

    @staticmethod
    def extract_sentences(text: str) -> List[str]:
        """Split text into sentences for sentence-level matching."""
        raw_sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        return [s.strip() for s in raw_sentences if len(s.strip()) > 15]

    @staticmethod
    def get_k_shingles(text: str, k: int = 4) -> set:
        """Generate word-level k-shingles for Jaccard containment."""
        words = re.findall(r'\b\w+\b', text.lower())
        if len(words) < k:
            return set([" ".join(words)]) if words else set()
        return set([" ".join(words[i:i + k]) for i in range(len(words) - k + 1)])

    @classmethod
    def jaccard_similarity(cls, set_a: set, set_b: set) -> float:
        """Calculate Jaccard similarity percentage between two shingle sets."""
        if not set_a or not set_b:
            return 0.0
        intersection = len(set_a.intersection(set_b))
        union = len(set_a.union(set_b))
        return (intersection / union) * 100.0 if union > 0 else 0.0

    @staticmethod
    def lexical_alignment_score(text_a: str, text_b: str) -> float:
        """Ratcliff-Obershelp sequence matching ratio percentage."""
        matcher = difflib.SequenceMatcher(None, text_a.lower(), text_b.lower())
        return matcher.ratio() * 100.0

    def compute_tfidf_similarity(self, text_a: str, text_b: str) -> float:
        """Calculate document-wide TF-IDF cosine similarity percentage."""
        try:
            tfidf_matrix = self.vectorizer.fit_transform([text_a, text_b])
            sim = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]) * 100.0
            return max(0.0, min(100.0, sim))
        except Exception:
            return 0.0

    @staticmethod
    def compute_token_containment(text_a: str, text_b: str) -> float:
        """Compute maximum token overlap / containment ratio between two texts."""
        words_a = set(re.findall(r'\b\w+\b', text_a.lower()))
        words_b = set(re.findall(r'\b\w+\b', text_b.lower()))
        if not words_a or not words_b:
            return 0.0
        # Stopword filter for token overlap
        stopwords = {'the', 'a', 'an', 'and', 'or', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were'}
        content_a = words_a - stopwords
        content_b = words_b - stopwords
        if not content_a or not content_b:
            content_a, content_b = words_a, words_b
        intersection = len(content_a.intersection(content_b))
        min_len = min(len(content_a), len(content_b))
        return (intersection / min_len) * 100.0 if min_len > 0 else 0.0

    def compare_documents(self, target_text: str, reference_text: str, threshold: float = 0.25) -> Dict[str, Any]:
        """
        Deep hybrid comparison between target document and reference document.
        Returns composite similarity score, risk level, and segment matches.
        """
        target_norm = self.normalize_text(target_text)
        ref_norm = self.normalize_text(reference_text)

        if not target_norm or not ref_norm:
            return {
                "similarity_score": 0.0,
                "risk_level": "none",
                "match_type": "none",
                "tfidf_score": 0.0,
                "jaccard_score": 0.0,
                "segments": []
            }

        # 1. Exact match check
        if target_norm.lower() == ref_norm.lower():
            return {
                "similarity_score": 100.0,
                "risk_level": "high",
                "match_type": "exact",
                "tfidf_score": 100.0,
                "jaccard_score": 100.0,
                "segments": [{
                    "target_excerpt": target_norm[:500],
                    "reference_excerpt": ref_norm[:500],
                    "similarity_score": 100.0,
                    "method": "Exact Match"
                }]
            }

        # 2. Document-wide TF-IDF Cosine Similarity
        tfidf_score = self.compute_tfidf_similarity(target_text, reference_text)

        # 3. Document-wide Lexical Shingling & Token Containment
        target_shingles = self.get_k_shingles(target_text, k=4)
        ref_shingles = self.get_k_shingles(reference_text, k=4)
        jaccard_score = self.jaccard_similarity(target_shingles, ref_shingles)
        token_overlap = self.compute_token_containment(target_text, reference_text)

        # 4. Paragraph & Sentence-level matching
        target_paras = self.extract_paragraphs(target_text)
        ref_paras = self.extract_paragraphs(reference_text)

        matched_segments = []
        max_segment_score = 0.0

        threshold_pct = threshold * 100.0

        for t_idx, t_para in enumerate(target_paras):
            t_shing = self.get_k_shingles(t_para, k=3)
            best_match = None
            best_score = 0.0

            for r_idx, r_para in enumerate(ref_paras):
                r_shing = self.get_k_shingles(r_para, k=3)
                jacc = self.jaccard_similarity(t_shing, r_shing)
                t_over = self.compute_token_containment(t_para, r_para)
                score = max(jacc, t_over * 0.8)

                if score > best_score:
                    best_score = score
                    best_match = {
                        "target_index": t_idx,
                        "reference_index": r_idx,
                        "target_excerpt": t_para,
                        "reference_excerpt": r_para,
                        "similarity_score": round(score, 2),
                        "method": "Lexical N-Gram" if jacc >= t_over else "Content Token Alignment"
                    }

            if best_match and best_score >= max(threshold_pct, 25.0):
                matched_segments.append(best_match)
                if best_score > max_segment_score:
                    max_segment_score = best_score

        # Composite score
        # Balances global TF-IDF, semantic vocabulary overlap, and peak segment alignment
        if matched_segments:
            segment_avg = float(np.mean([seg["similarity_score"] for seg in matched_segments]))
            composite = 0.45 * tfidf_score + 0.35 * token_overlap + 0.20 * segment_avg
            composite = max(composite, max_segment_score * 0.85)
        else:
            composite = 0.55 * tfidf_score + 0.35 * token_overlap + 0.10 * jaccard_score

        final_score = round(min(100.0, max(0.0, composite)), 2)

        # Risk classification
        if final_score >= 70.0:
            risk_level = "high"
            match_type = "high_similarity"
        elif final_score >= 35.0:
            risk_level = "medium"
            match_type = "partial_similarity"
        elif final_score >= 15.0:
            risk_level = "low"
            match_type = "potential_similarity"
        else:
            risk_level = "none"
            match_type = "no_match"

        return {
            "similarity_score": final_score,
            "risk_level": risk_level,
            "match_type": match_type,
            "tfidf_score": round(tfidf_score, 2),
            "jaccard_score": round(jaccard_score, 2),
            "segments": matched_segments[:10]  # Return top 10 matches
        }
