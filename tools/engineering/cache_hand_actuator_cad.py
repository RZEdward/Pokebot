"""Cache the manufacturer's actual XL/XC330 STEP, with download provenance."""

import hashlib
import json
import re
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'assets/vendor/robotis'
DEST = ROOT / 'design/character-exterior/studies/articulated-hands'
URL = 'https://www.robotis.com/service/download.php?no=1987'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(url, limit):
    request = urllib.request.Request(url, headers={'User-Agent': 'Pokebot-design-research'})
    with urllib.request.urlopen(request, timeout=45) as response:
        data = response.read(limit+1)
    if len(data) > limit:
        raise ValueError('Manufacturer download exceeds bounded download size')
    return data


def main():
    page = FOLDER / 'xl-xc330-cad-download.html'
    step = FOLDER / 'XL-XC-330.stp'
    provenance = FOLDER / 'xl-xc330-cad.provenance.json'
    FOLDER.mkdir(parents=True, exist_ok=True)
    if all(p.is_file() for p in (page, step, provenance)):
        record = json.loads(provenance.read_text(encoding='utf-8'))
        if record['manufacturer_landing_url'] != URL or record['step_sha256'] != sha(step) or record['landing_sha256'] != sha(page):
            raise ValueError('Cached manufacturer CAD provenance mismatch')
    else:
        data = fetch(URL, 500_000)
        match = re.search(r"call_url\('(https://[^']+)'\)", data.decode('utf-8'))
        if not match:
            raise ValueError('No direct CAD URL in official manufacturer download page')
        direct = match.group(1)
        if urlsplit(direct).hostname != 'www.dropbox.com' or '/XL,XC-330.stp' not in direct:
            raise ValueError('Manufacturer CAD link changed; review before using')
        contents = fetch(direct, 30_000_000)
        if not contents.lstrip().startswith(b'ISO-10303-21;'):
            raise ValueError('Download is not a STEP exchange file')
        page.write_bytes(data)
        step.write_bytes(contents)
        record = {'publisher': 'ROBOTIS', 'manufacturer_landing_url': URL, 'direct_download_url': direct,
                  'retrieved_utc': datetime.now(UTC).isoformat(), 'landing_sha256': sha(page), 'step_sha256': sha(step),
                  'license_scope': 'Manufacturer-distributed technical CAD reference. No open-source redistribution license or rights to internal design inferred.',
                  'model_scope': 'Shared XL/XC-330 manufacturer STEP. Exact configurations, bounds, connectors and mounting datums require inspection.'}
        provenance.write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    inputs = [page, step, provenance, Path(__file__).resolve()]
    result = {'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
              'step_path': step.relative_to(ROOT).as_posix(), 'provenance': record,
              'passed': True, 'adopted': False, 'selected_actuator': None,
              'scope': 'Actual manufacturer STEP cached for native inspection and packaging, superseding the earlier download-not-yet-performed note. Download authenticity and format do not establish variant identity, fit, force, continuous duty, thermal performance or a complete hand drive.'}
    (DEST / 'actuator-cad-source.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print('HAND_ACTUATOR_CAD_SOURCE', step.stat().st_size, 'bytes', flush=True)


if __name__ == '__main__':
    main()
