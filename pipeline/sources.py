"""Look up public brand names only. Never fetch arbitrary URLs from metadata."""
import json
import re
from urllib.parse import urlencode, quote, urlsplit
from urllib.request import Request, urlopen


def query(**params):
    url = 'https://www.wikidata.org/w/api.php?' + urlencode(dict(format='json', **params))
    req = Request(url, headers={'User-Agent':'SVG-LAB/1.0 (https://github.com/TAVCR/svg-lab)'})
    with urlopen(req, timeout=5) as response:
        data = json.loads(response.read(4000000))
    if 'error' in data:
        raise ValueError('Wikidata unavailable')
    return data


def values(entity, prop):
    for claim in entity.get('claims', {}).get(prop, []):
        if claim.get('rank') == 'deprecated':
            continue
        value = claim.get('mainsnak', {}).get('datavalue', {}).get('value')
        if isinstance(value, str):
            yield value


def official_asset(entity, name, site):
    if not site:
        return None
    domain = urlsplit(site).hostname.removeprefix('www.')
    for claim in entity.get('claims', {}).get('P154', []):
        if claim.get('mainsnak', {}).get('datavalue', {}).get('value') != name:
            continue
        for ref in claim.get('references', []):
            for snak in ref.get('snaks', {}).get('P854', []):
                url = snak.get('datavalue', {}).get('value', '')
                if not re.fullmatch(r'https://[a-zA-Z0-9.-]+/[^\s]*',url):
                    continue
                parsed = urlsplit(url)
                if (parsed.hostname == domain or parsed.hostname.endswith('.'+domain)) and parsed.path.lower().endswith(('.svg','.png')):
                    return url
    return None


def lookup(brand):
    hits = query(action='wbsearchentities', search=brand, language='en', limit=4)['search']
    if not hits:
        return []
    ids = '|'.join(h['id'] for h in hits)
    entities = query(action='wbgetentities', ids=ids, props='claims')['entities']
    results = []
    seen = set()
    for hit in hits:
        entity = entities.get(hit['id'], {})
        site = next((s for s in values(entity,'P856') if re.fullmatch(r'https://[a-zA-Z0-9.-]+(?:/[^\s]*)?',s)), None)
        for name in values(entity,'P154'):
            if name in seen or not name.lower().endswith(('.svg','.png')):
                continue
            seen.add(name)
            title = quote(name.replace(' ','_'), safe='')
            base = 'https://commons.wikimedia.org/wiki/'
            results.append(dict(label=hit['label'], site=site, official=official_asset(entity,name,site), format=name[-3:].upper(),
                                file=base+'Special:FilePath/'+title, source=base+'File:'+title))
    return sorted(results,key=lambda item: not item['official'])[:4]
