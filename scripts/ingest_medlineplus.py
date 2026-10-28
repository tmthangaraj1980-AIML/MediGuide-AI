"""Download official MedlinePlus health-topic XML and build Stage 1B JSON.
Run from project root: python scripts/ingest_medlineplus.py
"""
import json
import re
import shutil
import zipfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from defusedxml import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / 'data'
OUT = DATA_DIR / 'articles.json'
XML_PAGE = 'https://medlineplus.gov/xml.html'
LIMIT = 100
KEYWORDS = {
    'Diet and Nutrition': ['nutrition', 'diet', 'food', 'eating', 'vitamin', 'mineral', 'fiber', 'protein', 'vegetarian'],
    'Obesity and Weight Loss': ['obesity', 'overweight', 'weight control', 'weight loss', 'body weight'],
    'Lifestyle and Wellness': ['exercise', 'physical activity', 'fitness', 'wellness', 'stress', 'sleep', 'healthy living'],
    'Health Tips': ['prevention', 'child health', 'older adults', 'personal health', 'hygiene', 'screening'],
    'Nutrition Facts': ['nutrients', 'vitamins', 'minerals', 'food safety', 'carbohydrate'],
    'Beauty Tips': ['skin care', 'skin health', 'hair', 'sun exposure'],
    'Home Remedies': ['self-care', 'home care'],
    'Complementary Medicine': ['complementary', 'integrative', 'acupuncture', 'herbal'],
}


def download_xml():
    response = requests.get(XML_PAGE, timeout=30)
    response.raise_for_status()
    page = BeautifulSoup(response.text, 'html.parser')
    links = [urljoin(XML_PAGE, a['href']) for a in page.select('a[href]')
             if re.search(r'mplus_topics_compressed_\d{4}-\d{2}-\d{2}\.zip$', a['href'])]
    if not links:
        raise RuntimeError('Official compressed XML link not found. Check medlineplus.gov/xml.html')
    url = sorted(set(links), reverse=True)[0]
    print('Downloading:', url)
    archive_response = requests.get(url, timeout=120)
    archive_response.raise_for_status()
    with zipfile.ZipFile(BytesIO(archive_response.content)) as archive:
        xml_names = [n for n in archive.namelist() if n.lower().endswith('.xml') and not n.startswith('__MACOSX/')]
        if not xml_names:
            raise RuntimeError('ZIP contains no XML file')
        xml_bytes = archive.read(xml_names[0])
    return xml_bytes, url


def clean_text(element):
    """Extract readable paragraphs and lists from XML containing escaped HTML.

    The source may contain literal <p> elements or HTML-escaped markup.
    Never use this HTML directly in the browser.
    """
    if element is None:
        return ''
    raw = ET.tostring(element, encoding='unicode', method='xml')
    raw = re.sub(r'^<[^>]+>|</[^>]+>$', '', raw, flags=re.DOTALL)
    import html
    raw = html.unescape(raw)
    soup = BeautifulSoup(raw, 'html.parser')
    for tag in soup(['script', 'style', 'iframe', 'form']):
        tag.decompose()
    for tag in soup.find_all(['li']):
        tag.insert_before('\n• ')
        tag.append('\n')
    for tag in soup.find_all(['p', 'div', 'h1', 'h2', 'h3', 'h4', 'br', 'ul', 'ol']):
        tag.insert_before('\n')
        if tag.name != 'br':
            tag.append('\n')
    text = soup.get_text(separator=' ', strip=False)
    lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in text.splitlines()]
    return '\n\n'.join(line for line in lines if line)


def classify(title, groups):
    # Topic names are weighted more strongly than broad MedlinePlus group labels.
    title_lower = title.lower()
    group_lower = ' '.join(groups).lower()
    best, score = None, 0
    for category, terms in KEYWORDS.items():
        points = sum(3 for term in terms if term in title_lower)
        points += sum(1 for term in terms if term in group_lower)
        if points > score:
            best, score = category, points
    return best


def parse_topics(xml_bytes):
    root = ET.fromstring(xml_bytes)
    output = []
    seen = set()
    for node in root.findall('.//health-topic'):
        if node.get('language', '').lower() != 'english':
            continue
        title = node.get('title', '').strip()
        identifier = node.get('id', '').strip()
        source_url = node.get('url', '').strip()
        groups = [g.text.strip() for g in node.findall('group') if g.text]
        category = classify(title, groups)
        summary = clean_text(node.find('full-summary'))
        if not (title and identifier and source_url.startswith('https://medlineplus.gov/') and category and len(summary) >= 120):
            continue
        if identifier in seen:
            continue
        seen.add(identifier)
        output.append({
            'id': f'mlp-{identifier}',
            'category': category,
            'title': title,
            'summary': node.get('meta-desc', '').strip() or summary[:240],
            'sections': [{'id': 'overview', 'heading': 'Overview', 'text': summary}],
            'suggested_questions': [f'What does this article say about {title.lower()}?', 'What are the main points of this article?'],
            'faq': [],
            'source': {'provider': 'MedlinePlus', 'url': source_url, 'groups': groups},
            'review_status': 'imported_unreviewed',
        })
    return sorted(output, key=lambda a: (a['category'], a['title'].lower()))[:LIMIT]


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    xml_bytes, url = download_xml()
    articles = parse_topics(xml_bytes)
    if len(articles) < 10:
        raise RuntimeError(f'Only {len(articles)} topics matched. Existing articles.json was not changed.')
    if OUT.exists():
        shutil.copy2(OUT, DATA_DIR / 'articles_stage1_backup.json')
    OUT.write_text(json.dumps(articles, indent=2, ensure_ascii=False), encoding='utf-8')
    report = {
        'download_url': url,
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'article_count': len(articles),
        'categories': {c: sum(a['category'] == c for a in articles) for c in KEYWORDS},
        'note': 'Automatically mapped categories; requires review. No LLM answers generated.'
    }
    (DATA_DIR / 'ingestion_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Imported articles:', len(articles))
    print('Category counts:', report['categories'])
    print('Saved:', OUT)
    print('Backup:', DATA_DIR / 'articles_stage1_backup.json')


if __name__ == '__main__':
    main()
