import json
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from organizer.services.chat import (
    LocalChatAdapter,
    format_grounded_answer,
    validate_intent,
)
from organizer.queries import retrieve_chat_records


class Command(BaseCommand):
    help = "Run the 100-prompt local-chatbot parsing and latency benchmark."

    def add_arguments(self, parser):
        parser.add_argument("--prompts", required=True, help="Path to a JSON prompt set")
        parser.add_argument("--device", required=True, help="Human-readable device label")
        parser.add_argument("--representative", action="store_true", help="Mark evidence as representative 4-8 GB device validation")
        parser.add_argument("--output", default="_bmad-output/chat-benchmark.json", help="Report path")

    def handle(self, *args, **options):
        prompt_path = Path(options["prompts"])
        if not prompt_path.is_file():
            raise CommandError(f"Prompt file not found: {prompt_path}")
        try:
            data = json.loads(prompt_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise CommandError(f"Could not read prompt JSON: {error}")

        if not isinstance(data, list) or len(data) != 100:
            raise CommandError("The benchmark prompt set must contain exactly 100 prompts.")

        adapter = LocalChatAdapter()
        results = []
        durations = []
        if not adapter.runtime_available():
            raise CommandError("Ollama is unavailable at 127.0.0.1:11434.")

        runtime_version = None
        model_digest = None
        try:
            with urllib.request.urlopen(f"{adapter.base_url}/api/version", timeout=2) as response:
                runtime_version = json.loads(response.read().decode("utf-8")).get("version")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            runtime_version = "unknown"
        try:
            show_request = urllib.request.Request(
                f"{adapter.base_url}/api/show",
                data=json.dumps({"model": adapter.model_id}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(show_request, timeout=3) as response:
                show = json.loads(response.read().decode("utf-8"))
                model_digest = show.get("digest") or show.get("details", {}).get("digest")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            model_digest = "unknown"

        for index, item in enumerate(data, start=1):
            if not isinstance(item, dict) or not isinstance(item.get("prompt"), str) or not isinstance(item.get("expected"), dict):
                raise CommandError(f"Prompt {index} must contain prompt and expected objects.")
            started = time.perf_counter()
            try:
                intent, model_id = adapter.infer(item["prompt"], [])
                elapsed = time.perf_counter() - started
                passed = validate_intent(intent) == item["expected"]
                if intent["intent"] == "query":
                    records = retrieve_chat_records(intent, timezone_name="UTC")
                    format_grounded_answer(records, intent, timezone_name="UTC")
                    elapsed = time.perf_counter() - started
                    durations.append(elapsed)
                results.append({
                    "prompt": index,
                    "passed": passed,
                    "elapsed_seconds": round(elapsed, 6),
                    "actual": intent,
                    "expected": item["expected"],
                    "error_code": None,
                })
            except Exception as error:
                elapsed = time.perf_counter() - started
                durations.append(elapsed)
                results.append({
                    "prompt": index,
                    "passed": False,
                    "elapsed_seconds": round(elapsed, 6),
                    "actual": None,
                    "expected": item["expected"],
                    "error_code": getattr(error, "failure_code", "benchmark_error"),
                })

        passed_count = sum(1 for result in results if result["passed"])
        report = {
            "benchmark": "story-5-chat-retrieval",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "device": options["device"],
            "evidence_label": "preliminary laptop evidence" if not options["representative"] else "representative 4-8 GB device evidence",
            "representative_4_8_gb": options["representative"],
            "model": adapter.model_id,
            "model_digest": model_digest,
            "ollama_version": runtime_version,
            "context": {"num_ctx": 4096, "temperature": 0},
            "prompt_count": 100,
            "parsing_pass_count": passed_count,
            "parsing_fail_count": 100 - passed_count,
            "parsing_accuracy_percent": round(passed_count / 100 * 100, 2),
            "median_answer_seconds": round(statistics.median(durations), 6) if durations else None,
            "latency_seconds": sorted(round(duration, 6) for duration in durations),
            "results": results,
        }

        output_path = Path(options["output"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        self.stdout.write(
            f"100-prompt benchmark: {passed_count}/100 parsed exactly; "
            f"median {report['median_answer_seconds']} seconds; "
            f"{report['evidence_label']}; report {output_path}"
        )
