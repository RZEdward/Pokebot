"""Bounded segment interception against native material solids via optional OCP.

Coordinates and tolerances use the caller's units. This queries the saved
surface geometry, avoiding a display mesh's deflection near small apertures.
One instance owns mutable OCCT query state and must not be shared by threads.
"""

import numpy as np


class BrepSegmentIntersector:
    def __init__(self, shape, *, tolerance=1e-7):
        from OCP.Bnd import Bnd_Box
        from OCP.BRepBndLib import BRepBndLib
        from OCP.BRepClass3d import BRepClass3d_SolidClassifier
        from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector

        if not np.isfinite(tolerance) or tolerance <= 0 or shape.IsNull():
            raise ValueError('Expected non-null material geometry and positive tolerance')
        self.tolerance = float(tolerance)
        self.intersector = IntCurvesFace_ShapeIntersector()
        self.intersector.Load(shape, self.tolerance)
        self.classifier = BRepClass3d_SolidClassifier()
        self.classifier.Load(shape)
        bounds = Bnd_Box()
        BRepBndLib.Add_s(shape, bounds)
        low, high = bounds.CornerMin(), bounds.CornerMax()
        self.lower = np.array([low.X(), low.Y(), low.Z()])-self.tolerance
        self.upper = np.array([high.X(), high.Y(), high.Z()])+self.tolerance

    def first_hits(self, origins, endpoints, *, endpoint_margin=1e-5):
        """Return distances/points; misses are infinity/NaN.

        The terminal margin excludes a declared endpoint interface. An origin
        inside or on material is conservatively blocked at distance zero;
        an air cavity inside a hollow solid is not occupied material.
        """
        from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
        from OCP.TopAbs import TopAbs_IN, TopAbs_ON

        endpoints, origins = np.asarray(endpoints, dtype=float), np.asarray(origins, dtype=float)
        if endpoints.ndim != 2 or endpoints.shape[1] != 3:
            raise ValueError('Expected endpoints shaped (segments,3)')
        if origins.shape == (3,):
            origins = np.broadcast_to(origins, endpoints.shape)
        if (origins.shape != endpoints.shape or not np.isfinite(origins).all() or not np.isfinite(endpoints).all()
                or not np.isfinite(endpoint_margin) or endpoint_margin < self.tolerance):
            raise ValueError('Expected finite matching segment coordinates and sufficient endpoint margin')
        lengths = np.linalg.norm(endpoints-origins, axis=1)
        if np.any(lengths <= 2*endpoint_margin):
            raise ValueError('Segments must be longer than both endpoint margins')
        distances, points = np.full(len(endpoints), np.inf), np.full(endpoints.shape, np.nan)
        # OCCT's conservative material bounds reject only disjoint segments;
        # endpoints need not lie inside the box for a crossing to be retained.
        candidate = (np.maximum(origins, endpoints) >= self.lower).all(axis=1) & (
            np.minimum(origins, endpoints) <= self.upper).all(axis=1)
        origin_material = {}
        for index in np.flatnonzero(candidate):
            origin, end, length = origins[index], endpoints[index], lengths[index]
            start = gp_Pnt(*origin)
            key = tuple(origin)
            if key not in origin_material:
                self.classifier.Perform(start, self.tolerance)
                origin_material[key] = self.classifier.State() in (TopAbs_IN, TopAbs_ON)
            if origin_material[key]:
                distances[index], points[index] = 0., origin
                continue
            line = gp_Lin(start, gp_Dir(*((end-origin)/length)))
            self.intersector.PerformNearest(line, endpoint_margin, float(length-endpoint_margin))
            if not self.intersector.IsDone():
                raise ValueError('Native segment query did not finish')
            if self.intersector.NbPnt():
                hit = min(range(1, self.intersector.NbPnt()+1), key=self.intersector.WParameter)
                point = self.intersector.Pnt(hit)
                distances[index] = self.intersector.WParameter(hit)
                points[index] = [point.X(), point.Y(), point.Z()]
        return distances, points
