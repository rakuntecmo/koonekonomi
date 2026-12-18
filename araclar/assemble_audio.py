"""Ayça seslendirmesindeki uzun duraklamaları kısaltır, son cümleyi keser, zaman çizelgesi üretir.
Kullanım: python3 -I assemble_audio.py <girdi.mp3> <cikti_dizini> [hiz]
"""
import sys, re, json, subprocess
import numpy as np

SR = 44100
inp, outdir = sys.argv[1], sys.argv[2]
SPEED = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0

# 1) sessizlikleri bul
p = subprocess.run(['ffmpeg', '-hide_banner', '-i', inp, '-af', 'silencedetect=noise=-38dB:d=0.12', '-f', 'null', '-'],
                   capture_output=True, text=True)
starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', p.stderr)]
ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', p.stderr)]
sil = list(zip(starts, ends[:len(starts)]))

# 2) sesi çöz
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', inp, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                     capture_output=True).stdout
y = np.frombuffer(raw, dtype=np.float32)
total = len(y) / SR

# 3) cümle sınırları (ölçümle belirlenen, uzun sessizlikler); 9 cümle tutulur, 10. (Çünkü zam geldi... ama) kesilir
BOUNDARY_STARTS = [3.151, 6.921, 11.212, 13.980, 17.690, 21.244, 28.931, 32.820, 39.658]
def is_boundary(s):
    return any(abs(s - b) < 0.06 for b in BOUNDARY_STARTS)

# konuşma parçaları: sessizlikler arasında
speech = []
cur = 0.0
for s, e in sil:
    if s - cur > 0.03:
        speech.append((cur, s, is_boundary(s)))
    cur = e
speech.append((cur, total, True))

GAP_IN = 0.14   # cümle içi (virgül)
GAP_SENT = 0.30  # cümleler arası
fade = int(0.008 * SR)

out = []
t_out = 0.0
sentences = []      # her cümle: aktif parçalar (yeni zaman çizelgesinde)
cur_active = []
bounds = [0.0]
n_sent = 0
for (s, e, bnd) in speech:
    seg = y[int(s * SR):int(e * SR)].copy()
    if len(seg) > 2 * fade:
        seg[:fade] *= np.linspace(0, 1, fade)
        seg[-fade:] *= np.linspace(1, 0, fade)
    out.append(seg)
    cur_active.append((t_out, t_out + len(seg) / SR))
    t_out += len(seg) / SR
    if bnd:
        n_sent += 1
        sentences.append(cur_active)
        cur_active = []
        if n_sent == 9:       # 9. cümleden sonra kes
            break
        gap = GAP_SENT
        out.append(np.zeros(int(gap * SR), dtype=np.float32))
        bounds.append(t_out + gap / 2)
        t_out += gap
    else:
        out.append(np.zeros(int(GAP_IN * SR), dtype=np.float32))
        t_out += GAP_IN

voice = np.concatenate(out)
voice_end = t_out
bounds.append(voice_end + 0.12)   # 9. sahnenin sonu

# 4) isteğe bağlı hızlandırma (atempo) — zamanlar 1/SPEED ile ölçeklenir
import wave
def write_wav(path, arr):
    a = np.clip(arr, -1, 1)
    pcm = (a * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

raw_path = f'{outdir}/voice_tight_raw.wav'
write_wav(raw_path, voice)
final_path = f'{outdir}/voice_tight.wav'
if abs(SPEED - 1.0) > 1e-3:
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw_path, '-filter:a', f'atempo={SPEED}', final_path], check=True)
else:
    subprocess.run(['cp', raw_path, final_path], check=True)

k = 1.0 / SPEED
tl = {
    'speed': SPEED,
    'bounds': [b * k for b in bounds],        # 10 değer: 9 sahne
    'voice_end': voice_end * k,
    'sentences': [[(a * k, b * k) for (a, b) in s] for s in sentences],
}
json.dump(tl, open(f'{outdir}/timeline.json', 'w'), indent=1)
print('sessizlik sayisi', len(sil), 'cumle', len(sentences))
print('orijinal', round(total, 2), 'sn -> sıkıştırılmış', round(voice_end, 2), 'sn -> son', round(voice_end * k, 2), 'sn')
print('sahne sınırları', [round(b * k, 2) for b in bounds])
