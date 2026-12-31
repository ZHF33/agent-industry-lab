"""Declared real-sinusoid alias candidates; no samples, FFT or control."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

POLICY = {"source": "sampling-alias-policy-demo-01", "review_id": "ALIAS-DEMO-A",
          "issued_at": "2026-12-31T12:00:00Z", "max_age_seconds": 60,
          "acquisition_id": "DAQ-01"}
ACQUISITION_PATH = Path(__file__).with_name("acquisition_snapshot.json")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(ACQUISITION_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})", value) is None:
        raise ValueError("Explicit ISO offset and at most microsecond precision required")
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def bounded(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Strict bounded integer required")
    return value


def validate_scope(snapshot, policy, review_id, as_of):
    cutoff = instant(as_of)
    if review_id != "ALIAS-DEMO-A" or policy["acquisition_id"] != "DAQ-01" or snapshot["acquisition_id"] != policy["acquisition_id"]:
        raise ValueError("Unsupported review or acquisition")
    max_age = bounded(policy["max_age_seconds"], 60, 60)
    for evidence in (snapshot, policy):
        if evidence["review_id"] != review_id:
            raise ValueError("Evidence review mismatch")
        delta = cutoff - instant(evidence["issued_at"])
        age_us = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
        if not 0 <= age_us <= max_age * 1000000:
            raise ValueError("Fresh evidence at or before review required")


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    if snapshot["frequency_unit"] != "Hz":
        raise ValueError("Explicit Hz required")
    for key in ("uniform_sampling", "clock_confirmed", "no_resampling", "real_sinusoid_declared", "declared_complete"):
        if snapshot[key] is not True:
            raise ValueError("Explicit true model declarations required")
    fs = bounded(snapshot["sampling_rate_hz"], 1, 100000)
    center = bounded(snapshot["observed_frequency_hz"], 0, 50000)
    error = bounded(snapshot["absolute_error_hz"], 0, 10)
    low, high = center - error, center + error
    if low < 0 or 2 * high > fs:
        raise ValueError("Whole observation interval must lie in closed [0, fs/2]")
    declared = snapshot["candidates"]
    if not isinstance(declared, list) or not 1 <= len(declared) <= 8:
        raise ValueError("One to eight declared candidates required")
    candidates, ids, frequencies = [], set(), set()
    for item in declared:
        if not isinstance(item, dict) or set(item) != {"id", "frequency_hz"}:
            raise ValueError("Candidate id and frequency_hz required")
        ident = item["id"]
        if not isinstance(ident, str) or not ident.strip() or ident != ident.strip() or len(ident) > 80 or ident in ids:
            raise ValueError("Unique nonempty candidate IDs required")
        freq = bounded(item["frequency_hz"], 0, 1000000)
        if freq in frequencies:
            raise ValueError("Unique candidate frequencies required")
        ids.add(ident)
        frequencies.add(freq)
        remainder = freq % fs
        folded = min(remainder, fs - remainder)
        candidates.append({"id": ident, "frequency_hz": freq, "remainder_hz": remainder,
                           "folded_frequency_hz": folded, "matches_observation": low <= folded <= high,
                           "at_dc_or_nyquist": folded == 0 or 2 * folded == fs})
    matching = [item for item in candidates if item["matches_observation"]]
    status = ("no_compatible_candidates" if not matching else
              "single_within_declared_candidates" if len(matching) == 1 else "ambiguous_candidates")
    return {"source": "sampling-alias-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
            "review_id": policy["review_id"], "acquisition_id": snapshot["acquisition_id"],
            "original_inputs": {"acquisition": dict(snapshot), "policy": dict(policy), "as_of": as_of},
            "frequency_unit": "Hz", "sampling_rate_hz": fs,
            "observation_interval_hz": {"minimum": low, "maximum": high},
            "candidates": candidates, "compatible_candidate_ids": [item["id"] for item in matching],
            "status": status, "selected_frequency_hz": matching[0]["frequency_hz"] if len(matching) == 1 else None,
            "warnings": ["Uniqueness is restricted to declared candidates; no true frequency recovery or anti-alias certification.",
                         "DC/Nyquist endpoints can suffer phase/amplitude degeneracy; compatibility does not guarantee waveform observability."],
            "sampling_updated": False, "equipment_controlled": False, "actions_executed": False}


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read review identity and freshness policy",
    "lookup_acquisition": "Read declared uniform acquisition and frequency candidate list",
    "compute_aliases": "Fold declared candidates and retain ambiguity; no acquisition or equipment action"}

def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"review_id": {"type": "string"}},
                            "required": ["review_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, review_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"review_id": review_id}:
        raise ValueError("Invalid tool or review argument")
    validate_scope(snapshot, POLICY, review_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_acquisition":
        return [snapshot]
    return [assess(snapshot, POLICY, as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
