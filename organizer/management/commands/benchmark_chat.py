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
    format_note_search_answer,
    route_chat_request,
    validate_intent,
    validate_mutation_command,
    validate_search_notes,
)
from organizer.queries import retrieve_chat_records, search_saved_notes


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

        adapter = LocalChatAdapter(num_gpu=0)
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
            with urllib.request.urlopen(f"{adapter.base_url}/api/tags", timeout=2) as response:
                tags = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError, OSError) as error:
            raise CommandError(f"Could not read the exact Ollama model digest: {error}")
        if not isinstance(tags, dict) or not isinstance(tags.get("models"), list):
            raise CommandError("Ollama returned an invalid model list; cannot record the model digest.")
        model = next(
            (
                item for item in tags["models"]
                if isinstance(item, dict) and item.get("name") == adapter.model_id
            ),
            None,
        )
        model_digest = model.get("digest") if model else None
        if not isinstance(model_digest, str) or not model_digest:
            raise CommandError(f"Could not find an exact digest for {adapter.model_id}.")

        for index, item in enumerate(data, start=1):
            if not isinstance(item, dict) or not isinstance(item.get("prompt"), str) or not isinstance(item.get("expected"), dict):
                raise CommandError(f"Prompt {index} must contain prompt and expected objects.")
            started = time.perf_counter()
            try:
                expected = item["expected"]
                route = route_chat_request(item["prompt"])
                if route == "mutation" and hasattr(adapter, "infer_mutation"):
                    actual, model_id = adapter.infer_mutation(item["prompt"], [], "UTC")
                    actual = validate_mutation_command(actual)
                    passed = (
                        "action_kind" in expected
                        and actual == validate_mutation_command(expected)
                    )
                elif route == "search_notes" and hasattr(adapter, "infer_search_notes"):
                    actual, model_id = adapter.infer_search_notes(item["prompt"], [], "UTC")
                    actual = validate_search_notes(actual)
                    passed = (
                        expected.get("intent") == "search_notes"
                        and actual == validate_search_notes(expected)
                    )
                    if passed:
                        records, partial = search_saved_notes(actual["phrase"])
                        format_note_search_answer(records, partial)
                else:
                    intent, model_id = adapter.infer(item["prompt"], [], "UTC")
                    passed = (
                        "action_kind" not in expected
                        and expected.get("intent") != "search_notes"
                        and validate_intent(intent) == expected
                    )
                    if intent["intent"] == "query":
                        records = retrieve_chat_records(intent, timezone_name="UTC")
                        format_grounded_answer(records, intent, timezone_name="UTC")
                    actual = intent
                elapsed = time.perf_counter() - started
                if passed and (
                    "action_kind" in expected
                    or actual["intent"] in {"query", "search_notes"}
                ):
                    durations.append(elapsed)
                results.append({
                    "prompt": index,
                    "passed": passed,
                    "elapsed_seconds": round(elapsed, 6),
                    "actual": actual,
                    "expected": item["expected"],
                    "error_code": None,
                })
            except Exception as error:
                elapsed = time.perf_counter() - started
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
            "benchmark": "local-chat-organization",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "device": options["device"],
            "evidence_label": "preliminary laptop evidence" if not options["representative"] else "representative 4-8 GB device evidence",
            "representative_4_8_gb": options["representative"],
            "model": adapter.model_id,
            "model_digest": model_digest,
            "ollama_version": runtime_version,
            "context": {
                "num_ctx": 4096,
                "temperature": 0,
                "num_gpu": 0,
                "think": False,
            },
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
