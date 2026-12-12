"""读取本地 LeRobot v3 DROID 数据，按 episode 准备真实演示。"""

import json
import subprocess
from functools import lru_cache


def episodes(dataset):
    from pyarrow import parquet

    paths = sorted((dataset / "meta" / "episodes").glob("chunk-*/*.parquet"))
    if not paths:
        raise ValueError(f"找不到 LeRobot v3 episode 元数据：{dataset}")
    rows = [
        row
        for path in paths
        for row in parquet.ParquetFile(path).read().to_pylist()
    ]
    by_index = {row["episode_index"]: row for row in rows}
    if len(by_index) != len(rows):
        raise ValueError("episode_index 重复")
    return by_index


@lru_cache(maxsize=1)
def _state_table(path):
    from pyarrow import parquet

    return parquet.ParquetFile(path).read(
        columns=["episode_index", "frame_index", "timestamp", "observation.state", "action"]
    )


def prepare_demo(dataset, episode, destination):
    """写入原始状态和动作，并按每个相机自己的视频时间戳截取关键帧。"""
    index = episode["episode_index"]
    info = json.loads((dataset / "meta" / "info.json").read_text(encoding="utf-8"))
    state_path = dataset / info["data_path"].format(
        chunk_index=episode["data/chunk_index"], file_index=episode["data/file_index"]
    )
    table = _state_table(state_path)
    from pyarrow import compute

    records = (
        table.filter(compute.equal(table["episode_index"], index))
        .sort_by("frame_index")
        .to_pylist()
    )
    length = episode["length"]
    if length < 2 or len(records) != length:
        raise ValueError(f"episode {index} 的实际状态帧数与元数据不符或不足两帧")
    destination.mkdir(parents=True)
    (destination / "states.json").write_text(
        json.dumps(records, ensure_ascii=False), encoding="utf-8"
    )

    images = []
    cameras = {}
    for key, feature in info["features"].items():
        if feature["dtype"] != "video":
            continue
        prefix = f"videos/{key}"
        video = dataset / info["video_path"].format(
            video_key=key,
            chunk_index=episode[f"{prefix}/chunk_index"],
            file_index=episode[f"{prefix}/file_index"],
        )
        start = episode[f"{prefix}/from_timestamp"]
        end = episode[f"{prefix}/to_timestamp"]
        fps = feature["video_info"]["video.fps"]
        frames = {}
        for label, offset in (("start", 0), ("middle", length // 2), ("end", length - 1)):
            timestamp = start + offset / fps
            if not 0 <= timestamp < end:
                raise ValueError(f"{key} 的关键帧超出演示视频段")
            image = destination / f"{key.removeprefix('observation.images.')}_{label}.jpg"
            # 共享视频中的帧时间戳可能四舍五入。略早 seek，避免跳过目标帧。
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-v", "error", "-ss",
                    f"{max(0, timestamp - 0.1 / fps):.6f}", "-i", str(video),
                    "-frames:v", "1", "-threads", "1", str(image),
                ],
                check=True, capture_output=True, text=True, timeout=60,
            )
            if not image.is_file() or not image.stat().st_size:
                raise ValueError(f"未提取到关键帧：{key} {timestamp:.3f}s")
            images.append(image)
            frames[label] = {"file": image.name, "video_timestamp": timestamp}
        cameras[key] = frames

    if not images:
        raise ValueError(f"episode {index} 缺少视频")
    metadata = {"episode_index": index, "instructions": episode["tasks"], "frames": cameras}
    (destination / "demo.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return images
