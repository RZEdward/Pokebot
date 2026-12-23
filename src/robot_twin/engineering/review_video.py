"""Bounded video delivery checks shared by engineering inspection producers."""

from pathlib import Path

import imageio.v2 as imageio
import numpy as np


def write_verified_video(path, frames, *, fps, size_px):
    """Encode RGB frames, then decode the actual output and verify its size/count.

    This checks media delivery only. The caller owns scene/physics validation
    and must label what the clip demonstrates.
    """
    path = Path(path)
    width,height = size_px
    if fps <= 0 or min(width,height) < 1:
        raise ValueError('Video dimensions and frame rate must be positive')
    count = 0
    with imageio.get_writer(path,fps=fps,macro_block_size=1,codec='libx264',
                           ffmpeg_params=['-threads','2','-preset','fast','-crf','23']) as writer:
        for frame in frames:
            frame = np.asarray(frame)
            if frame.shape != (height,width,3) or frame.dtype != np.uint8:
                raise ValueError('Expected fixed-size uint8 RGB video frame')
            writer.append_data(frame)
            count += 1
    if count == 0:
        raise ValueError('Empty review video')
    decoded = 0
    with imageio.get_reader(path) as reader:
        for frame in reader:
            if frame.shape[:2] != (height,width):
                raise ValueError('Decoded review video dimensions changed')
            decoded += 1
    if decoded != count:
        raise ValueError('Review video did not decode completely')
    return {'encoded_frames':count,'decoded_frames':decoded,'fps':fps,
            'size_px':[width,height],'duration_seconds':count/fps}
