"""
VARSA Shield AI — Website & Link Forensic Analysis Engine
Safe, SSRF-protected web crawler and link graph extractor.
Parses page metadata, headings, paragraphs, outbound links, and assets
for copyright plagiarism comparison and link relationship mapping.
"""
import re
import socket
import ipaddress
import urllib.parse
from html.parser import HTMLParser
from datetime import datetime
from typing import Dict, Any, List, Optional
import requests


class SafeHTMLParser(HTMLParser):
    """Clean HTML parser that strips scripts, styles, and extracts structured text & links."""
    def __init__(self):
        super().__init__()
        self.in_script = False
        self.in_style = False
        self.in_title = False
        self.title = ""
        self.meta_desc = ""
        self.headings = []
        self.paragraphs = []
        self.links = []
        self.images = []
        self._current_tag = ""
        self._current_text = []

    def handle_starttag(self, tag, attrs):
        self._current_tag = tag.lower()
        attr_dict = dict(attrs)

        if self._current_tag in ('script', 'noscript'):
            self.in_script = True
        elif self._current_tag == 'style':
            self.in_style = True
        elif self._current_tag == 'title':
            self.in_title = True
        elif self._current_tag == 'meta':
            name = attr_dict.get('name', '').lower() or attr_dict.get('property', '').lower()
            if 'description' in name or 'og:description' in name:
                self.meta_desc = attr_dict.get('content', '')
        elif self._current_tag == 'a':
            href = attr_dict.get('href', '')
            if href and not href.startswith(('javascript:', '#', 'mailto:', 'tel:')):
                self.links.append({
                    "href": href,
                    "text": ""
                })
        elif self._current_tag == 'img':
            src = attr_dict.get('src', '')
            alt = attr_dict.get('alt', '')
            if src:
                self.images.append({"src": src, "alt": alt})

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ('script', 'noscript'):
            self.in_script = False
        elif tag == 'style':
            self.in_style = False
        elif tag == 'title':
            self.in_title = False
        elif tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            text = " ".join(self._current_text).strip()
            if text:
                self.headings.append({"tag": tag, "text": text})
            self._current_text = []
        elif tag == 'p':
            text = " ".join(self._current_text).strip()
            if text:
                self.paragraphs.append(text)
            self._current_text = []

    def handle_data(self, data):
        if self.in_script or self.in_style:
            return
        if self.in_title:
            self.title += data.strip() + " "
        elif self._current_tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'div', 'span', 'li', 'td'):
            cleaned = data.strip()
            if cleaned:
                self._current_text.append(cleaned)


class WebAndLinkEngine:
    USER_AGENT = "VARSAShieldAI-ForensicBot/2.4 (+https://varsashield.ai/bot-info)"
    TIMEOUT = 10  # seconds

    @classmethod
    def validate_and_sanitize_url(cls, target_url: str) -> Tuple[bool, str, Optional[str]]:
        """
        SSRF Protection: Ensure URL has valid http/https scheme and does NOT resolve
        to loopback (127.0.0.1), private RFC1918 (10.x, 192.168.x, 172.16-31.x),
        link-local/cloud metadata (169.254.169.254), or multicast addresses.
        """
        if not target_url:
            return False, "URL is required", None

        url = target_url.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        try:
            parsed = urllib.parse.urlparse(url)
            hostname = parsed.hostname
            if not hostname:
                return False, "Invalid hostname in URL", None

            # Resolve hostname to IPv4/IPv6 addresses
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_str = item[4][0]
                ip_obj = ipaddress.ip_address(ip_str)

                # Strict SSRF Filter
                if ip_obj.is_loopback or ip_obj.is_private or ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_reserved:
                    return False, f"Access to private/internal network destination ({ip_str}) is blocked for security.", None

            return True, "Valid public URL", url
        except socket.gaierror:
            return False, f"Could not resolve host '{parsed.hostname}'. Domain may not exist.", None
        except Exception as e:
            return False, f"URL validation error: {str(e)}", None

    @classmethod
    def fetch_and_parse_website(cls, url: str) -> Dict[str, Any]:
        """
        Safely fetch public website and parse metadata, headings, paragraphs,
        and outbound link structures without executing JavaScript.
        """
        is_valid, msg, safe_url = cls.validate_and_sanitize_url(url)
        if not is_valid:
            return {
                "success": False,
                "error": msg,
                "status_code": 0
            }

        headers = {
            "User-Agent": cls.USER_AGENT,
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"
        }

        try:
            start_time = datetime.utcnow()
            response = requests.get(
                safe_url,
                headers=headers,
                timeout=cls.TIMEOUT,
                allow_redirects=True,
                stream=True
            )
            # Limit download to first 2MB to prevent decompression bombs
            content_chunks = []
            size = 0
            for chunk in response.iter_content(chunk_size=16384):
                content_chunks.append(chunk)
                size += len(chunk)
                if size > 2 * 1024 * 1024:
                    break

            raw_html = b"".join(content_chunks).decode(response.encoding or 'utf-8', errors='replace')
            latency_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

            # Parse with safe HTML parser
            parser = SafeHTMLParser()
            parser.feed(raw_html)

            domain = urllib.parse.urlparse(response.url).netloc
            title = parser.title.strip() or domain

            all_paragraphs = "\n\n".join(parser.paragraphs)
            headings_text = "\n".join([f"[{h['tag'].upper()}] {h['text']}" for h in parser.headings])
            extracted_text = f"TITLE: {title}\nDOMAIN: {domain}\n\nHEADINGS:\n{headings_text}\n\nBODY CONTENT:\n{all_paragraphs}"

            return {
                "success": True,
                "url": safe_url,
                "final_url": response.url,
                "domain": domain,
                "status_code": response.status_code,
                "latency_ms": latency_ms,
                "title": title,
                "meta_description": parser.meta_desc,
                "headings": parser.headings[:20],
                "paragraphs_count": len(parser.paragraphs),
                "links_count": len(parser.links),
                "images_count": len(parser.images),
                "extracted_text": extracted_text,
                "word_count": len(extracted_text.split()),
                "sample_links": parser.links[:15],
                "sample_images": parser.images[:10],
                "snapshot_timestamp": datetime.utcnow().isoformat()
            }
        except requests.Timeout:
            return {"success": False, "error": f"Target server timed out after {cls.TIMEOUT} seconds."}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    @classmethod
    def analyze_link_relationships(cls, url: str) -> Dict[str, Any]:
        """
        Link Analysis: Extracts domain hierarchy, redirect chains, protocols,
        and generates a node/link graph dataset for relationship visualization.
        """
        web_res = cls.fetch_and_parse_website(url)
        if not web_res.get("success"):
            return web_res

        parsed = urllib.parse.urlparse(web_res["final_url"])
        root_domain = parsed.netloc

        nodes = [{"id": root_domain, "type": "root", "label": root_domain, "status": web_res["status_code"]}]
        links = []

        seen_domains = set()
        for l in web_res.get("sample_links", []):
            try:
                tgt = urllib.parse.urljoin(web_res["final_url"], l["href"])
                tgt_parsed = urllib.parse.urlparse(tgt)
                tgt_domain = tgt_parsed.netloc or root_domain

                if tgt_domain not in seen_domains and tgt_domain != root_domain:
                    seen_domains.add(tgt_domain)
                    nodes.append({
                        "id": tgt_domain,
                        "type": "outbound",
                        "label": tgt_domain
                    })
                    links.append({
                        "source": root_domain,
                        "target": tgt_domain
                    })
            except Exception:
                pass

        web_res["graph"] = {
            "nodes": nodes[:25],
            "links": links[:30]
        }
        return web_res
