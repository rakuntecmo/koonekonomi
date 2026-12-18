# Video araçları (SIFIRDAN EKONOMİ)

- `assemble_audio.py <ses.mp3> <cikti_dizini> [hiz]`: ElevenLabs seslendirmesindeki uzun duraklamaları kısaltır, sıkıştırılmış ses ve `timeline.json` üretir. Cümle sınırları ilk videoya göre elle belirlenmiştir (`BOUNDARY_STARTS`), her yeni videoda ölçülüp güncellenir.
- `render.py <timeline.json> <voice.wav> <cikti_dizini>`: 1080x1920 videoyu, altyazısız/altyazılı sürümleri, .srt ve efekt .wav dosyasını üretir. Sahneler ve altyazı metinleri dosyanın içindedir.
