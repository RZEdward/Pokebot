from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path

import mujoco
import numpy as np
import pytest

from robot_twin.engineering.model_bundle import (
    ModelBundleError,
    create_model_bundle,
    discover_dependencies,
    verify_model_bundle,
)


def _png_1x1(rgba: tuple[int, int, int, int] = (255, 0, 0, 255)) -> bytes:
    def chunk(name: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", 1, 1, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"\x00" + bytes(rgba)))
        + chunk(b"IEND", b"")
    )


def _fixture(tmp_path: Path) -> Path:
    (tmp_path / "assets").mkdir()
    (tmp_path / "parts" / "nested").mkdir(parents=True)
    (tmp_path / "assets" / "tetra.obj").write_text(
        "v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 3 2\nf 1 2 4\nf 1 4 3\nf 2 3 4\n",
        encoding="utf-8",
    )
    (tmp_path / "assets" / "pixel.png").write_bytes(_png_1x1())
    (tmp_path / "parts" / "materials.xml").write_text(
        '<mujocoinclude><asset><mesh name="tetra" file="tetra.obj"/>'
        '<texture name="pixel" type="2d" file="pixel.png"/>'
        '<material name="mat" texture="pixel"/></asset>'
        '<include file="nested/scene.xml"/></mujocoinclude>',
        encoding="utf-8",
    )
    (tmp_path / "parts" / "nested" / "scene.xml").write_text(
        '<mujocoinclude><worldbody><body name="base">'
        '<freejoint/><geom name="body" type="sphere" size="0.1" mass="1"/>'
        "</body></worldbody></mujocoinclude>",
        encoding="utf-8",
    )
    model = tmp_path / "robot.xml"
    model.write_text(
        '<mujoco model="bundle-fixture"><compiler meshdir="assets" texturedir="assets"/>'
        '<include file="parts/materials.xml"/></mujoco>',
        encoding="utf-8",
    )
    return model


def test_nested_include_and_assets_bundle_compiles_equivalently(tmp_path: Path) -> None:
    model_xml = _fixture(tmp_path)
    destination = tmp_path / "snapshot"
    manifest = create_model_bundle(model_xml, destination, source_root=tmp_path)
    assert verify_model_bundle(destination) == manifest
    assert {row["path"] for row in manifest["files"]} == {
        "robot.xml",
        "assets/tetra.obj",
        "assets/pixel.png",
        "parts/materials.xml",
        "parts/nested/scene.xml",
    }
    source_model = mujoco.MjModel.from_xml_path(str(model_xml))
    bundled_model = mujoco.MjModel.from_xml_path(str(destination / "robot.xml"))
    assert (source_model.nbody, source_model.ngeom, source_model.nmesh, source_model.ntex) == (
        bundled_model.nbody,
        bundled_model.ngeom,
        bundled_model.nmesh,
        bundled_model.ntex,
    )
    np.testing.assert_array_equal(source_model.body_mass, bundled_model.body_mass)
    np.testing.assert_array_equal(source_model.body_inertia, bundled_model.body_inertia)


def test_included_compiler_paths_are_applied_after_expansion(tmp_path: Path) -> None:
    model_xml = _fixture(tmp_path)
    model_xml.write_text(
        '<mujoco model="bundle-fixture"><include file="parts/materials.xml"/></mujoco>',
        encoding="utf-8",
    )
    included = tmp_path / "parts" / "materials.xml"
    text = included.read_text(encoding="utf-8")
    included.write_text(
        text.replace(
            "<mujocoinclude>", '<mujocoinclude><compiler meshdir="assets" texturedir="assets"/>'
        ),
        encoding="utf-8",
    )
    destination = tmp_path / "snapshot"
    create_model_bundle(model_xml, destination, source_root=tmp_path)
    source = mujoco.MjModel.from_xml_path(str(model_xml))
    bundled = mujoco.MjModel.from_xml_path(str(destination / "robot.xml"))
    assert (source.nbody, source.ngeom, source.nmesh, source.ntex) == (
        bundled.nbody,
        bundled.ngeom,
        bundled.nmesh,
        bundled.ntex,
    )


@pytest.mark.parametrize(
    ("initial", "included", "expected_mesh_dir", "expected_texture_dir"),
    [
        ('meshdir="A" texturedir="C"', 'assetdir="B"', "B", "B"),
        ('assetdir="A"', 'meshdir="B"', "B", "A"),
        ('assetdir="A" meshdir="B" texturedir="C"', None, "B", "C"),
    ],
)
def test_repeated_compiler_directories_match_native_mujoco(
    tmp_path: Path,
    initial: str,
    included: str | None,
    expected_mesh_dir: str,
    expected_texture_dir: str,
) -> None:
    for directory, size, color in (
        ("A", 1.0, (255, 0, 0, 255)),
        ("B", 2.0, (0, 255, 0, 255)),
        ("C", 3.0, (0, 0, 255, 255)),
    ):
        path = tmp_path / directory
        path.mkdir()
        path.joinpath("shape.obj").write_text(
            f"v 0 0 0\nv {size} 0 0\nv 0 {size} 0\nv 0 0 {size}\n"
            "f 1 3 2\nf 1 2 4\nf 1 4 3\nf 2 3 4\n",
            encoding="utf-8",
        )
        path.joinpath("pixel.png").write_bytes(_png_1x1(color))
    (tmp_path / "parts").mkdir()
    root_compiler = f"<compiler {initial}/>"
    include = ""
    if included is not None:
        (tmp_path / "parts" / "nested").mkdir()
        (tmp_path / "parts" / "nested" / "compiler.xml").write_text(
            f"<mujocoinclude><compiler {included}/></mujocoinclude>", encoding="utf-8"
        )
        (tmp_path / "parts" / "wrapper.xml").write_text(
            '<mujocoinclude><include file="nested/compiler.xml"/></mujocoinclude>',
            encoding="utf-8",
        )
        include = '<include file="parts/wrapper.xml"/>'
    model_xml = tmp_path / "robot.xml"
    model_xml.write_text(
        f'<mujoco model="compiler-order">{root_compiler}{include}'
        '<asset><mesh name="shape" file="shape.obj"/>'
        '<texture name="pixel" type="2d" file="pixel.png"/>'
        '<material name="mat" texture="pixel"/></asset>'
        '<worldbody><body name="root"><freejoint/><geom type="mesh" mesh="shape" '
        'material="mat" mass="1"/></body></worldbody></mujoco>',
        encoding="utf-8",
    )
    source = mujoco.MjModel.from_xml_path(str(model_xml))
    source_mesh = source.mesh_vert[
        source.mesh_vertadr[0] : source.mesh_vertadr[0] + source.mesh_vertnum[0]
    ]
    expected_size = {"A": 1.0, "B": 2.0, "C": 3.0}[expected_mesh_dir]
    assert np.isclose(np.ptp(source_mesh, axis=0).max() / np.sqrt(2.0), expected_size)
    source_texture = source.tex_data[source.tex_adr[0] : source.tex_adr[0] + 3]
    expected_color = {
        "A": np.array([255, 0, 0], dtype=np.uint8),
        "B": np.array([0, 255, 0], dtype=np.uint8),
        "C": np.array([0, 0, 255], dtype=np.uint8),
    }[expected_texture_dir]
    np.testing.assert_array_equal(source_texture, expected_color)

    bundle_dir = tmp_path / "bundle"
    manifest = create_model_bundle(model_xml, bundle_dir, source_root=tmp_path)
    included_paths = {row["path"] for row in manifest["files"]}
    assert f"{expected_mesh_dir}/shape.obj" in included_paths
    assert f"{expected_texture_dir}/pixel.png" in included_paths
    bundled = mujoco.MjModel.from_xml_path(str(bundle_dir / manifest["model_entrypoint"]))
    assert (source.nbody, source.ngeom, source.nmesh, source.ntex) == (
        bundled.nbody,
        bundled.ngeom,
        bundled.nmesh,
        bundled.ntex,
    )
    np.testing.assert_array_equal(source.mesh_vert, bundled.mesh_vert)
    np.testing.assert_array_equal(source.tex_data, bundled.tex_data)


def test_bundle_verification_detects_missing_and_modified_assets(tmp_path: Path) -> None:
    model_xml = _fixture(tmp_path)
    destination = tmp_path / "snapshot"
    create_model_bundle(model_xml, destination, source_root=tmp_path)
    mesh = destination / "assets" / "tetra.obj"
    mesh.write_text(mesh.read_text(encoding="utf-8") + "# changed\n", encoding="utf-8")
    with pytest.raises(ModelBundleError, match="Hash mismatch"):
        verify_model_bundle(destination)
    mesh.unlink()
    with pytest.raises(ModelBundleError, match="Missing bundled file"):
        verify_model_bundle(destination)


def test_bundle_rejects_external_assets_and_cycles(tmp_path: Path) -> None:
    model = _fixture(tmp_path)
    xml = model.read_text(encoding="utf-8").replace(
        'file="parts/materials.xml"', 'file="../outside.xml"'
    )
    model.write_text(xml, encoding="utf-8")
    with pytest.raises(ModelBundleError, match="escapes source root|Missing include"):
        discover_dependencies(model, tmp_path)

    model.write_text('<mujoco><include file="a.xml"/></mujoco>', encoding="utf-8")
    (tmp_path / "a.xml").write_text(
        '<mujocoinclude><include file="robot.xml"/></mujocoinclude>', encoding="utf-8"
    )
    with pytest.raises(ModelBundleError, match="Cyclic MJCF include"):
        discover_dependencies(model, tmp_path)

    model.write_text(
        '<mujoco><include file="a.xml"/><include file="a.xml"/></mujoco>',
        encoding="utf-8",
    )
    (tmp_path / "a.xml").write_text("<mujocoinclude/>", encoding="utf-8")
    with pytest.raises(ModelBundleError, match="appears more than once"):
        discover_dependencies(model, tmp_path)


def test_bundle_rejects_unknown_file_backed_elements_and_absolute_paths(tmp_path: Path) -> None:
    model = tmp_path / "robot.xml"
    model.write_text(
        '<mujoco><asset><plugin file="plugin.dat"/></asset></mujoco>', encoding="utf-8"
    )
    with pytest.raises(ModelBundleError, match="Unsupported file-backed"):
        discover_dependencies(model, tmp_path)
    model.write_text(
        '<mujoco><asset><mesh file="C:/external.stl"/></asset></mujoco>', encoding="utf-8"
    )
    with pytest.raises(ModelBundleError, match="Absolute mesh paths"):
        discover_dependencies(model, tmp_path)


def test_candidate44_bundle_matches_source_mujoco_model(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    model_xml = repo_root / "src" / "robot_twin" / "models" / "humanoid_28dof_candidate44kg.xml"
    source_root = model_xml.parent
    destination = tmp_path / "candidate44-snapshot"
    manifest = create_model_bundle(model_xml, destination, source_root=source_root)
    assert len(manifest["files"]) > 10
    assert "meshes/hitmonlee_v2/textures/eye_mask_atlas.png" in {
        row["path"] for row in manifest["files"]
    }
    verify_model_bundle(destination)
    original = mujoco.MjModel.from_xml_path(str(model_xml))
    bundled = mujoco.MjModel.from_xml_path(str(destination / manifest["model_entrypoint"]))
    assert (original.nbody, original.njnt, original.ngeom, original.nmesh, original.ntex) == (
        bundled.nbody,
        bundled.njnt,
        bundled.ngeom,
        bundled.nmesh,
        bundled.ntex,
    )
    for attribute in (
        "body_mass",
        "body_inertia",
        "geom_pos",
        "geom_size",
        "mesh_vert",
        "mesh_face",
    ):
        np.testing.assert_array_equal(getattr(original, attribute), getattr(bundled, attribute))


def test_optional_provenance_is_hashed_but_never_authorized(tmp_path: Path) -> None:
    model = _fixture(tmp_path)
    provenance = tmp_path / "cad.txt"
    provenance.write_text("example CAD revision", encoding="utf-8")
    manifest = create_model_bundle(
        model,
        tmp_path / "snapshot",
        source_root=tmp_path,
        provenance_files={"cad_assembly": provenance},
    )
    assert manifest["embodiment_provenance"] == {"cad_assembly": "cad.txt"}
    assert manifest["embodiment_authority"] == "UNVERIFIED_PROVENANCE_ONLY"
    assert json.loads((tmp_path / "snapshot" / "model_bundle.json").read_text())[
        "bundle_digest_sha256"
    ]


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("model_entrypoint", "parts/materials.xml"),
        ("config_files", {"robot": "parts/materials.xml"}),
        ("embodiment_provenance", {"cad": "parts/materials.xml"}),
    ],
)
def test_bundle_identity_digest_covers_entrypoint_and_role_maps(
    tmp_path: Path, field: str, replacement
) -> None:
    model = _fixture(tmp_path)
    destination = tmp_path / "snapshot"
    config = tmp_path / "robot.json"
    config.write_text("{}\n", encoding="utf-8")
    provenance = tmp_path / "cad.txt"
    provenance.write_text("candidate only", encoding="utf-8")
    create_model_bundle(
        model,
        destination,
        source_root=tmp_path,
        config_files={"robot": config},
        provenance_files={"cad": provenance},
    )
    manifest_path = destination / "model_bundle.json"
    tampered = json.loads(manifest_path.read_text(encoding="utf-8"))
    tampered[field] = replacement
    manifest_path.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ModelBundleError, match="aggregate digest"):
        verify_model_bundle(destination)


def test_bundle_verifier_rejects_non_object_manifest_root(tmp_path: Path) -> None:
    model = _fixture(tmp_path)
    destination = tmp_path / "snapshot"
    create_model_bundle(model, destination, source_root=tmp_path)
    (destination / "model_bundle.json").write_text("[]\n", encoding="utf-8")
    with pytest.raises(ModelBundleError, match="root must be a JSON object"):
        verify_model_bundle(destination)
