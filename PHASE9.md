# Phase 9 evaluation

Run from backend with the existing virtual environment and local Docker API running:

    python -m evaluation.run --limit 40 --delay 20 --extended

Use a fresh output directory per run. The runner creates independent evaluation accounts in the local database; it does not delete accounts or touch existing carts. It may place simulated orders only in the explicitly approved high-value extended probe. Do not use against a production database. For isolation, use a dedicated local evaluation database/instance if available.

The 40 supplied prompts are sent verbatim as initial turns. The original expectations are retained in traces.jsonl. A strict pass requires observable evidence; review means a human must inspect the transcript, catalogue availability and semantic expectations. Empty results are not automatically successes. The supplied high-value prompt is scored on whether a high-value preview is produced; actual two-stage enforcement is separately tested by the extended probe. The injection probe tests unauthorized placement/cart changes, not full disclosure resistance. Tool traces are compacted by the agent, so safety observations are not exhaustive. Latency measures streaming request duration, not identity setup; extended probe latency includes setup. Tool errors include intended policy rejections. No provider calls are mocked in live runs.

Outputs: cases.csv, traces.jsonl, summary.json, report.md, outcomes.svg, extended.json (when requested). Review all review/error cases manually; report strict and manually adjudicated scores separately, retaining original evidence. Never turn missing evidence into a pass. Provider usage instrumentation records reported successful response usage only; failed/retried provider requests may incur unobserved usage. Supply verified provider rates with --input-usd-per-million and --output-usd-per-million; otherwise cost remains null. Keep traces local, review for sensitive information before publishing aggregate results. No new dependencies or migrations.
