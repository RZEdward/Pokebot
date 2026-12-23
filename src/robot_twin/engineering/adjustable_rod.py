"""Axial packaging ledger for two male rod ends and a machined connecting body.

Nominal lengths are in mm. This checks geometry/engagement budgets, not thread
strength, fatigue, locking torque or material suitability. Adjustment changes
the calibrated pin distance and must be reflected in the kinematic model.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class MaleRodEnd:
    pin_to_tip_mm: float
    male_thread_length_mm: float
    thread_major_mm: float
    jamnut_height_mm: float

    def __post_init__(self):
        values = (self.pin_to_tip_mm, self.male_thread_length_mm, self.thread_major_mm, self.jamnut_height_mm)
        if not all(math.isfinite(x) and x > 0 for x in values):
            raise ValueError('Rod-end dimensions must be finite and positive')
        if self.male_thread_length_mm >= self.pin_to_tip_mm:
            raise ValueError('Thread cannot extend beyond its eye centre')


def connecting_body_plan(pin_distance_mm, crank, foot, crank_exposure_mm, foot_exposure_mm,
                         *, adjustment_each_end_mm=1., engagement_diameters=1.5, bottom_clearance_mm=1.5):
    """Budget actual male threads, jamnuts, blind-hole depths and central web.

Exposure is measured from the nominal thread shoulder to the body end face;
the jamnut occupies part of this distance, rather than adding hidden length.
"""
    values = (pin_distance_mm, crank_exposure_mm, foot_exposure_mm, adjustment_each_end_mm,
              engagement_diameters, bottom_clearance_mm)
    if not all(math.isfinite(x) for x in values) or pin_distance_mm <= 0:
        raise ValueError('Expected finite dimensions and positive pin distance')
    if min(crank_exposure_mm, foot_exposure_mm, adjustment_each_end_mm, bottom_clearance_mm) < 0 or engagement_diameters <= 0:
        raise ValueError('Invalid exposure, adjustment, engagement or bottom clearance')
    rows = []
    for end, exposure in ((crank, crank_exposure_mm), (foot, foot_exposure_mm)):
        free_thread_min = exposure-adjustment_each_end_mm
        minimum_engagement = end.male_thread_length_mm-exposure-adjustment_each_end_mm
        required = engagement_diameters*end.thread_major_mm
        if free_thread_min < end.jamnut_height_mm:
            raise ValueError('Jamnut consumes the available exposed thread')
        if minimum_engagement < required:
            raise ValueError('Insufficient thread engagement at maximum extension')
        rows.append({'pin_to_body_face_mm': end.pin_to_tip_mm-end.male_thread_length_mm+exposure,
                     'nominal_engagement_mm': end.male_thread_length_mm-exposure,
                     'minimum_engagement_mm': minimum_engagement, 'required_engagement_mm': required,
                     'minimum_bare_thread_beyond_jamnut_mm': free_thread_min-end.jamnut_height_mm,
                     'blind_hole_depth_mm': end.male_thread_length_mm-exposure+adjustment_each_end_mm+bottom_clearance_mm})
    length = pin_distance_mm-sum(r['pin_to_body_face_mm'] for r in rows)
    web = length-sum(r['blind_hole_depth_mm'] for r in rows)
    if length <= 0 or web <= 0:
        raise ValueError('Body cannot contain both blind threaded end regions')
    return {'pin_distance_mm': pin_distance_mm, 'body_length_mm': length,
            'crank': rows[0], 'foot': rows[1], 'web_between_declared_thread_depths_mm': web,
            'independent_adjustment_each_end_mm': adjustment_each_end_mm,
            'engagement_factor': engagement_diameters,
            'scope': 'Axial envelope and minimum engagement only. Adjustment requires recalibration; no load or manufacturing qualification.'}
