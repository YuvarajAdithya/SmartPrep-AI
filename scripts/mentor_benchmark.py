"""Measure the local mentor on a small set of public teaching examples."""

import argparse
import json
import time

from smartprep.integrations.ollama import OllamaProvider, ProviderUnavailable
from smartprep.mentor import build_prompt

SOURCE = "def count_warming_steps(a):\n    return sum(x < y for x, y in zip(a, a[1:]))\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--url", default="http://127.0.0.1:11434")
    args = parser.parse_args()
    provider = OllamaProvider(args.url, args.model)
    failed = False
    for mode, level in [
        ("explain", None),
        ("debug", None),
        ("trace", None),
        ("compare", None),
        ("complexity", None),
        ("hint", 1),
        ("hint", 2),
        ("hint", 3),
    ]:
        prompt = build_prompt("warming-steps", "python", mode, SOURCE, hint_level=level)
        start = time.monotonic()
        try:
            response = provider.generate(prompt)
            record = {
                "mode": mode,
                "hint_level": level,
                "seconds": round(time.monotonic() - start, 2),
                "response": response,
            }
        except ProviderUnavailable as error:
            record = {"mode": mode, "hint_level": level, "error": str(error)}
            failed = True
        print(json.dumps(record, ensure_ascii=False), flush=True)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
