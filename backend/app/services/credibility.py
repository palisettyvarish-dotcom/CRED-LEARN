"""
TruthGuard AI - Source Transparency & Credibility Analysis
Evaluates publisher signals, author attribution, citation index, and corroboration
WITHOUT treating domain reputation alone as proof of truth or falsity.
"""
import re
from typing import Optional, List, Dict
from urllib.parse import urlparse
from app.models.schemas import SourceTransparency

# Known domain registries for context (not as sole truth determiners)
KNOWN_FACT_CHECKERS = {
    "snopes.com", "politifact.com", "factcheck.org", "apnews.com/hub/ap-fact-check",
    "reuters.com/fact-check", "fullfact.org", "afp.com/en/fact-checking"
}

KNOWN_SATIRE_DOMAINS = {
    "theonion.com", "babylonbee.com", "clickhole.com", "newsthump.com", "thespoof.com"
}

KNOWN_INSTITUTIONAL_DOMAINS = {
    "nature.com", "science.org", "nih.gov", "cdc.gov", "who.int", "nasa.gov",
    "bls.gov", "fda.gov", "sec.gov", "noaa.gov", "un.org"
}

KNOWN_MAJOR_NEWS_DOMAINS = {
    "reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "nytimes.com",
    "washingtonpost.com", "wsj.com", "bloomberg.com", "theguardian.com",
    "npr.org", "pbs.org", "ft.com", "economist.com"
}

def clean_domain(url_or_domain: str) -> str:
    """Normalize URL or domain string to plain hostname."""
    if not url_or_domain:
        return "unknown"
    if "://" not in url_or_domain:
        url_or_domain = "https://" + url_or_domain
    try:
        parsed = urlparse(url_or_domain)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain or "unknown"
    except Exception:
        return url_or_domain.lower()

def count_in_text_citations(content: str) -> int:
    """Detect reference markers, footnotes, academic citations, or explicit attribution in text."""
    citation_patterns = [
        r'\[\d+\]',                          # [1], [2]
        r'\((?:19|20)\d{2}\)',                # (2024), (2021)
        r'according to [A-Z][a-zA-Z\s]+',    # according to Reuters, according to Dr. Smith
        r'published in [A-Z][a-zA-Z\s]+',    # published in Nature
        r'study conducted by [A-Z]',          # study conducted by Harvard
        r'data from the [A-Z]',               # data from the CDC
        r'https?://[^\s\)]+',                 # Raw hyperlinks
    ]
    total_matches = 0
    for pattern in citation_patterns:
        total_matches += len(re.findall(pattern, content, flags=re.IGNORECASE))
    return min(total_matches, 25)

def analyze_source_transparency(
    url: str,
    content: str,
    author: Optional[str] = None,
    published_date: Optional[str] = None,
    claim_corroboration_ratio: float = 0.5
) -> SourceTransparency:
    """
    Produce a distinct source transparency audit.
    Highlights author presence, citation hygiene, publisher type, and corroboration.
    """
    domain = clean_domain(url)
    citations_count = count_in_text_citations(content)
    
    # External link approximations
    link_matches = len(re.findall(r'https?://[^\s"\'<>]+', content))

    has_author = bool(author and author.strip() and author.lower() not in {"staff", "admin", "editorial", "none", "unknown"})
    has_date = bool(published_date and published_date.strip() and published_date.lower() not in {"none", "unknown"})

    is_satire = any(s in domain for s in KNOWN_SATIRE_DOMAINS)
    is_fact_checker = any(f in domain for f in KNOWN_FACT_CHECKERS)
    is_institutional = any(inst in domain for inst in KNOWN_INSTITUTIONAL_DOMAINS)
    is_major_news = any(news in domain for news in KNOWN_MAJOR_NEWS_DOMAINS)

    if is_satire:
        publisher_type = "Known Satire / Parody Publication"
        domain_trust = "Non-Literal / Humorous Content"
    elif is_fact_checker:
        publisher_type = "Independent Fact-Checking Organization"
        domain_trust = "Verified Fact-Checking Registry"
    elif is_institutional:
        publisher_type = "Academic / Governmental Institution"
        domain_trust = "Primary Institutional Authority"
    elif is_major_news:
        publisher_type = "Established News Organization"
        domain_trust = "Mainstream Journalistic Standards"
    else:
        publisher_type = "Independent Website / Digital Publisher"
        domain_trust = "Unindexed / Independent Outlet"

    # Evaluate Corroboration Status
    if claim_corroboration_ratio >= 0.7:
        corroboration = "High cross-source corroboration found across independent publishers."
    elif claim_corroboration_ratio >= 0.3:
        corroboration = "Moderate corroboration; some claims diverge from mainstream reporting."
    else:
        corroboration = "Low corroboration; primary claims are not backed by independent reporting."

    # Build human-readable transparency notes
    notes: List[str] = []
    
    if has_author:
        notes.append(f"Named author byline present: {author.strip()}")
    else:
        notes.append("No individual author byline detected (published anonymously or as staff).")

    if has_date:
        notes.append(f"Clear timestamp/publication date detected: {published_date.strip()}")
    else:
        notes.append("Lacks explicit publication timestamp; verify recency before sharing.")

    if citations_count >= 3:
        notes.append(f"Contains {citations_count} citations or source attributions within the text.")
    elif citations_count > 0:
        notes.append("Limited citations: article mentions few external sources.")
    else:
        notes.append("No direct citations, studies, or outbound references detected in the text.")

    if is_satire:
        notes.append("WARNING: This domain is a known satirical site; stories are fictional humor.")

    return SourceTransparency(
        domain=domain,
        publisher_type=publisher_type,
        domain_trust_indicator=domain_trust,
        is_known_fact_checker=is_fact_checker,
        is_known_satire=is_satire,
        has_author_byline=has_author,
        author_name=author if has_author else None,
        has_publication_date=has_date,
        publication_date=published_date if has_date else None,
        citations_count=citations_count,
        external_links_count=link_matches,
        corroboration_status=corroboration,
        transparency_notes=notes
    )
