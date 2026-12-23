"""Optional OCCT mass-property integration with explicit numerical settings.

Units follow the input BRep: repository CAD exports use millimetres and unit
density, so volume is mm^3 and centre-based inertia is mm^5. Integration error
estimates are not guaranteed bounds or physical manufacturing uncertainties.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class BrepMassProperties:
    volume: float
    center: np.ndarray
    inertia_at_center: np.ndarray
    estimated_relative_error: float | None


def read_valid_single_solid(path):
    """Read a native BRep through optional cad-qa bindings, preserving geometry."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepTools import BRepTools
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS_Shape

    path = Path(path)
    shape = TopoDS_Shape()
    if not path.is_file() or not BRepTools.Read_s(shape, str(path), BRep_Builder()) or shape.IsNull():
        raise ValueError('Cannot read native BRep')
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    solids = []
    while explorer.More():
        solids.append(explorer.Current())
        explorer.Next()
    if len(solids) != 1 or not BRepCheck_Analyzer(shape).IsValid():
        raise ValueError('Expected one valid BRep solid')
    return shape


def integrate_brep(shape, *, method='gauss', tolerance=1e-9):
    """Integrate underlying surfaces; do not use cached triangles.

    Default replicates the uncontrolled native-property call for comparison.
    Gauss and Kronrod use explicit tolerances; callers must check convergence
    and independent geometry rather than treating the estimate as proof.
    """
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    if method not in ('default', 'gauss', 'kronrod') or not np.isfinite(tolerance) or not 0 < tolerance <= 1e-3:
        raise ValueError('Expected supported integration method and adaptive tolerance')
    props = GProp_GProps()
    if method == 'default':
        BRepGProp.VolumeProperties_s(shape, props, OnlyClosed=True, UseTriangulation=False)
        error = None
    elif method == 'gauss':
        error = BRepGProp.VolumeProperties_s(shape, props, Eps=tolerance, OnlyClosed=True)
    else:
        error = BRepGProp.VolumePropertiesGK_s(shape, props, Eps=tolerance, OnlyClosed=True,
                                             IsUseSpan=True, CGFlag=True, IFlag=True)
    center, inertia = props.CentreOfMass(), props.MatrixOfInertia()
    result = BrepMassProperties(float(props.Mass()), np.array([center.X(), center.Y(), center.Z()]),
                                np.array([[inertia.Value(i+1, j+1) for j in range(3)] for i in range(3)]),
                                None if error is None else float(error))
    if (result.volume <= 0 or not np.isfinite(result.volume) or not np.isfinite(result.center).all()
            or not np.isfinite(result.inertia_at_center).all() or np.any(np.linalg.eigvalsh(result.inertia_at_center) <= 0)
            or (result.estimated_relative_error is not None and (not np.isfinite(error) or error < 0))):
        raise ValueError('Native mass integration failed')
    return result
