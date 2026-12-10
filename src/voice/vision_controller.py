import json
import socket

from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


class VisionController:

    def __init__(self, base_url="http://127.0.0.1:5050"):

        self.base_url = base_url.rstrip("/")

    def request(self, endpoint, method="GET"):

        request = Request(
            self.base_url + endpoint,
            method=method
        )

        try:

            with urlopen(request, timeout=60) as response:

                return json.loads(
                    response.read().decode("utf-8")
                )

        except HTTPError as error:

            try:
                return json.loads(
                    error.read().decode("utf-8")
                )
            except Exception:
                return {
                    "status": "FAILED",
                    "message": f"HTTP {error.code}"
                }

        except (socket.timeout, TimeoutError):

            return {
                "status": "FAILED",
                "message": "TIMEOUT"
            }

        except URLError:

            return {
                "status": "FAILED",
                "message": "VISION_SERVER_UNAVAILABLE"
            }

        except Exception as error:

            return {
                "status": "FAILED",
                "message": str(error)
            }

    def camera_status(self):

        return self.request("/vision_status")

    def scan_plant(self):

        return self.request(
            "/scan_plant",
            method="POST"
        )

    def latest_report(self):

        return self.request("/health_report")

    def health_history(self):

        return self.request("/health_history")

    def monitoring_status(self):

        return self.request("/auto_health/status")

    def start_monitoring(self):

        return self.request(
            "/auto_health/enable",
            method="POST"
        )

    def stop_monitoring(self):

        return self.request(
            "/auto_health/disable",
            method="POST"
        )
