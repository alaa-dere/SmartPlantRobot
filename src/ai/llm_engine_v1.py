import json
import time
import urllib.request


class LLMEngine:

    def __init__(self, model="leafy:v3"):

        self.model = model

        self.api_url = (
            "http://127.0.0.1:11434/api/generate"
        )

    def ask(self, question, context):

        prompt = f"""
PLANT CONTEXT:
{json.dumps(context, indent=2)}

USER QUESTION:
{question}

RESPONSE RULES:
- Answer using the supplied facts.
- Treat simulated data as a test scenario.
- Speak as Leafy using I and my.
- Explain the reason for a decision when asked.
- Mention all relevant needs.
- Do not invent missing information.
- Never confuse a recommendation with an action.
- Unknown action history does not mean
  an action happened or did not happen.
- Never claim a disease or healthy leaves
  without visual evidence.
- Never invent causal relationships.
- Keep the answer short and friendly.
- Return only the spoken response.

LEAFY:
"""

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "10m",

            "options": {
                "temperature": 0.0,
                "num_ctx": 4096,
                "num_predict": 80,
                "seed": 42
            }
        }

        request = urllib.request.Request(
            self.api_url,

            data=json.dumps(payload).encode(
                "utf-8"
            ),

            headers={
                "Content-Type": "application/json"
            },

            method="POST"
        )

        start = time.perf_counter()

        try:

            with urllib.request.urlopen(
                request,
                timeout=180
            ) as response:

                result = json.load(response)

            answer = result.get(
                "response", ""
            ).strip()

            if not answer:
                raise ValueError(
                    "Empty AI response"
                )

            return {
                "success": True,
                "answer": answer,
                "response_seconds": round(
                    time.perf_counter() - start,
                    2
                ),
                "model": self.model
            }

        except Exception as error:

            return {
                "success": False,
                "answer": (
                    "Sorry, I can't answer "
                    "right now."
                ),
                "error": str(error)
            }
