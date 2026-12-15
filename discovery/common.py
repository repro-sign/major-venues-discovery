"""Shared record format, search patterns and cached HTTP for all harvesters. Standard library only."""
import hashlib, html, http.client, json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
RAW = ROOT / "data" / "raw"
UA = "major-venues-discovery/1.0 (literature survey)"

# High recall on purpose: hits are candidates, and every one is screened afterwards.
# (?<![a-z]) keeps "design generation" and "assigned language" out.
STRONG = re.compile(
    r"(?<![a-z])(?:sign(?:ed)?[- ]?languages?|signwriting|hamnosys|finger[- ]?spell|\bdeaf\b|hard[- ]of[- ]hearing"
    r"|sign(?:ing)? avatars?|sign (?:recognition|spotting|translation|production|generation|segmentation|retrieval|lexicon|corpus|corpora|gloss|video|word|sentence)s?"
    r"|(?:continuous|isolated|word[- ]level) signs?\b|sign-to-|text2sign|sign2(?:text|gloss|gpt|vec)|text2gloss|gloss2text|gloss-to-text|text-to-gloss|gloss[- ]free"
    r"|langues? des signes|lengua de (?:signos|señas)|língua (?:brasileira )?de sinais|gebärden"
    r"|phoenix[- ]?(?:2014|14t|weather)|how2sign|youtube-asl|wlasl|ms-asl|csl-daily|openasl|bobsl|autsl)|-to-sign\b", re.I)
# Ambiguous on their own (traffic signs, sign of a number, loss names): worth a look in a title only.
TITLE_ONLY = re.compile(
    r"\bsign(?:ing|ers?|s)?\b|\b(?-i:[Ss]ign(?=[A-Z0-9])\w+)|\b(?-i:S[Ii][Gg][Nn]\w*(?:BERT|GPT|LLM|CLIP|[Nn]et|[Ff]ormer|Diff|Gen|Mo))\b"
    r"|\bgloss(?:es)?\b|\b(?:ASL|BSL|DGS|LSF|NGT|LSE|GSL|CSL|ISL|KSL|JSL|LIS|LIBRAS|VGT|LSA|TSL|PJM)\b|\bmouthings?\b", re.I)


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def matches(title, abstract=""):
    """Returns the sorted search terms that hit, or [] when the paper is not a candidate."""
    hits = {m.group(0).lower() for t in (title, abstract) for m in STRONG.finditer(t or "")}
    hits |= {"title:" + m.group(0).lower() for m in TITLE_ONLY.finditer(title or "")}
    return sorted(hits)


def title_key(title):
    s = unicodedata.normalize("NFKD", clean(title)).lower()
    return re.sub(r"[^0-9a-z]+", "", "".join(c for c in s if not unicodedata.combining(c)))


def record(*, source, title, year, venue, url, authors=(), abstract="", pdf_url="", doi="", track="main",
           venue_name="", arxiv_id="", openreview_id="", all_volume=False, ids=None):
    """One candidate. venue is a short label (CVPR, ECCV, NeurIPS); track is main, workshop, findings, journal...
    all_volume marks papers taken because their whole volume is about sign language."""
    return dict(source=source, title=clean(title), authors=[clean(a) for a in authors], year=int(year), venue=venue,
                track=track, venue_name=clean(venue_name), url=url, pdf_url=pdf_url, doi=doi.lower(),
                arxiv_id=arxiv_id, openreview_id=openreview_id, abstract=clean(abstract),
                matched=matches(title, abstract), all_volume=all_volume, ids=ids or {})


def cache_file(url, data=None):
    """Where get() keeps the answer for this request."""
    return CACHE / hashlib.sha1(url.encode() + (json.dumps(data).encode() if data is not None else b"")).hexdigest()


def get(url, *, data=None, headers=None, delay=0.5, tries=8, binary=False):
    """Cached GET (or POST when data is given). Raises after the last try, so gaps are never silent."""
    f = cache_file(url, data)
    body = json.dumps(data).encode() if data is not None else None
    if f.exists():
        raw = f.read_bytes()
    else:
        h = {"User-Agent": UA, **({"Content-Type": "application/json"} if body else {}), **(headers or {})}
        for k in range(tries):
            try:
                # The cache key stays the url as given; only the request is percent-encoded (spaces in CVF paths).
                safe = urllib.parse.quote(url, safe=":/?&=%#~+,;@!$'()*[]")
                with urllib.request.urlopen(urllib.request.Request(safe, body, h), timeout=90) as r:
                    raw = r.read()
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
                code = getattr(e, "code", None)
                if code in (400, 401, 403, 404, 410) or k == tries - 1:
                    raise
                time.sleep(min(60, 3 * 2 ** k))
        # An anti-bot page arrives as HTTP 200; caching it would turn it into data.
        title = re.search(rb"<title>(.*?)</title>", raw[:20000], re.S | re.I)
        if title and re.search(rb"not a bot|just a moment|attention required", title[1], re.I):
            raise RuntimeError(f"anti-bot challenge instead of content: {url}")
        CACHE.mkdir(exist_ok=True)
        f.write_bytes(raw)
        time.sleep(delay)
    return raw if binary else raw.decode("utf-8", "replace")


def save(name, records, coverage):
    """Writes data/raw/<name>.jsonl and <name>.coverage.json.
    coverage: list of {venue, year, track, listed, matched, url, note}; listed = papers scanned in that volume."""
    RAW.mkdir(parents=True, exist_ok=True)
    records = sorted(records, key=lambda r: (r["venue"], r["year"], r["track"], r["title"]))
    (RAW / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    (RAW / f"{name}.coverage.json").write_text(json.dumps(coverage, indent=1, ensure_ascii=False) + "\n")
    print(f"{name}: {len(records)} candidates from {sum(c['listed'] or 0 for c in coverage)} papers", file=sys.stderr)
