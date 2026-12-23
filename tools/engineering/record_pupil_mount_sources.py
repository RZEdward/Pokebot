"""Bind camera-mount material and fastener references to cached publisher bytes."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "design/character-exterior/studies/eye-service/mask-seam/continuous-optical-mask/pupil-camera/mounts"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    references = (
        ("victrex/450g-mic-datasheet", "Unfilled PEEK family density 1300 kg/m3; not the selected machined-stock certificate."),
        ("eos/alsi10mg-material-datasheet", "AlSi10Mg process-reference density at least 2670 kg/m3; not the bracket supplier's process or strength qualification."),
        ("kaiser/6061-density-reference", "6061 density 2700 kg/m3 only. Tube/extrusion mechanical properties do not qualify the cross-tie plate."),
        ("bossard/bn610-screw-dimensions", "M2/M3 nominal screw dimensions and manufacturer table references. No measured unit masses, availability, preload or strength certification."),
        ("bossard/bn628-nut-dimensions", "M2/M3 nominal nut dimensions and manufacturer table references. Do not extend the document's M5-M24 A2-70 statement to these smaller nuts."),
        ("formlabs/nylon-12-powder", "Printed Nylon12 density 990 kg/m3, ASTM D792. Manufacturer specimens conditioned at 50% RH and 23 C for 48 hours; not our supplier's process or dyed finish qualification."),
    )
    sources, inputs = [], [Path(__file__).resolve(), DEST / "export-spec.json"]
    for stem, supported_scope in references:
        extension = ".html" if stem.startswith("formlabs/") else ".pdf"
        pdf = ROOT / "assets/vendor" / (stem + extension)
        provenance = ROOT / "assets/vendor" / (stem + ".provenance.json")
        record = json.loads(provenance.read_text(encoding="utf-8"))
        if sha(pdf) != record["sha256"]:
            raise ValueError("Cached publisher bytes differ from retrieval provenance: " + stem)
        sources.append(dict(record, cached_source=pdf.relative_to(ROOT).as_posix(),
                            provenance_file=provenance.relative_to(ROOT).as_posix(),
                            supported_scope=supported_scope))
        inputs.extend((pdf, provenance))
    spec = json.loads((DEST / "export-spec.json").read_text(encoding="utf-8"))
    result = {
        "source_hashes": {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
        "sources": sources,
        "stock_table_references": spec["stock_fasteners"],
        "unsourced_or_unqualified_assumptions": [
            "A2 fastener density 7900 kg/m3 is an engineering estimate, not a measured purchased-part mass.",
            "Printed PA12 process, black dye, moisture uptake, finish thickness and actual part density remain unqualified; nominal density 990 kg/m3 is a material-family reference.",
            "PEEK shim stack follows simplified supplier CAD and must be measured against the actual camera PCB and lens datums.",
            "Hexagonal pockets resist nut rotation but currently provide no positive axial anti-loss retention with the screws removed.",
            "No reference establishes complete assembly strength, tolerances, environmental sealing or manufacturing release.",
        ],
        "license_scope": "Cached public technical references retain their publisher copyrights. No broader redistribution license or license to character artwork is inferred.",
        "passed": len(sources) == 6,
        "manufacturing_release": False,
    }
    (DEST / "source-manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("MOUNT_SOURCE_MANIFEST", len(sources), "cached references verified")


if __name__ == "__main__":
    main()
