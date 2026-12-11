import re
from src.ai.data_freshness import DataFreshness


class VisualResponseEngine:

    def detect(self, question):

        text = question.lower().strip()
        text = text.replace("’", "'")

        def has(pattern):
            return bool(re.search(pattern, text))

        # Avoid hypothetical and fictional questions
        if has(
            r"\b(if|imagine|suppose|pretend|"
            r"story|joke|poem)\b"
        ):
            return None

        # Personal plant questions only
        personal = has(
            r"\b(you|your|yourself)\b"
        )

        if not personal:
            return None

        # Health alerts
        if has(
            r"\b(alert|alerts|warning|warnings)\b"
        ):
            return "HEALTH_ALERTS"

        # Monitoring history
        if has(
            r"\b(days|history|how long)\b"
        ) and has(
            r"\b(monitored|monitoring|scans|measurements)\b"
        ):
            return "MONITORING_HISTORY"

        # Short questions about plant health trends
        if re.fullmatch(
            r"(?:are you|have you|"
            r"is your health)\s+"
            r"(?:getting better|getting worse|"
            r"improving|declining|"
            r"improved|deteriorating)[?!.]?",
            text
        ):
            return "HEALTH_TREND"

        # Long-term visual health trends
        if has(
            r"\b(health|leaves|leaf|foliage|appearance)\b"
        ) and has(
            r"\b(trend|trends|improving|declining|"
            r"getting better|getting worse|"
            r"deteriorating|stable|fluctuating)\b"
        ):
            return "HEALTH_TREND"

        # Last camera scan
        if has(
            r"\b(last|latest|recent)\b"
        ) and has(
            r"\b(scan|inspection|"
            r"visual report|camera report)\b"
        ) and has(
            r"\b(when|time|old)\b"
        ):
            return "LAST_SCAN"

        # Changes between scans
        if has(
            r"\b(leaves|leaf|foliage|spots|"
            r"appearance|visual health)\b"
        ) and has(
            r"\b(changed|change|changes|"
            r"improved|worse|better|"
            r"previous|recently|yesterday)\b"
        ):
            return "VISUAL_HISTORY"

        # Disease or infection
        if has(
            r"\b(disease|diseases|diseased|"
            r"infection|infected|fungal|"
            r"fungus|sick)\b"
        ):
            return "DISEASE_STATUS"

        # Yellow foliage
        if has(r"\b(yellow|yellowing)\b"):
            return "YELLOW_LEAVES"

        # Dark spots
        if has(
            r"\b(spot|spots|lesion|lesions|"
            r"marks|damage)\b"
        ):
            return "LEAF_SPOTS"

        # Brown foliage
        if has(
            r"\b(brown|browning)\b"
        ):
            return "BROWN_LEAVES"

        # General foliage color
        if has(
            r"\b(color|colour|colors|"
            r"colours|green)\b"
        ) and has(
            r"\b(leaf|leaves|foliage)\b"
        ):
            return "LEAF_COLOR"

        # Overall visual appearance
        if has(
            r"\b(leaf|leaves|foliage|"
            r"appearance|visual health)\b"
        ):
            return "VISUAL_HEALTH"

        return None

    def answer(self, intent, vision):

        answer = self._build_answer(intent, vision)

        if not answer or not vision:
            return answer

        if not vision.get("available"):
            return answer

        if intent not in (
            "VISUAL_HEALTH",
            "LEAF_COLOR",
            "YELLOW_LEAVES",
            "BROWN_LEAVES",
            "LEAF_SPOTS",
            "VISUAL_HISTORY",
            "HEALTH_TREND",
            "HEALTH_ALERTS",
            "LAST_SCAN"
        ):
            return answer

        freshness = DataFreshness().evaluate(
            vision.get("scan_age_minutes")
        )

        if freshness["rescan_recommended"]:
            answer += " " + freshness["message"]

        return answer

    def _build_answer(self, intent, vision):

        if intent is None:
            return None

        if not vision or not vision.get("available"):

            return (
                "I don't have a saved visual scan "
                "yet. Please scan my leaves first."
            )

        colors = vision.get(
            "visible_foliage", {}
        )

        history = vision.get(
            "history", {}
        )

        green = colors.get("green_percentage")
        yellow = colors.get("yellow_percentage")
        brown = colors.get("brown_percentage")

        spots = vision.get("possible_spots")

        age = vision.get("scan_age_minutes")

        prefix = "In my last camera scan"

        trends = vision.get("health_trends") or {}
        alerts = vision.get("health_alerts") or {}

        # HEALTH TREND

        if intent == "HEALTH_TREND":

            status = trends.get("status")
            overall = trends.get("overall_trend")

            if status == "INSUFFICIENT_DATA" or overall == "INSUFFICIENT_DATA":

                days = trends.get("days_with_data", 0)
                required = trends.get("minimum_required_days", 3)

                return (
                    "I don't have enough daily measurements "
                    "to determine a reliable health trend yet. "
                    f"I have data from {days} day(s), "
                    f"and I need at least {required} different days."
                )

            if status in ("ERROR", "UNAVAILABLE"):
                return "My health trend data is currently unavailable."

            messages = {
                "IMPROVING": (
                    "My visible foliage measurements "
                    "show an improving trend."
                ),
                "STABLE": (
                    "My visible foliage measurements "
                    "have remained relatively stable."
                ),
                "DECLINING": (
                    "My visible foliage measurements "
                    "show a declining trend. "
                    "My leaves may need closer inspection."
                ),
                "FLUCTUATING": (
                    "My visual measurements are fluctuating. "
                    "Lighting and camera angle may affect them."
                )
            }

            return messages.get(
                overall,
                "I cannot determine my visual health trend yet."
            )

        # HEALTH ALERTS

        if intent == "HEALTH_ALERTS":

            status = alerts.get("status")

            if status == "INSUFFICIENT_DATA":
                return (
                    "I don't have enough daily measurements "
                    "to generate reliable health warnings yet. "
                    "This does not mean that I am completely healthy."
                )

            if status in ("ERROR", "UNAVAILABLE") or not alerts:
                return "My health warning data is currently unavailable."

            if status == "NO_ALERTS":
                return (
                    "No trend-based visual health warnings "
                    "were generated from my available measurements."
                )

            count = alerts.get("alert_count")

            if isinstance(count, int) and count > 0:

                details = []

                for alert in alerts.get("alerts", []):

                    if not isinstance(alert, dict):
                        continue

                    message = alert.get("message")
                    recommendation = alert.get("recommendation")

                    if isinstance(message, str) and message.strip():
                        details.append(message.strip())

                    if isinstance(recommendation, str) and recommendation.strip():
                        details.append(
                            "Recommendation: " + recommendation.strip()
                        )

                parts = [
                    f"I have {count} trend-based visual health warning(s)."
                ]

                if details:
                    parts.extend(details)
                else:
                    parts.append(
                        "My leaves may need closer inspection."
                    )

                parts.append(
                    "These warnings do not confirm a disease."
                )

                return " ".join(parts)

            return "I cannot confirm my current health warnings."

        # MONITORING HISTORY

        if intent == "MONITORING_HISTORY":

            if not trends or trends.get("status") in (
                "ERROR", "UNAVAILABLE"
            ):
                return "My monitoring history is unavailable."

            days = trends.get("days_with_data", 0)
            scans = trends.get("eligible_scans", 0)

            return (
                f"I have {scans} eligible health scans "
                f"across {days} different day(s)."
            )


        # ================================
        # VISUAL HEALTH
        # ================================

        if intent == "VISUAL_HEALTH":

            if green is None:
                return "My visual color data is unavailable."

            return (
                f"{prefix}, {green}% of the analyzed "
                "foliage was green. "
                "This describes my visible leaves, "
                "not my overall health."
            )

        # ================================
        # LEAF COLOR
        # ================================

        if intent == "LEAF_COLOR":

            if None in (green, yellow, brown):
                return "My leaf color data is incomplete."

            return (
                f"{prefix}, {green}% of the analyzed "
                f"foliage was green, {yellow}% yellow "
                f"and {brown}% brown."
            )

        # ================================
        # YELLOW LEAVES
        # ================================

        if intent == "YELLOW_LEAVES":

            if yellow is None:
                return "I don't have yellow color measurements."

            if yellow == 0:
                return (
                    f"{prefix}, no yellow regions "
                    "were detected in the analyzed foliage."
                )

            return (
                f"{prefix}, approximately {yellow}% "
                "of the analyzed foliage appeared yellow. "
                "Some coloration may be natural."
            )

        # ================================
        # BROWN LEAVES
        # ================================

        if intent == "BROWN_LEAVES":

            if brown is None:
                return "I don't have brown color measurements."

            if brown == 0:
                return (
                    f"{prefix}, no brown regions "
                    "were detected in the analyzed foliage."
                )

            return (
                f"{prefix}, approximately {brown}% "
                "of the analyzed foliage appeared brown. "
                "The cause is not confirmed."
            )

        # ================================
        # DARK SPOTS
        # ================================

        if intent == "LEAF_SPOTS":

            if spots is None:
                return "My spot analysis is unavailable."

            if spots == 0:
                return (
                    f"{prefix}, no possible dark "
                    "spots were detected."
                )

            return (
                f"{prefix}, {spots} possible dark "
                "spots were detected. Some may be "
                "shadows or leaf veins, so they "
                "need manual inspection."
            )

        # ================================
        # DISEASE STATUS
        # ================================

        if intent == "DISEASE_STATUS":

            return (
                "My camera analysis cannot confirm "
                "whether I have a disease. "
                "A closer inspection is needed."
            )

        # ================================
        # VISUAL HISTORY
        # ================================

        if intent == "VISUAL_HISTORY":

            if not history.get("available"):

                return (
                    "I need at least two saved scans "
                    "to compare my visible foliage."
                )

            green_change = history.get(
                "green_change"
            )

            yellow_change = history.get(
                "yellow_change"
            )

            if None in (green_change, yellow_change):
                return "My historical color data is incomplete."

            return (
                "Compared with my previous scan, "
                f"green coverage changed by "
                f"{green_change:+.2f} percentage points "
                f"and yellow coverage by "
                f"{yellow_change:+.2f} percentage points. "
                "Lighting and camera angle may "
                "explain these differences."
            )

        # ================================
        # LAST SCAN
        # ================================

        if intent == "LAST_SCAN":

            if age is None:
                return "My last scan time is unavailable."

            if age < 1:

                return (
                    "My latest saved visual scan "
                    "was less than a minute ago."
                )

            if age < 60:

                return (
                    "My latest saved visual scan "
                    f"was about {round(age)} minutes ago."
                )

            return (
                "My latest saved visual scan "
                f"was about {age / 60:.1f} hours ago."
            )

        return None
