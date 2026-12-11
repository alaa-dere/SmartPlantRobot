import re


class SmartCommandRecovery:

    ALIASES = {

        "SCAN_PLANT": {
            "scan the leaves",
            "scan my plant",
            "please scan the plant",
            "scan the plant",
            "check the leaves",
            "scan your leaf",
            "can you scan the leaves",
            "could you scan your leaves",
            "scan your leaves please",
            "scan your leafs"
        },

        "START_MONITORING": {
            "start plant monitoring",
            "enable automatic monitoring",
            "begin monitoring",
            "turn on monitoring",
            "start monitoring please"
        },

        "STOP_MONITORING": {
            "stop plant monitoring",
            "disable automatic monitoring",
            "turn off monitoring",
            "stop monitoring please"
        },

        "MONITORING_STATUS": {
            "is monitoring active",
            "is monitoring running",
            "is automatic monitoring active",
            "are you monitoring now"
        },

        "CAMERA_STATUS": {
            "does your camera work",
            "is the camera working",
            "is your camera on",
            "check the camera"
        },

        "PERSON_PRESENT": {
            "can you see me now",
            "do you see me",
            "can you detect me"
        },

        "PERSON_COUNT": {
            "how many people are there",
            "how many faces can you see"
        },

        "LAST_SCAN": {
            "when did you last scan",
            "when was the last scan",
            "tell me your last scan time"
        }
    }

    def normalize(self, text):

        text = text.lower().strip()

        text = re.sub(
            r"[^a-z0-9\s]",
            "",
            text
        )

        text = " ".join(text.split())

        text = re.sub(
            r"^(?:hey |hello |hi )?leafy\s+",
            "",
            text
        )

        text = re.sub(
            r"^please\s+",
            "",
            text
        )

        text = re.sub(
            r"\s+please$",
            "",
            text
        )

        return text

    def recover(self, text):

        normalized = self.normalize(text)

        for intent, aliases in self.ALIASES.items():

            for alias in aliases:

                if normalized == self.normalize(alias):

                    return {
                        "intent": intent,
                        "method": "KNOWN_ALIAS",
                        "original": text,
                        "matched": alias
                    }

        return None
