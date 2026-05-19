"""
CHSH Inequality Violation Simulation using Qiskit
==================================================

Demonstrates that quantum entanglement produces correlations that violate
the CHSH inequality (|S| ≤ 2), achieving values up to 2√2 ≈ 2.828 — the
Tsirelson bound. This proves that no local hidden variable theory can
explain quantum correlations.

Theory
------
The CHSH parameter is:
    S = E(a,b) - E(a,b') + E(a',b) + E(a',b')

where E(x,y) is the correlation between Alice's measurement at angle x
and Bob's measurement at angle y.

Classical (local hidden variable) bound:  |S| ≤ 2
Quantum (Tsirelson) bound:               |S| ≤ 2√2 ≈ 2.828

Optimal measurement angles (for |Φ⁺⟩ Bell state):
    Alice:  a = 0,    a' = π/4      (0° and 45°)
    Bob:    b = π/8,  b' = 3π/8     (22.5° and 67.5°)
"""

import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


# ─── Configuration ────────────────────────────────────────────────────────────

SHOTS = 100_000  # Number of measurements per angle combination

# Optimal CHSH angles (radians)
ALICE_ANGLES = [0, np.pi / 4]             # a=0°, a'=45°
BOB_ANGLES = [np.pi / 8, 3 * np.pi / 8]  # b=22.5°, b'=67.5°


# ─── Quantum Circuit Construction ────────────────────────────────────────────

def create_bell_state() -> QuantumCircuit:
    """Create the Bell state |Φ⁺⟩ = (1/√2)(|00⟩ + |11⟩)."""
    qc = QuantumCircuit(2)
    qc.h(0)       # Hadamard on qubit 0: |0⟩ → (|0⟩+|1⟩)/√2
    qc.cx(0, 1)   # CNOT: entangles qubit 0 and qubit 1
    return qc


def add_measurement_rotations(
    qc: QuantumCircuit,
    alice_angle: float,
    bob_angle: float,
) -> QuantumCircuit:
    """
    Add rotations to measure in the bases defined by the given angles.

    Measuring qubit in a rotated basis {|+θ⟩, |-θ⟩} is equivalent to
    rotating by -θ around the Z-axis and then measuring in the Z basis.
    For CHSH, the measurement observable at angle θ is:
        M(θ) = cos(2θ)·Z + sin(2θ)·X

    This is implemented by rotating with Ry(-2θ) before measuring in Z.
    """
    circuit = qc.copy()
    circuit.ry(-2 * alice_angle, 0)
    circuit.ry(-2 * bob_angle, 1)
    circuit.measure_all()
    return circuit


# ─── Quantum CHSH Measurement ────────────────────────────────────────────────

def compute_correlation(counts: dict, shots: int) -> float:
    """
    Compute the correlation E(a,b) from measurement counts.

    E(a,b) = (N_same - N_different) / N_total

    where N_same counts outcomes where Alice and Bob got the same result
    (00 or 11) and N_different counts outcomes where they differed (01 or 10).
    """
    n_same = counts.get("00", 0) + counts.get("11", 0)
    n_diff = counts.get("01", 0) + counts.get("10", 0)
    return (n_same - n_diff) / shots


def run_quantum_chsh() -> dict:
    """
    Run the full quantum CHSH experiment.

    Returns a dictionary with:
        - correlations: dict of (i,j) -> E(a_i, b_j)
        - S: the CHSH parameter value
        - circuits: the quantum circuits used
    """
    simulator = AerSimulator()
    bell = create_bell_state()

    correlations = {}
    circuits = {}

    for i, a in enumerate(ALICE_ANGLES):
        for j, b in enumerate(BOB_ANGLES):
            circuit = add_measurement_rotations(bell, a, b)
            circuits[(i, j)] = circuit

            result = simulator.run(circuit, shots=SHOTS).result()
            counts = result.get_counts()
            correlations[(i, j)] = compute_correlation(counts, SHOTS)

    # S = E(a,b) - E(a,b') + E(a',b) + E(a',b')
    s_value = (
        correlations[(0, 0)]
        - correlations[(0, 1)]
        + correlations[(1, 0)]
        + correlations[(1, 1)]
    )

    return {"correlations": correlations, "S": s_value, "circuits": circuits}


# ─── Classical (Local Hidden Variable) Simulation ────────────────────────────

def run_classical_chsh(num_trials: int = 100_000) -> dict:
    """
    Simulate a classical local hidden variable model.

    In this model, each particle pair carries a hidden variable λ (a shared
    random angle). Alice and Bob's measurement outcomes are deterministically
    determined by their measurement angles and λ:

        A(a, λ) = +1 if cos(a - λ) ≥ 0, else -1
        B(b, λ) = +1 if cos(b - λ) ≥ 0, else -1

    This is one of the most generous classical strategies. It still cannot
    exceed |S| = 2.
    """
    rng = np.random.default_rng(42)
    lambdas = rng.uniform(0, 2 * np.pi, num_trials)

    correlations = {}

    for i, a in enumerate(ALICE_ANGLES):
        for j, b in enumerate(BOB_ANGLES):
            alice_outcomes = np.sign(np.cos(a - lambdas))
            bob_outcomes = np.sign(np.cos(b - lambdas))
            # Replace zeros (extremely rare) with +1
            alice_outcomes[alice_outcomes == 0] = 1
            bob_outcomes[bob_outcomes == 0] = 1
            correlations[(i, j)] = np.mean(alice_outcomes * bob_outcomes)

    s_value = (
        correlations[(0, 0)]
        - correlations[(0, 1)]
        + correlations[(1, 0)]
        + correlations[(1, 1)]
    )

    return {"correlations": correlations, "S": s_value}


# ─── Theoretical Predictions ─────────────────────────────────────────────────

def theoretical_quantum_chsh() -> dict:
    """Compute the exact theoretical quantum CHSH correlations."""
    correlations = {}
    for i, a in enumerate(ALICE_ANGLES):
        for j, b in enumerate(BOB_ANGLES):
            correlations[(i, j)] = np.cos(2 * (a - b))

    s_value = (
        correlations[(0, 0)]
        - correlations[(0, 1)]
        + correlations[(1, 0)]
        + correlations[(1, 1)]
    )

    return {"correlations": correlations, "S": s_value}


# ─── Display ─────────────────────────────────────────────────────────────────

def print_header(title: str) -> None:
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def print_correlations(
    correlations: dict,
    label: str,
) -> None:
    print(f"\n  {label} Correlations:")
    print(f"  {'─'*40}")
    names = [
        ((0, 0), "E(a, b) "),
        ((0, 1), "E(a, b')"),
        ((1, 0), "E(a',b) "),
        ((1, 1), "E(a',b')"),
    ]
    for key, name in names:
        print(f"    {name} = {correlations[key]:+.4f}")


def print_results(
    quantum_result: dict,
    classical_result: dict,
    theory: dict,
) -> None:
    classical_bound = 2.0
    tsirelson_bound = 2 * np.sqrt(2)

    # --- Measurement Angles ---
    print_header("CHSH Inequality Violation — Quantum vs Classical")

    print("\n  Measurement Angles:")
    print(f"  {'─'*40}")
    print(f"    Alice:  a  = {np.degrees(ALICE_ANGLES[0]):6.1f}°")
    print(f"            a' = {np.degrees(ALICE_ANGLES[1]):6.1f}°")
    print(f"    Bob:    b  = {np.degrees(BOB_ANGLES[0]):6.1f}°")
    print(f"            b' = {np.degrees(BOB_ANGLES[1]):6.1f}°")
    print(f"    Shots per setting: {SHOTS:,}")

    # --- Correlations ---
    print_correlations(theory["correlations"], "Theoretical (QM)")
    print_correlations(quantum_result["correlations"], "Simulated (Qiskit)")
    print_correlations(classical_result["correlations"], "Classical (LHV)")

    # --- CHSH Parameter ---
    print(f"\n  CHSH Parameter  S = E(a,b) - E(a,b') + E(a',b) + E(a',b')")
    print(f"  {'─'*50}")
    print(f"    Theoretical (QM):       S = {theory['S']:.4f}")
    print(f"    Simulated   (Qiskit):   S = {quantum_result['S']:.4f}")
    print(f"    Classical   (LHV):      S = {classical_result['S']:.4f}")

    # --- Bounds ---
    print(f"\n  Bounds:")
    print(f"  {'─'*50}")
    print(f"    Classical (CHSH):       |S| ≤ {classical_bound:.4f}")
    print(f"    Quantum (Tsirelson):    |S| ≤ {tsirelson_bound:.4f}")
    print(f"    Algebraic maximum:      |S| ≤ 4.0000")

    # --- Verdict ---
    print_header("Verdict")
    q_s = abs(quantum_result["S"])
    c_s = abs(classical_result["S"])

    if q_s > classical_bound:
        print(f"\n  ✓ Quantum S = {quantum_result['S']:.4f} VIOLATES the "
              f"classical bound of {classical_bound}")
        print(f"    → Local hidden variable theories CANNOT explain these "
              f"correlations")
        pct = (q_s - classical_bound) / classical_bound * 100
        print(f"    → Exceeds classical bound by {pct:.1f}%")
    else:
        print(f"\n  ✗ Quantum S = {quantum_result['S']:.4f} does not violate "
              f"(unexpected — increase shots)")

    if c_s <= classical_bound + 0.01:  # small tolerance for finite statistics
        print(f"\n  ✓ Classical S = {classical_result['S']:.4f} RESPECTS the "
              f"classical bound of {classical_bound}")
        print(f"    → Consistent with local hidden variable model")
    else:
        print(f"\n  ✗ Classical S = {classical_result['S']:.4f} exceeds bound "
              f"(unexpected)")

    # --- Comparison to Tsirelson bound ---
    deficit = tsirelson_bound - q_s
    print(f"\n  Distance from Tsirelson bound (2√2): {deficit:.4f}")
    print(f"  (Statistical noise; decreases with more shots)\n")


# ─── Circuit Visualization ───────────────────────────────────────────────────

def print_circuit_diagrams(circuits: dict) -> None:
    """Print the quantum circuits for one of the angle settings."""
    print_header("Example Quantum Circuit (a=0°, b=22.5°)")
    print()
    print(circuits[(0, 0)].draw(output="text"))
    print()


# ─── Main ────────────────────────────────────────────────────────────────────

def main() -> None:
    print("\nRunning quantum CHSH simulation with Qiskit...")
    print(f"  (Using {SHOTS:,} shots per measurement setting)\n")

    # Theoretical predictions
    theory = theoretical_quantum_chsh()

    # Quantum simulation
    quantum_result = run_quantum_chsh()

    # Classical simulation
    classical_result = run_classical_chsh()

    # Display results
    print_results(quantum_result, classical_result, theory)
    print_circuit_diagrams(quantum_result["circuits"])


if __name__ == "__main__":
    main()
