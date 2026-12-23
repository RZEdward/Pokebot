"""Primary PA12 density reference for a provisional cover mass ledger."""

import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://store.eos.info/products/pa-2200-polyamide-12'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cache = ROOT / 'assets/vendor/eos/pa-2200-product.html'
    provenance = cache.with_suffix('.provenance.json')
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.is_file() and provenance.is_file():
        record = json.loads(provenance.read_text(encoding='utf-8'))
        if record['sha256'] != sha(cache) or record['url'] != URL:
            raise ValueError('Changed EOS material cache')
    else:
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Pokebot-design-research'}), timeout=30) as response:
            cache.write_bytes(response.read())
        text = cache.read_text(encoding='utf-8')
        if '930' not in text or 'PA 2200' not in text:
            raise ValueError('Unexpected primary material response')
        record = {'url': URL, 'publisher': 'EOS GmbH', 'retrieved_utc': datetime.now(UTC).isoformat(),
                  'sha256': sha(cache), 'license_scope': 'Primary technical reference; no open redistribution license inferred.'}
        provenance.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    folder = ROOT / 'design/character-exterior/studies/surface-refinement/smooth-band-profiles/forearm-covers'
    folder.mkdir(exist_ok=True)
    inputs = [cache, provenance, Path(__file__).resolve()]
    result = {'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
              'material_candidate': 'EOS PA 2200, SLS PA12', 'nominal_density_kg_m3': 930,
              'source_url': URL, 'supplier_selected': False, 'passed': True, 'adopted': False,
              'scope': 'Manufacturer nominal density for provisional bare-cover mass only. Not MJF density, finished-part acceptance, supplier qualification, strength/fatigue or as-built mass. Coatings, fasteners and attachments are excluded.'}
    (folder / 'material-source.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('FOREARM_PA12_SOURCE', result['passed'], flush=True)


if __name__ == '__main__':
    main()
