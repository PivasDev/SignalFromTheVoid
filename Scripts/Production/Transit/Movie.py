"""Encode 540 sequential frames captured in the game viewport. No grading or audio."""
import subprocess,imageio_ffmpeg as ff
from Run import LAB,DOC,OUT
exe=ff.get_ffmpeg_exe()
images=sorted((OUT/'film').glob('*.png'))
assert [f.name for f in images]==[f'{i:04}.png' for i in range(540)]
assert 'TRANSIT capture PASS film 540' in (LAB/'film.log').read_text(errors='ignore')
target=DOC/'UE/Transit.mp4'
target.parent.mkdir(parents=True,exist_ok=True)
subprocess.run([exe,'-y','-loglevel','warning','-framerate','30','-i',str(OUT/'film/%04d.png'),
        '-an','-c:v','libx264','-threads','6','-crf','15','-pix_fmt','yuv420p',
        '-preset','medium','-movflags','+faststart',str(target)],check=True)
assert ff.count_frames_and_secs(str(target))==(540,18.)
print('Transit video validated',target)
