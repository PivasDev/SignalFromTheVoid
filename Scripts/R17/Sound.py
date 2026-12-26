"""Render game audio from the team source WAV files."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "ArtSource/R17/Audio"
OUTPUT = ROOT / "Saved/R17/Audio"
OUTPUT.mkdir(parents=True, exist_ok=True)
def take(name, mono=True):
    rate, samples=wavfile.read(SOURCES / (name + ".wav"))
    sound=samples.astype(np.float32)/32768
    if mono:
        sound=sound.mean(axis=1)
    return resample_poly(sound,24000,rate)

def save(name, data, gain=.8):
    data=data*gain/np.abs(data).max()
    data[:120]*=np.linspace(0,1,120)
    data[-120:]*=np.linspace(1,0,120)
    print(name,len(data)/24000,np.max(np.abs(data)),np.std(data))
    wavfile.write(OUTPUT/("SW_"+name+".wav"),24000,(data*32767).astype(np.int16))

save("Breath",take("Mask"))
save("Alarm",take("Alarm"))
steps=take("Steps")
for i, t in enumerate([.45,1.73,2.99,4.30]):
    save(f"Step{i+1}",steps[int((t-.085)*24000):int((t+.81)*24000)])
bed=take("Station",False)
mix=np.linspace(0,1,48000)[:,None]
bed[-48000:]=bed[-48000:]*np.sqrt(1-mix)+bed[:48000]*np.sqrt(mix)
wavfile.write(OUTPUT/"SW_Station.wav",24000,(bed[48000:]*32767*.38/np.abs(bed).max()).astype(np.int16))
