"""Primary compact-drive specifications; stall is never a continuous rating."""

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
    for slug, mass, voltage, recommended, torque, current in (
        ('xl330-m288', .018, [3.7, 6.0], 5., .52, 1.47),
        ('xc330-t288', .023, [6.5, 12.0], 11.1, .92, .80),
    ):
        url = f'https://emanual.robotis.com/docs/en/dxl/x/{slug}/'
        path = ROOT / f'assets/vendor/robotis/{slug}-manual.html'
        provenance = path.with_name(path.stem + '.provenance.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file() and provenance.is_file():
            record = json.loads(provenance.read_text(encoding='utf-8'))
            if record['url'] != url or record['sha256'] != sha(path):
                raise ValueError('Cached actuator source changed: ' + slug)
        else:
            request = urllib.request.Request(url, headers={'User-Agent': 'Pokebot-design-research'})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read()
            path.write_bytes(data)
            record = {'url': url, 'publisher': 'ROBOTIS', 'retrieved_utc': datetime.now(UTC).isoformat(),
                      'sha256': sha(path), 'license_scope': 'Cached primary technical reference; no open CAD or character-art license inferred.'}
            provenance.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        candidates.append({'model': slug.upper() + '-T', 'dimensions_whd_mm': [20., 34., 26.], 'manufacturer_mass_kg': mass,
                           'supply_range_v': voltage, 'recommended_supply_v': recommended,
                           'stall_torque_at_recommended_voltage_nm': torque, 'stall_current_at_recommended_voltage_a': current,
                           'continuous_torque_nm': None,
                           'continuous_rating_status': 'Reviewed manufacturer specification distinguishes momentary stall from continuous output; no numeric continuous-duty torque adopted.',
                           'cad_download_url': 'https://www.robotis.com/service/download.php?no=1987',
                           'cad_status': 'Manufacturer link identified; CAD not yet downloaded or dimension-checked in this study.',
                           'source_url': url, 'source_cache': path.relative_to(ROOT).as_posix(), 'selected': False})
        inputs.extend((path, provenance))
    result = {'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs}, 'candidates': candidates,
              'scope': 'Primary specification shortlist only. Dimensions and stall figures do not prove tendon fit, force control, sustained grip, thermals, brace or impact capability. No motor selected and no catalog-price estimate adopted.',
              'passed': len(candidates) == 2, 'adopted': False}
    (DEST / 'actuator-source-shortlist.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('HAND_ACTUATOR_SOURCES', len(candidates), 'manufacturer candidates; no continuous rating adopted', flush=True)


if __name__ == '__main__':
    main()
