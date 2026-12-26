"""
VARSA Shield AI — Source Code Forensic Similarity Engine
Provides multi-language code parsing, comment stripping, identifier-agnostic token normalization,
structural AST/control-flow comparison, token n-gram shingle containment, duplicate function detection,
matching code section extraction, and line-by-line diff generation.
"""
import ast
import io
import re
import textwrap
import tokenize
import difflib
import keyword
from typing import Dict, Any, List, Tuple, Optional


class CodeSimilarityEngine:
    LANGUAGE_EXTENSIONS = {
        'py': 'Python',
        'js': 'JavaScript',
        'jsx': 'JavaScript (React)',
        'mjs': 'JavaScript',
        'cjs': 'JavaScript',
        'ts': 'TypeScript',
        'tsx': 'TypeScript (React)',
        'java': 'Java',
        'kt': 'Kotlin',
        'kts': 'Kotlin',
        'c': 'C',
        'cpp': 'C++',
        'cc': 'C++',
        'cxx': 'C++',
        'h': 'C/C++ Header',
        'hpp': 'C/C++ Header',
        'cs': 'C#',
        'go': 'Go',
        'rs': 'Rust',
        'php': 'PHP',
        'rb': 'Ruby',
        'swift': 'Swift',
        'dart': 'Dart',
        'r': 'R',
        'scala': 'Scala',
        'pl': 'Perl',
        'lua': 'Lua',
        'vue': 'Vue',
        'svelte': 'Svelte',
        'html': 'HTML',
        'htm': 'HTML',
        'css': 'CSS',
        'sql': 'SQL',
        'sh': 'Shell Script',
        'ps1': 'PowerShell',
        'bat': 'Batch Script',
        'json': 'JSON',
        'xml': 'XML',
        'yaml': 'YAML',
        'yml': 'YAML',
        'md': 'Markdown',
        'txt': 'Source Code',
        'ipynb': 'Jupyter Notebook'
    }

    EXT_BY_LANGUAGE = {
        'Python': 'py',
        'JavaScript': 'js',
        'JavaScript (React)': 'jsx',
        'TypeScript': 'ts',
        'TypeScript (React)': 'tsx',
        'Java': 'java',
        'C': 'c',
        'C++': 'cpp',
        'C/C++ Header': 'h',
        'C#': 'cs',
        'Go': 'go',
        'Rust': 'rs',
        'PHP': 'php',
        'Ruby': 'rb',
        'HTML': 'html',
        'CSS': 'css',
        'SQL': 'sql',
        'Shell Script': 'sh'
    }

    PYTHON_KEYWORDS = {
        *set(keyword.kwlist), 'self', 'cls', 'print', 'len', 'range', 'enumerate',
        'dict', 'list', 'set', 'tuple', 'str', 'int', 'float', 'bool', 'None', 'True', 'False'
    }

    CFAMILY_KEYWORDS = {
        'function', 'const', 'let', 'var', 'return', 'if', 'else', 'for', 'while', 'do',
        'switch', 'case', 'default', 'break', 'continue', 'try', 'catch', 'finally', 'throw',
        'new', 'this', 'super', 'class', 'extends', 'implements', 'interface', 'struct', 'enum',
        'public', 'private', 'protected', 'static', 'final', 'void', 'async', 'await',
        'import', 'export', 'from', 'require', 'package', 'using', 'namespace', 'include',
        'func', 'fn', 'mut', 'pub', 'impl', 'match', 'defer', 'go', 'chan',
        'null', 'undefined', 'true', 'false', 'typeof', 'instanceof', 'sizeof',
        'int', 'long', 'double', 'float', 'char', 'boolean', 'bool', 'string', 'byte', 'auto',
        'std', 'cout', 'cin', 'printf', 'scanf', 'console', 'log', 'Math', 'Array', 'Object'
    }

    SQL_KEYWORDS = {
        'SELECT', 'FROM', 'WHERE', 'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE',
        'JOIN', 'INNER', 'LEFT', 'RIGHT', 'ON', 'GROUP', 'BY', 'ORDER', 'HAVING', 'LIMIT',
        'select', 'from', 'where', 'insert', 'into', 'values', 'update', 'set', 'delete',
        'join', 'inner', 'left', 'right', 'on', 'group', 'by', 'order', 'having', 'limit',
        'CREATE', 'TABLE', 'create', 'table', 'AND', 'OR', 'NOT', 'and', 'or', 'not'
    }

    COMMON_KEYWORDS = PYTHON_KEYWORDS | CFAMILY_KEYWORDS

    @classmethod
    def _keywords_for_language(cls, language: str) -> set:
        if language == 'Python':
            return cls.PYTHON_KEYWORDS
        if language == 'SQL':
            return cls.SQL_KEYWORDS
        if language in ('JavaScript', 'JavaScript (React)', 'TypeScript', 'TypeScript (React)',
                        'Java', 'C', 'C++', 'C/C++ Header', 'C#', 'Go', 'Rust', 'PHP'):
            return cls.CFAMILY_KEYWORDS
        return cls.COMMON_KEYWORDS

    STRUCTURAL_KEYWORDS = {
        'def', 'class', 'if', 'elif', 'else', 'for', 'while', 'try', 'except', 'finally',
        'with', 'return', 'yield', 'import', 'from', 'async', 'await', 'lambda',
        'function', 'switch', 'case', 'catch', 'throw', 'do', 'func', 'fn', 'struct',
        'select', 'from', 'where', 'join', 'group', 'order'
    }

    @classmethod
    def detect_language(cls, filename: str, code: str = "") -> str:
        ext = filename.rsplit('.', 1)[-1].lower() if filename and '.' in filename else ''
        is_synthetic = bool(filename and ('source_input' in filename or filename.startswith('remote_source')))
        if ext in cls.LANGUAGE_EXTENSIONS and cls.LANGUAGE_EXTENSIONS[ext] != 'Source Code' and not is_synthetic:
            return cls.LANGUAGE_EXTENSIONS[ext]
        if code:
            guessed = cls.detect_language_from_content(code)
            if guessed != 'Source Code':
                return guessed
        return cls.LANGUAGE_EXTENSIONS.get(ext, 'Source Code')

    @classmethod
    def detect_language_from_content(cls, code: str) -> str:
        """Heuristic language detection for pasted source code buffers."""
        if not code or not code.strip():
            return 'Source Code'
        sample = code[:4000]
        if re.search(r'^\s*(import|from)\s+[\w.]+\s*(import|$)', sample, re.MULTILINE) or re.search(r'^\s*(?:async\s+)?def\s+\w+\s*\([^)]*\)\s*(->\s*[\w\[\], ]+)?\s*:', sample, re.MULTILINE):
            return 'Python'
        if re.search(r'\bpublic\s+(?:class|static|interface)\b|System\.out\.println|\bint\[\]\s+\w+', sample):
            return 'Java'
        if re.search(r'#include\s*<[\w./]+>|std::|printf\s*\(', sample):
            return 'C++' if ('std::' in sample or 'iostream' in sample or 'vector<' in sample or 'class ' in sample) else 'C'
        if re.search(r'\bfunc\s+\w+\s*\([^)]*\)\s*(\([^)]*\))?\s*\{|package\s+main\b', sample):
            return 'Go'
        if re.search(r'\bfn\s+\w+\s*\([^)]*\)|let\s+mut\s+\w+|println!\s*\(', sample):
            return 'Rust'
        if re.search(r'<\?php\b|\$[a-zA-Z_]\w*\s*=', sample):
            return 'PHP'
        if re.search(r'\b(const|let|var)\s+\w+\s*=|function\s+\w+\s*\(|=>\s*\{|console\.log\(', sample):
            if re.search(r':\s*(string|number|boolean|any|void)\b|interface\s+\w+', sample):
                return 'TypeScript'
            return 'JavaScript'
        if re.search(r'^\s*<!DOCTYPE\s+html|<html\b|<div\b|<script\b', sample, re.IGNORECASE):
            return 'HTML'
        if re.search(r'^\s*SELECT\b.+\bFROM\b', sample, re.IGNORECASE | re.DOTALL):
            return 'SQL'
        if re.search(r'^\s*#!/bin/(ba)?sh\b', sample):
            return 'Shell Script'
        stripped = sample.strip()
        if (stripped.startswith('{') and stripped.endswith('}') and re.search(r'"[^"]+"\s*:', stripped)) or (
            stripped.startswith('[') and stripped.endswith(']') and re.search(r'"[^"]+"\s*:', stripped)
        ):
            return 'JSON'
        if re.search(r'(?:^|\n)\s*[.#]?[a-zA-Z][\w-]*\s*\{[^}]*:\s*[^;{}]+;', sample):
            return 'CSS'
        return 'Source Code'

    @classmethod
    def get_extension_for_language(cls, language: str) -> str:
        return cls.EXT_BY_LANGUAGE.get(language, 'txt')

    @classmethod
    def is_allowed_code_file(cls, filename: str) -> bool:
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        return ext in cls.LANGUAGE_EXTENSIONS

    @classmethod
    def _strip_regex_preserving_strings(cls, code: str, comment_pattern: str) -> str:
        """Strip comments matching comment_pattern while keeping string literals intact."""
        combined = re.compile(
            r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`)|(?:' + comment_pattern + r')',
            re.DOTALL | re.MULTILINE
        )
        return combined.sub(lambda m: m.group(1) if m.group(1) is not None else '', code)

    @classmethod
    def strip_comments_and_docstrings(cls, code: str, language: str) -> str:
        """Strip single-line and multi-line comments, docstrings, and blank lines."""
        if not code:
            return ""

        if language == 'Python':
            dedented = textwrap.dedent(code)
            try:
                out_tokens = []
                prev_toktype = tokenize.INDENT
                last_lineno = -1
                last_col = 0
                tokgen = tokenize.generate_tokens(io.StringIO(dedented).readline)
                for toktype, ttext, (slineno, scol), (elineno, ecol), _ in tokgen:
                    if toktype == tokenize.COMMENT:
                        continue
                    if toktype == tokenize.STRING and prev_toktype in (tokenize.INDENT, tokenize.NEWLINE, tokenize.NL, tokenize.DEDENT, tokenize.ENCODING):
                        # Docstring literal
                        prev_toktype = toktype
                        continue
                    if slineno > last_lineno:
                        last_col = 0
                    if scol > last_col:
                        out_tokens.append(" " * (scol - last_col))
                    out_tokens.append(ttext)
                    prev_toktype = toktype
                    last_col = ecol
                    last_lineno = elineno
                cleaned = "".join(out_tokens)
                lines = [line.rstrip() for line in cleaned.splitlines() if line.strip()]
                return "\n".join(lines)
            except Exception:
                code = re.sub(r'("""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\')', '', dedented)
                code = cls._strip_regex_preserving_strings(code, r'#[^\r\n]*')
        elif language in ('HTML',):
            code = re.sub(r'<!--.*?-->', '', code, flags=re.DOTALL)
        elif language in ('JSON',):
            pass
        elif language in ('SQL',):
            code = cls._strip_regex_preserving_strings(code, r'/\*[\s\S]*?\*/|--[^\r\n]*')
        elif language in ('Shell Script', 'Ruby'):
            code = cls._strip_regex_preserving_strings(code, r'#[^\r\n]*')
        else:
            c_pattern = r'/\*[\s\S]*?\*/|//[^\r\n]*|#[^\r\n]*' if language == 'PHP' else r'/\*[\s\S]*?\*/|//[^\r\n]*'
            code = cls._strip_regex_preserving_strings(code, c_pattern)

        lines = [line.rstrip() for line in code.splitlines() if line.strip()]
        return "\n".join(lines)

    @classmethod
    def normalize_code_tokens(cls, code: str, language: str) -> str:
        """
        Strip comments/docstrings and collapse whitespace for comment-invariant matching.
        """
        cleaned = cls.strip_comments_and_docstrings(code, language)
        normalized = re.sub(r'\s+', ' ', cleaned).strip()
        return normalized

    @classmethod
    def tokenize_identifier_normalized(cls, code: str, language: str, positional: bool = True) -> List[str]:
        """
        Tokenize code and replace user-defined identifiers with canonical
        tokens ($ID_0, $ID_1, ... when positional=True, or $ID when positional=False)
        and literals ($NUM, $STR) so similarity survives variable/function renaming,
        formatting, spacing, and comment edits.
        """
        cleaned = cls.strip_comments_and_docstrings(code, language)
        if not cleaned:
            return []

        kw_set = cls._keywords_for_language(language)
        tokens: List[str] = []
        id_map: Dict[str, str] = {}

        if language == 'Python':
            try:
                tokgen = tokenize.generate_tokens(io.StringIO(cleaned).readline)
                for toktype, ttext, _, _, _ in tokgen:
                    if toktype in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER, tokenize.ENCODING):
                        continue
                    if toktype == tokenize.STRING:
                        tokens.append('$STR')
                    elif toktype == tokenize.NUMBER:
                        tokens.append('$NUM')
                    elif toktype == tokenize.NAME:
                        if ttext in kw_set:
                            tokens.append(ttext)
                        else:
                            if not positional:
                                tokens.append('$ID')
                            else:
                                if ttext not in id_map:
                                    id_map[ttext] = f'$ID_{len(id_map)}'
                                tokens.append(id_map[ttext])
                    else:
                        if ttext.strip():
                            tokens.append(ttext)
                if tokens:
                    return tokens
            except Exception:
                pass

        # Multi-language regex lexer
        pattern = re.compile(
            r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`'
            r'|\b\d+(?:\.\d+)?\b'
            r'|[A-Za-z_][A-Za-z0-9_]*'
            r'|==|!=|<=|>=|=>|->|&&|\|\||\+=|-=|\*=|/=|\+\+|--'
            r'|[^\s]'
        )
        for match in pattern.finditer(cleaned):
            tok = match.group(0)
            if tok[0] in ('"', "'", '`'):
                tokens.append('$STR')
            elif tok[0].isdigit():
                tokens.append('$NUM')
            elif re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', tok):
                if tok in kw_set:
                    tokens.append(tok)
                else:
                    if not positional:
                        tokens.append('$ID')
                    else:
                        if tok not in id_map:
                            id_map[tok] = f'$ID_{len(id_map)}'
                        tokens.append(id_map[tok])
            else:
                tokens.append(tok)

        return tokens

    @classmethod
    def _normalize_single_line_for_alignment(cls, line: str, language: str) -> str:
        """Normalize a single code line with identifier abstraction for line-level matching."""
        toks = cls.tokenize_identifier_normalized(line, language)
        return " ".join(toks)

    @classmethod
    def extract_python_ast_structure(cls, code: str) -> Optional[List[str]]:
        """Extract sequence of AST node types for deep syntactic structure comparison."""
        import textwrap
        try:
            tree = ast.parse(textwrap.dedent(code))
            nodes = [
                type(node).__name__
                for node in ast.walk(tree)
                if not isinstance(node, (ast.Load, ast.Store, ast.Del))
            ]
            return nodes
        except Exception:
            return None

    @classmethod
    def extract_control_flow_skeleton(cls, code: str, language: str) -> List[str]:
        """Extract structural control-flow/operator skeleton across languages."""
        if language == 'Python':
            ast_nodes = cls.extract_python_ast_structure(code)
            if ast_nodes:
                return ast_nodes

        cleaned = cls.strip_comments_and_docstrings(code, language)
        skeleton_pat = re.compile(
            r'\b(?:' + '|'.join(sorted(cls.STRUCTURAL_KEYWORDS)) + r')\b'
            r'|[{}()\[\];:=<>+\-*/%&|^!]'
        )
        return skeleton_pat.findall(cleaned)

    @classmethod
    def compute_shingle_containment(cls, tokens_a: List[str], tokens_b: List[str], k: int = 5) -> float:
        """Compute token k-shingle containment/Jaccard percentage."""
        if not tokens_a or not tokens_b:
            return 0.0
        eff_k = min(k, len(tokens_a), len(tokens_b))
        if eff_k < 2:
            return 0.0
        shingles_a = {tuple(tokens_a[i:i + eff_k]) for i in range(len(tokens_a) - eff_k + 1)}
        shingles_b = {tuple(tokens_b[i:i + eff_k]) for i in range(len(tokens_b) - eff_k + 1)}
        if not shingles_a or not shingles_b:
            return 0.0
        inter = len(shingles_a.intersection(shingles_b))
        union = len(shingles_a.union(shingles_b))
        containment = inter / min(len(shingles_a), len(shingles_b))
        jaccard = inter / union
        # Blend containment (catches partial copy inside larger repo) and jaccard
        return ((containment * 0.65) + (jaccard * 0.35)) * 100.0

    @classmethod
    def extract_functions(cls, code: str, language: str) -> List[Dict[str, Any]]:
        """Extract top-level functions/methods and line bounds."""
        functions = []
        clean_code = textwrap.dedent(code)
        lines = clean_code.splitlines()

        if language == 'Python':
            try:
                tree = ast.parse(clean_code)
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        start_line = node.lineno
                        end_line = getattr(node, 'end_lineno', start_line + 5)
                        fn_body = "\n".join(lines[start_line - 1:end_line])
                        functions.append({
                            "name": node.name,
                            "start_line": start_line,
                            "end_line": end_line,
                            "code": fn_body,
                            "line_count": end_line - start_line + 1
                        })
            except Exception:
                pass

        if not functions:
            fn_pattern = re.compile(
                r'^\s*(?:'
                r'(?:async\s+)?function\s*\*?\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*\(|'
                r'(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*(?:async\s+)?(?:function\s*\(|\([^)]*\)\s*=>)|'
                r'(?:(?:public|private|protected|static|final|abstract|synchronized|virtual|override|async|inline|extern)\s+)*'
                r'(?:func|fn|def|[\w<>[\]]+)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\([^;]*\)\s*(?:->\s*[\w<>[\]]+\s*)?\{'
                r')'
            )
            non_fn_keywords = {'if', 'for', 'while', 'switch', 'catch', 'else', 'try', 'return'}
            for idx, line in enumerate(lines):
                m = fn_pattern.search(line)
                if not m:
                    continue
                fn_name = m.group(1) or m.group(2) or m.group(3) or "anonymous_fn"
                if fn_name in non_fn_keywords:
                    continue
                # Track brace balance when braces are used so we capture the exact function body
                brace_depth = 0
                saw_brace = False
                end_idx = min(len(lines) - 1, idx + 24)
                for j in range(idx, min(len(lines), idx + 120)):
                    stripped_line = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', '', lines[j])
                    opens = stripped_line.count('{')
                    closes = stripped_line.count('}')
                    if opens:
                        saw_brace = True
                    brace_depth += opens - closes
                    if saw_brace and brace_depth <= 0:
                        end_idx = j
                        break
                functions.append({
                    "name": fn_name,
                    "start_line": idx + 1,
                    "end_line": end_idx + 1,
                    "code": "\n".join(lines[idx:end_idx + 1]),
                    "line_count": end_idx - idx + 1
                })

        return functions

    @classmethod
    def extract_matching_sections(
        cls,
        target_code: str,
        reference_code: str,
        target_lang: str,
        reference_lang: str
    ) -> List[Dict[str, Any]]:
        """
        Identify specific matching code blocks/sections between target and reference
        even when variable names, spacing, or comments were changed.
        """
        t_raw = target_code.splitlines()
        r_raw = reference_code.splitlines()

        t_mapped = [
            (idx + 1, line, cls._normalize_single_line_for_alignment(line, target_lang))
            for idx, line in enumerate(t_raw)
        ]
        r_mapped = [
            (idx + 1, line, cls._normalize_single_line_for_alignment(line, reference_lang))
            for idx, line in enumerate(r_raw)
        ]

        t_nonempty = [item for item in t_mapped if item[2]]
        r_nonempty = [item for item in r_mapped if item[2]]

        if not t_nonempty or not r_nonempty:
            return []

        t_norm_lines = [item[2] for item in t_nonempty]
        r_norm_lines = [item[2] for item in r_nonempty]

        matcher = difflib.SequenceMatcher(None, t_norm_lines, r_norm_lines)
        sections: List[Dict[str, Any]] = []

        for block in matcher.get_matching_blocks():
            if block.size < 2:
                continue
            t_slice = t_nonempty[block.a:block.a + block.size]
            r_slice = r_nonempty[block.b:block.b + block.size]

            t_start, t_end = t_slice[0][0], t_slice[-1][0]
            r_start, r_end = r_slice[0][0], r_slice[-1][0]

            t_excerpt = "\n".join(t_raw[t_start - 1:t_end])
            r_excerpt = "\n".join(r_raw[r_start - 1:r_end])

            exact_verbatim = (
                cls.normalize_code_tokens(t_excerpt, target_lang)
                == cls.normalize_code_tokens(r_excerpt, reference_lang)
            )
            sections.append({
                "target_lines": f"{t_start}-{t_end}",
                "reference_lines": f"{r_start}-{r_end}",
                "line_count": block.size,
                "target_snippet": t_excerpt[:1200],
                "reference_snippet": r_excerpt[:1200],
                "section_similarity": 100.0 if exact_verbatim else 92.0,
                "match_kind": "Exact Block Match" if exact_verbatim else "Logic & Structure Match (Renamed/Reformatted)"
            })

        # Sort longest/most meaningful sections first
        sections.sort(key=lambda s: (s["line_count"], s["section_similarity"]), reverse=True)
        return sections[:5]

    @classmethod
    def compare_code(
        cls,
        target_code: str,
        reference_code: str,
        target_lang: str = "Source Code",
        reference_lang: str = "Source Code",
        threshold: float = 0.30
    ) -> Dict[str, Any]:
        """
        Comprehensive source code forensic comparison:
        1. Exact verbatim & comment-stripped code identity check
        2. Identifier-agnostic normalized token sequence matching
        3. Token k-shingle containment (partial copy detection)
        4. Structural AST / control-flow skeleton similarity
        5. Duplicate function & matching code section extraction
        6. Side-by-side line diff mapping with invariant match highlighting
        """
        if not target_code or not target_code.strip() or not reference_code or not reference_code.strip():
            return {
                "similarity_score": 0.0,
                "originality_score": 100.0,
                "match_type": "no_match",
                "detection_status": "No Significant Match",
                "detection_status_code": "no_match",
                "risk_level": "none",
                "target_language": target_lang,
                "reference_language": reference_lang,
                "target_lines": len((target_code or "").splitlines()),
                "reference_lines": len((reference_code or "").splitlines()),
                "matched_functions": [],
                "matched_sections": [],
                "side_by_side": {"target_lines": [], "reference_lines": []},
                "explanation": "Empty source buffer provided."
            }

        if target_lang == "Source Code":
            target_lang = cls.detect_language("", target_code)
        if reference_lang == "Source Code":
            reference_lang = cls.detect_language("", reference_code)

        t_tokens_id = cls.tokenize_identifier_normalized(target_code, target_lang)
        r_tokens_id = cls.tokenize_identifier_normalized(reference_code, reference_lang)
        min_tokens = min(len(t_tokens_id), len(r_tokens_id))

        target_norm = cls.normalize_code_tokens(target_code, target_lang)
        ref_norm = cls.normalize_code_tokens(reference_code, reference_lang)

        # 1. Exact verbatim or comment/whitespace-stripped verbatim match
        is_verbatim = target_code.strip() == reference_code.strip()
        is_norm_verbatim = bool(target_norm) and (target_norm == ref_norm)

        if is_verbatim or is_norm_verbatim:
            sections = cls.extract_matching_sections(target_code, reference_code, target_lang, reference_lang)
            if not sections:
                sections = [{
                    "target_lines": f"1-{len(target_code.splitlines())}",
                    "reference_lines": f"1-{len(reference_code.splitlines())}",
                    "line_count": len(target_code.splitlines()),
                    "target_snippet": target_code.strip()[:1200],
                    "reference_snippet": reference_code.strip()[:1200],
                    "section_similarity": 100.0,
                    "match_kind": "Exact Verbatim Match" if is_verbatim else "Exact Logic Match (Comments/Spacing Edited)"
                }]

            # Evidence check: tiny <16-token expressions aren't claimed as confirmed plagiarism
            if min_tokens < 16:
                status_label = "Possible Similarity"
                status_code = "possible_similarity"
                match_type = "trivial_snippet_overlap"
                risk_level = "medium"
                explanation = "Exact text overlap detected, but snippet is too short for confirmed plagiarism attribution."
            else:
                status_label = "Confirmed Match"
                status_code = "confirmed_match"
                match_type = "exact_code_copy" if is_verbatim else "normalized_exact_copy"
                risk_level = "high"
                explanation = (
                    "Exact verbatim byte-for-byte source code duplicate."
                    if is_verbatim
                    else "Exact code logic duplicate after stripping comments, docstrings, and whitespace changes."
                )

            exact_fns = []
            for fn in cls.extract_functions(target_code, target_lang):
                exact_fns.append({
                    "target_function": fn["name"],
                    "target_lines": f"{fn['start_line']}-{fn['end_line']}",
                    "reference_function": fn["name"],
                    "reference_lines": f"{fn['start_line']}-{fn['end_line']}",
                    "function_similarity": 100.0
                })

            side_by_side = cls._build_side_by_side(target_code, reference_code, target_lang, reference_lang)
            matched_line_count = sum(1 for item in side_by_side["target_lines"] if item["is_match"])
            different_line_count = sum(
                1 for item in side_by_side["target_lines"]
                if not item["is_match"] and cls._normalize_single_line_for_alignment(item["text"], target_lang)
            )

            return {
                "similarity_score": 100.0,
                "originality_score": 0.0,
                "match_type": match_type,
                "detection_status": status_label,
                "detection_status_code": status_code,
                "risk_level": risk_level,
                "target_language": target_lang,
                "reference_language": reference_lang,
                "target_lines": len(target_code.splitlines()),
                "reference_lines": len(reference_code.splitlines()),
                "matched_line_count": matched_line_count,
                "different_line_count": different_line_count,
                "token_similarity": 100.0,
                "structural_similarity": 100.0,
                "shingle_containment": 100.0,
                "matched_functions": exact_fns[:6],
                "matched_sections": sections,
                "side_by_side": side_by_side,
                "explanation": explanation
            }

        # 2. Raw normalized similarity & Identifier-agnostic token similarity
        t_tokens_canon = cls.tokenize_identifier_normalized(target_code, target_lang, positional=False)
        r_tokens_canon = cls.tokenize_identifier_normalized(reference_code, reference_lang, positional=False)

        raw_ratio = difflib.SequenceMatcher(None, target_norm, ref_norm).ratio() * 100.0
        pos_id_ratio = difflib.SequenceMatcher(None, t_tokens_id, r_tokens_id).ratio() * 100.0
        canon_id_ratio = difflib.SequenceMatcher(None, t_tokens_canon, r_tokens_canon).ratio() * 100.0
        id_ratio = max(pos_id_ratio, canon_id_ratio * 0.96)

        pos_shingle = cls.compute_shingle_containment(t_tokens_id, r_tokens_id, k=5)
        canon_shingle = cls.compute_shingle_containment(t_tokens_canon, r_tokens_canon, k=5)
        shingle_score = max(pos_shingle, canon_shingle * 0.96)

        # 3. Structural AST / Control-flow skeleton similarity
        t_skel = cls.extract_control_flow_skeleton(target_code, target_lang)
        r_skel = cls.extract_control_flow_skeleton(reference_code, reference_lang)
        structural_score = 0.0
        if t_skel and r_skel:
            structural_score = difflib.SequenceMatcher(None, t_skel, r_skel).ratio() * 100.0

        # 4. Duplicate function check (identifier-normalized!)
        t_fns = cls.extract_functions(target_code, target_lang)
        r_fns = cls.extract_functions(reference_code, reference_lang)
        matched_fns = []

        for tf in t_fns:
            tf_toks = cls.tokenize_identifier_normalized(tf["code"], target_lang)
            tf_canon = cls.tokenize_identifier_normalized(tf["code"], target_lang, positional=False)
            if len(tf_toks) < 10:
                continue
            for rf in r_fns:
                rf_toks = cls.tokenize_identifier_normalized(rf["code"], reference_lang)
                rf_canon = cls.tokenize_identifier_normalized(rf["code"], reference_lang, positional=False)
                if len(rf_toks) < 10:
                    continue
                fn_sim_pos = difflib.SequenceMatcher(None, tf_toks, rf_toks).ratio() * 100.0
                fn_sim_canon = difflib.SequenceMatcher(None, tf_canon, rf_canon).ratio() * 100.0
                fn_sim = max(fn_sim_pos, fn_sim_canon * 0.96)
                if fn_sim >= 70.0:
                    matched_fns.append({
                        "target_function": tf["name"],
                        "target_lines": f"{tf['start_line']}-{tf['end_line']}",
                        "reference_function": rf["name"],
                        "reference_lines": f"{rf['start_line']}-{rf['end_line']}",
                        "function_similarity": round(fn_sim, 1)
                    })

        # 5. Matching code sections
        matched_sections = cls.extract_matching_sections(target_code, reference_code, target_lang, reference_lang)

        # 6. Composite forensic score (combines raw, renamed-token, shingle containment, and structural AST)
        has_shingle_evidence = shingle_score >= 25.0
        has_block_evidence = bool(matched_fns) or any(s["line_count"] >= 2 for s in matched_sections)
        has_concrete_evidence = has_shingle_evidence or has_block_evidence

        token_signal = max(raw_ratio, id_ratio)
        if structural_score > 0:
            base_score = (token_signal * 0.48) + (shingle_score * 0.27) + (structural_score * 0.25)
        else:
            base_score = (token_signal * 0.65) + (shingle_score * 0.35)

        # Boost when high-confidence duplicate functions or multi-line matching sections exist
        if matched_fns:
            peak_fn = max(fn["function_similarity"] for fn in matched_fns)
            base_score = max(base_score, peak_fn * 0.85)
        matched_section_lines = sum(s["line_count"] for s in matched_sections)
        if matched_sections and matched_section_lines >= 4:
            if id_ratio >= 82.0:
                base_score = max(base_score, id_ratio * 0.96)
            elif matched_section_lines >= 6 and shingle_score >= 60.0:
                base_score = max(base_score, min(88.0, (shingle_score * 0.6) + (id_ratio * 0.4)))

        # Dampen unrelated scripts that only share generic syntax tokens/keywords
        # (no shared k-shingle sequences, no matching functions, no contiguous line blocks)
        if not has_concrete_evidence:
            base_score = min(base_score, (shingle_score * 0.8) + (pos_id_ratio * 0.25))

        final_score = round(min(99.5, max(0.0, base_score)), 2)

        # Guard against false positives on tiny snippets with insufficient evidence
        sufficient_evidence = min_tokens >= 20
        if not sufficient_evidence and final_score >= 65.0:
            final_score = round(min(final_score, 62.0), 2)

        originality_score = round(max(0.0, 100.0 - final_score), 2)
        threshold_pct = threshold * 100.0

        # 7. Distinguish Confirmed Match vs Possible Similarity vs No Significant Match
        has_strong_block = bool(matched_fns) or any(s["line_count"] >= 3 for s in matched_sections)
        if final_score >= 75.0 and sufficient_evidence and (has_strong_block or (id_ratio >= 78.0 and shingle_score >= 65.0)):
            match_type = "duplicate_source_code" if final_score >= 85.0 else "structural_code_reappropriation"
            detection_status = "Confirmed Match"
            detection_status_code = "confirmed_match"
            risk_level = "high"
            explanation = (
                "Confirmed source code match: strong structural and identifier-normalized token correspondence "
                "persisting across variable renames, formatting edits, and comment modifications."
            )
        elif has_concrete_evidence and final_score >= max(threshold_pct, 32.0) and (min_tokens >= 10):
            match_type = "possible_code_similarity" if final_score >= 50.0 else "partial_code_overlap"
            detection_status = "Possible Similarity"
            detection_status_code = "possible_similarity"
            risk_level = "medium"
            explanation = (
                "Possible similarity detected: partial algorithmic or structural overlap found. "
                "Evidence is not conclusive for verbatim copying; manual review is recommended."
            )
        else:
            match_type = "no_match"
            detection_status = "No Significant Match"
            detection_status_code = "no_match"
            risk_level = "none"
            explanation = (
                "No significant matching evidence identified. Code exhibits distinct structure or only trivial common syntax."
            )

        side_by_side = cls._build_side_by_side(target_code, reference_code, target_lang, reference_lang)
        matched_line_count = sum(1 for item in side_by_side["target_lines"] if item["is_match"])
        different_line_count = sum(
            1 for item in side_by_side["target_lines"]
            if not item["is_match"] and cls._normalize_single_line_for_alignment(item["text"], target_lang)
        )

        return {
            "similarity_score": final_score,
            "originality_score": originality_score,
            "match_type": match_type,
            "detection_status": detection_status,
            "detection_status_code": detection_status_code,
            "risk_level": risk_level,
            "target_language": target_lang,
            "reference_language": reference_lang,
            "target_lines": len(target_code.splitlines()),
            "reference_lines": len(reference_code.splitlines()),
            "matched_line_count": matched_line_count,
            "different_line_count": different_line_count,
            "token_similarity": round(id_ratio, 2),
            "structural_similarity": round(structural_score, 2),
            "shingle_containment": round(shingle_score, 2),
            "matched_functions": matched_fns[:6],
            "matched_sections": matched_sections,
            "side_by_side": side_by_side,
            "explanation": explanation
        }

    @classmethod
    def _build_side_by_side(
        cls,
        target_code: str,
        reference_code: str,
        target_lang: str = "Source Code",
        reference_lang: str = "Source Code",
        max_lines: int = 160
    ) -> Dict[str, Any]:
        """Build structured side-by-side lines highlighting exact and identifier-renamed line matches."""
        t_lines = target_code.splitlines()[:max_lines]
        r_lines = reference_code.splitlines()[:max_lines]

        t_norm = [cls._normalize_single_line_for_alignment(l, target_lang) for l in t_lines]
        r_norm = [cls._normalize_single_line_for_alignment(l, reference_lang) for l in r_lines]

        t_matched_idx = set()
        r_matched_idx = set()

        # Sequence alignment on non-trivial normalized lines (>= 2 tokens)
        matcher = difflib.SequenceMatcher(None, t_norm, r_norm)
        for block in matcher.get_matching_blocks():
            for offset in range(block.size):
                ti = block.a + offset
                ri = block.b + offset
                if t_norm[ti] and len(t_norm[ti].split()) >= 2:
                    t_matched_idx.add(ti)
                    r_matched_idx.add(ri)

        # Fallback per-line normalized match for reordered functions/lines
        r_norm_set = {s for s in r_norm if len(s.split()) >= 3}
        t_norm_set = {s for s in t_norm if len(s.split()) >= 3}
        for idx, s in enumerate(t_norm):
            if s in r_norm_set:
                t_matched_idx.add(idx)
        for idx, s in enumerate(r_norm):
            if s in t_norm_set:
                r_matched_idx.add(idx)

        target_items = [
            {"num": idx + 1, "text": line, "is_match": idx in t_matched_idx}
            for idx, line in enumerate(t_lines)
        ]
        reference_items = [
            {"num": idx + 1, "text": line, "is_match": idx in r_matched_idx}
            for idx, line in enumerate(r_lines)
        ]

        return {
            "target_lines": target_items,
            "reference_lines": reference_items
        }

    AI_CODE_PATTERNS = [
        r'#\s*enter\s+(the\s+)?data',
        r'#\s*create\s+(qr\s*code|database|app|model|instance)',
        r'#\s*generate\s+(qr\s*code|image|output|hash|token)',
        r'#\s*save\s+(qr\s*code|image|file|model)',
        r'#\s*prompt\s+(user|input)',
        r'#\s*import\s+(necessary|required)\s+libraries',
        r'#\s*example\s+usage',
        r'#\s*step\s*\d+[:\-]',
        r'#\s*define\s+(function|class|route)',
        r'#\s*print\s+(the\s+)?result',
        r'#\s*display\s+(the\s+)?result',
        r'#\s*initialize',
        r'#\s*handle\s+error',
        r'#\s*sample\s+data',
        r'#\s*connect\s+to\s+database'
    ]

    @classmethod
    def analyze_ai_code(cls, code: str, language: str = 'Python') -> Dict[str, Any]:
        """
        Analyze source code for AI/LLM-generated stylistic markers,
        canonical ChatGPT boilerplates, and instructional comment patterns.
        """
        if not code or not code.strip():
            return {"is_ai_generated": False, "ai_score": 0.0, "markers": []}

        lower_code = code.lower()
        matched_markers = []
        for pat in cls.AI_CODE_PATTERNS:
            if re.search(pat, lower_code):
                matched_markers.append(pat.replace(r'#\s*', '# '))

        lines = [l.strip() for l in code.splitlines() if l.strip()]
        comment_lines = [l for l in lines if l.startswith('#') or l.startswith('//')]
        comment_ratio = len(comment_lines) / max(1, len(lines))

        has_qrcode_pattern = 'import qrcode' in lower_code and ('qrcode.qrcode' in lower_code or 'make_image' in lower_code or 'add_data' in lower_code)
        has_bs4_pattern = 'beautifulsoup' in lower_code and 'requests.get' in lower_code
        has_flask_pattern = 'flask(__name__)' in lower_code and '@app.route' in lower_code

        base_score = 0.0
        if matched_markers:
            base_score += len(matched_markers) * 22.0

        if has_qrcode_pattern or has_bs4_pattern or has_flask_pattern:
            base_score += 48.0
            matched_markers.append("Canonical AI Assistant Template")

        if 0.15 <= comment_ratio <= 0.65 and len(comment_lines) >= 2:
            base_score += 15.0

        ai_score = min(98.5, max(0.0, round(base_score, 2)))
        is_ai = ai_score >= 50.0

        return {
            "is_ai_generated": is_ai,
            "ai_score": ai_score,
            "markers": matched_markers,
            "comment_ratio": round(comment_ratio, 2),
            "explanation": "High prevalence of instructional AI commentary and canonical LLM template signatures." if is_ai else "No dominant AI boilerplate detected."
        }
