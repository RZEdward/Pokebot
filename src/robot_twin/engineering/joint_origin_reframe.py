"""Re-centre intersecting hinge bodies without altering their bind geometry.

This is a kinematic design operation, not a hardware or inertia update. Existing
mass distributions are preserved at an explicit reference posture. Revised hardware
must subsequently replace them before a candidate can be used for dynamics.
"""

from copy import deepcopy

import mujoco
import numpy as np


def _vector(text, default):
    value = np.fromstring(text, sep=' ') if text is not None else np.asarray(default, float)
    if value.shape != (3,) or not np.isfinite(value).all():
        raise ValueError('Expected a finite three-vector')
    return value


def _write(node, key, value):
    node.set(key, ' '.join(format(float(v), '.17g') for v in value))


def reframe_hinge_bodies(source_root, source_model, world_centres, *, reference_qpos=None):
    """Return a copied MJCF tree and explicit frame changes in metres.

    Each selected body must have exactly one named, zero-reference hinge at
    its origin. Body orientations and all non-selected joint anchors remain
    unchanged at the reference posture (qpos0 by default). Local attachment and
    skin bind frames are compensated; the selected posture is preserved, while
    geometry at other postures can change. Centres are world positions at that
    reference posture, not fitted points at a different pose.
    Included or replicated MJCF and unsupported position-bearing features are
    rejected rather than silently guessed. Compile the result using the same
    assets, and independently verify its rest geometry before use.
    """
    root = deepcopy(source_root)
    for tag in ('include', 'replicate', 'frame', 'composite', 'flexcomp'):
        if next(root.iter(tag), None) is not None:
            raise ValueError('Expand unsupported MJCF element before reframing: '+tag)
    if not world_centres:
        raise ValueError('No hinge centres requested')
    state = mujoco.MjData(source_model)
    if reference_qpos is not None:
        qpos = np.asarray(reference_qpos, dtype=float)
        if qpos.shape != (source_model.nq,) or not np.isfinite(qpos).all():
            raise ValueError('Invalid reference posture')
        state.qpos[:] = qpos
    mujoco.mj_forward(source_model, state)
    body_nodes = list(root.iter('body'))
    nodes = {node.get('name'): node for node in body_nodes}
    if None in nodes or len(nodes) != len(body_nodes):
        raise ValueError('Reframing requires unique named bodies')
    centres = {}
    records = []
    supported_children = {'body', 'joint', 'geom', 'site', 'camera', 'light', 'inertial'}
    for name, desired in world_centres.items():
        if name not in nodes:
            raise ValueError('Missing named hinge body: '+name)
        body = source_model.body(name)
        node = nodes[name]
        joints = node.findall('joint')
        if (len(joints) != 1 or not joints[0].get('name')
                or int(body.jntnum[0]) != 1 or any(c.tag not in supported_children for c in node)):
            raise ValueError('Selected body is not a supported single-hinge body: '+name)
        joint = source_model.joint(joints[0].get('name'))
        if (int(joint.type[0]) != mujoco.mjtJoint.mjJNT_HINGE
                or not np.allclose(joint.pos, 0, atol=1e-12, rtol=0)
                or not np.isclose(source_model.qpos0[int(joint.qposadr[0])], 0, atol=1e-12)):
            raise ValueError('Selected hinge must have zero local anchor and reference: '+name)
        centres[name] = _vector(None, desired)
        records.append({'body': name, 'joint': joint.name,
                        'old_world_centre_m': state.body(name).xpos.tolist(),
                        'new_world_centre_m': centres[name].tolist(),
                        'displacement_m': (centres[name]-state.body(name).xpos).tolist()})

    # Re-express every affected parent/child relationship in its retained
    # orientation. Shared mesh assets themselves are deliberately not edited.
    for name, node in nodes.items():
        body = source_model.body(name)
        parent = source_model.body(int(body.parentid[0]))
        parent_name = parent.name
        current = state.body(name)
        old_parent = state.body(parent_name) if parent_name else None
        desired = centres.get(name, current.xpos)
        parent_pos = centres.get(parent_name, old_parent.xpos if old_parent else np.zeros(3))
        parent_rotation = old_parent.xmat.reshape(3, 3) if old_parent else np.eye(3)
        if name in centres or parent_name in centres:
            _write(node, 'pos', (desired-parent_pos) @ parent_rotation)
        if name not in centres:
            continue
        local_shift = (current.xpos-desired) @ current.xmat.reshape(3, 3)
        for child in node:
            if child.tag in {'body', 'joint'}:
                continue
            if child.tag in {'geom', 'site'} and 'fromto' in child.attrib:
                endpoints = np.fromstring(child.get('fromto'), sep=' ').reshape(2, 3)
                _write(child, 'fromto', (endpoints+local_shift).ravel())
            else:
                _write(child, 'pos', _vector(child.get('pos'), [0, 0, 0])+local_shift)
        _write(node.find('joint'), 'pos', [0, 0, 0])

    for bone in root.iter('bone'):
        name = bone.get('body')
        if name in centres:
            quaternion = np.fromstring(bone.get('bindquat', '1 0 0 0'), sep=' ')
            if quaternion.shape != (4,) or not np.isfinite(quaternion).all() or np.linalg.norm(quaternion) < 1e-12:
                raise ValueError('Invalid skin bone bind orientation')
            quaternion /= np.linalg.norm(quaternion)
            bind_rotation = np.empty(9)
            mujoco.mju_quat2Mat(bind_rotation, quaternion)
            displacement = bind_rotation.reshape(3, 3) @ state.body(name).xmat.reshape(3, 3).T @ (centres[name]-state.body(name).xpos)
            _write(bone, 'bindpos', _vector(bone.get('bindpos'), [0, 0, 0])
                   + displacement)
    return root, records
