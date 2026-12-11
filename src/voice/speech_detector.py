from collections import deque
from statistics import median


class SmartSpeechDetector:

    def __init__(self, chunk_ms=20):

        self.chunk_ms = chunk_ms
        self.noise_floor = 20.0

        self.noise_history = deque(maxlen=100)

        self.speech_started = False
        self.consecutive_voice = 0
        self.silent_chunks = 0

        self.start_threshold = 60
        self.continue_threshold = 40

    def calibrate(self, levels):

        if not levels:
            return

        self.noise_floor = max(
            10.0,
            float(median(levels))
        )

        self.noise_history.clear()

        self.noise_history.extend(levels)

        self.update_thresholds()

    def update_thresholds(self):

        self.start_threshold = max(
            60,
            self.noise_floor * 3.0
        )

        self.continue_threshold = max(
            35,
            self.noise_floor * 1.8
        )

    def update_noise(self, level):

        if level < self.continue_threshold:

            self.noise_history.append(level)

            target = max(
                10.0,
                float(median(self.noise_history))
            )

            self.noise_floor = (
                self.noise_floor * 0.95
                + target * 0.05
            )

            self.update_thresholds()

    def process(self, level):

        if not self.speech_started:

            voiced = level >= self.start_threshold

            if voiced:

                self.consecutive_voice += 1

            else:

                self.consecutive_voice = 0
                self.update_noise(level)

            if self.consecutive_voice >= 3:

                self.speech_started = True
                self.silent_chunks = 0

                return "SPEECH_START"

            return "WAITING"

        if level >= self.continue_threshold:

            self.silent_chunks = 0

            return "VOICE"

        self.silent_chunks += 1

        return "SILENCE"

    def silence_duration_ms(self):

        return self.silent_chunks * self.chunk_ms

    def reset(self):

        self.speech_started = False
        self.consecutive_voice = 0
        self.silent_chunks = 0

    def status(self):

        return {
            "noise_floor": round(self.noise_floor, 2),
            "start_threshold": round(
                self.start_threshold, 2
            ),
            "continue_threshold": round(
                self.continue_threshold, 2
            ),
            "speech_started": self.speech_started,
            "silence_ms": self.silence_duration_ms()
        }
