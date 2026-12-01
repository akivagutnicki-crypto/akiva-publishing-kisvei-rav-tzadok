#!/usr/bin/env python3
"""Two-engine shiur transcription (ivrit.ai Hebrew Whisper + Whisper turbo held to English).
Usage: transcribe.py AUDIO OUT_TXT   -> writes OUT_TXT (one paragraph per minute: English draft, then the Hebrew model's hearing)
and OUT_TXT.accuracy.json (recognizer confidence)."""
import json, math, os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
from huggingface_hub import snapshot_download
MODELS = {'he': 'ivrit-ai/whisper-large-v3-turbo-ct2', 'en': 'mobiuslabsgmbh/faster-whisper-large-v3-turbo'}
audio, out = sys.argv[1], sys.argv[2]
import imageio_ffmpeg
raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', audio, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True, check=True).stdout
pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
total = len(pcm) / 16000
segs = {}
for lang, name in MODELS.items():
    path = snapshot_download(name)
    m = WhisperModel(path, device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 2)
    s, _ = m.transcribe(pcm, language=lang, beam_size=5, vad_filter=True, condition_on_previous_text=False)
    segs[lang] = [{'s': x.start, 'e': x.end, 't': x.text.strip(), 'p': x.avg_logprob} for x in s]
    print(lang, 'done', len(segs[lang]), flush=True)
    del m
paras = []
for lo in range(0, int(total) + 60, 60):
    E = ' '.join(x['t'] for x in segs['en'] if lo <= x['s'] < lo + 60).strip()
    H = ' '.join(x['t'] for x in segs['he'] if lo <= x['s'] < lo + 60).strip()
    if E or H:
        paras.append(E + ('\n(Hebrew recognizer: ' + H + ')' if H else ''))
open(out, 'w').write('\n\n'.join(paras) + '\n')
en = segs['en']; dur = sum(x['e'] - x['s'] for x in en) or 1
conf = sum(math.exp(x['p']) * (x['e'] - x['s']) for x in en) / dur
low = [x for x in en if math.exp(x['p']) < 0.6]
json.dump({'minutes': round(total / 60, 1), 'english_confidence': round(conf, 3),
           'english_low_confidence_share': round(sum(x['e'] - x['s'] for x in low) / dur, 3)},
          open(out + '.accuracy.json', 'w'), indent=1)
print('done', round(total / 60, 1), 'min; English confidence', round(conf, 3))
