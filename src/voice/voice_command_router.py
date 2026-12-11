import re
import time

from src.voice.vision_controller import VisionController
from src.voice.command_recovery import SmartCommandRecovery


class VoiceCommandRouter:

    COMMANDS = {

        "SCAN_PLANT": {
            "scan your leaves",
            "scan your leaves now",
            "scan your plant",
            "scan your foliage",
            "check your leaves",
            "can you check your leaves",
            "can you scan your leaves",
            "scan yourself",
            "analyze your leaves"
        },

        "START_MONITORING": {
            "start monitoring",
            "start automatic monitoring",
            "enable monitoring",
            "start health monitoring"
        },

        "STOP_MONITORING": {
            "stop monitoring",
            "disable monitoring",
            "stop automatic monitoring"
        },

        "MONITORING_STATUS": {
            "are you monitoring",
            "is monitoring enabled",
            "monitoring status",
            "are you monitoring your plant"
        },

        "CAMERA_STATUS": {
            "is your camera working",
            "is your camera connected",
            "check your camera"
        },

        "PERSON_COUNT": {
            "how many people can you see",
            "how many people do you see"
        },

        "PERSON_PRESENT": {
            "can you see me",
            "do you see anyone",
            "is anyone there"
        },

        "LAST_SCAN": {
            "when was your last scan",
            "when did you last scan your leaves"
        }
    }

    def __init__(self):

        self.vision = VisionController()
        self.recovery = SmartCommandRecovery()
        self.pending_monitoring = False
        self.confirmation_deadline = 0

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

        text = re.sub(r"^please\s+", "", text)

        return text

    def detect(self, text):

        text = self.normalize(text)

        for intent, phrases in self.COMMANDS.items():

            if text in phrases:
                return intent

        recovered = self.recovery.recover(text)

        if recovered is not None:

            print(
                "[COMMAND RECOVERY]",
                recovered
            )

            return recovered["intent"]

        return None

    def response(self, intent, answer):

        return {
            "intent": intent,
            "answer": answer
        }

    def failure_response(self, result):

        message = str(
            result.get("message", "")
        ).upper()

        print("[VISION FAILURE]", result)

        if "UNAVAILABLE" in message:

            return "My vision system is unavailable."

        if "ANOTHER SCAN" in message:

            return "A scan is already running."

        if "CAMERA" in message:

            return "My camera is not ready."

        if "TIMEOUT" in message:

            return "I could not confirm the scan result."

        if "FACE" in message or "PERSON" in message:

            return "Please point my camera at my leaves."

        if "DARK" in message or "BRIGHT" in message:

            return "Please adjust the lighting."

        return (
            "I could not complete the scan. "
            "Please check my camera and lighting."
        )

    def handle(self, text):

        normalized = self.normalize(text)
        intent = self.detect(text)

        if self.pending_monitoring:

            self.pending_monitoring = False

            if normalized in {
                "yes", "confirm", "yes start monitoring"
            }:

                if time.monotonic() > self.confirmation_deadline:

                    return self.response(
                        "START_MONITORING",
                        "Confirmation expired. Please ask me again."
                    )

                state = self.vision.camera_status()

                if state.get("camera_connected") is not True:

                    return self.response(
                        "START_MONITORING",
                        "My camera is not connected."
                    )

                result = self.vision.start_monitoring()

                answer = (
                    "Automatic monitoring is now enabled."
                    if result.get("enabled") is True
                    else "I could not start monitoring."
                )

                return self.response(
                    "START_MONITORING", answer
                )

            if normalized in {"no", "cancel"}:

                return self.response(
                    "CANCEL_MONITORING",
                    "Okay, monitoring will not be started."
                )

        if intent is None:

            return None

        print("[VOICE COMMAND]", intent)

        if intent == "SCAN_PLANT":

            result = self.vision.scan_plant()

            if (
                result.get("status") != "SUCCESS"
                or result.get("record_id") is None
            ):

                answer = self.failure_response(result)

            else:

                report = result["report"]
                colors = report["color_analysis"]
                spots = report["spot_analysis"]

                print(
                    "[NEW SCAN RECORD]",
                    result["record_id"]
                )

                print(
                    "[SCAN TIMESTAMP]",
                    report.get("timestamp")
                )

                print(
                    "[FRAMES ANALYZED]",
                    report.get("frames_analyzed")
                )

                answer = (
                    f"Scan complete! "
                    f"{colors['green']:.1f} percent "
                    f"of my visible foliage is green. "
                    f"{colors['yellow']:.1f} percent is yellow, "
                    f"and {colors['brown']:.1f} percent is brown. "
                    f"I found {spots['possible_spots']} possible dark spots."
                )

        elif intent == "START_MONITORING":

            state = self.vision.camera_status()

            if state.get("camera_connected") is not True:

                answer = "My camera is not available."

            else:

                self.pending_monitoring = True

                self.confirmation_deadline = (
                    time.monotonic() + 60
                )

                answer = (
                    "Point my camera at my leaves. "
                    "Say yes to start monitoring."
                )

        elif intent == "STOP_MONITORING":

            result = self.vision.stop_monitoring()

            answer = (
                "Automatic monitoring is now disabled."
                if result.get("enabled") is False
                else "I could not stop monitoring."
            )

        elif intent == "MONITORING_STATUS":

            result = self.vision.monitoring_status()

            if result.get("enabled") is True:

                interval = result.get("interval_seconds")

                answer = (
                    "Monitoring is enabled. "
                    f"I attempt a scan every {interval} seconds."
                )

            elif result.get("enabled") is False:

                answer = "Automatic monitoring is disabled."

            else:

                answer = "I cannot check monitoring right now."

        elif intent == "CAMERA_STATUS":

            state = self.vision.camera_status()

            answer = (
                "Yes! My camera is connected."
                if state.get("camera_connected") is True
                else "My camera is unavailable."
            )

        elif intent in ("PERSON_COUNT", "PERSON_PRESENT"):

            state = self.vision.camera_status()

            if state.get("camera_connected") is not True:

                answer = "I cannot access my camera."

            elif state.get("person_present") is None:

                answer = "I do not have a detection yet."

            elif intent == "PERSON_COUNT":

                count = state.get("face_count", 0)

                answer = (
                    f"I detected {count} faces "
                    "in my latest camera check."
                )

            elif state.get("person_present") is True:

                answer = "I can detect someone near me!"

            else:

                answer = (
                    "I did not detect anyone "
                    "in my latest check."
                )

        elif intent == "LAST_SCAN":

            report = self.vision.latest_report()

            timestamp = report.get("timestamp")

            if timestamp:

                answer = (
                    "My last saved scan was at "
                    + str(timestamp).replace("T", " ")[:19]
                )

            else:

                answer = "I cannot find my last scan time."

        return self.response(intent, answer)
