import time


class PresenceTracker:

    def __init__(self):

        self.present = False

        self.last_seen = None

        self.departure_delay = 2.0

    def update(self, face_count):

        now = time.monotonic()

        event = None

        if face_count > 0:

            self.last_seen = now

            if not self.present:

                self.present = True

                event = "PERSON_ARRIVED"

        elif self.present:

            if (
                self.last_seen is not None
                and now - self.last_seen
                >= self.departure_delay
            ):

                self.present = False

                event = "PERSON_LEFT"

        return self.present, event

    def reset(self):

        self.present = False
        self.last_seen = None
