# Stage 9 · Local AI coding mentor

The coding workspace offers explanations, likely issues, public-example dry runs, approach comparisons, complexity feedback and three progressive hint levels. Students can inspect source structure without a model. Python inspection includes parsing and counts of functions and branches. All languages include line and marker counts. Public sample traces are deterministic. A common Python adjacent-pair pattern also has a deterministic complexity estimate.

The mentor uses the current editor text and public exercise examples. Requests do not include account identifiers, hidden cases or learning profiles. Responses appear as plain text. Model answers can be inaccurate, and dry runs are suggestions generated from the supplied example. The judge remains the source of execution results.

## Run locally

Start the optional Ollama profile and install a model in its volume. The example uses the small Qwen coder model for local evaluation. [Ollama model details](https://ollama.com/library/qwen2.5-coder)

```sh
docker compose --profile ai up --build -d --wait
docker compose --profile ai exec ollama ollama pull qwen2.5-coder:0.5b
```

Set `OLLAMA_MODEL=qwen2.5-coder:0.5b` in the private `.env` file, then recreate the API with the same Compose profile. On Windows the stack wrapper accepts `-AI` when starting services. The app uses port 8086 and the Stage 9 Compose project has its own volumes. Stop a previous stage using that port before starting this stack. Judge setup remains documented in [the judge runbook](../infra/judge/README.md).

The API allows one inference at a time across workers. A busy request receives a retryable response. The browser can stop waiting while the server finishes its bounded request. If the model is missing or unavailable, the workspace displays an error and source inspection remains available.

## Evaluation

Run the benchmark against a local Ollama endpoint after installing the chosen model. From the repository root, set `PYTHONPATH` to `backend` if the backend package is not installed.

```sh
python scripts/mentor_benchmark.py --model qwen2.5-coder:0.5b --url http://127.0.0.1:11434
```

The benchmark emits each response and elapsed time for five teaching actions and three hints. Review the responses for correctness, useful guidance, increasing hint detail and explicit uncertainty. These eight prompts cover one public Python example and provide a starting point for evaluation across other languages and exercises.

The opt-in API integration test uses a real local model when `RUN_MENTOR_LIVE=1` is set. It uses a disposable SQLite database and a mocked inference lock. The regular Compose runtime checks cover MySQL and Redis separately.

## Local verification

The Windows standalone Ollama runtime returned responses for all eight benchmark prompts using `qwen2.5-coder:0.5b`. The final run took 1.88 to 6.68 seconds per prompt. Manual review found inaccurate claims in some generated responses, including an unnecessary suggested data structure. The workspace therefore uses deterministic public traces and the recognized Python complexity estimate where available. The model requires further evaluation across exercises and languages.

The backend suite passed 95 tests with 94.87% statement coverage. Four tests were skipped in that run. The live Ollama API test passed separately using SQLite and a mocked inference lock. The remaining three tests require MySQL and Redis.

The frontend production build, eight frontend unit tests and the browser mentor interaction test passed. The browser test uses a simulated API response. Repository checks and Python formatting and lint checks passed.

The full Stage 9 Compose run remains unverified. Windows WSL could not start in this session because it reported insufficient system resources. The Stage 8 Compose run passed previously. Stage 9 uses a separate Compose project and volumes.

Stage 10 owns consent-controlled use of learning evidence and adaptive recommendations.
