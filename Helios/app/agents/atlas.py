import json
from pathlib import Path
from urllib.request import Request, urlopen


class Atlas:
    def __init__(self, config_path=None):
        config_path = config_path or Path(__file__).with_name("config.json")
        with config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)

        self.model = config["agents"]["atlas"]["model"]
        self.messages = [
            {
                "role": "system",
                "content": (
                    "You are Atlas, a careful research agent. "
                    "Use clear reasoning, identify uncertainty, "
                    "and never invent sources."
                ),
            }
        ]

    def ask(self, prompt):
        self.messages.append({
            "role": "user",
            "content": prompt,
        })

        body = json.dumps({
            "model": self.model,
            "messages": self.messages,
            "stream": False,
            "think": False,
        }).encode("utf-8")

        request = Request(
            "http://localhost:11434/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))

        answer = result["message"]["content"]

        self.messages.append({
            "role": "assistant",
            "content": answer,
        })

        return answer


def main():
    atlas = Atlas()
    print(f"Atlas connected to {atlas.model}")
    print("Type a question, or type 'exit' to quit.")

    while True:
        try:
            prompt = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if prompt.lower() in {"exit", "quit"}:
            break
        if not prompt:
            continue

        print("Atlas is thinking...", flush=True)
        try:
            print(f"\nAtlas: {atlas.ask(prompt)}")
        except Exception as error:
            print(f"\nAtlas error: {error}")


if __name__ == "__main__":
    main()
