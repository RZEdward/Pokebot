"""Version primary X330 interface observations and explicit CAD configurations."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'design/character-exterior/studies/articulated-hands'
VENDOR = ROOT / 'assets/vendor/robotis/hand-drive-interface-research'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    native_path = DEST / 'actuator-cad-native-validation.json'
    native = json.loads(native_path.read_text(encoding='utf-8'))
    if not native['screen_completed']:
        raise ValueError('Supplier geometry inventory incomplete')
    for field in ('source_hashes', 'output_hashes'):
        for name, digest in native.get(field, {}).items():
            if sha(ROOT / name) != digest:
                raise ValueError('Stale supplier reference inventory: '+name)
    inputs = [native_path, Path(__file__).resolve()]
    drawings = []
    for name in ('xl-xc-330', 'hnx330-n101'):
        pdf = VENDOR / (name+'.pdf')
        provenance = VENDOR / (name+'.provenance.json')
        source = json.loads(provenance.read_text(encoding='utf-8'))
        if sha(pdf) != source['sha256']:
            raise ValueError('Primary drawing cache/provenance mismatch')
        inputs += [pdf, provenance]
        drawings.append({'path': pdf.relative_to(ROOT).as_posix(), 'provenance': source})
    omitted = {'Part__Feature015': 'opposite-side idler horn', 'Part__Feature016': 'opposite-side idler cap',
               'Part__Feature017': 'opposite-side idler center fastener'}
    actual = {p['object']: p for p in native['parts']}
    if set(omitted) - actual.keys() or actual['Part__Feature015']['label'] != 'DC15_A01_HORN_IDLE2_DUMMY' or actual['Part__Feature016']['label'] != 'DC15_A01_IDLE_CAP_DUMMY':
        raise ValueError('Supplier hierarchy changed; inspect accessory identities')
    if actual['Part__Feature017']['world_bounds']['minimum_xyz_mm'][2] >= -19.5:
        raise ValueError('Idler fastener identity no longer matches the observed source side')
    configurations = {}
    for name, excluded in (('with-idler', {}), ('output-side-reference', omitted)):
        selected = [p for p in native['parts'] if p['object'] not in excluded]
        low = [min(p['world_bounds']['minimum_xyz_mm'][i] for p in selected) for i in range(3)]
        high = [max(p['world_bounds']['maximum_xyz_mm'][i] for p in selected) for i in range(3)]
        configurations[name] = {'included_source_objects': [p['object'] for p in selected],
                                'omitted_source_objects': excluded,
                                'source_bounds': {'minimum_xyz_mm': low, 'maximum_xyz_mm': high,
                                                  'dimensions_xyz_mm': [b-a for a, b in zip(low, high, strict=True)]},
                                'scope': 'Bounds of explicitly included shared supplier STEP leaf shapes, not an HNX330 metal-horn/spool design, selected product variant or manufacturing tolerance.'}
    if abs(configurations['with-idler']['source_bounds']['dimensions_xyz_mm'][2]-29) > 1e-5 or abs(configurations['output-side-reference']['source_bounds']['dimensions_xyz_mm'][2]-26) > 1e-5:
        raise ValueError('Source configurations disagree with inspected drawing depth scopes')
    report = {'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
              'drawings': drawings, 'package_configurations': configurations,
              'visually_reviewed_drawing_observations': {
                  'x330': {'body_depth_mm': 23, 'output_side_projection_mm': 3, 'opposite_idler_projection_mm': 3,
                           'nominal_width_height_mm': [20, 34], 'case_mount_pattern_mm': [16, 30],
                           'case_mount_callout': 'M2 tapping screw, four case positions',
                           'output_axis_from_top_case_edge_mm': 9.5,
                           'datum_scope': '9.5 mm vertical dimension is visibly between top case edge and output centerline in the manufacturer front view. Native STEP frame is a separate observation.',
                           'output_and_idler_face_holes': {'count': 4, 'pilot_diameter_mm': 1.6, 'maximum_depth_mm': 3, 'pcd_mm': 12, 'screw_callout': 'M2 tapping'}},
                  'hnx330_n101': {'flange_diameter_mm': 16, 'axial_length_mm': 5.6, 'hole_pcd_mm': 12,
                                  'hole_callout': 'four M2 x 0.4 tapped through', 'serration_tooth_count': 20,
                                  'center_fastener_by_variant': {'XC330': 'BHS M2.5 x 06 NYLOC K', 'XL330': 'BHS M2.6 x 06 TAP K'}}},
              'unresolved': ['Exact supplier tolerances and engagement qualification', 'Chosen SKU, horn and spool stack',
                             'Cable routing, strain relief, mounts, transmission, continuous torque and thermal duty',
                             'Strict BOP failures retained in shared source CAD; not qualified mating Boolean geometry'],
              'passed': True, 'adopted': False, 'selected_motor': None,
              'scope': 'Primary drawing facts visually checked from local PDF rasterization, plus traceable accessory-inclusive/output-side source configurations. Published reference-only drawing notes are not a tolerance or load qualification. No physical drive or source CAD healing adopted.'}
    (DEST / 'actuator-interface-source.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print('HAND_DRIVE_INTERFACE_SOURCES', {k:v['source_bounds']['dimensions_xyz_mm'] for k,v in configurations.items()}, flush=True)


if __name__ == '__main__':
    main()
