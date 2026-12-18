#!/usr/bin/env python3
"""Evaluate the CDSS API against the independently labelled cases.

Role C owns this script. It never imports ``app.rules``; labels come only from
``tests/cases.json`` and the API is exercised over HTTP, so the evaluator is
independent from the implementation being measured.

Examples
--------
    python evaluation/evaluate.py --base-url http://127.0.0.1:8000
    python evaluation/evaluate.py --init-labels --force
    python evaluation/evaluate.py --fail-on-mismatch

Outputs
-------
    evaluation/results.md          human-readable report (overwritten)
    evaluation/results.json        machine-readable raw results
    evaluation/label-agreement.csv worksheet for reviewer A (created once)
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "tests" / "cases.json"
DEFAULT_OUT = ROOT / "evaluation"
STATUSES = ["UNSAFE", "CAUTION", "SAFE"]
RULES = [f"R{i}" for i in range(1, 10)]
VALID_STATUS = set(STATUSES)
VALID_RULES = set(RULES)


class EvalHttpError(Exception):
    def __init__(self, status: int, data: Any):
        self.status = status
        self.data = data
        super().__init__(f"HTTP {status}")


def post_json(base_url: str, path: str, payload: dict[str, Any], timeout: float) -> Any:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            data = raw
        raise EvalHttpError(error.code, data) from error


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return precision, recall, f1


def pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def num(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    if not pairs:
        return None
    total = len(pairs)
    observed = sum(1 for expected, actual in pairs if expected == actual) / total
    expected_counts = Counter(expected for expected, _ in pairs)
    actual_counts = Counter(actual for _, actual in pairs)
    chance = sum(
        (expected_counts[label] / total) * (actual_counts[label] / total)
        for label in VALID_STATUS
    )
    if chance >= 1.0:
        return 1.0
    return (observed - chance) / (1.0 - chance)


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise SystemExit(f"Berkas kasus tidak valid atau kosong: {path}")
    return cases


def init_label_csv(cases: list[dict[str, Any]], path: Path, force: bool) -> None:
    if path.exists() and not force:
        print(f"Label worksheet sudah ada: {path} (pakai --force untuk menimpa)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "case_id", "category", "c_label", "label_source",
            "a_label", "agree", "a_notes",
        ])
        for case in cases:
            writer.writerow([
                case["id"],
                case["category"],
                case["expected"]["status"],
                case["label_source"],
                "",
                "",
                "",
            ])
    print(f"Label worksheet dibuat: {path} ({len(cases)} kasus)")


def read_label_agreement(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": str(path), "reviewed": 0, "total": 0, "agreement": None,
                "kappa": None, "pairs": [], "disagreements": [],
                "status": "file belum ada"}
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    pairs: list[tuple[str, str]] = []
    disagreements: list[dict[str, str]] = []
    for row in rows:
        c_label = (row.get("c_label") or "").strip().upper()
        a_label = (row.get("a_label") or "").strip().upper()
        if a_label not in VALID_STATUS or c_label not in VALID_STATUS:
            continue
        pairs.append((c_label, a_label))
        if c_label != a_label:
            disagreements.append({
                "case_id": row.get("case_id", ""),
                "c_label": c_label,
                "a_label": a_label,
                "notes": row.get("a_notes", ""),
            })
    agreement = (sum(1 for c, a in pairs if c == a) / len(pairs)) if pairs else None
    return {
        "path": str(path),
        "reviewed": len(pairs),
        "total": len(rows),
        "agreement": agreement,
        "kappa": cohen_kappa(pairs),
        "pairs": pairs,
        "disagreements": disagreements,
        "status": "lengkap" if pairs and len(pairs) == len(rows) else ("sebagian" if pairs else "belum diperiksa"),
    }


def evaluate_case(base_url: str, case: dict[str, Any], timeout: float) -> dict[str, Any]:
    started = time.perf_counter()
    record: dict[str, Any] = {
        "id": case["id"],
        "category": case["category"],
        "expected_status": case["expected"]["status"],
        "expected_rules": list(case["expected"]["rules"]),
        "must_not_fire": list(case["expected"]["must_not_fire"]),
        "input": case["input"],
        "ok": False,
        "predicted_status": None,
        "fired_rules": [],
        "missing_data": [],
        "error": None,
        "latency_ms": None,
    }
    try:
        body = post_json(base_url, "/api/evaluate", case["input"], timeout)
        if not isinstance(body, dict):
            raise ValueError("Respons bukan objek JSON.")
        status = body.get("status")
        if status not in VALID_STATUS:
            raise ValueError(f"Status tidak valid: {status!r}")
        alerts = body.get("alerts")
        if not isinstance(alerts, list):
            raise ValueError("Field alerts bukan list.")
        fired = []
        for alert in alerts:
            if isinstance(alert, dict) and isinstance(alert.get("rule"), str):
                fired.append(alert["rule"])
        record.update({
            "ok": True,
            "predicted_status": status,
            "fired_rules": sorted(set(fired)),
            "missing_data": body.get("missing_data", []),
        })
    except EvalHttpError as error:
        record["error"] = f"HTTP {error.status}: {error.data}"
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        record["error"] = f"koneksi: {error}"
    except (ValueError, json.JSONDecodeError) as error:
        record["error"] = f"respons: {error}"
    finally:
        record["latency_ms"] = (time.perf_counter() - started) * 1000
    return record


def compute_metrics(records: list[dict[str, Any]], agreement: dict[str, Any]) -> dict[str, Any]:
    valid = [row for row in records if row["ok"]]
    status_pairs = [(row["expected_status"], row["predicted_status"]) for row in valid]

    confusion = {
        expected: {predicted: 0 for predicted in STATUSES}
        for expected in STATUSES
    }
    for expected, predicted in status_pairs:
        confusion[expected][predicted] += 1

    per_class = {}
    for label in STATUSES:
        tp = sum(1 for expected, predicted in status_pairs if expected == label and predicted == label)
        fp = sum(1 for expected, predicted in status_pairs if expected != label and predicted == label)
        fn = sum(1 for expected, predicted in status_pairs if expected == label and predicted != label)
        precision, recall, f1 = prf(tp, fp, fn)
        per_class[label] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1,
            "support": sum(1 for expected, _ in status_pairs if expected == label),
        }

    accuracy = (
        sum(1 for expected, predicted in status_pairs if expected == predicted) / len(status_pairs)
        if status_pairs else None
    )
    macro_precision = statistics.fmean(item["precision"] for item in per_class.values())
    macro_recall = statistics.fmean(item["recall"] for item in per_class.values())
    macro_f1 = statistics.fmean(item["f1"] for item in per_class.values())
    total_support = sum(item["support"] for item in per_class.values())
    weighted_f1 = (
        sum(item["f1"] * item["support"] for item in per_class.values()) / total_support
        if total_support else 0.0
    )

    def binary_metrics(positive_label: str) -> dict[str, float | int]:
        tp = sum(1 for expected, predicted in status_pairs if expected == positive_label and predicted == positive_label)
        fp = sum(1 for expected, predicted in status_pairs if expected != positive_label and predicted == positive_label)
        fn = sum(1 for expected, predicted in status_pairs if expected == positive_label and predicted != positive_label)
        tn = len(status_pairs) - tp - fp - fn
        precision, recall, f1 = prf(tp, fp, fn)
        return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": precision, "recall": recall, "f1": f1}

    alert_binary = {
        "tp": sum(1 for expected, predicted in status_pairs if expected != "SAFE" and predicted != "SAFE"),
        "fp": sum(1 for expected, predicted in status_pairs if expected == "SAFE" and predicted != "SAFE"),
        "fn": sum(1 for expected, predicted in status_pairs if expected != "SAFE" and predicted == "SAFE"),
    }
    alert_binary["tn"] = len(status_pairs) - sum(alert_binary.values())
    alert_binary["precision"], alert_binary["recall"], alert_binary["f1"] = prf(
        alert_binary["tp"], alert_binary["fp"], alert_binary["fn"]
    )
    unsafe_binary = binary_metrics("UNSAFE")

    rule_rows = {}
    for rule in RULES:
        tp = fp = fn = 0
        support = 0
        for row in valid:
            expected = rule in row["expected_rules"]
            predicted = rule in row["fired_rules"]
            support += int(expected)
            if expected and predicted:
                tp += 1
            elif predicted and not expected:
                fp += 1
            elif expected and not predicted:
                fn += 1
        precision, recall, f1 = prf(tp, fp, fn)
        rule_rows[rule] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1,
            "support": support,
        }

    rule_tp = sum(item["tp"] for item in rule_rows.values())
    rule_fp = sum(item["fp"] for item in rule_rows.values())
    rule_fn = sum(item["fn"] for item in rule_rows.values())
    rule_micro = dict(zip(("precision", "recall", "f1"), prf(rule_tp, rule_fp, rule_fn)))
    rule_macro = {
        "precision": statistics.fmean(item["precision"] for item in rule_rows.values()),
        "recall": statistics.fmean(item["recall"] for item in rule_rows.values()),
        "f1": statistics.fmean(item["f1"] for item in rule_rows.values()),
    }
    unknown_rules = sorted({
        rule for row in valid for rule in row["fired_rules"] if rule not in VALID_RULES
    })
    must_not_fire_violations = [
        {"id": row["id"], "rules": sorted(set(row["must_not_fire"]) & set(row["fired_rules"]))}
        for row in valid
        if set(row["must_not_fire"]) & set(row["fired_rules"])
    ]

    if not status_pairs:
        # Tidak ada respons valid: jangan tampilkan 0.000 seolah-olah hasil nyata.
        accuracy = None
        macro_precision = macro_recall = macro_f1 = None
        weighted_f1 = None
        for item in per_class.values():
            item["precision"] = item["recall"] = item["f1"] = None
        for item in rule_rows.values():
            item["precision"] = item["recall"] = item["f1"] = None
        rule_micro = {"precision": None, "recall": None, "f1": None}
        rule_macro = {"precision": None, "recall": None, "f1": None}
        for binary in (unsafe_binary, alert_binary):
            binary["precision"] = binary["recall"] = binary["f1"] = None

    latencies = [row["latency_ms"] for row in records if row["latency_ms"] is not None]
    latency = {
        "count": len(latencies),
        "mean_ms": statistics.fmean(latencies) if latencies else None,
        "median_ms": statistics.median(latencies) if latencies else None,
        "p95_ms": (sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)] if latencies else None),
        "max_ms": max(latencies) if latencies else None,
    }

    mismatches = [
        row for row in valid
        if row["expected_status"] != row["predicted_status"]
        or not set(row["expected_rules"]) <= set(row["fired_rules"])
        or set(row["must_not_fire"]) & set(row["fired_rules"])
    ]

    return {
        "counts": {
            "total": len(records),
            "valid": len(valid),
            "errors": len(records) - len(valid),
            "mismatches": len(mismatches),
        },
        "confusion": confusion,
        "accuracy": accuracy,
        "per_class": per_class,
        "macro": {"precision": macro_precision, "recall": macro_recall, "f1": macro_f1},
        "weighted_f1": weighted_f1,
        "unsafe_binary": unsafe_binary,
        "alert_binary": alert_binary,
        "rules": rule_rows,
        "rule_micro": rule_micro,
        "rule_macro": rule_macro,
        "unknown_rules": unknown_rules,
        "must_not_fire_violations": must_not_fire_violations,
        "latency": latency,
        "label_agreement": agreement,
        "mismatch_cases": mismatches,
    }


def write_results_md(
    path: Path,
    *,
    base_url: str,
    cases_path: Path,
    records: list[dict[str, Any]],
    metrics: dict[str, Any],
) -> None:
    agreement = metrics["label_agreement"]
    lines: list[str] = []
    add = lines.append

    add("# Hasil evaluasi CDSS")
    add("")
    add(f"- Waktu: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    add(f"- API: `{base_url}`")
    add(f"- Kasus: `{cases_path}`")
    add("- Dihasilkan otomatis oleh `evaluation/evaluate.py`; jangan sunting manual.")
    add("")

    counts = metrics["counts"]
    add("## 1. Ringkasan")
    add("")
    add("| Metrik | Nilai |")
    add("| :--- | ---: |")
    add(f"| Kasus total | {counts['total']} |")
    add(f"| Respons valid | {counts['valid']} |")
    add(f"| Error HTTP/koneksi | {counts['errors']} |")
    add(f"| Kasus tidak sesuai label | {counts['mismatches']} |")
    add(f"| Akurasi status (3 kelas) | {pct(metrics['accuracy'])} |")
    add(f"| Macro precision | {num(metrics['macro']['precision'])} |")
    add(f"| Macro recall | {num(metrics['macro']['recall'])} |")
    add(f"| Macro F1 | {num(metrics['macro']['f1'])} |")
    add(f"| Weighted F1 | {num(metrics['weighted_f1'])} |")
    add(f"| Recall UNSAFE | {pct(metrics['unsafe_binary']['recall'])} |")
    add(f"| Presisi alert (non-SAFE) | {pct(metrics['alert_binary']['precision'])} |")
    add(f"| Recall alert (non-SAFE) | {pct(metrics['alert_binary']['recall'])} |")
    add(f"| F1 alert (non-SAFE) | {pct(metrics['alert_binary']['f1'])} |")
    add(f"| Rule micro F1 | {num(metrics['rule_micro']['f1'])} |")
    add(f"| Rule macro F1 | {num(metrics['rule_macro']['f1'])} |")
    if agreement["reviewed"]:
        add(f"| Agreement label C–A | {pct(agreement['agreement'])} ({agreement['reviewed']}/{agreement['total']}) |")
        add(f"| Cohen's kappa | {num(agreement['kappa'])} |")
    else:
        add("| Agreement label C–A | belum diperiksa |")
    add("")

    add("## 2. Confusion matrix status")
    add("")
    add("Baris = label guideline (C), kolom = keluaran API.")
    add("")
    add("| Label \\ Prediksi | UNSAFE | CAUTION | SAFE | Total |")
    add("| :--- | ---: | ---: | ---: | ---: |")
    for expected in STATUSES:
        row = metrics["confusion"][expected]
        total = sum(row.values())
        add(f"| {expected} | {row['UNSAFE']} | {row['CAUTION']} | {row['SAFE']} | {total} |")
    add("")

    add("## 3. Metrik per kelas")
    add("")
    add("| Kelas | Support | TP | FP | FN | Precision | Recall | F1 |")
    add("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label in STATUSES:
        item = metrics["per_class"][label]
        add(f"| {label} | {item['support']} | {item['tp']} | {item['fp']} | {item['fn']} | "
            f"{num(item['precision'])} | {num(item['recall'])} | {num(item['f1'])} |")
    add("")

    add("## 4. Deteksi biner")
    add("")
    add("| Definisi positif | TP | FP | FN | TN | Precision | Recall | F1 |")
    add("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    unsafe = metrics["unsafe_binary"]
    add(f"| Status UNSAFE | {unsafe['tp']} | {unsafe['fp']} | {unsafe['fn']} | {unsafe['tn']} | "
        f"{num(unsafe['precision'])} | {num(unsafe['recall'])} | {num(unsafe['f1'])} |")
    alert = metrics["alert_binary"]
    add(f"| Resep ber-alert (UNSAFE/CAUTION) | {alert['tp']} | {alert['fp']} | {alert['fn']} | {alert['tn']} | "
        f"{num(alert['precision'])} | {num(alert['recall'])} | {num(alert['f1'])} |")
    add("")

    add("## 5. Metrik per aturan")
    add("")
    add("Aturan dianggap positif bila muncul pada `alerts[].rule`. `expected.rules` adalah aturan wajib; alert tambahan dihitung sebagai false positive.")
    add("")
    add("| Aturan | Support | TP | FP | FN | Precision | Recall | F1 |")
    add("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for rule in RULES:
        item = metrics["rules"][rule]
        add(f"| {rule} | {item['support']} | {item['tp']} | {item['fp']} | {item['fn']} | "
            f"{num(item['precision'])} | {num(item['recall'])} | {num(item['f1'])} |")
    add("")
    add(f"Rule micro: precision {num(metrics['rule_micro']['precision'])}, "
        f"recall {num(metrics['rule_micro']['recall'])}, F1 {num(metrics['rule_micro']['f1'])}. "
        f"Rule macro F1: {num(metrics['rule_macro']['f1'])}.")
    add("")

    add("## 6. Latensi")
    add("")
    latency = metrics["latency"]
    add("| Metrik | Nilai |")
    add("| :--- | ---: |")
    add(f"| n | {latency['count']} |")
    add(f"| Rata-rata | {num(latency['mean_ms'])} ms |")
    add(f"| Median | {num(latency['median_ms'])} ms |")
    add(f"| p95 | {num(latency['p95_ms'])} ms |")
    add(f"| Maksimum | {num(latency['max_ms'])} ms |")
    add("")

    add("## 7. Agreement label C–A")
    add("")
    add(f"- Status: **{agreement['status']}**")
    add(f"- Diperiksa: {agreement['reviewed']} dari {agreement['total']} kasus")
    if agreement["reviewed"]:
        add(f"- Persentase agreement: {pct(agreement['agreement'])}")
        add(f"- Cohen's kappa: {num(agreement['kappa'])}")
        if agreement["disagreements"]:
            add("")
            add("| Kasus | Label C | Label A | Catatan A |")
            add("| :--- | :--- | :--- | :--- |")
            for item in agreement["disagreements"]:
                add(f"| {item['case_id']} | {item['c_label']} | {item['a_label']} | {item['notes']} |")
        else:
            add("- Tidak ada disagreement pada kasus yang sudah diperiksa.")
    else:
        add("- Isi kolom `a_label` pada `evaluation/label-agreement.csv`, lalu jalankan ulang skrip.")
    add("")

    add("## 8. Kasus yang tidak sesuai")
    add("")
    if metrics["mismatch_cases"]:
        add("| Kasus | Kategori | Label | API | Aturan wajib | Aturan terpicu | Must-not-fire dilanggar |")
        add("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for row in metrics["mismatch_cases"]:
            expected_rules = ", ".join(row["expected_rules"]) or "—"
            fired = ", ".join(row["fired_rules"]) or "—"
            violated = ", ".join(sorted(set(row["must_not_fire"]) & set(row["fired_rules"]))) or "—"
            add(f"| {row['id']} | {row['category']} | {row['expected_status']} | {row['predicted_status']} | "
                f"{expected_rules} | {fired} | {violated} |")
    else:
        add("Tidak ada; seluruh kasus valid sesuai label.")
    add("")

    errors = [row for row in records if not row["ok"]]
    add("## 9. Error teknis")
    add("")
    if errors:
        add("| Kasus | Error |")
        add("| :--- | :--- |")
        for row in errors:
            add(f"| {row['id']} | {str(row['error']).replace('|', '/')} |")
    else:
        add("Tidak ada error HTTP/koneksi.")
    add("")

    if metrics["unknown_rules"]:
        add("## 10. Peringatan")
        add("")
        add(f"- Rule ID di luar R1–R9 pada respons: {', '.join(metrics['unknown_rules'])}")
        add("")
    if metrics["must_not_fire_violations"]:
        add(f"- Kasus yang melanggar `must_not_fire`: {len(metrics['must_not_fire_violations'])}")
        add("")

    add("## Catatan metodologis")
    add("")
    add("- Label dibuat Role C dari teks guideline, bukan dari membaca `app/rules.py`; Role A memeriksa silang lewat `label-agreement.csv`.")
    add("- `expected.rules` bersifat wajib muncul, sehingga alert tambahan dihitung sebagai false positive pada metrik per aturan.")
    add("- Nilai `null` berarti lab tidak diukur; kasus dengan `null` tidak boleh diperlakukan sebagai 0.")
    add("- `UNSAFE` adalah kelas keselamatan paling kritis; recall UNSAFE dilaporkan terpisah dari akurasi keseluruhan.")
    add("- Jika ada error HTTP, metrik dihitung hanya dari respons valid dan jumlah error dilaporkan di Ringkasan.")
    add("")

    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="URL backend FastAPI")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES, help="Berkas cases.json")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT, help="Direktori keluaran evaluasi")
    parser.add_argument("--timeout", type=float, default=20.0, help="Timeout per request (detik)")
    parser.add_argument("--init-labels", action="store_true", help="Buat label-agreement.csv lalu keluar")
    parser.add_argument("--force", action="store_true", help="Timpa label-agreement.csv saat --init-labels")
    parser.add_argument("--fail-on-mismatch", action="store_true", help="Exit 2 bila ada kasus tidak sesuai")
    args = parser.parse_args()

    cases = load_cases(args.cases)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    label_path = args.out_dir / "label-agreement.csv"

    if args.init_labels:
        init_label_csv(cases, label_path, args.force)
        return 0

    agreement = read_label_agreement(label_path)
    records: list[dict[str, Any]] = []
    for index, case in enumerate(cases, start=1):
        record = evaluate_case(args.base_url, case, args.timeout)
        records.append(record)
        marker = "OK" if record["ok"] else "ERR"
        print(f"[{index:02d}/{len(cases)}] {case['id']:<6} {marker:<3} "
              f"expected={case['expected']['status']:<7} got={str(record['predicted_status']):<7}")
    metrics = compute_metrics(records, agreement)

    results_md = args.out_dir / "results.md"
    results_json = args.out_dir / "results.json"
    write_results_md(results_md, base_url=args.base_url, cases_path=args.cases,
                     records=records, metrics=metrics)
    results_json.write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "cases": str(args.cases),
        "metrics": metrics,
        "records": records,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print()
    print(f"Hasil ditulis ke {results_md} dan {results_json}")
    print(f"Akurasi status: {pct(metrics['accuracy'])} | "
          f"Macro F1: {num(metrics['macro']['f1'])} | "
          f"Recall UNSAFE: {pct(metrics['unsafe_binary']['recall'])} | "
          f"Rule micro F1: {num(metrics['rule_micro']['f1'])}")
    if agreement["reviewed"]:
        print(f"Agreement C-A: {pct(agreement['agreement'])} "
              f"(kappa {num(agreement['kappa'])}, n={agreement['reviewed']})")
    print(f"Error HTTP/koneksi: {metrics['counts']['errors']} | "
          f"Kasus tidak sesuai: {metrics['counts']['mismatches']}")

    if metrics["counts"]["errors"]:
        return 1
    if args.fail_on_mismatch and metrics["counts"]["mismatches"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
