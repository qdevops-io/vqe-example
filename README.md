# vqe-example

Variational quantum eigensolver convergence on
[QDevOps](https://qdevops.io). Submits a 2-qubit Ising-like
Hamiltonian, runs COBYLA on the server, and scores how close the
final energy is to the analytic ground state.

> Infrastructure trust comes from examples. If this repo's CI is green,
> the iterative/parameterised circuit pipeline works end-to-end —
> not just one-shot circuit families like Bell or GHZ.

## What it does

1. Submits the built-in `vqe` circuit to `simulator` with
   `params: {nQubits: 2, iterations: 6, shotsPerIteration: 256}`.
2. The worker runs COBYLA over the parameterised ansatz, evaluating
   the Hamiltonian `H = Z0 + Z1 + Z0Z1` at each iterate.
3. The SDK polls until the run finishes (~30–60 s on a warm simulator).
4. Scores `1 - |E - E_min| / |E_min|`, clamped to `[0, 1]`. Ground
   truth `E_min = -1` for this Hamiltonian. Anything ≥ 0.90 passes.

The Hamiltonian's four computational-basis energies are
`{|00>: +3, |01>: -1, |10>: -1, |11>: -1}`, so the minimum eigenvalue
the optimiser can reach is **-1, not -3** — a subtle off-by-one that
historically scored every successful VQE run as 0%.

## Run it

```bash
pip install -r requirements.txt

export QDEVOPS_API_TOKEN=qass_pat_...
export QDEVOPS_PROJECT_ID=42

python vqe.py
```

| Variable                    | Default                | Meaning                                                       |
| --------------------------- | ---------------------- | ------------------------------------------------------------- |
| `QDEVOPS_VQE_ITERATIONS`    | `6`                    | COBYLA iterations. More = better convergence, slower runs.     |
| `QDEVOPS_VQE_SHOTS`         | `256`                  | Shots per iterate. Higher = lower variance in energy estimate. |
| `QDEVOPS_BASE_URL`          | `https://qdevops.io`   | Override for self-hosted / staging deployments                |

Only the simulator is exercised by default — IBM and Braket take many
minutes per optimiser step and aren't a good fit for a fast CI signal.
(They work via the SDK, just edit `backend="simulator"` in `vqe.py`.)

## Expected output

```
vqe-example: submitting vqe on simulator (iterations=6, shotsPerIteration=256, project=42)
vqe-example: queued runId=123457 — waiting (up to 6 min)…
vqe-example: final_energy = -0.9531 (ground truth: -1.0)
vqe-example: fidelity     = 0.9531 (min: 0.90)
vqe-example: duration     = 42183 ms
```

## CI

`.github/workflows/run.yml` runs this on every push, every PR, and
weekly via cron. The job's `timeout-minutes` is bumped to **15** (vs.
10 for the one-shot examples) to give the optimiser headroom on cold
workers. Secrets needed:

- `QDEVOPS_API_TOKEN`
- `QDEVOPS_PROJECT_ID`

## See also

- [bell-example](https://github.com/qdevops-io/bell-example) — minimal entanglement
- [ghz-example](https://github.com/qdevops-io/ghz-example) — multi-qubit entanglement
- [compare-example](https://github.com/qdevops-io/compare-example) — side-by-side error mitigation
- [reproducibility-example](https://github.com/qdevops-io/reproducibility-example) — pinned environments
- [rerun-example](https://github.com/qdevops-io/rerun-example) — re-execute a previous run
- [qdevops-python-sdk](https://github.com/qdevops-io/qdevops-python-sdk) — the SDK itself

## License

Apache-2.0 — see [LICENSE](./LICENSE).
