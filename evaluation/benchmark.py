"""
Benchmarking and Evaluation Suite.
Executes the golden dataset through the complete Multi-Agent LangGraph workflow
and calculates actual, measured metrics without fabrication.
"""

import sys
import os
import json
import time
from typing import Dict, Any, List
from tabulate import tabulate

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.graph.workflow import run_nl_sql_workflow
from app.database.seed import seed_database
from app.config import settings


def run_benchmark(dataset_path: str = None) -> Dict[str, Any]:
    if dataset_path is None:
        dataset_path = os.path.join(os.path.dirname(__file__), "golden_dataset.json")

    with open(dataset_path, "r", encoding="utf-8") as f:
        golden_cases = json.load(f)

    # Ensure database is seeded
    seed_database(reset=False)

    total_cases = len(golden_cases)
    results_detail = []

    valid_sql_count = 0
    exec_success_count = 0
    correct_result_count = 0
    end_to_end_success_count = 0
    retries_count = 0
    total_sql_exec_time = 0.0
    total_workflow_time = 0.0

    print("================================================================================")
    print(f"Starting Multi-Agent NL->SQL Benchmark Evaluation ({total_cases} test cases)")
    print(f"LLM Provider: {settings.LLM_PROVIDER} | Bedrock Model: {settings.BEDROCK_MODEL_ID}")
    print("================================================================================")

    for item in golden_cases:
        qid = item["id"]
        question = item["question"]
        expected_cols = item.get("expected_columns", [])
        min_rows = item.get("min_expected_rows", 1)

        print(f"\n[Q{qid:02d}] '{question}'")
        t0 = time.time()
        state = run_nl_sql_workflow(question)
        elapsed = (time.time() - t0) * 1000

        is_valid = state.get("is_valid", False)
        exec_error = state.get("execution_error")
        row_count = state.get("row_count", 0)
        returned_cols = [c.lower() for c in (state.get("columns") or [])]
        retries = state.get("retry_count", 0)
        explanation = state.get("final_explanation")
        sql_time = state.get("execution_time_ms", 0.0)
        workflow_status = state.get("workflow_status")

        # 1. SQL Validity
        sql_valid = is_valid

        # 2. SQL Execution
        exec_success = sql_valid and (exec_error is None)

        # 3. Result Correctness
        has_min_rows = row_count >= min_rows
        has_expected_cols = all(
            any(ec.lower() in rc for rc in returned_cols)
            for ec in expected_cols
        ) if expected_cols else True
        result_correct = exec_success and has_min_rows and has_expected_cols

        # 4. Explainer Quality
        explainer_ok = bool(explanation and len(explanation) > 30 and "Query Validation Alert" not in explanation)

        # 5. End-to-End Success
        e2e_success = sql_valid and exec_success and result_correct and explainer_ok

        # Accumulate metrics
        if sql_valid:
            valid_sql_count += 1
        if exec_success:
            exec_success_count += 1
        if result_correct:
            correct_result_count += 1
        if e2e_success:
            end_to_end_success_count += 1
        if retries > 0:
            retries_count += 1

        total_sql_exec_time += sql_time
        total_workflow_time += elapsed

        status_flag = "PASS" if e2e_success else "FAIL"
        print(f"      Status: {status_flag} | Rows: {row_count} | SQL Time: {sql_time:.1f}ms | Latency: {elapsed:.1f}ms | Retries: {retries}")
        if not e2e_success:
            print(f"      [Diagnostic] is_valid={sql_valid}, exec_err={exec_error}, min_rows={min_rows}/{row_count}")

        results_detail.append({
            "id": qid,
            "question": question,
            "sql_valid": sql_valid,
            "exec_success": exec_success,
            "result_correct": result_correct,
            "e2e_success": e2e_success,
            "row_count": row_count,
            "retries": retries,
            "sql_time_ms": sql_time,
            "total_time_ms": round(elapsed, 2),
            "sql_query": state.get("sql_query"),
        })

    # Calculate summary metrics
    sql_accuracy = round((valid_sql_count / total_cases) * 100, 2)
    exec_accuracy = round((exec_success_count / total_cases) * 100, 2)
    result_correctness_pct = round((correct_result_count / total_cases) * 100, 2)
    e2e_accuracy = round((end_to_end_success_count / total_cases) * 100, 2)
    validation_fail_rate = round(((total_cases - valid_sql_count) / total_cases) * 100, 2)
    retry_rate = round((retries_count / total_cases) * 100, 2)
    avg_sql_time = round(total_sql_exec_time / total_cases, 2)
    avg_workflow_time = round(total_workflow_time / total_cases, 2)

    summary = {
        "evaluation_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "llm_provider": settings.LLM_PROVIDER,
        "model_id": settings.BEDROCK_MODEL_ID if settings.LLM_PROVIDER.lower() == "bedrock" else "local_mock_engine",
        "total_test_cases": total_cases,
        "metrics": {
            "sql_validity_rate_pct": sql_accuracy,
            "sql_execution_accuracy_pct": exec_accuracy,
            "result_correctness_pct": result_correctness_pct,
            "end_to_end_workflow_accuracy_pct": e2e_accuracy,
            "validation_failure_rate_pct": validation_fail_rate,
            "agent_retry_rate_pct": retry_rate,
            "average_sql_execution_time_ms": avg_sql_time,
            "average_total_latency_ms": avg_workflow_time,
            "target_accuracy_pct": 85.0,
            "target_met": e2e_accuracy >= 85.0,
        },
        "details": results_detail,
    }

    # Print summary table
    table_data = [
        ["Total Test Cases", total_cases],
        ["SQL Validity Rate", f"{sql_accuracy}%"],
        ["SQL Execution Accuracy", f"{exec_accuracy}%"],
        ["Result Correctness Rate", f"{result_correctness_pct}%"],
        ["End-to-End Workflow Accuracy", f"{e2e_accuracy}%"],
        ["Validation Failure Rate", f"{validation_fail_rate}%"],
        ["Agent Retry Rate", f"{retry_rate}%"],
        ["Average SQL Exec Time", f"{avg_sql_time} ms"],
        ["Average Workflow Latency", f"{avg_workflow_time} ms"],
        ["Target (>= 85% Accuracy)", "PASSED" if e2e_accuracy >= 85.0 else "FAILED"],
    ]

    print("\n" + "=" * 55)
    print("           BENCHMARK EVALUATION REPORT           ")
    print("=" * 55)
    print(tabulate(table_data, headers=["Metric", "Measured Value"], tablefmt="grid"))

    # Save to JSON
    report_file = os.path.join(os.path.dirname(__file__), "benchmark_report.json")
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"\n[REPORT SAVED] Saved detailed benchmark report to: {report_file}")

    return summary


if __name__ == "__main__":
    run_benchmark()
