"""VQE example — variational eigensolver convergence on QDevOps.

Submits a 2-qubit Ising-like Hamiltonian (H = Z0 + Z1 + Z0Z1) to the
simulator, runs COBYLA for a few iterations server-side, and scores
how close the final energy is to the analytic ground state.

Ground state for this Hamiltonian on 2 qubits has eigenvalue -1:
    |00> -> +3   |01> -> -1   |10> -> -1   |11> -> -1

So the optimiser is hunting for energy ≈ -1; a successful run scores
near 1.0 on `1 - |E - (-1)| / 1`. A run trapped at the +3 maximum
scores 0.0.
"""

from __future__ import annotations

import os
import sys
from typing import Any

from qdevops import APIError, Client

GROUND_TRUTH_ENERGY = -1.0
MIN_FIDELITY = 0.90


def vqe_fidelity(result: dict[str, Any]) -> float:
    energy = result.get("final_energy")
    if not isinstance(energy, (int, float)):
        raise ValueError(
            "vqe result is missing `final_energy` — server contract has drifted"
        )
    distance = abs(float(energy) - GROUND_TRUTH_ENERGY)
    score = 1.0 - distance / abs(GROUND_TRUTH_ENERGY)
    return max(0.0, min(1.0, score))


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        print(f"vqe-example: missing env var {name}", file=sys.stderr)
        sys.exit(2)
    return value


def main() -> int:
    project_id = int(required_env("QDEVOPS_PROJECT_ID"))
    client = Client(
        api_token=required_env("QDEVOPS_API_TOKEN"),
        base_url=os.environ.get("QDEVOPS_BASE_URL") or "https://qdevops.io",
    )
    iterations = int(os.environ.get("QDEVOPS_VQE_ITERATIONS", "6"))
    shots = int(os.environ.get("QDEVOPS_VQE_SHOTS", "256"))

    print(
        f"vqe-example: submitting vqe on simulator "
        f"(iterations={iterations}, shotsPerIteration={shots}, project={project_id})"
    )
    try:
        submission = client.submit_run(
            project_id=project_id,
            circuit="vqe",
            backend="simulator",
            params={
                "nQubits": 2,
                "iterations": iterations,
                "shotsPerIteration": shots,
            },
        )
    except APIError as exc:
        print(
            f"vqe-example: submit failed: HTTP {exc.status_code} — {exc.message}",
            file=sys.stderr,
        )
        return 1

    print(f"vqe-example: queued runId={submission.run_id} — waiting (up to 6 min)…")
    try:
        # VQE is iterative; per-iteration cost compounds. The
        # benchmarks/_common.py uses a 360s timeout for this exact
        # circuit shape — mirroring it here.
        full = client.wait_for_run(submission.run_id, timeout=360.0, poll_interval=3)
    except Exception as exc:
        print(f"vqe-example: wait failed: {exc}", file=sys.stderr)
        return 1

    if full.status != "succeeded" or full.result is None:
        reason = full.failure_reason or f"run terminated as {full.status}"
        print(f"vqe-example: run did not succeed — {reason}", file=sys.stderr)
        return 1

    fidelity = vqe_fidelity(full.result)
    energy = full.result.get("final_energy")
    print(f"vqe-example: final_energy = {energy:.4f} (ground truth: {GROUND_TRUTH_ENERGY})")
    print(f"vqe-example: fidelity     = {fidelity:.4f} (min: {MIN_FIDELITY})")
    print(f"vqe-example: duration     = {full.duration_ms} ms")

    if fidelity < MIN_FIDELITY:
        print(
            f"vqe-example: convergence {fidelity:.4f} < {MIN_FIDELITY} — "
            "increase QDEVOPS_VQE_ITERATIONS for deeper runs.",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
