#!/usr/bin/env python3
"""Rebuild layer-registry.yaml by enumerating the services listed in tools/registry-sources.json.

Standard library only. For every service it:
  * ArcGIS REST  - reads the service JSON (?f=json) and every layer JSON (/<id>?f=json)
  * WFS          - reads GetCapabilities (2.0.0, falling back to 1.1.0) and lists every FeatureType
  * checks the CORS header the browser app depends on (Origin: https://gallpeters.github.io)
and writes the verified result (or the real failure status) to layer-registry.yaml.

Usage:  python3 tools/discover_registry.py [--only provider_id ...] [--out layer-registry.yaml]
"""
import argparse, concurrent.futures as cf, datetime, json, re, ssl, sys, urllib.error, urllib.parse, urllib.request, zlib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://gallpeters.github.io'
UA = 'TerraCheck-registry-builder/1.0'
TIMEOUT = 40
CTX = ssl.create_default_context()
LAX_CTX = ssl._create_unverified_context()   # only used to tell "bad certificate" apart from "offline"
BAD_TLS_HOSTS = set()  # hosts whose certificate browsers reject (expired / invalid)

GEOM = {'esriGeometryPoint': 'point', 'esriGeometryMultipoint': 'point', 'esriGeometryPolyline': 'line',
        'esriGeometryPolygon': 'polygon', 'esriGeometryEnvelope': 'polygon', 'esriGeometryMultiPatch': 'multipatch'}


def iri_to_uri(url):
    """Percent-encodes non-ASCII service names (many Israeli services have Hebrew names)."""
    if url.startswith('//'):
        url = 'https:' + url
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(urllib.parse.unquote(parts.path), safe="/:@!$&'()*+,;=~-._")
    query = urllib.parse.quote(parts.query, safe="=&:/,%+;@?'()*!$~-._")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def http(url, origin=True):
    """Returns (status, headers, body-bytes, error-string)."""
    url = iri_to_uri(url)
    headers = {'User-Agent': UA, 'Accept': 'application/json, text/xml, */*'}
    if origin:
        headers['Origin'] = ORIGIN
    req = urllib.request.Request(url, headers=headers)
    host = urllib.parse.urlsplit(url).netloc
    for attempt in range(2):  # one retry: public servers time out intermittently under load
        ctx = LAX_CTX if host in BAD_TLS_HOSTS else CTX
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as res:
                return res.status, dict((k.lower(), v) for k, v in res.headers.items()), res.read(), None
        except urllib.error.HTTPError as e:
            return e.code, dict((k.lower(), v) for k, v in (e.headers or {}).items()), e.read() or b'', f'HTTP {e.code}'
        except (ssl.SSLError, urllib.error.URLError) as e:
            reason = getattr(e, 'reason', e)
            if isinstance(e, ssl.SSLError) or isinstance(reason, ssl.SSLError) or 'CERTIFICATE' in str(reason).upper():
                if host in BAD_TLS_HOSTS:
                    return None, {}, b'', f'TLS error: {reason}'
                BAD_TLS_HOSTS.add(host)  # retry without verification only to learn whether the service itself works
                continue
            if 'Name or service not known' in str(reason) or attempt:
                return None, {}, b'', f'unreachable: {reason}'
        except Exception as e:  # timeouts, resets
            if attempt:
                return None, {}, b'', f'unreachable: {e}'
    return None, {}, b'', 'unreachable'


def get_json(url, origin=False):
    status, headers, body, err = http(url, origin)
    if err and status is None:
        return None, headers, err
    try:
        data = json.loads(body.decode('utf-8', 'replace'))
    except ValueError:
        return None, headers, err or 'response is not JSON (login page or HTML)'
    if isinstance(data, dict) and data.get('error'):
        e = data['error']
        code = e.get('code')
        msg = e.get('message') or 'error'
        if code in (498, 499) or 'token' in msg.lower():
            return None, headers, f'authentication required ({code} {msg})'
        if code == 403:
            return None, headers, f'forbidden ({msg})'
        return None, headers, f'service error {code}: {msg}'
    return data, headers, err


def cors_check(url, expect_json=True):
    """True when a cross-origin browser request would succeed (JSON body + matching ACAO header)."""
    status, headers, body, err = http(url, True)
    if status is None:
        return None
    if expect_json and body.lstrip()[:1] not in (b'{', b'['):
        return False  # some servers answer foreign origins with an HTML block page
    return cors_of(headers)


def cors_of(headers):
    acao = headers.get('access-control-allow-origin')
    if acao in ('*', ORIGIN):
        return True
    return False if headers else None


def wkid_of(sr):
    if not sr:
        return None
    w = sr.get('latestWkid') or sr.get('wkid')
    if w in (102100, 102113, 900913):
        w = 3857
    return f'EPSG:{w}' if w else None


def arcgis_service(svc):
    url = svc['url'].rstrip('/')
    meta, headers, err = get_json(url + '?f=json')
    out = {'cors': cors_check(url + '?f=json') if meta is not None else cors_of(headers)}
    if meta is None:
        out['status'] = 'auth_required' if err and 'authentication' in err else 'unavailable'
        out['status_detail'] = err
        out['layers'] = []
        return out
    caps = [c.strip() for c in (meta.get('capabilities') or '').split(',') if c.strip()]
    out['service_capabilities'] = caps
    out['crs'] = wkid_of(meta.get('spatialReference'))
    out['max_record_count'] = meta.get('maxRecordCount')
    out['version'] = meta.get('currentVersion')
    out['title'] = meta.get('documentInfo', {}).get('Title') or meta.get('mapName') or meta.get('serviceDescription', '')[:80] or None
    entries = list(meta.get('layers') or []) + [dict(t, _table=True) for t in (meta.get('tables') or [])]
    # Fetch full layer JSON (geometry type, layer capabilities, parent) - /layers is one request when supported
    full = {}
    all_meta, _, _ = get_json(url + '/layers?f=json')
    if all_meta and isinstance(all_meta.get('layers'), list):
        for item in (all_meta.get('layers') or []) + (all_meta.get('tables') or []):
            full[item.get('id')] = item
    else:
        def one(entry):
            m, _, _ = get_json(f"{url}/{entry['id']}?f=json")
            return entry['id'], m
        with cf.ThreadPoolExecutor(6) as ex:
            for lid, m in ex.map(one, entries):
                if m:
                    full[lid] = m
    query_ok = 'Query' in caps or 'query' in [c.lower() for c in caps]
    layers = []
    for e in entries:
        m = full.get(e['id'], {})
        ltype = m.get('type') or e.get('type') or ('Table' if e.get('_table') else None)
        sub = e.get('subLayerIds') or m.get('subLayers') and [s['id'] for s in m['subLayers']]
        geom = GEOM.get(m.get('geometryType') or e.get('geometryType'), None)
        lcaps = [c.strip() for c in (m.get('capabilities') or '').split(',') if c.strip()] or caps
        entry = {'id': e['id'], 'name': (e.get('name') or m.get('name') or f"Layer {e['id']}").strip()}
        parent = e.get('parentLayerId', m.get('parentLayer', {}).get('id') if isinstance(m.get('parentLayer'), dict) else -1)
        if parent is not None and parent != -1:
            entry['parent'] = parent
        if ltype == 'Group Layer' or sub:
            entry['type'] = 'group'
            entry['usage'] = 'group'
        elif ltype in ('Raster Layer', 'Mosaic Layer', 'Raster Catalog Layer') or (ltype and 'Raster' in ltype):
            entry['type'] = 'raster'
            entry['usage'] = 'visualization'
        elif ltype == 'Table' or e.get('_table'):
            entry['type'] = 'table'
            entry['usage'] = 'download'
        elif geom in ('point', 'line', 'polygon'):
            entry['type'] = 'feature'
            entry['geometry'] = geom
            entry['usage'] = 'analysis' if (query_ok and 'Query' in lcaps) else 'visualization'
        else:
            entry['type'] = (ltype or 'unknown').lower().replace(' ', '_')
            if geom:
                entry['geometry'] = geom
            entry['usage'] = 'visualization'
        if m.get('maxScale') or m.get('minScale'):
            pass
        layers.append(entry)
    out['layers'] = layers
    out['status'] = 'operational'
    if urllib.parse.urlsplit(iri_to_uri(url)).netloc in BAD_TLS_HOSTS:
        out['status'] = 'cors_blocked'
        out['status_detail'] = 'invalid or expired TLS certificate; browsers refuse the connection (the service itself responds)'
    elif out['cors'] is False and any(l['usage'] == 'analysis' for l in layers):
        out['status'] = 'cors_blocked'
        out['status_detail'] = 'no Access-Control-Allow-Origin header; browser queries are blocked'
    return out


def localname(tag):
    return tag.rsplit('}', 1)[-1]


def wfs_service(svc):
    base = svc['url']
    sep = '&' if '?' in base else '?'
    last_err = None
    for version in ('2.0.0', '1.1.0'):
        status, headers, body, err = http(f'{base}{sep}service=WFS&version={version}&request=GetCapabilities')
        if err and status is None:
            last_err = err
            continue
        if status and status >= 400:
            last_err = err or f'HTTP {status}'
            if status in (401, 403):
                return {'status': 'auth_required', 'status_detail': last_err, 'cors': cors_of(headers), 'layers': []}
            continue
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            last_err = 'GetCapabilities is not valid XML'
            continue
        if 'Exception' in localname(root.tag):
            last_err = 'ExceptionReport: ' + ' '.join(t.strip() for t in root.itertext() if t.strip())[:200]
            continue
        ops = sorted({n.get('name') for n in root.iter() if localname(n.tag) == 'SpatialOperator' and n.get('name')})
        formats = []
        for op in root.iter():
            if localname(op.tag) == 'Operation' and op.get('name') == 'GetFeature':
                for p in op.iter():
                    if localname(p.tag) == 'Parameter' and p.get('name', '').lower() == 'outputformat':
                        formats = [v.text.strip() for v in p.iter() if localname(v.tag) == 'Value' and v.text]
        layers = []
        for ft in root.iter():
            if localname(ft.tag) != 'FeatureType':
                continue
            vals = {}
            crs = []
            for child in ft:
                ln = localname(child.tag)
                if ln in ('Name', 'Title') and child.text:
                    vals[ln] = child.text.strip()
                if ln in ('DefaultCRS', 'DefaultSRS', 'OtherCRS', 'OtherSRS') and child.text:
                    crs.append(child.text.strip())
            if not vals.get('Name'):
                continue
            layers.append({'id': vals['Name'], 'name': vals.get('Title') or vals['Name'], 'type': 'feature',
                           'crs': [normalize_crs(c) for c in crs if normalize_crs(c)], 'usage': 'analysis'})
        out = {'status': 'operational' if layers else 'unavailable', 'cors': cors_check(f'{base}{sep}service=WFS&version={version}&request=GetCapabilities', expect_json=False), 'wfs_version': version,
               'spatial_operators': ops, 'output_formats': formats[:12], 'layers': layers}
        if not layers:
            out['status_detail'] = 'GetCapabilities lists no FeatureType'
        if out['cors'] is False and layers:
            out['status'] = 'cors_blocked'
            out['status_detail'] = 'no Access-Control-Allow-Origin header; browser queries are blocked'
        return out
    return {'status': 'unavailable', 'status_detail': last_err, 'layers': []}


def normalize_crs(value):
    m = re.search(r'(?:EPSG|epsg)[:/]+(?:[\d.]*:)?(\d+)\s*$', value) or re.search(r'EPSG::(\d+)', value)
    if m:
        code = m.group(1)
        return f'EPSG:{3857 if code in ("900913", "102100") else code}'
    if 'CRS84' in value:
        return 'EPSG:4326'
    return None


def wfs_geometry_types(svc, layers):
    """DescribeFeatureType per layer to record geometry type (best effort, small services only)."""
    if len(layers) > 60:
        return
    base = svc['url']
    sep = '&' if '?' in base else '?'

    def one(layer):
        status, _, body, err = http(f"{base}{sep}service=WFS&version=2.0.0&request=DescribeFeatureType&typeNames={urllib.parse.quote(layer['id'])}")
        if err:
            return layer, None
        text = body.decode('utf-8', 'replace')
        m = re.search(r'type="gml:(Multi)?(Point|LineString|Curve|Polygon|Surface|Geometry)PropertyType"', text)
        if not m:
            return layer, None
        g = m.group(2)
        return layer, {'Point': 'point', 'LineString': 'line', 'Curve': 'line', 'Polygon': 'polygon', 'Surface': 'polygon'}.get(g)

    with cf.ThreadPoolExecutor(6) as ex:
        for layer, geom in ex.map(one, layers):
            if geom:
                layer['geometry'] = geom


FGB_MAGIC = b'fgb\x03'


def fgb_probe(url):
    """Reads the first bytes of a FlatGeobuf file the way the browser does (Range request + Origin).
    Returns (problem or None, cors True/False/None)."""
    req = urllib.request.Request(iri_to_uri(url), headers={'User-Agent': UA, 'Origin': ORIGIN, 'Range': 'bytes=0-7'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=CTX) as res:
            head, headers = res.read(8), {k.lower(): v for k, v in res.headers.items()}
            status = res.status
    except urllib.error.HTTPError as e:
        return f'HTTP {e.code}', None
    except Exception as e:  # timeouts, DNS, TLS
        return f'unreachable: {e}', None
    if head[:4] != FGB_MAGIC:
        return 'not a FlatGeobuf v3 file', cors_of(headers)
    if status != 206:
        return 'server ignores HTTP Range requests (must answer 206)', cors_of(headers)
    return None, cors_of(headers)


def fgb_service(svc):
    """FlatGeobuf files (S3 / CDN / same hosting as the app). Layers come from the seed list: {id, name, file?, crs?, geometry?}.
    Relative URLs are served with the app itself and cannot be checked from here."""
    base = (svc.get('url') or './').rstrip('/') + '/'
    remote = base.startswith(('http://', 'https://'))
    layers, problems, cors_values = [], [], []
    for l in svc.get('layers', []):
        layer = {'id': l['id'], 'name': l.get('name') or l['id'], 'type': 'feature', 'usage': 'analysis'}
        for k in ('file', 'crs', 'geometry'):
            if l.get(k):
                layer[k] = l[k]
        if remote:
            problem, cors = fgb_probe(urllib.parse.urljoin(base, l.get('file') or f"{l['id']}.fgb"))
            cors_values.append(cors)
            if problem:
                layer['usage'] = 'unavailable'
                problems.append(f"{l['id']}: {problem}")
        layers.append(layer)
    result = {'status': 'operational', 'layers': layers}
    if remote:
        result['cors'] = all(c is True for c in cors_values if c is not None) if any(c is not None for c in cors_values) else None
        if result['cors'] is False:
            result['status'], result['status_detail'] = 'cors_blocked', 'missing Access-Control-Allow-Origin (see README: S3 CORS)'
        elif not any(l['usage'] == 'analysis' for l in layers):
            result['status'], result['status_detail'] = 'unavailable', '; '.join(problems)[:300]
        elif problems:
            result['status_detail'] = 'skipped: ' + '; '.join(problems)[:300]
    else:
        result['note'] = 'same hosting as the app; checked by the browser only'
    return result


def discover(svc):
    kind = svc['type']
    if svc.get('url', '').startswith('http://'):
        https = 'https://' + svc['url'][7:]
        status, _, _, _ = http(https + ('?f=json' if kind in ('MapServer', 'FeatureServer') else ''), False)
        if status and status < 400:
            svc['url'] = https
        else:
            status, _, _, err = http(svc['url'] + ('?f=json' if kind in ('MapServer', 'FeatureServer') else ''), False)
            if not status or status >= 400:
                return {'status': 'unavailable', 'status_detail': err or f'HTTP {status}', 'layers': []}
            return {'status': 'cors_blocked', 'status_detail': 'HTTP-only endpoint; browsers block it from the HTTPS app (mixed content)', 'layers': []}
    if kind in ('MapServer', 'FeatureServer'):
        result = arcgis_service(svc)
    elif kind == 'FlatGeobuf':
        result = fgb_service(svc)
    elif kind == 'WFS':
        result = wfs_service(svc)
        if result['layers']:
            wfs_geometry_types(svc, result['layers'])
    else:  # WMS, portal, download page: recorded as declared, reachability checked only
        status, headers, _, err = http(svc['url'])
        result = {'status': svc.get('status', 'visualization_only'), 'cors': cors_of(headers), 'layers': svc.get('layers', [])}
        if status is None or (status and status >= 400):
            result['status'] = 'auth_required' if status in (401, 403) else 'unavailable'
            result['status_detail'] = err or f'HTTP {status}'
    return result


def agol_search(q):
    items, start = [], 1
    while start and start > 0:
        d, _, err = get_json('https://www.arcgis.com/sharing/rest/search?' + urllib.parse.urlencode({'q': q, 'num': 100, 'start': start, 'f': 'json'}))
        if not d:
            break
        items += d.get('results', [])
        start = d.get('nextStart', -1)
    return items


def agol_org_services(org_id):
    """Public Feature/Map services owned by an ArcGIS Online organisation."""
    out = {}
    for it in agol_search(f'orgid:{org_id} AND (type:"Feature Service" OR type:"Map Service")'):
        url = (it.get('url') or '').rstrip('/')
        m = re.match(r'(.*/(?:FeatureServer|MapServer))(?:/\d+)?$', url)
        if it.get('access') == 'public' and m:
            out.setdefault(m.group(1), it.get('title') or m.group(1).split('/')[-2])
    return out


def hub_services(domain):
    """Services referenced by the datasets an ArcGIS Hub open-data site publishes."""
    out, url = {}, f'https://{domain}/api/search/v1/collections/all/items?limit=100'
    while url:
        d, _, err = get_json(url)
        if not d:
            break
        for f in d.get('features', []):
            p = f.get('properties', {})
            m = re.match(r'(.*/(?:FeatureServer|MapServer))(?:/\d+)?/?$', p.get('url') or '')
            if m:
                out.setdefault(m.group(1), p.get('title'))
        url = next((l['href'] for l in d.get('links', []) if l.get('rel') == 'next'), None)
    return out


def stable_id(name, url):
    """Deterministic id: ASCII slug of the service name, or a CRC of the URL for non-Latin names."""
    slug = re.sub(r'[^A-Za-z0-9_]+', '_', urllib.parse.unquote(name)).strip('_').lower()
    return slug if re.search('[a-z]{2}', slug) else 'svc_' + format(zlib.crc32(urllib.parse.unquote(url).encode()), '08x')


def norm_url(url):
    url = urllib.parse.unquote(url or '').strip().rstrip('/')
    return re.sub(r'^(https?:)?//', '', url, flags=re.I).lower()


def arcgis_expand(root_url, folders=None):
    """Lists every MapServer/FeatureServer under an ArcGIS REST root (all folders, or only `folders`)."""
    found, todo = [], list(folders) if folders else ['']
    while todo:
        folder = todo.pop()
        url = root_url.rstrip('/') + ('/' + folder if folder else '') + '?f=json'
        data, _, err = get_json(url)
        if not data:
            if not folder or folders:
                return None, err
            continue
        if isinstance(data, dict) and data.get('status') == 'error':
            return None, '; '.join(data.get('messages') or ['server error'])
        if not folders:
            todo += data.get('folders') or []  # folder names are already absolute from the root
        for s in data.get('services') or []:
            if s.get('type') in ('MapServer', 'FeatureServer'):
                found.append(s)
    return found, None


# ---------------------------------------------------------------- YAML writer (small, deterministic, no dependency)
def ys(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return json.dumps(v)
    if isinstance(v, list):
        return '[' + ', '.join(ys(x) for x in v) + ']'
    if isinstance(v, dict):
        return '{' + ', '.join(f'{k}: {ys(x)}' for k, x in v.items()) + '}'
    return json.dumps(str(v), ensure_ascii=False)  # JSON strings are valid double-quoted YAML scalars


def emit(registry):
    out = []
    w = out.append
    w('# TerraCheck layer registry - single source of truth for every remote service and layer the app offers.')
    w('# Generated by tools/discover_registry.py from tools/registry-sources.json; re-run it to refresh verification.')
    w('# Only layers usable for spatial intersection are kept (usage: analysis), plus group layers that contain them.')
    w('# status: operational | auth_required (needs a token) | cors_blocked (browser refuses: CORS, HTTP-only or bad TLS certificate)')
    w('# Unavailable, view-only and non-queryable entries are dropped at build time and listed in the build log.')
    w(f'version: 1')
    w(f'generated: {ys(registry["generated"])}')
    w('cors_test_origin: ' + ys(ORIGIN))
    w('providers:')
    for p in registry['providers']:
        w(f'  - id: {ys(p["id"])}')
        for k in ('name', 'name_en', 'level', 'publisher', 'source_url'):
            if p.get(k) is not None:
                w(f'    {k}: {ys(p[k])}')
        w('    services:')
        for s in p['services']:
            w(f'      - id: {ys(s["id"])}')
            for k in ('name', 'type', 'url', 'status', 'status_detail', 'cors', 'auth', 'crs', 'wfs_version', 'service_capabilities',
                      'spatial_operators', 'output_formats', 'max_record_count', 'query', 'source_url', 'hosted_by', 'note', 'verified'):
                if s.get(k) is not None and s.get(k) != []:
                    w(f'        {k}: {ys(s[k])}')
            if s.get('layers'):
                w('        layers:')
                for l in s['layers']:
                    w('          - ' + ys(l))
            else:
                w('        layers: []')
    return '\n'.join(out) + '\n'


# survey forms, test copies and scratch services are not reference layers
DEFAULT_EXCLUDE = [r'(?i)survey123', r'(?i)_form\b', r'(?i)_results\b', r'(?i)\btest', r'(?i)_test', r'(?i)sample', r'(?i)\bcopy\b|_copy', r'עותק', r'(?i)scratch']

SPATIAL_OPS = {'arcgis': ['esriSpatialRelIntersects', 'esriSpatialRelContains', 'esriSpatialRelWithin', 'esriSpatialRelEnvelopeIntersects'],
               }


def prune(services):
    """Keeps only what the intersection workflow can use or could use after a fix (token / browser block).
    Returns (kept_services, dropped_reasons)."""
    kept, dropped = [], []
    for s in services:
        if s.get('status') in ('unavailable', 'visualization_only'):
            dropped.append(f"{s['id']}: {s.get('status')} - {s.get('status_detail') or ''}"[:200])
            continue
        layers = s.get('layers') or []
        by_id = {str(l['id']): l for l in layers}
        keep = set()
        for l in layers:
            if l.get('usage') == 'analysis':
                node = l
                while node is not None and str(node['id']) not in keep:
                    keep.add(str(node['id']))
                    node = by_id.get(str(node.get('parent'))) if node.get('parent') is not None else None
        s['layers'] = [l for l in layers if str(l['id']) in keep]
        if not s['layers'] and s.get('status') == 'operational':
            dropped.append(f"{s['id']}: no queryable vector layers (raster / table / view-only)")
            continue
        kept.append(s)
    return kept, dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', default=str(ROOT / 'tools' / 'registry-sources.json'))
    ap.add_argument('--out', default=str(ROOT / 'layer-registry.yaml'))
    ap.add_argument('--only', nargs='*')
    args = ap.parse_args()
    sources = json.loads(Path(args.sources).read_text(encoding='utf-8'))
    today = datetime.date.today().isoformat()
    previous = {}
    if args.only and Path(args.out).exists():
        print('note: --only re-verifies selected providers; others are dropped from the output', file=sys.stderr)

    jobs, seen_urls, seen_ids = [], set(), set()
    for p in sources['providers']:
        if args.only and p['id'] not in args.only:
            continue
        expanded = []
        for s in p['services']:
            if s.get('expand') in ('agol_org', 'hub'):
                found = agol_org_services(s['org_id']) if s['expand'] == 'agol_org' else hub_services(s['hub'])
                rx = s.get('include_re')
                if not found:
                    expanded.append({**s, 'type': 'FeatureServer', 'url': s.get('source_url'), 'name': s.get('hub') or s.get('org_id'),
                                     '_root_error': 'no public services could be listed'})
                    continue
                before = len(expanded)
                for url, title in found.items():
                    name = url.split('/')[-2]
                    text = f'{name} {title}'
                    if rx and not re.search(rx, text):
                        continue
                    if any(re.search(x, text) for x in s.get('exclude_re', []) + DEFAULT_EXCLUDE):
                        continue
                    if url.startswith('//'):
                        url = 'https:' + url
                    kind = url.split('/')[-1]
                    sid = stable_id(name, url)
                    expanded.append({'id': f"{s.get('id_prefix', p['id'])}_{sid}_{kind.lower()}", 'name': title or name, 'type': kind,
                                     'url': url, 'source_url': s.get('source_url'), 'hosted_by': s.get('hosted_by')})
                if len(expanded) == before:
                    expanded.append({**s, 'type': 'FeatureServer', 'url': s.get('source_url'), 'name': s.get('hub') or s.get('org_id'),
                                     '_root_error': f'only survey forms / test services are public ({len(found)} excluded)'})
                continue
            if s.get('expand'):  # an ArcGIS REST root: enumerate every service under it
                services, err = arcgis_expand(s['url'], s.get('folders'))
                if services is not None and not services:
                    services, err = None, 'service directory lists no services'
                if services is None:
                    expanded.append({**s, 'type': 'MapServer', '_root_error': err})
                    continue
                skip = set(s.get('exclude', []))
                for item in services:
                    if s.get('include_re') and not re.search(s['include_re'], item['name']):
                        continue
                    if item['name'] in skip or any(re.search(x, item['name']) for x in s.get('exclude_re', []) + DEFAULT_EXCLUDE):
                        continue
                    sid = stable_id(item['name'], item['name'])
                    expanded.append({'id': f"{s.get('id_prefix', p['id'])}_{sid}_{item['type'].lower()}",
                                     'name': item['name'].split('/')[-1], 'type': item['type'],
                                     'url': f"{s['url'].rstrip('/')}/{item['name']}/{item['type']}",
                                     'source_url': s.get('source_url') or s['url'], 'hosted_by': s.get('hosted_by')})
            else:
                expanded.append(s)
        unique = []
        for svc in expanded:
            key = norm_url(svc.get('url')) if svc['type'] in ('MapServer', 'FeatureServer', 'WFS') and not svc.get('_root_error') else svc['id']
            if key in seen_urls:
                continue  # same service already registered (e.g. an org item pointing at a server listed above)
            seen_urls.add(key)
            while svc['id'] in seen_ids:
                svc['id'] += '_2'
            seen_ids.add(svc['id'])
            unique.append(svc)
        p['_services'] = unique
        jobs += [(p, s) for s in unique]

    print(f'verifying {len(jobs)} services...', file=sys.stderr)

    def run(job):
        p, s = job
        if s.get('_root_error'):
            return job, {'status': 'unavailable', 'status_detail': 'service directory: ' + s['_root_error'], 'layers': []}
        if s.get('declared_status'):  # documented portal-only / restricted entries
            r = discover(s) if s['type'] in ('WMS', 'Portal', 'Download') else {'layers': []}
            r['status'] = s['declared_status'] if r.get('status') not in ('unavailable',) else r['status']
            return job, r
        try:
            return job, discover(s)
        except Exception as e:  # never let one service break the build
            return job, {'status': 'unavailable', 'status_detail': f'discovery error: {e}', 'layers': []}

    results = {}
    with cf.ThreadPoolExecutor(8) as ex:
        for (p, s), r in ex.map(run, jobs):
            results[id(s)] = r
            print(f"  {p['id']:<22} {s['id']:<48} {r.get('status'):<18} {len(r.get('layers', []))} layers", file=sys.stderr)

    registry = {'generated': today, 'providers': []}
    for p in sources['providers']:
        if '_services' not in p:
            continue
        services = []
        for s in p['_services']:
            r = results[id(s)]
            entry = {k: v for k, v in s.items() if not k.startswith('_') and k not in ('expand', 'exclude', 'exclude_re', 'id_prefix', 'declared_status', 'layers')}
            entry.update({k: v for k, v in r.items() if k != 'layers'})
            if r.get('status_detail') is None and s.get('status_detail'):
                entry['status_detail'] = s['status_detail']
            if s['type'] in ('MapServer', 'FeatureServer'):
                entry['query'] = {'protocol': 'arcgis-rest', 'operation': 'query', 'spatial_rel': SPATIAL_OPS['arcgis'],
                                  'formats': ['geojson', 'json']} if 'Query' in (r.get('service_capabilities') or []) else None
            elif s['type'] == 'FlatGeobuf':
                entry['query'] = {'protocol': 'flatgeobuf', 'operation': 'range-read', 'filter': 'BBOX (packed R-tree)'}
            elif s['type'] == 'WFS' and r.get('layers'):
                entry['query'] = {'protocol': 'wfs', 'operation': 'GetFeature', 'filter': 'BBOX', 'formats': ['application/json', 'GML']}
            entry.setdefault('name', s.get('name') or urllib.parse.urlparse(s.get('url') or '').netloc or s['id'])
            if s['type'] in ('Portal', 'Download'):
                entry.pop('cors', None)
            entry['verified'] = today
            entry['layers'] = r.get('layers', [])
            services.append(entry)
        services, dropped = prune(services)
        for line in dropped:
            print(f"  dropped {p['id']}/{line}", file=sys.stderr)
        if not services:
            print(f"  dropped provider {p['id']}: nothing usable for intersection", file=sys.stderr)
            continue
        registry['providers'].append({k: p.get(k) for k in ('id', 'name', 'name_en', 'level', 'publisher', 'source_url')} | {'services': services})

    Path(args.out).write_text(emit(registry), encoding='utf-8')
    n_s = sum(len(p['services']) for p in registry['providers'])
    n_l = sum(len(s['layers']) for p in registry['providers'] for s in p['services'])
    print(f'wrote {args.out}: {len(registry["providers"])} providers, {n_s} services, {n_l} layers', file=sys.stderr)
    try:  # the app loads the compact JSON copy (falls back to the YAML when it is missing)
        from registry_json import convert
        convert(Path(args.out), Path(args.out).with_suffix('.json'))
    except ImportError as e:
        print(f'note: layer-registry.json not rebuilt ({e}); run tools/registry_json.py after installing PyYAML', file=sys.stderr)


if __name__ == '__main__':
    main()
