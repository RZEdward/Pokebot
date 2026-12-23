import unittest

from robot_twin.engineering.training_gate import reject_inspection_only_training
from robot_twin.training_gate import (
    reject_inspection_only_training as public_reject_inspection_only_training,
)


class TrainingAuthorityTests(unittest.TestCase):
    def test_explicit_inspection_profile_rejected(self):
        with self.assertRaisesRegex(ValueError, "no training authority"):
            reject_inspection_only_training({"training_authority": False})

    def test_non_boolean_cannot_silently_authorize(self):
        for value in ("false", "true", 0, 1, None, [], {}):
            with self.assertRaisesRegex(TypeError, "JSON boolean"):
                reject_inspection_only_training({"training_authority": value})

    def test_missing_training_authority_fails_closed(self):
        # Strictly fail-closed: configs lacking an explicit training_authority key
        # must be rejected rather than silently permitted to train.
        with self.assertRaisesRegex(ValueError, "no training authority"):
            reject_inspection_only_training({"model_path": "historical_model.xml"})

    def test_explicit_true_authorizes_training(self):
        reject_inspection_only_training({"training_authority": True})
        public_reject_inspection_only_training({"training_authority": True})


if __name__ == "__main__":
    unittest.main()
