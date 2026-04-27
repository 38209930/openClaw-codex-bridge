from pathlib import Path

import imageio_ffmpeg

p = Path(imageio_ffmpeg.get_ffmpeg_exe())
p.chmod(p.stat().st_mode | 0o111)
print(p)
