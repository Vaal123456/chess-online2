import math
import os
import random
import struct
import wave

os.makedirs("assets/sounds", exist_ok=True)

def make_wood_sound(filename: str, base_freq: float, duration: float, double_tap: bool = False):
    """Генерирует глухой деревянный стук фигуры о доску."""
    rate = 44100
    frames = []
    taps = [0.0, 0.09] if double_tap else [0.0]
    total_samples = int(rate * (duration + (0.1 if double_tap else 0.0)))

    for i in range(total_samples):
        t = i / rate
        sample = 0.0
        for start_t in taps:
            dt = t - start_t
            if 0 <= dt <= duration:
                # Резкое затухание, как при ударе дерева о дерево
                env = math.exp(-dt * 55.0)
                # Глухой резонанс корпуса доски + легкий щелчок соприкосновения
                tone = math.sin(2 * math.pi * base_freq * dt) * 0.7
                sub = math.sin(2 * math.pi * (base_freq * 0.55) * dt) * 0.5
                click = (random.uniform(-1, 1) * math.exp(-dt * 280.0)) * 0.45
                sample += env * (tone + sub + click)
        val = max(-32767, min(32767, int(24000 * sample)))
        frames.append(struct.pack("<h", val))

    with wave.open(f"assets/sounds/{filename}", "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"".join(frames))

make_wood_sound("move.wav", 185.0, 0.07)                     # Мягкий деревянный стук хода
make_wood_sound("capture.wav", 145.0, 0.09)                  # Более низкий, тяжёлый удар взятия
make_wood_sound("check.wav", 240.0, 0.07, double_tap=True)   # Двойной деревянный перестук при шахе
print("Деревянные звуки обновлены!")
