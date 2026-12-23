"""Measure whether an installed local model produces valid practice drafts."""

import argparse
import time

from smartprep.integrations.ollama import OllamaProvider, ProviderUnavailable
from smartprep.practice_content import (
    SCENARIOS,
    draft_schema,
    parse_candidate,
    prompt_for,
    validate,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--url", default="http://127.0.0.1:11434")
    args = parser.parse_args()
    provider = OllamaProvider(args.url, args.model)
    unavailable = False
    for family in SCENARIOS:
        start = time.monotonic()
        try:
            raw = provider.generate_json(prompt_for(family), draft_schema(family))
            validate(parse_candidate(raw), family)
            status = "validated"
        except ValueError as error:
            status = f"rejected ({error}); verified fallback required"
        except ProviderUnavailable:
            status = "model unavailable"
            unavailable = True
        print(f"{family}: {status} ({time.monotonic() - start:.2f}s)")
    return int(unavailable)


if __name__ == "__main__":
    raise SystemExit(main())
