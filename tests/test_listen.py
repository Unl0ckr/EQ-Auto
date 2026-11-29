import io
import wave

from eq_auto.listen_test import build_wav


def test_wav_has_valid_header_and_matches_duration():
    data, _, duration = build_wav()
    with wave.open(io.BytesIO(data)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 48000)
        assert abs(w.getnframes() / w.getframerate() - duration) < 0.01


def test_schedule_alternates_without_and_with_correction():
    _, schedule, duration = build_wav()
    assert [with_eq for _, with_eq in schedule] == [False, True] * 3
    offsets = [offset for offset, _ in schedule]
    assert offsets[0] == 0 and offsets == sorted(offsets) and offsets[-1] < duration


def test_listen_test_is_quiet():
    data, _, _ = build_wav()
    with wave.open(io.BytesIO(data)) as w:
        samples = w.readframes(w.getnframes())
    peak = max(abs(int.from_bytes(samples[i:i + 2], "little", signed=True)) for i in range(0, len(samples), 2))
    assert peak < 0.25 * 32767
