"""Voice delivery analysis: confidence and nervousness estimates (rule based)."""
import av
import numpy as np

FILLERS = {"um", "uh", "umm", "uhh", "hmm", "er", "erm", "ah"}
SR = 16000


def load_audio(path):
    container = av.open(path)
    resampler = av.AudioResampler(format="s16", layout="mono", rate=SR)
    parts = []
    for frame in container.decode(audio=0):
        for out in resampler.resample(frame) or []:
            parts.append(out.to_ndarray().reshape(-1))
    for out in resampler.resample(None) or []:
        parts.append(out.to_ndarray().reshape(-1))
    container.close()
    if not parts:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(parts).astype(np.float32) / 32768.0


def voice_stats(y):
    frame, hop = int(0.04 * SR), int(0.02 * SR)
    count = (len(y) - frame) // hop
    empty = {"volume": 0.0, "volume_cv": 0.0, "pitch_var": 0.0}
    if count < 10:
        return empty
    idx = np.arange(frame)[None, :] + hop * np.arange(count)[:, None]
    frames = y[idx]
    rms = np.sqrt((frames ** 2).mean(axis=1))
    voiced = rms > max(0.005, 0.25 * np.percentile(rms, 95))
    if voiced.sum() < 10:
        return empty
    level = rms[voiced]
    stats = {"volume": float(level.mean()), "volume_cv": float(level.std() / level.mean()), "pitch_var": 0.0}
    chosen = frames[voiced][:: max(1, int(voiced.sum() // 200))]
    chosen = (chosen - chosen.mean(axis=1, keepdims=True)) * np.hanning(frame)
    spectrum = np.fft.rfft(chosen, n=2 * frame)
    ac = np.fft.irfft(np.abs(spectrum) ** 2)[:, : frame]
    lo, hi = SR // 400, SR // 75
    peak = ac[:, lo:hi].argmax(axis=1) + lo
    strength = ac[np.arange(len(ac)), peak] / (ac[:, 0] + 1e-9)
    pitch = SR / peak[strength > 0.3]
    if len(pitch) >= 10:
        stats["pitch_var"] = float(np.std(12 * np.log2(pitch / np.median(pitch))))
    return stats


def delivery_scores(words, duration, stats):
    """words: list of (text, start, end) from the speech recogniser."""
    n = len(words)
    if n < 5:
        return {
            "confidence_score": 0, "nervousness_score": 0, "long_pauses": 0, "pause_count": 0,
            "filler_words": sum(w[0] in FILLERS for w in words), "words_per_minute": 0,
            "feedback": ["Your answer was too short to judge confidence. Try to speak for at least 20 seconds."],
        }
    speaking = words[-1][2] - words[0][1]
    wpm = round(n / speaking * 60) if speaking > 2 else round(n / max(duration, 1) * 60)
    gaps = [words[i + 1][1] - words[i][2] for i in range(n - 1)]
    pauses = sum(g > 0.6 for g in gaps)
    long_pauses = sum(g > 1.2 for g in gaps)
    minutes = max(speaking, 5) / 60
    fillers = sum(w[0] in FILLERS for w in words)
    filler_rate = fillers / n * 100
    long_per_min = long_pauses / minutes

    conf = 100.0
    if wpm < 110:
        conf -= min(20, (110 - wpm) * 0.5)
    if wpm > 170:
        conf -= min(15, (wpm - 170) * 0.5)
    conf -= min(25, long_per_min * 5)
    conf -= min(20, filler_rate * 4)
    if n < 20:
        conf -= 15
    if stats["volume"] < 0.015:
        conf -= 15

    nerv = 10.0
    nerv += min(30, filler_rate * 5)
    nerv += min(30, long_per_min * 6)
    if wpm > 180:
        nerv += 15
    elif wpm < 90:
        nerv += 10
    if stats["pitch_var"] > 4:
        nerv += 15
    if stats["volume_cv"] > 0.8:
        nerv += 10

    feedback = []
    if wpm < 110:
        feedback.append(f"You spoke slowly ({wpm} words per minute). Aim for 120 to 160.")
    elif wpm > 170:
        feedback.append(f"You spoke fast ({wpm} words per minute). Slow down so each point is clear.")
    else:
        feedback.append(f"Your speaking speed ({wpm} words per minute) is in a comfortable range.")
    if long_pauses >= 2:
        feedback.append(f"You had {long_pauses} long pauses. Plan your first sentence before you start.")
    if fillers >= 2:
        feedback.append(f"You used {fillers} filler words such as um and uh. Pause quietly instead.")
    if stats["volume"] < 0.015:
        feedback.append("Your voice was quiet. Speak a little louder and closer to the microphone.")
    if stats["pitch_var"] > 4:
        feedback.append("Your pitch changed a lot, which can sound nervous. Take a slow breath before answering.")
    if len(feedback) == 1 and wpm >= 110 and wpm <= 170:
        feedback.append("Steady delivery with few pauses. Keep practising to stay consistent.")
    return {
        "confidence_score": int(round(max(0, min(100, conf)))),
        "nervousness_score": int(round(max(0, min(100, nerv)))),
        "pause_count": int(pauses), "long_pauses": int(long_pauses),
        "filler_words": int(fillers), "words_per_minute": int(wpm), "feedback": feedback,
    }