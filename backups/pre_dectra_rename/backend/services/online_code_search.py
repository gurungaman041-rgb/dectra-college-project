"""
VARSA Shield AI — HTTPS Online Public Code Search & Attribution Service
Queries public developer platforms over HTTPS (Stack Exchange API, GitHub Code Search API
when token-configured, and user-supplied HTTPS code URLs) with strict SSRF & HTTPS guards.
Always reports exact search scope and limitations; never claims to scan the entire internet.
"""
import os
import re
import html
import socket
import ipaddress
import urllib.parse
from typing import Dict, Any, List, Tuple, Optional
import requests

from backend.services.code_detection import CodeSimilarityEngine


class OnlineCodeSearchService:
    USER_AGENT = "VARSAShieldAI-CodeForensics/2.4 (+https://varsashield.ai)"
    REQUEST_TIMEOUT = 6  # seconds
    MAX_CANDIDATES_PER_SOURCE = 8
    MAX_DOWNLOAD_BYTES = 512 * 1024  # 512 KB

    @classmethod
    def validate_https_url(cls, target_url: str) -> Tuple[bool, str, Optional[str]]:
        """Enforce HTTPS-only public URLs and block SSRF targets."""
        if not target_url or not target_url.strip():
            return False, "Empty URL", None

        url = target_url.strip()
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme.lower() != 'https':
            return False, "Only HTTPS URLs are permitted for online code verification.", None

        hostname = parsed.hostname
        if not hostname:
            return False, "Invalid hostname in URL.", None

        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_obj = ipaddress.ip_address(item[4][0])
                if (
                    ip_obj.is_loopback
                    or ip_obj.is_private
                    or ip_obj.is_link_local
                    or ip_obj.is_multicast
                    or ip_obj.is_reserved
                ):
                    return False, f"Blocked non-public IP address ({ip_obj}) for security.", None
        except socket.gaierror:
            return False, f"DNS resolution failed for '{hostname}'.", None
        except Exception as exc:
            return False, f"URL validation error: {exc}", None

        return True, "Valid public HTTPS URL", url

    @classmethod
    def normalize_github_raw_url(cls, url: str) -> str:
        """Convert a github.com/owner/repo/blob/branch/path URL into its raw HTTPS URL."""
        parsed = urllib.parse.urlparse(url)
        if parsed.netloc.lower() == 'github.com':
            parts = [p for p in parsed.path.split('/') if p]
            if len(parts) >= 5 and parts[2] == 'blob':
                owner, repo, _, branch = parts[0], parts[1], parts[2], parts[3]
                file_path = '/'.join(parts[4:])
                return f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{file_path}"
        return url

    @classmethod
    def extract_search_queries(cls, code: str, language: str = "Source Code") -> List[str]:
        """Extract distinctive function names, imports, and code signatures for search."""
        queries: List[str] = []

        # Extract function / class names (excluding ultra-generic names)
        generic = {'main', 'init', 'test', 'run', 'get', 'set', 'data', 'temp', 'helper', 'solve', 'app'}
        fn_names = re.findall(r'\b(?:def|function|class|func|fn)\s+([A-Za-z_][A-Za-z0-9_]{3,40})', code)
        distinct_fns = [fn for fn in fn_names if fn.lower() not in generic]

        if distinct_fns:
            queries.append(" ".join(distinct_fns[:3]))

        # Extract non-comment meaningful code lines
        cleaned = CodeSimilarityEngine.strip_comments_and_docstrings(code, language)
        lines = [l.strip() for l in cleaned.splitlines() if len(l.strip()) >= 16]
        if lines:
            # Pick up to 2 informative lines (e.g. imports or algorithmic statements)
            ranked = sorted(lines[:15], key=lambda s: len(set(re.findall(r'[A-Za-z_]\w+', s))), reverse=True)
            snippet_tokens = re.findall(r'[A-Za-z_][A-Za-z0-9_]{2,}', " ".join(ranked[:3]))
            filtered = [t for t in snippet_tokens if t.lower() not in {'return', 'import', 'from', 'self', 'true', 'false', 'none', 'const', 'let', 'var'}]
            if filtered:
                queries.append(" ".join(filtered[:6]))

        # Deduplicate preserving order
        seen = set()
        unique_queries = []
        for q in queries:
            q_clean = " ".join(q.split())[:120]
            if q_clean and q_clean not in seen:
                seen.add(q_clean)
                unique_queries.append(q_clean)
        return unique_queries[:2]

    @classmethod
    def _extract_code_blocks_from_html(cls, raw_html: str) -> List[str]:
        """Extract <code> and <pre> blocks from Stack Overflow / HTML responses."""
        if not raw_html:
            return []

        def _clean_block(snippet: str) -> str:
            with_newlines = re.sub(r'<br\s*/?>|</tr>|</div>|</p>', '\n', snippet, flags=re.IGNORECASE)
            raw_block = re.sub(r'<[^>]+>', '', with_newlines)
            return html.unescape(raw_block).strip()

        blocks: List[str] = []
        for m in re.finditer(r'<pre[^>]*>\s*(?:<code[^>]*>)?(.*?)(?:</code>)?\s*</pre>', raw_html, re.DOTALL | re.IGNORECASE):
            decoded = _clean_block(m.group(1))
            if len(decoded.splitlines()) >= 3 and len(decoded) >= 40:
                blocks.append(decoded)

        if not blocks:
            for m in re.finditer(r'<code[^>]*>(.*?)</code>', raw_html, re.DOTALL | re.IGNORECASE):
                decoded = _clean_block(m.group(1))
                if len(decoded.splitlines()) >= 3 and len(decoded) >= 40:
                    blocks.append(decoded)
        return blocks

    @classmethod
    def _safe_https_get(cls, url: str, headers: Optional[Dict[str, str]] = None, stream: bool = False, max_redirects: int = 3) -> requests.Response:
        """Perform HTTPS GET without following redirects to private/non-HTTPS destinations."""
        current_url = cls.normalize_github_raw_url(url)
        for _ in range(max_redirects + 1):
            ok, msg, safe_url = cls.validate_https_url(current_url)
            if not ok or not safe_url:
                raise ValueError(msg)
            resp = requests.get(
                safe_url,
                headers=headers or {"User-Agent": cls.USER_AGENT},
                timeout=cls.REQUEST_TIMEOUT,
                allow_redirects=False,
                stream=stream
            )
            if resp.is_redirect or resp.is_permanent_redirect or resp.status_code in (301, 302, 303, 307, 308):
                loc = resp.headers.get("Location")
                resp.close()
                if not loc:
                    raise ValueError("Redirect without Location header.")
                current_url = cls.normalize_github_raw_url(urllib.parse.urljoin(safe_url, loc))
                continue
            return resp
        raise ValueError("Too many HTTPS redirects.")

    @classmethod
    def search_stackoverflow_https(
        cls,
        target_code: str,
        target_lang: str,
        threshold: float = 0.30
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Query Stack Overflow public HTTPS API and compare returned code blocks."""
        queries = cls.extract_search_queries(target_code, target_lang)
        if not queries:
            return [], {"platform": "Stack Overflow", "protocol": "HTTPS", "status": "skipped", "reason": "Insufficient distinctive tokens"}

        lang_tag = target_lang.lower().split()[0] if target_lang and target_lang != "Source Code" else ""
        if lang_tag == "shell":
            lang_tag = "bash"
        candidates_seen = set()
        matches: List[Dict[str, Any]] = []
        status_info = {"platform": "Stack Overflow", "protocol": "HTTPS", "status": "queried", "candidates_checked": 0}

        try:
            items: List[Dict[str, Any]] = []
            for q in queries:
                params = {
                    "order": "desc",
                    "sort": "relevance",
                    "site": "stackoverflow",
                    "q": q,
                    "pagesize": 5,
                    "filter": "withbody"
                }
                if lang_tag in ("python", "javascript", "java", "c", "c++", "c#", "go", "rust", "php", "ruby", "sql", "html", "css", "typescript", "bash"):
                    params["tagged"] = lang_tag

                resp = requests.get(
                    "https://api.stackexchange.com/2.3/search/advanced",
                    params=params,
                    headers={"User-Agent": cls.USER_AGENT, "Accept": "application/json"},
                    timeout=cls.REQUEST_TIMEOUT
                )

                if resp.status_code == 429 or resp.status_code == 400:
                    status_info["status"] = "rate_limited"
                    status_info["http_status"] = resp.status_code
                    return [], status_info
                if resp.status_code != 200:
                    status_info["status"] = "unavailable"
                    status_info["http_status"] = resp.status_code
                    return [], status_info

                data = resp.json()
                items = data.get("items", [])[:5]
                if items:
                    break

            question_ids = [str(item["question_id"]) for item in items if item.get("question_id")]

            # Also fetch answers with body when questions exist
            answers_by_q: Dict[int, List[Dict[str, Any]]] = {}
            if question_ids:
                ans_resp = requests.get(
                    f"https://api.stackexchange.com/2.3/questions/{';'.join(question_ids)}/answers",
                    params={"order": "desc", "sort": "votes", "site": "stackoverflow", "pagesize": 10, "filter": "withbody"},
                    headers={"User-Agent": cls.USER_AGENT, "Accept": "application/json"},
                    timeout=cls.REQUEST_TIMEOUT
                )
                if ans_resp.status_code == 200:
                    for ans in ans_resp.json().get("items", []):
                        qid = ans.get("question_id")
                        if qid:
                            answers_by_q.setdefault(qid, []).append(ans)

            for item in items:
                qid = item.get("question_id")
                q_link = item.get("link") or f"https://stackoverflow.com/questions/{qid}"
                q_title = html.unescape(item.get("title", "Stack Overflow Question"))

                # Gather code blocks from answers first, then question body
                code_sources: List[Tuple[str, str, str]] = []
                for ans in answers_by_q.get(qid, [])[:3]:
                    aid = ans.get("answer_id")
                    ans_link = f"https://stackoverflow.com/a/{aid}" if aid else q_link
                    owner = (ans.get("owner") or {}).get("display_name", "Stack Overflow Contributor")
                    for block in cls._extract_code_blocks_from_html(ans.get("body", "")):
                        code_sources.append((block, ans_link, owner))

                q_owner = (item.get("owner") or {}).get("display_name", "Stack Overflow Contributor")
                for block in cls._extract_code_blocks_from_html(item.get("body", "")):
                    code_sources.append((block, q_link, q_owner))

                for block, src_url, author in code_sources:
                    if status_info["candidates_checked"] >= cls.MAX_CANDIDATES_PER_SOURCE:
                        break
                    sig = hash(block[:200])
                    if sig in candidates_seen:
                        continue
                    candidates_seen.add(sig)
                    status_info["candidates_checked"] += 1

                    comp = CodeSimilarityEngine.compare_code(
                        target_code,
                        block,
                        target_lang=target_lang,
                        reference_lang=target_lang,
                        threshold=threshold
                    )
                    if comp["similarity_score"] >= (threshold * 100.0) and comp["detection_status_code"] != "no_match":
                        matches.append({
                            "source_origin": "online_https",
                            "source_platform": "Stack Overflow",
                            "repository_name": q_title,
                            "source_url": src_url,
                            "creator_info": author,
                            "license_info": "CC BY-SA 4.0 (Stack Overflow)",
                            "reference_file_name": f"stackoverflow_{qid}.txt",
                            "reference_code": block,
                            "comparison": comp
                        })

        except requests.Timeout:
            status_info["status"] = "timeout"
        except Exception as exc:
            status_info["status"] = "offline_or_unreachable"
            status_info["error"] = str(exc)

        return matches, status_info

    @classmethod
    def search_github_https(
        cls,
        target_code: str,
        target_lang: str,
        threshold: float = 0.30
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Query GitHub Code Search API over HTTPS when GITHUB_TOKEN/GH_TOKEN is configured.
        """
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            return [], {
                "platform": "GitHub",
                "protocol": "HTTPS",
                "status": "auth_required",
                "reason": "GitHub Code Search API requires GITHUB_TOKEN environment variable."
            }

        queries = cls.extract_search_queries(target_code, target_lang)
        if not queries:
            return [], {"platform": "GitHub", "protocol": "HTTPS", "status": "skipped", "reason": "Insufficient distinctive tokens"}

        status_info = {"platform": "GitHub", "protocol": "HTTPS", "status": "queried", "candidates_checked": 0}
        matches: List[Dict[str, Any]] = []

        try:
            lang_q = target_lang.lower().split()[0]
            if lang_q == "c#":
                lang_q = "csharp"
            headers = {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": cls.USER_AGENT
            }
            gh_items: List[Dict[str, Any]] = []
            for q in queries:
                q_str = q
                if lang_q in ("python", "javascript", "typescript", "java", "c", "c++", "csharp", "go", "rust", "php", "ruby", "html", "css", "sql"):
                    q_str = f"{q_str} language:{lang_q}"

                resp = requests.get(
                    "https://api.github.com/search/code",
                    params={"q": q_str, "per_page": 5},
                    headers=headers,
                    timeout=cls.REQUEST_TIMEOUT
                )
                if resp.status_code in (401, 403, 429):
                    status_info["status"] = "rate_limited_or_unauthorized"
                    status_info["http_status"] = resp.status_code
                    return [], status_info
                if resp.status_code != 200:
                    status_info["status"] = "unavailable"
                    status_info["http_status"] = resp.status_code
                    return [], status_info

                gh_items = resp.json().get("items", [])[:cls.MAX_CANDIDATES_PER_SOURCE]
                if gh_items:
                    break

            for item in gh_items:
                html_url = item.get("html_url", "")
                raw_url = cls.normalize_github_raw_url(html_url)
                repo_meta = item.get("repository") or {}
                repo_name = repo_meta.get("full_name", "GitHub Repository")
                owner_login = (repo_meta.get("owner") or {}).get("login", "GitHub Author")
                file_name = item.get("name", "source_file")

                if not raw_url.startswith("https://"):
                    continue

                raw_resp = requests.get(
                    raw_url,
                    headers={"User-Agent": cls.USER_AGENT},
                    timeout=cls.REQUEST_TIMEOUT
                )
                if raw_resp.status_code != 200 or len(raw_resp.content) > cls.MAX_DOWNLOAD_BYTES:
                    continue

                status_info["candidates_checked"] += 1
                ref_code = raw_resp.text
                ref_lang = CodeSimilarityEngine.detect_language(file_name, ref_code)
                comp = CodeSimilarityEngine.compare_code(
                    target_code,
                    ref_code,
                    target_lang=target_lang,
                    reference_lang=ref_lang,
                    threshold=threshold
                )
                if comp["similarity_score"] >= (threshold * 100.0) and comp["detection_status_code"] != "no_match":
                    matches.append({
                        "source_origin": "online_https",
                        "source_platform": "GitHub",
                        "repository_name": repo_name,
                        "source_url": html_url,
                        "creator_info": owner_login,
                        "license_info": ((repo_meta.get("license") or {}).get("spdx_id") or "Public GitHub Repository"),
                        "reference_file_name": file_name,
                        "reference_code": ref_code,
                        "comparison": comp
                    })

        except requests.Timeout:
            status_info["status"] = "timeout"
        except Exception as exc:
            status_info["status"] = "offline_or_unreachable"
            status_info["error"] = str(exc)

        return matches, status_info

    @classmethod
    def check_specific_https_url(
        cls,
        target_code: str,
        target_lang: str,
        source_url: str,
        threshold: float = 0.30
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Fetch and compare against a user-specified public HTTPS code URL."""
        ok, msg, safe_url = cls.validate_https_url(source_url)
        if not ok:
            return [], {"platform": "Direct HTTPS URL", "protocol": "HTTPS", "status": "rejected", "reason": msg, "url": source_url}

        fetch_url = cls.normalize_github_raw_url(safe_url)
        parsed = urllib.parse.urlparse(fetch_url)
        host = parsed.netloc.lower()
        platform = "GitHub" if "github" in host else ("Stack Overflow" if "stackoverflow" in host else host)

        status_info = {"platform": platform, "protocol": "HTTPS", "status": "queried", "url": safe_url, "candidates_checked": 0}
        matches: List[Dict[str, Any]] = []

        try:
            resp = cls._safe_https_get(
                fetch_url,
                headers={"User-Agent": cls.USER_AGENT},
                stream=True
            )
            if resp.status_code != 200:
                status_info["status"] = "unavailable"
                status_info["http_status"] = resp.status_code
                return [], status_info

            chunks = []
            total = 0
            for chunk in resp.iter_content(chunk_size=16384):
                chunks.append(chunk)
                total += len(chunk)
                if total > cls.MAX_DOWNLOAD_BYTES:
                    break
            raw_text = b"".join(chunks).decode(resp.encoding or "utf-8", errors="replace")

            content_type = resp.headers.get("Content-Type", "").lower()
            candidates: List[str] = []
            if "html" in content_type or "<html" in raw_text[:400].lower():
                candidates = cls._extract_code_blocks_from_html(raw_text)
            else:
                candidates = [raw_text]

            file_name = parsed.path.rsplit("/", 1)[-1] or "remote_source.txt"
            for idx, cand in enumerate(candidates[:cls.MAX_CANDIDATES_PER_SOURCE]):
                status_info["candidates_checked"] += 1
                cand_lang = CodeSimilarityEngine.detect_language(file_name, cand)
                comp = CodeSimilarityEngine.compare_code(
                    target_code,
                    cand,
                    target_lang=target_lang,
                    reference_lang=cand_lang,
                    threshold=threshold
                )
                if comp["similarity_score"] >= (threshold * 100.0) and comp["detection_status_code"] != "no_match":
                    matches.append({
                        "source_origin": "online_https",
                        "source_platform": platform,
                        "repository_name": f"{host}{parsed.path[:60]}",
                        "source_url": safe_url,
                        "creator_info": host,
                        "license_info": "Public Web Source",
                        "reference_file_name": file_name if idx == 0 else f"{file_name}#block{idx+1}",
                        "reference_code": cand,
                        "comparison": comp
                    })

        except ValueError as exc:
            status_info["status"] = "rejected"
            status_info["reason"] = str(exc)
        except requests.Timeout:
            status_info["status"] = "timeout"
        except Exception as exc:
            status_info["status"] = "offline_or_unreachable"
            status_info["error"] = str(exc)

        return matches, status_info

    @classmethod
    def search_online_sources(
        cls,
        target_code: str,
        target_lang: str,
        threshold: float = 0.30,
        enable_online: bool = True,
        target_source_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute HTTPS online public repository search across supported platforms.
        Returns matched items and transparent scope/limitation telemetry.
        """
        all_matches: List[Dict[str, Any]] = []
        sources_status: List[Dict[str, Any]] = []

        if target_source_url and target_source_url.strip():
            url_matches, url_status = cls.check_specific_https_url(
                target_code, target_lang, target_source_url.strip(), threshold=threshold
            )
            all_matches.extend(url_matches)
            sources_status.append(url_status)

        if enable_online:
            so_matches, so_status = cls.search_stackoverflow_https(target_code, target_lang, threshold=threshold)
            all_matches.extend(so_matches)
            sources_status.append(so_status)

            gh_matches, gh_status = cls.search_github_https(target_code, target_lang, threshold=threshold)
            all_matches.extend(gh_matches)
            sources_status.append(gh_status)
        else:
            sources_status.append({
                "platform": "Online HTTPS Search",
                "protocol": "HTTPS",
                "status": "disabled_by_user"
            })

        return {
            "matches": all_matches,
            "sources_status": sources_status,
            "limitation_notice": (
                "VARSA Shield AI checks the local indexed repository corpus plus reachable public HTTPS APIs "
                "(Stack Overflow API, optional GitHub Code Search API with GITHUB_TOKEN, and specified HTTPS URLs). "
                "It does not scan the entire internet or private/paywalled repositories."
            )
        }
