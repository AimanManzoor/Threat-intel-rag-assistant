"""Check a bounded REA jsonl/v1 object collection with Python 3.10+.

Run python rea_receipt.py observations.jsonl --exit-code 0 with the actual
REA process status. Omit the flag when unknown. Exit 0 means framed rows,
2 means review coverage or process status, and 1 means unusable input.
The counts describe this collection only. They cannot authenticate a file
or prove that an analysis covered every observation. Bare arrays lack the
terminal metadata this consumer requires. No observation text is printed.
"""
import argparse
import hashlib
import json
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError("Duplicate JSON field")
        fields[key] = value
    return fields


def invalid_number(value):
    raise ValueError("Invalid JSON number")


def inspect_export(raw, exit_code=None):
    if len(raw) > MAX_BYTES:
        return {"status": "blocked", "reason": "Export exceeds the 2 MiB example limit."}
    receipt = {"sha256": hashlib.sha256(raw).hexdigest(), "exit_code": exit_code,
               "status": "blocked", "rows": 0}

    def stop(reason):
        return {**receipt, "reason": reason}

    if exit_code is not None and (type(exit_code) is not int or exit_code != 0):
        return stop("REA reported a failed command.")
    metadata = None
    try:
        for line in raw.decode("utf-8").split("\n"):
            if not line.strip():
                continue
            if metadata is not None:
                return stop("Unexpected content after terminal metadata.")
            item = json.loads(line, object_pairs_hook=unique_fields, parse_constant=invalid_number)
            if not isinstance(item, dict) or "$rea" not in item:
                receipt["rows"] += 1
                continue
            if item["$rea"] != "jsonl/v1" or item.get("type") != "metadata":
                return stop("REA error or unsupported control record.")
            metadata = item
    except (ValueError, RecursionError):
        return stop("Malformed UTF-8 or JSON record.")
    if metadata is None:
        return stop("Missing terminal metadata. Check for a bare array or interrupted export.")
    records = metadata.get("records")
    context = metadata.get("context")
    if not isinstance(records, dict) or not isinstance(context, dict):
        return stop("Missing records or context object.")
    emitted, source = records.get("emitted"), records.get("source")
    if type(emitted) is not int or type(source) is not int or not 0 <= emitted <= source:
        return stop("Invalid collection counts.")
    receipt.update(emitted=emitted, source=source)
    if receipt["rows"] != emitted:
        return stop("Observed rows differ from the emitted count.")
    normalized = context.get("normalized_result", context)
    coverage = normalized.get("coverage") if isinstance(normalized, dict) else None
    flags = []
    if exit_code is None:
        flags.append("Confirm the original command exit status.")
    if emitted < source or records.get("filter") is not None:
        flags.append("Inspect the source selection and filters.")
    if not emitted:
        flags.append("The collection contains no observations.")
    if not isinstance(coverage, dict) or coverage.get("exhausted") is not True:
        flags.append("Coverage is unknown or more pages may exist.")
    elif (coverage.get("next_offset") is not None or coverage.get("status") in {"page", "partial"}
          or coverage.get("examined") != coverage.get("total")):
        flags.append("Inspect pagination and coverage before drawing conclusions.")
    return {**receipt, "status": "review" if flags else "framed",
            "reason": " ".join(flags) or "Row counts match. Verify source quality separately."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--exit-code", type=int)
    args = parser.parse_args()
    with args.file.open("rb") as stream:
        result = inspect_export(stream.read(MAX_BYTES + 1), args.exit_code)
    print(json.dumps(result, indent=2))
    raise SystemExit({"framed": 0, "review": 2, "blocked": 1}[result["status"]])
