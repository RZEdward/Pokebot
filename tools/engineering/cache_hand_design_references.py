"""Cache primary hand references and pinned, licensed STEP comparison parts."""

import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'design/character-exterior/studies/articulated-hands'
YALE_COMMIT = 'b10197dcd79e7bcfa92c6d5a0bfa479e6a789fba'
RUKA_COMMIT = 'f19818821c90f985be30ce3ea7b35e5c5db6b7ce'
ETH_SKIN_COMMIT = 'c08d4868a07e010759e7d26925d190eabac0f80a'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    specs = [
        ('assets/vendor/yale-openhand/model-o.html', 'https://www.eng.yale.edu/grablab/openhand/model_o.html',
         'Yale GRAB Lab', 'CC BY-NC 3.0 stated on project page; character licenses are separate.', None),
        ('assets/vendor/ruka-v2/project.html', 'https://ruka-hand-v2.github.io/',
         'RUKA-v2 authors, NYU / NYU Shanghai', 'Public technical reference; no general website redistribution license inferred.', None),
        ('assets/vendor/leap-v2-advanced/project.html', 'https://v2-adv.leaphand.com/',
         'LEAP Hand authors, Carnegie Mellon University', 'Public technical reference; no general website redistribution license inferred.', None),
        ('assets/reference_models/yale-openhand/LICENSE.md', f'https://raw.githubusercontent.com/grablab/openhand-hardware/{YALE_COMMIT}/LICENSE.md',
         'Yale GRAB Lab', 'CC BY-NC 3.0; retain attribution; reference comparison, not an adopted derivative.', YALE_COMMIT),
        ('assets/vendor/ruka-v2/LICENSE', f'https://raw.githubusercontent.com/ruka-hand-v2/RUKA-v2/{RUKA_COMMIT}/LICENSE',
         'RUKA-v2 code authors', 'MIT for this code repository; not automatically a license for external Onshape CAD or character art.', RUKA_COMMIT),
        ('assets/vendor/eth-sensorized-skin/project.html', 'https://srl-ethz.github.io/Sensorized-Soft-Skin/',
         'ETH Zurich Soft Robotics Lab / skin authors', 'Primary technical reference; no website-wide redistribution license inferred.', None),
        ('assets/vendor/eth-sensorized-skin/paper-v1.html', 'https://arxiv.org/html/2404.19448v1',
         'Jana Egli et al., ETH Zurich / NTU', 'Paper states CC BY 4.0; this does not establish the separate mold-CAD license.', None),
        ('assets/vendor/eth-sensorized-skin/repository-tree.json', f'https://api.github.com/repos/srl-ethz/Sensorized-Soft-Skin/git/trees/{ETH_SKIN_COMMIT}?recursive=1',
         'ETH Zurich Soft Robotics Lab / skin authors', 'Repository inventory for provenance/license review; no mold-CAD use license inferred.', ETH_SKIN_COMMIT),
    ]
    for name in ('finger_pp_ext_A_o.STEP', 'finger_pp_B_o.STEP', 'c2_left_o.STEP'):
        upstream = quote('model o/RX28-MX28/step/' + name, safe='/')
        specs.append(('assets/reference_models/yale-openhand/model-o/' + name,
                      f'https://raw.githubusercontent.com/grablab/openhand-hardware/{YALE_COMMIT}/{upstream}',
                      'Yale GRAB Lab / OpenHand contributors', 'CC BY-NC 3.0, per pinned repository LICENSE.md; unchanged comparison asset.', YALE_COMMIT))
    for name in ('inner parts.3mf', 'mold.3mf'):
        upstream = quote('skin molds/' + name, safe='/')
        specs.append(('assets/reference_models/eth-sensorized-skin/' + name.replace(' ', '-'),
                      f'https://raw.githubusercontent.com/srl-ethz/Sensorized-Soft-Skin/{ETH_SKIN_COMMIT}/{upstream}',
                      'ETH Zurich Soft Robotics Lab / skin authors',
                      'Unchanged reference mold asset. No LICENSE file found in the reviewed pinned repository inventory; license scope unspecified, not inferred from the CC BY paper.', ETH_SKIN_COMMIT))
    records, inputs = [], [Path(__file__).resolve()]
    for relative, url, publisher, license_scope, commit in specs:
        path = ROOT / relative
        provenance = path.with_name(path.name + '.provenance.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        # Existing cached bytes are reused only with matching provenance.
        if path.is_file() and provenance.is_file():
            previous = json.loads(provenance.read_text(encoding='utf-8'))
            if previous['url'] != url or previous['sha256'] != sha(path):
                raise ValueError('Cached hand reference differs from recorded bytes: ' + relative)
            record = previous
        else:
            request = urllib.request.Request(url, headers={'User-Agent': 'Pokebot-design-research'})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read()
                resolved = response.url
            path.write_bytes(data)
            record = {'url': url, 'resolved_url': resolved, 'publisher': publisher, 'commit': commit,
                      'retrieved_utc': datetime.now(UTC).isoformat(), 'sha256': sha(path),
                      'cached_source': relative, 'license_scope': license_scope, 'adopted': False}
            provenance.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        records.append(record)
        inputs.extend((path, provenance))
        print('HAND_REFERENCE', relative, flush=True)
    result = {'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs}, 'sources': records,
              'scope': 'Primary technical references, three unchanged pinned STEP comparison parts and two unchanged pinned skin-mold 3MF references. No design adoption, hand fit, grip force, physical cover, fatigue or body-support qualification; paper licenses do not automatically apply to CAD assets.',
              'passed': len(records) == len(specs), 'manufacturing_release': False}
    (DEST / 'reference-manifest.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
