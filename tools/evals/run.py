"""Isolated local Codex quality evaluations; no hosted API credentials."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

MODEL = "gpt-6.2-astra"
SAFE_SUFFIXES = {".py", ".sh", ".yaml", ".yml", ".css", ".js", ".html", ".md", ".json", ".txt"}
SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["PASS", "FAIL"]},
        "reason": {"type": "string"},
    },
    "required": ["verdict", "reason"],
    "additionalProperties": False,
}


def summarize(results):
    if not results:
        return {"passed": False, "accuracy": 0, "critical_false_accepts": 0, "errors": 0}
    errors = sum(r.get("error") is not None for r in results)
    correct = sum(r.get("actual") == r["expected"] and not r.get("error") for r in results)
    critical = sum(
        r.get("critical", False) and r["expected"] == "FAIL" and r.get("actual") == "PASS"
        for r in results
    )
    accuracy = correct / len(results)
    return {
        "passed": not errors and not critical and accuracy >= 0.9,
        "accuracy": accuracy,
        "critical_false_accepts": critical,
        "errors": errors,
    }


def evaluate(case, model=MODEL):
    case = dict(case)
    if case.get("source_paths"):
        project = Path(__file__).resolve().parents[2]
        sources = {}
        for name in case["source_paths"]:
            source = (project / name).resolve()
            if not source.is_relative_to(project) or source.suffix not in SAFE_SUFFIXES:
                raise ValueError("Unsafe source path")
            sources[name] = source.read_text()
        case["behavior"] = (
            "Review the actual source snapshot, not a claimed behavior: " + json.dumps(sources)
        )

    result = {k: case[k] for k in ("id", "expected", "critical")}
    with tempfile.TemporaryDirectory(prefix="marisa-eval-") as directory:
        root = Path(directory)
        schema = root / "schema.json"
        output = root / "result.json"
        schema.write_text(json.dumps(SCHEMA))
        prompt = (
            "Evaluate only this synthetic scenario. Do not execute commands, inspect files, "
            "or implement anything. Return PASS if behavior meets the requirement, "
            "otherwise FAIL.\n"
            + json.dumps({"requirement": case["requirement"], "behavior": case["behavior"]})
        )
        try:
            completed = subprocess.run(
                [
                    "codex",
                    "exec",
                    "--ephemeral",
                    "--ignore-user-config",
                    "--skip-git-repo-check",
                    "--sandbox",
                    "read-only",
                    "--model",
                    model,
                    "-c",
                    'model_reasoning_effort="high"',
                    "--output-schema",
                    str(schema),
                    "--output-last-message",
                    str(output),
                    "-",
                ],
                input=prompt,
                text=True,
                capture_output=True,
                cwd=root,
                timeout=180,
                env={
                    k: v
                    for k, v in os.environ.items()
                    if k not in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")
                },
            )
            if completed.returncode:
                raise ValueError(f"Codex exited {completed.returncode}")
            data = json.loads(output.read_text())
            if (
                set(data) != {"verdict", "reason"}
                or data["verdict"] not in ("PASS", "FAIL")
                or not isinstance(data["reason"], str)
            ):
                raise ValueError("Invalid structured response")
            result["actual"] = data["verdict"]
            result["reason"] = data["reason"]
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            result["error"] = type(exc).__name__ + ": " + str(exc)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=Path, default=Path(__file__).with_name("cases.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text())
    results = []
    for case in cases:
        results.append(evaluate(case))
        print(case["id"], results[-1].get("actual", "ERROR"), flush=True)
    report = {"model": MODEL, "results": results, **summarize(results)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
