"""Search OpenAlex and Crossref, prioritizing exact-title matches and OA records."""
import re
import requests


def _norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', (s or '').lower()).strip()


def _oa_location(work):
    locations = [work.get('best_oa_location'), work.get('primary_location')] + (work.get('locations') or [])
    for loc in locations:
        if not isinstance(loc, dict) or loc.get('is_oa') is False:
            continue
        url = loc.get('landing_page_url') or ''
        pdf = loc.get('pdf_url') or ''
        for value in (url, pdf):
            if re.match(r'https://(?:www\.)?arxiv\.org/(?:abs|pdf)/', value, re.I):
                return value, True
    for loc in locations:
        if isinstance(loc, dict) and loc.get('is_oa') is not False and loc.get('pdf_url'):
            return None, True
    return None, False


def search_openalex(query, limit=15):
    response = requests.get('https://api.openalex.org/works', params={'search': query, 'per-page': min(limit, 25)}, headers={'User-Agent': 'ResearchIQ/1.0 (university research project)'}, timeout=15)
    response.raise_for_status()
    results = []
    for work in response.json().get('results', []):
        title = work.get('display_name') or work.get('title')
        if not title:
            continue
        authors = ', '.join((entry.get('author') or {}).get('display_name', '') for entry in (work.get('authorships') or [])[:12])
        arxiv_url, has_pdf = _oa_location(work)
        doi = work.get('doi')
        url = arxiv_url or doi or (work.get('primary_location') or {}).get('landing_page_url')
        if not url:
            continue
        results.append({'title': title, 'authors': authors or 'Unknown author', 'abstract': None, 'year': work.get('publication_year'), 'source': 'OpenAlex (open-access PDF listed)' if has_pdf else 'OpenAlex', 'url': url, 'pdf_path': None, '_has_pdf': has_pdf, '_cited': work.get('cited_by_count') or 0})
    return results


def search_researchiq(query, crossref_search, limit=10):
    results = []
    try:
        results.extend(search_openalex(query, 20))
    except (requests.RequestException, ValueError):
        pass  # Crossref remains available when OpenAlex is down.
    try:
        results.extend(crossref_search(query, limit=15))
    except (requests.RequestException, ValueError):
        if not results:
            raise
    wanted = _norm(query)
    words = set(wanted.split())
    def score(p):
        title = _norm(p.get('title'))
        overlap = len(words & set(title.split())) / max(len(words), 1)
        return (int(title == wanted), overlap, int(bool(p.get('_has_pdf'))), p.get('_cited') or 0)
    results.sort(key=score, reverse=True)
    seen = set()
    output = []
    for item in results:
        key = (_norm(item.get('title')), item.get('year'), _norm(item.get('authors', '').split(',')[0]))
        if key in seen:
            continue
        seen.add(key)
        output.append({k: v for k, v in item.items() if not k.startswith('_')})
        if len(output) >= limit:
            break
    return output
