"""SI coordinate and mesh interchange primitives, independent of CAD/sim APIs.

Native CAD producers perform millimetre conversion at their boundary. These
helpers consume metres and proper rigid frames; no material or inertia is
inferred from display meshes.
"""

import math
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RigidFrame:
    rotation_world_from_local: tuple[tuple[float,float,float],...]
    origin_world_m: tuple[float,float,float]

    def __post_init__(self):
        r=self.rotation_world_from_local
        if len(r)!=3 or any(len(row)!=3 for row in r) or len(self.origin_world_m)!=3:
            raise ValueError('Rigid frame requires a3x3 rotation and3-vector origin')
        if not all(math.isfinite(value) for row in r for value in row) or not all(math.isfinite(value) for value in self.origin_world_m):
            raise ValueError('Rigid frame contains non-finite coordinates')
        error=max(abs(sum(r[k][i]*r[k][j] for k in range(3))-(i==j)) for i in range(3) for j in range(3))
        determinant=r[0][0]*(r[1][1]*r[2][2]-r[1][2]*r[2][1])-r[0][1]*(r[1][0]*r[2][2]-r[1][2]*r[2][0])+r[0][2]*(r[1][0]*r[2][1]-r[1][1]*r[2][0])
        if error>1e-9 or abs(determinant-1)>1e-9:
            raise ValueError('Frame rotation must be proper orthonormal; reflection is not a body frame')

    def local_to_world(self,point):
        return tuple(self.origin_world_m[i]+sum(self.rotation_world_from_local[i][j]*point[j] for j in range(3)) for i in range(3))

    def world_to_local(self,point):
        return tuple(sum(self.rotation_world_from_local[j][i]*(point[j]-self.origin_world_m[j]) for j in range(3)) for i in range(3))

    def to_dict(self):
        return {'rotation_world_from_local':[list(row) for row in self.rotation_world_from_local],
                'origin_world_m':list(self.origin_world_m)}

    @classmethod
    def from_dict(cls,record):
        return cls(tuple(tuple(row) for row in record['rotation_world_from_local']),tuple(record['origin_world_m']))


def coordinate_bounds(points):
    iterator=iter(points)
    try:
        first=next(iterator)
    except StopIteration as exc:
        raise ValueError('Cannot bound an empty mesh') from exc
    if len(first)!=3 or not all(math.isfinite(value) for value in first):
        raise ValueError('Invalid mesh coordinate')
    low,high=list(first),list(first)
    for point in iterator:
        if len(point)!=3 or not all(math.isfinite(value) for value in point):
            raise ValueError('Invalid mesh coordinate')
        low=[min(a,b) for a,b in zip(low,point,strict=True)]
        high=[max(a,b) for a,b in zip(high,point,strict=True)]
    return low+high


def read_triangle_obj(path):
    """Read the strict positive-index triangular OBJ subset emitted by CAD."""
    vertices,triangles=[],[]
    for line in Path(path).read_text(encoding='ascii').splitlines():
        fields=line.split()
        if not fields or fields[0].startswith('#'):
            continue
        if fields[0]=='v':
            if len(fields)!=4:
                raise ValueError('Expected three OBJ vertex coordinates')
            vertices.append(tuple(float(value) for value in fields[1:]))
        elif fields[0]=='f':
            if len(fields)!=4:
                raise ValueError('Expected triangular OBJ face')
            triangle=tuple(int(value)-1 for value in fields[1:])
            if min(triangle)<0 or max(triangle)>=len(vertices) or len(set(triangle))!=3:
                raise ValueError('Invalid OBJ triangle indices')
            triangles.append(triangle)
        elif fields[0] not in {'o','g','usemtl','mtllib','s'}:
            raise ValueError(f'Unexpected CAD OBJ directive: {fields[0]}')
    if not vertices or not triangles:
        raise ValueError('Empty CAD OBJ mesh')
    coordinate_bounds(vertices)
    return vertices,triangles
