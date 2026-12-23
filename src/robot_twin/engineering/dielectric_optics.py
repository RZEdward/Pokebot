"""Geometric two-interface refraction through an outward-wound closed shell.

Isotropic, homogeneous dielectric in air. No diffraction, dispersion, internal
reflection paths, attenuation, lens model or image-quality prediction.
"""

import numpy as np

from .optics import first_triangle_hits


def refract(directions, opposing_normals, n_in, n_out):
    """Apply vector Snell law; normals must oppose the incident directions.

    Total-internal-reflection rows return NaN directions and a false mask.
    """
    directions,normals = [np.asarray(a,dtype=float) for a in (directions,opposing_normals)]
    if directions.ndim != 2 or directions.shape[1] != 3 or normals.shape != directions.shape:
        raise ValueError('Expected matching (rays,3) directions and normals')
    if not np.isfinite([n_in,n_out]).all() or min(n_in,n_out) <= 0:
        raise ValueError('Refractive indices must be finite and positive')
    if not np.isfinite(directions).all() or not np.isfinite(normals).all():
        raise ValueError('Directions and normals must be finite')
    if np.any(np.linalg.norm(directions,axis=1)==0) or np.any(np.linalg.norm(normals,axis=1)==0):
        raise ValueError('Zero direction or normal')
    directions = directions/np.linalg.norm(directions,axis=1)[:,None]
    normals = normals/np.linalg.norm(normals,axis=1)[:,None]
    cosine = -np.einsum('ij,ij->i',directions,normals)
    if np.any(cosine < -1e-9):
        raise ValueError('Interface normal does not oppose incident direction')
    cosine = np.clip(cosine,0,1)
    ratio = n_in/n_out
    radicand = 1-ratio**2*(1-cosine**2)
    transmitted = radicand >= -1e-12
    result = ratio*directions+(ratio*cosine-np.sqrt(np.maximum(0,radicand)))[:,None]*normals
    result[~transmitted] = np.nan
    return result,transmitted


def trace_closed_cover(origin, directions, triangles, *, index, epsilon=1e-5):
    """Trace entry and first exit, retaining misses, orientation errors and TIR.

    Distances use the triangles' units; epsilon is in those same units. Starts
    must lie in air outside the cover. Reflected paths are flagged, not traced.
    """
    if not np.isfinite(epsilon) or epsilon <= 0:
        raise ValueError('Ray offset must be finite and positive')
    directions = np.asarray(directions,dtype=float)
    triangles = np.asarray(triangles,dtype=float)
    origin = np.asarray(origin,dtype=float)
    lengths = np.linalg.norm(directions,axis=1)
    if np.any(lengths==0):
        raise ValueError('Zero ray direction')
    directions = directions/lengths[:,None]
    normals = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    norms = np.linalg.norm(normals,axis=1)
    if np.any(norms==0):
        raise ValueError('Degenerate cover triangle')
    normals /= norms[:,None]
    distance,entry_ids,_ = first_triangle_hits(origin,directions,triangles)
    entry = origin+distance[:,None]*directions
    valid_entry = entry_ids >= 0
    entry_cos = np.zeros(len(directions))
    entry_cos[valid_entry] = np.einsum('ij,ij->i',directions[valid_entry],normals[entry_ids[valid_entry]])
    valid_entry &= entry_cos < -1e-9
    inside = np.full_like(directions,np.nan)
    inside[valid_entry],_ = refract(directions[valid_entry],normals[entry_ids[valid_entry]],1.,index)
    exit_points,exterior = np.full_like(directions,np.nan),np.full_like(directions,np.nan)
    exit_ids = np.full(len(directions),-1,dtype=int)
    valid_exit,tir = np.zeros(len(directions),dtype=bool),np.zeros(len(directions),dtype=bool)
    ids = np.flatnonzero(valid_entry)
    if len(ids):
        distances,faces,_ = first_triangle_hits(entry[ids]+epsilon*inside[ids],inside[ids],triangles)
        exit_ids[ids] = faces
        hit = faces >= 0
        good_ids = ids[hit]
        if len(good_ids):
            oriented = np.einsum('ij,ij->i',inside[good_ids],normals[exit_ids[good_ids]]) > 1e-9
            good_ids = good_ids[oriented]
            if len(good_ids):
                exit_points[good_ids] = entry[good_ids]+(distances[hit][oriented]+epsilon)[:,None]*inside[good_ids]
                external,transmits = refract(inside[good_ids],-normals[exit_ids[good_ids]],index,1.)
                exterior[good_ids] = external
                valid_exit[good_ids] = transmits
                tir[good_ids] = ~transmits
    return {'entry_points':entry,'inside_directions':inside,'exit_points':exit_points,
            'exterior_directions':exterior,'entry_face_ids':entry_ids,'exit_face_ids':exit_ids,
            'valid_entry':valid_entry,'transmitted':valid_exit,'total_internal_reflection':tir}
