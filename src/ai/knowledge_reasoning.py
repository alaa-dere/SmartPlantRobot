import re


class KnowledgeReasoningEngine:

    def answer(self, question, entries):

        text = question.lower().strip()

        if re.search(
            r"\b(joke|story|poem|pretend)\b",
            text
        ):
            return None

        plant = re.search(
            r"\b(pothos|plant|leaf|leaves|"
            r"foliage|your soil)\b",
            text
        )

        if not plant:
            return None

        selected_ids = []

        yellow = re.search(
            r"\b(yellow|yellowing|yellowish)\b",
            text
        )

        natural = re.search(
            r"\b(natural|unnatural|normal|"
            r"variegation|abnormal)\b",
            text
        )

        comparison = re.search(
            r"\b(distinguish|difference|"
            r"compare|tell apart)\b",
            text
        )

        if yellow and natural and comparison:

            selected_ids = [
                "KB018",
                "KB014"
            ]

            answer = (
                "Natural variegation often appears "
                "as yellow or cream patterns. "
                "New or spreading yellowing may "
                "indicate stress. "
                "Check watering and light before "
                "assuming disease."
            )

        elif (
            yellow
            and re.search(
                r"\b(wet|soggy|saturated)\b",
                text
            )
            and "soil" in text
        ):

            selected_ids = [
                "KB014",
                "KB016"
            ]

            answer = (
                "If the soil stays wet and leaves "
                "turn yellow, excess moisture "
                "may be contributing to stress. "
                "Check drainage and avoid adding "
                "more water until moisture is reassessed."
            )

        elif (
            yellow
            and "dry" in text
            and "soil" in text
        ):

            selected_ids = [
                "KB014",
                "KB017"
            ]

            answer = (
                "If the soil is dry and leaves "
                "turn yellow, insufficient watering "
                "may be a factor. "
                "Check moisture below the surface "
                "before deciding to water."
            )

        else:
            return None

        sources = []

        for identifier in selected_ids:

            for entry in entries:

                if entry["id"] == identifier:

                    sources.append({
                        "topic": entry["topic"],
                        "source": entry["source"],
                        "url": entry["url"]
                    })

        if len(sources) != len(selected_ids):
            return None

        return {
            "answer": answer,
            "sources": sources
        }
