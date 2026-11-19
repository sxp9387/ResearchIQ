"""Find and download publicly available research PDFs for ResearchIQ.

Uses OpenAlex DOI metadata, with direct support for arXiv paper links.
Does not bypass paywalls or require an API key.
"""
import ipaddress
import os
import re
import socket
import tempfile
from urllib.parse import quote, unquote, urljoin, urlparse

import requests

MAX_PDF_BYTES = 20 * 1024 * 1024
HEADERS = {"User-Agent": "ResearchIQ/1.0 (academic research project)", "Accept": "application/json"}


class NoOpenAccessPDF(Exception):
    """A suitable publicly accessible PDF was not found."""


def extract_doi(paper_url):
    if not paper_url:
        return None
    value = str(paper_url).strip()
    value = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", value, flags=re.I)
    value = re.sub(r"^doi:\s*", "", value, flags=re.I)
    value = unquote(value).split("?", 1)[0].split("#", 1)[0].strip()
    return value if re.fullmatch(r"10\.\d{4,9}/\S+", value, flags=re.I) else None


def _arxiv_pdf_url(paper_url):
    if not paper_url:
        return None
    parsed = urlparse(str(paper_url).strip())
    if parsed.scheme != "https" or parsed.hostname not in ("arxiv.org", "www.arxiv.org"):
        return None
    match = re.fullmatch(r"/(?:abs|pdf)/(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)(?:\.pdf)?/?", parsed.path, re.I)
    return "https://arxiv.org/pdf/" + match.group(1) if match else None


def _check_public_https(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise NoOpenAccessPDF("PDF source must be a public HTTPS URL")
    try:
        port = parsed.port
    except ValueError as exc:
        raise NoOpenAccessPDF("Invalid PDF source port") from exc
    if port not in (None, 443):
        raise NoOpenAccessPDF("Nonstandard PDF source ports are blocked")
    try:
        addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise NoOpenAccessPDF("Could not resolve the PDF host") from exc
    if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
        raise NoOpenAccessPDF("Private or restricted PDF hosts are blocked")


def _download_pdf(url):
    session = requests.Session()
    session.trust_env = False
    try:
        current_url = url
        for _ in range(5):
            _check_public_https(current_url)
            with session.get(current_url, headers={"User-Agent": HEADERS["User-Agent"], "Accept": "application/pdf"}, timeout=(6, 25), stream=True, allow_redirects=False) as response:
                if response.status_code in (301, 302, 303, 307, 308):
                    target = response.headers.get("Location")
                    if not target:
                        raise NoOpenAccessPDF("PDF redirect had no destination")
                    current_url = urljoin(current_url, target)
                    continue
                response.raise_for_status()
                content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
                if content_type not in ("application/pdf", "application/octet-stream", ""):
                    raise NoOpenAccessPDF("The source returned a webpage rather than a PDF")
                length = response.headers.get("Content-Length")
                if length and int(length) > MAX_PDF_BYTES:
                    raise NoOpenAccessPDF("PDF exceeds the 20 MB limit")
                path = None
                try:
                    with tempfile.NamedTemporaryFile(prefix="researchiq_oa_", suffix=".pdf", delete=False) as out:
                        path = out.name
                        size = 0
                        for chunk in response.iter_content(chunk_size=65536):
                            if chunk:
                                size += len(chunk)
                                if size > MAX_PDF_BYTES:
                                    raise NoOpenAccessPDF("PDF exceeds the 20 MB limit")
                                out.write(chunk)
                    with open(path, "rb") as downloaded:
                        if downloaded.read(5) != b"%PDF-":
                            raise NoOpenAccessPDF("The downloaded file is not a PDF")
                    return path
                except Exception:
                    if path and os.path.exists(path):
                        os.unlink(path)
                    raise
        raise NoOpenAccessPDF("PDF source redirected too many times")
    finally:
        session.close()


def download_open_access_pdf(paper_url):
    """Return (temporary_pdf_path, source_url) for a paper URL/DOI."""
    candidates = []
    arxiv = _arxiv_pdf_url(paper_url)
    if arxiv:
        candidates.append(arxiv)

    doi = extract_doi(paper_url)
    if doi:
        work_url = "https://api.openalex.org/works/https://doi.org/" + quote(doi, safe="/")
        try:
            with requests.get(work_url, headers=HEADERS, timeout=(6, 15)) as response:
                if response.status_code == 404:
                    raise NoOpenAccessPDF("This DOI was not found in OpenAlex")
                response.raise_for_status()
                work = response.json()
        except requests.RequestException as exc:
            raise NoOpenAccessPDF("OpenAlex lookup failed; please try again later") from exc

        locations = [work.get("best_oa_location"), work.get("primary_location")]
        locations.extend(work.get("locations") or [])
        for location in locations:
            if not isinstance(location, dict) or location.get("is_oa") is False:
                continue
            pdf_url = location.get("pdf_url")
            if pdf_url and pdf_url not in candidates:
                candidates.append(pdf_url)

    if not candidates:
        if not doi and not arxiv:
            raise NoOpenAccessPDF("The saved paper link is not a DOI or arXiv paper link. Upload its PDF manually.")
        raise NoOpenAccessPDF("No open-access PDF link was listed for this paper. Upload its PDF manually.")

    for candidate in candidates[:8]:
        try:
            return _download_pdf(candidate), candidate
        except (NoOpenAccessPDF, requests.RequestException, OSError, ValueError):
            continue
    raise NoOpenAccessPDF("Open-access PDF links were found, but none could be downloaded. Upload the PDF manually.")
