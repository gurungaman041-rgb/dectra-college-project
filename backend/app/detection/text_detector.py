import re
import difflib
from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.core.config import settings

class TextSimilarityDetector:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            sublinear_tf=True
        )

    @staticmethod
    def extract_paragraphs(text: str, min_length: int = 30) -> List[str]:
        """Split text into coherent paragraphs/chunks for granular evidence."""
        # Split by double newline or page breaks
        raw_chunks = re.split(r'\n\s*\n', text)
        paragraphs = []
        for chunk in raw_chunks:
            cleaned = " ".join(chunk.split())
            if len(cleaned) >= min_length:
                paragraphs.append(cleaned)
        
        # If no paragraphs found (e.g., single block), split by sentences
        if not paragraphs and len(text.strip()) >= min_length:
            sentences = re.split(r'(?<=[.!?]) +', text.strip())
            current = []
            for s in sentences:
                current.append(s)
                if sum(len(x) for x in current) > 120:
                    paragraphs.append(" ".join(current))
                    current = []
            if current:
                paragraphs.append(" ".join(current))
        
        return paragraphs if paragraphs else [text.strip()]

    @staticmethod
    def get_k_shingles(text: str, k: int = 4) -> set:
        """Generate word-level k-shingles for Jaccard containment."""
        words = re.findall(r'\b\w+\b', text.lower())
        if len(words) < k:
            return set([" ".join(words)])
        return set([" ".join(words[i:i+k]) for i in range(len(words) - k + 1)])

    @classmethod
    def jaccard_similarity(cls, set_a: set, set_b: set) -> float:
        if not set_a or not set_b:
            return 0.0
        intersection = len(set_a.intersection(set_b))
        union = len(set_a.union(set_b))
        return (intersection / union) * 100.0 if union > 0 else 0.0

    @staticmethod
    def lexical_alignment_score(text_a: str, text_b: str) -> float:
        """Ratcliff-Obershelp sequence matching ratio."""
        matcher = difflib.SequenceMatcher(None, text_a.lower(), text_b.lower())
        return matcher.ratio() * 100.0

    def compare_documents(self, target_text: str, reference_text: str) -> Dict[str, Any]:
        """
        Deep hybrid comparison between target and reference texts.
        Returns overall score, risk level, and granular segment-level evidence.
        """
        if not target_text.strip() or not reference_text.strip():
            return {
                "overall_similarity_score": 0.0,
                "risk_level": "low",
                "method": "Empty input comparison",
                "evidence_segments": []
            }

        # 1. Document-wide Global TF-IDF Cosine Similarity
        try:
            tfidf_matrix = self.vectorizer.fit_transform([target_text, reference_text])
            global_tfidf_sim = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]) * 100.0
        except Exception:
            global_tfidf_sim = 0.0

        # 2. Document-wide Lexical Shingling
        target_shingles = self.get_k_shingles(target_text, k=4)
        ref_shingles = self.get_k_shingles(reference_text, k=4)
        global_jaccard_sim = self.jaccard_similarity(target_shingles, ref_shingles)

        # 3. Fine-grained Paragraph / Segment-Level Alignment
        target_paras = self.extract_paragraphs(target_text)
        ref_paras = self.extract_paragraphs(reference_text)

        evidence_segments = []
        max_segment_score = 0.0

        for t_idx, t_para in enumerate(target_paras):
            t_shingles = self.get_k_shingles(t_para, k=3)
            best_match_for_para = None
            best_score = 0.0

            for r_idx, r_para in enumerate(ref_paras):
                r_shingles = self.get_k_shingles(r_para, k=3)
                jaccard = self.jaccard_similarity(t_shingles, r_shingles)
                lexical = self.lexical_alignment_score(t_para, r_para)
                
                # Hybrid paragraph score
                score = max(jaccard, lexical)
                if score > best_score:
                    best_score = score
                    best_match_for_para = {
                        "target_segment_index": t_idx,
                        "reference_segment_index": r_idx,
                        "target_excerpt": t_para,
                        "reference_excerpt": r_para,
                        "similarity_score": round(score, 2),
                        "method": "Lexical N-Gram + Alignment" if jaccard > lexical else "Sequence Alignment"
                    }

            if best_match_for_para and best_score >= settings.TEXT_LEXICAL_THRESHOLD:
                evidence_segments.append(best_match_for_para)
                if best_score > max_segment_score:
                    max_segment_score = best_score

        # Composite score weighting global semantic overview with peak localized copying
        if evidence_segments:
            # Weighted average favoring verified matched segments
            segment_avg = np.mean([seg["similarity_score"] for seg in evidence_segments])
            overall_score = float(0.4 * global_tfidf_sim + 0.3 * global_jaccard_sim + 0.3 * segment_avg)
            overall_score = max(overall_score, max_segment_score * 0.85)
        else:
            overall_score = float(0.6 * global_tfidf_sim + 0.4 * global_jaccard_sim)

        overall_score = round(min(100.0, max(0.0, overall_score)), 2)

        # Risk classification
        if overall_score >= 70.0:
            risk_level = "high"
        elif overall_score >= 35.0:
            risk_level = "medium"
        else:
            risk_level = "low"

        return {
            "overall_similarity_score": overall_score,
            "risk_level": risk_level,
            "global_tfidf_similarity": round(global_tfidf_sim, 2),
            "global_jaccard_similarity": round(global_jaccard_sim, 2),
            "evidence_segments": evidence_segments
        }
