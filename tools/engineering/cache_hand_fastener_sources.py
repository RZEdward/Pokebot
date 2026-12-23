"""Record visually checked NBK shoulder-bolt dimensions without selecting a part."""

import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'design/character-exterior/studies/articulated-hands'
URL = 'https://static.nbk1560.com/images/ja-JP/product/adjustbolt/SBSM/SBSM_1.pdf'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    path = ROOT / 'assets/vendor/nbk/sbsm-shoulder-bolts.pdf'
    provenance = path.with_suffix('.provenance.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and provenance.is_file():
        record = json.loads(provenance.read_text(encoding='utf-8'))
        if record['url'] != URL or record['sha256'] != sha(path):
            raise ValueError('Cached NBK drawing changed')
    else:
        request = urllib.request.Request(URL, headers={'User-Agent': 'Pokebot-design-research'})
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read()
        if not data.startswith(b'%PDF'):
            raise ValueError('NBK response is not a PDF')
        path.write_bytes(data)
        record = {'url': URL, 'publisher': 'NBK / Nabeya Bi-tech',
                  'retrieved_utc': datetime.now(UTC).isoformat(), 'sha256': sha(path),
                  'license_scope': 'Primary technical drawing reference only. No open CAD or redistribution license inferred.'}
        provenance.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    candidates = []
    for length, mass in ((16., .002), (20., .003)):
        candidates.append({'model': f'SBSM-M3-4-{int(length)}', 'selected': False,
                           'thread_diameter_mm': 3., 'thread_pitch_mm': .5,
                           'shoulder_diameter_mm': 4., 'shoulder_tolerance_class': 'f9',
                           'shoulder_length_mm': length, 'shoulder_length_deviation_mm': [0., .25],
                           'threaded_end_length_mm': 7., 'head_diameter_mm': 7.,
                           'head_height_mm': 3., 'hex_socket_width_mm': 2.,
                           'manufacturer_mass_kg': mass, 'body_material': 'Steel, black oxide',
                           'manufacturer_strength_class': '12.9',
                           'source_url': URL, 'drawing_page': 1,
                           'drawing_label_mapping': {'D2': 'shoulder diameter', 'L2': 'shoulder length',
                                                     'L': 'threaded-end length', 'D': 'head diameter',
                                                     'L1': 'head height', 'B': 'hex socket width'},
                           'geometry_scope': 'Nominal drawing envelope only; actual undercuts, thread runout and fillets require supplier CAD/detailed drawing. No assembled-hand strength inferred.'})
    inputs = [path, provenance, Path(__file__).resolve()]
    result = {'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
              'candidates': candidates, 'passed': len(candidates) == 2, 'adopted': False,
              'visual_review': 'Page 1 drawing and rows visually inspected 2026-12-01 after Poppler rendering. L is the threaded end; L1 is head height. Text extraction alone was ambiguous.',
              'current_placeholder_differences': {'shoulder_length_mm': 18., 'threaded_end_length_mm': 4., 'head_height_mm': 2.},
              'scope': 'Primary fastener shortlist, not adopted hardware. No 18 mm shoulder option in this reviewed standard series. Clevis/spacer/retention redesign and fresh containment are required before substitution.'}
    (DEST / 'fastener-source-shortlist.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('HAND_FASTENER_SOURCES', len(candidates), 'manufacturer candidates; placeholder not adopted', flush=True)


if __name__ == '__main__':
    main()
