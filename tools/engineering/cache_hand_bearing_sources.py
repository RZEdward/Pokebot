"""Cache primary bearing dimensions; catalog ratings are not hand load ratings."""

import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'design/character-exterior/studies/articulated-hands'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    inputs, candidates = [Path(__file__).resolve()], []
    for model, eid, dimensions, mass, dynamic, static, shoulder in (
        ('686ZZ', '00617', [6., 13., 5.], .0025, 1080., 438.,
         {'shaft_diameter_min_max_mm': [7.2, 7.3], 'housing_diameter_min_max_mm': [11.8, 12.2], 'maximum_fillet_radius_mm': .15}),
        ('MR84ZZ', '00303', [4., 8., 3.], .00051, 395., 140.,
         {'shaft_diameter_min_max_mm': [4.8, 4.9], 'housing_diameter_min_max_mm': [7.5, 7.5], 'maximum_fillet_radius_mm': .1}),
    ):
        url = f'https://www.ezo-brg.co.jp/english/product/spec.php?eid={eid}'
        path = ROOT / f'assets/vendor/ezo/{model.lower()}-spec.html'
        provenance = path.with_suffix('.provenance.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file() and provenance.is_file():
            record = json.loads(provenance.read_text(encoding='utf-8'))
            if record['url'] != url or record['sha256'] != sha(path):
                raise ValueError('Cached bearing specification changed: ' + model)
        else:
            request = urllib.request.Request(url, headers={'User-Agent': 'Pokebot-design-research'})
            with urllib.request.urlopen(request, timeout=30) as response:
                path.write_bytes(response.read())
            record = {'url': url, 'publisher': 'Kitanihon Seiki / EZO',
                      'retrieved_utc': datetime.now(UTC).isoformat(), 'sha256': sha(path),
                      'license_scope': 'Primary technical reference only. No open CAD or redistribution license inferred.'}
            provenance.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        if model not in path.read_text(encoding='utf-8'):
            raise ValueError('Unexpected bearing response: ' + model)
        candidates.append({'model': model, 'manufacturer': 'EZO / Kitanihon Seiki',
                           'dimensions_bore_outer_width_mm': dimensions, 'reference_mass_kg': mass,
                           'basic_dynamic_load_rating_n': dynamic, 'basic_static_load_rating_n': static,
                           'abutment_dimensions': shoulder, 'source_url': url,
                           'source_cache': path.relative_to(ROOT).as_posix(), 'selected': False,
                           'cad_status': 'No manufacturer CAD downloaded. Any local annulus is a nominal envelope, not supplier internal geometry.',
                           'load_scope': 'Separate basic catalog load ratings. No axial, combined-load, cantilever, shock, bracing, fatigue-life or assembled-hand capacity inferred.'})
        inputs.extend((path, provenance))
    result = {'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
              'candidates': candidates, 'passed': len(candidates) == 2, 'adopted': False,
              'scope': 'Primary dimensional and catalog-rating shortlist, not bearing selection or design qualification. Fit class, retention, preload, shaft/housing material, loads and service access remain open.'}
    (DEST / 'bearing-source-shortlist.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('HAND_BEARING_SOURCES', len(candidates), 'manufacturer candidates; none selected', flush=True)


if __name__ == '__main__':
    main()
