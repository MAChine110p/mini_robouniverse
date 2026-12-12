"""Reference policy using only public RGB and proprioception."""

import base64
from io import BytesIO
from math import dist

from PIL import Image

from robot_api import describe, finish, observe, step, step_chunk


def cube_xy(info, observation):
    image = Image.open(BytesIO(base64.b64decode(observation["rgb_png_base64"]))).convert("RGB")
    points = [
        (index // image.width, index % image.width)
        for index, (red, green, blue) in enumerate(image.get_flattened_data())
        if red > 55 and red > 1.65 * green and red > 1.65 * blue
    ]
    if not points:
        raise RuntimeError("Red cube is not visible")
    calibration = info["birdview"]
    scale = calibration["meters_per_pixel_at_cube_top"]
    center = calibration["center_pixel"]
    return [
        origin + scale * (sum(axis) / len(points) - center)
        for origin, axis in zip(calibration["center_xy_m"], zip(*points))
    ]


def move(obs, target, gripper, tolerance=0.004):
    for _ in range(100):
        pos = obs["eef_pos"]
        if dist(pos, target) < tolerance:
            return obs
        correction = [max(-1., min(1., 10 * (goal - value))) for goal, value in zip(target, pos)]
        obs = step([*correction, 0, 0, 0, gripper])
    raise RuntimeError(f"Could not reach {target}: {obs['eef_pos']}")


def main():
    info = describe()
    observation = observe()
    x, y = cube_xy(info, observation)
    z = info["nominal_cube_center_z_m"] + 0.01
    observation = move(observation, [x, y, z + 0.13], -1)
    move(observation, [x, y, z], -1)
    observation = step_chunk([[0, 0, 0, 0, 0, 0, 1]] * 20)
    if not 0.028 < observation["gripper_width"] < 0.060:
        raise RuntimeError(f"Unexpected grasp width: {observation['gripper_width']}")
    observation = move(observation, [x, y, z + 0.15], 1)
    gx, gy = info["goal_xy_m"]
    observation = move(observation, [gx, gy, z + 0.15], 1)
    move(observation, [gx, gy, z + 0.008], 1)
    observation = step_chunk([[0, 0, 0, 0, 0, 0, -1]] * 20)
    move(observation, [gx, gy, z + 0.14], -1)
    step_chunk([[0, 0, 0, 0, 0, 0, -1]] * 16)
    print(finish())


if __name__ == "__main__":
    main()
