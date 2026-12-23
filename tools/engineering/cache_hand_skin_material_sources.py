"""Cache primary Smooth-On Dragon Skin 10 MEDIUM sources, without selecting it."""

import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'design/character-exterior/studies/articulated-hands'
SOURCES = (
    ('dragon-skin-10-medium.html',
     'https://www.smooth-on.com/products/dragon-skin-10-medium/', 'html'),
    ('dragon-skin-series-tb.pdf',
     'https://www.smooth-on.com/tb/files/DRAGON_SKIN_SERIES_TB.pdf', 'pdf'),
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    folder = ROOT / 'assets/vendor/smooth-on'
    folder.mkdir(parents=True, exist_ok=True)
    inputs = [Path(__file__).resolve()]
    records = []
    for filename, url, kind in SOURCES:
        path = folder / filename
        provenance = path.with_suffix(path.suffix + '.provenance.json')
        if path.is_file() and provenance.is_file():
            record = json.loads(provenance.read_text(encoding='utf-8'))
            if record['url'] != url or record['sha256'] != sha(path):
                raise ValueError('Cached Smooth-On source changed: ' + filename)
        else:
            request = urllib.request.Request(url, headers={'User-Agent': 'Pokebot-design-research'})
            with urllib.request.urlopen(request, timeout=30) as response:
                content = response.read()
            if kind == 'pdf' and not content.startswith(b'%PDF'):
                raise ValueError('Smooth-On technical bulletin response is not a PDF')
            if kind == 'html' and b'Dragon Skin' not in content:
                raise ValueError('Unexpected Smooth-On product page response')
            path.write_bytes(content)
            record = {'url': url, 'publisher': 'Smooth-On, Inc.',
                      'retrieved_utc': datetime.now(UTC).isoformat(), 'sha256': sha(path),
                      'license_scope': 'Primary product information / technical bulletin reference. No open redistribution or CAD license inferred.'}
            provenance.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        records.append({'path': path.relative_to(ROOT).as_posix(), **record})
        inputs.extend((path, provenance))

    psi_to_mpa = 0.006894757293168
    pli_to_n_per_m = 175.126835
    properties = {
        'specific_gravity_g_per_cm3': {'source': 1.07, 'si_kg_per_m3': 1070.0},
        'shore_hardness': {'source': '10A', 'standard': 'ASTM D-2240'},
        'tensile_strength_psi': {'source': 475, 'si_mpa': 475 * psi_to_mpa,
                                 'standard': 'ASTM D-412'},
        '100_percent_modulus_psi': {'source': 22, 'si_mpa': 22 * psi_to_mpa,
                                    'standard': 'ASTM D-412',
                                    'interpretation': 'Stress at 100% elongation; not Young modulus.'},
        'elongation_at_break_percent': {'source': 1000, 'standard': 'ASTM D-412'},
        'die_b_tear_strength_pli': {'source': 102, 'si_n_per_m': 102 * pli_to_n_per_m,
                                    'standard': 'ASTM D-624'},
        'shrinkage_in_per_in': {'source': '<0.001', 'si_mm_per_mm': '<0.001',
                                'equivalent_percent': '<0.1'},
        'mixed_viscosity_cps': {'source': 23000, 'si_pa_s': 23,
                                'standard': 'ASTM D-2393'},
        'pot_life_minutes': 20, 'cure_time_hours': 5,
        'mix_ratio_by_weight': '1A:1B', 'mix_ratio_by_volume': '1A:1B',
    }
    result = {
        'schema_version': 1,
        'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
        'sources': records,
        'candidate': {
            'product': 'Dragon Skin 10 MEDIUM', 'manufacturer': 'Smooth-On, Inc.',
            'selected': False, 'properties': properties,
            'property_condition': 'Technical bulletin states all table values measured after 7 days at 73°F/23°C.',
            'scope': 'Manufacturer material-property reference only. Elongation at break is not a recommended cyclic/service strain; no fatigue, tear-propagation life, stress-strain model, FEA constitutive model, joint-bridge performance, skin adhesion, or robot service-life claim is inferred. Coupon testing and application-specific validation are required before material adoption.',
        },
        'adopted': False,
        'scope': 'Standalone primary-source shortlist for replaceable skin-bridge research; no material selected and no existing manifests or producers changed.',
    }
    output = DEST / 'skin-material-source-shortlist.json'
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('HAND_SKIN_MATERIAL_SOURCES', len(records), 'sources; candidate not selected', flush=True)


if __name__ == '__main__':
    main()
