import json
import math

import numpy as np
import pytest

from robot_twin.env import HumanoidBalanceEnv, load_config


def test_seeded_horizontal_push_applies_expected_impulse_and_resets(tmp_path):
    config = load_config()
    config["horizontal_push"] = {
        "body": "pelvis",
        "probability": 1.0,
        "force_range_n": [9.0, 11.0],
        "start_range_s": [0.03, 0.05],
        "duration_s": 0.04,
    }
    path = tmp_path / "push.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    env = HumanoidBalanceEnv(config_path=path, randomize=False)
    try:
        def rollout(seed):
            _, reset_info = env.reset(seed=seed)
            expected = reset_info["horizontal_push"]
            assert expected["applied_impulse_xy_ns"] == [0.0, 0.0]
            external_force = env.data.xfrc_applied[env.model.body("pelvis").id, :2]
            external_force[:] = [1.0, -2.0]
            action = np.zeros(env.model.nu)
            steps = math.ceil((expected["start_s"] + expected["duration_s"]) / env.dt) + 2
            for _ in range(steps):
                observation, _, terminated, truncated, info = env.step(action)
                assert not terminated and not truncated
                np.testing.assert_array_equal(external_force, [1.0, -2.0])
            push = info["horizontal_push"]
            np.testing.assert_allclose(
                push["applied_impulse_xy_ns"], np.asarray(push["force_xy_n"]) * push["duration_s"]
            )
            assert 9.0 <= np.linalg.norm(push["force_xy_n"]) <= 11.0
            assert 0.03 - 1e-12 <= push["start_s"] <= 0.05 + 1e-12
            return push, observation

        first, first_obs = rollout(52)
        repeated, repeated_obs = rollout(52)
        different, different_obs = rollout(91)
        assert first == repeated
        np.testing.assert_array_equal(first_obs, repeated_obs)
        assert first["force_xy_n"] != different["force_xy_n"]
        assert not np.array_equal(first_obs, different_obs)
    finally:
        env.close()

    config["horizontal_push"]["duration_s"] = 1000
    path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match="horizontal_push"):
        HumanoidBalanceEnv(config_path=path, randomize=False)
