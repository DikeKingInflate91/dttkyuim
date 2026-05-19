# Quantum Entanglement & CHSH Inequality Violation

## Quantum Entanglement

Quantum entanglement is one of the most profound and counterintuitive phenomena in
quantum mechanics. When two or more particles become entangled, they form a single
quantum system whose state cannot be described independently of the others — even when
separated by arbitrary distances.

### How Entanglement Arises

Entanglement occurs when particles interact in a way that the quantum state of each
particle becomes correlated with the others. Consider two qubits prepared in the
**Bell state** (also called an EPR pair):

```
|Φ⁺⟩ = (1/√2)(|00⟩ + |11⟩)
```

This state means:
- There is a 50% probability of measuring both qubits as `|0⟩`
- There is a 50% probability of measuring both qubits as `|1⟩`
- There is **zero** probability of measuring one as `|0⟩` and the other as `|1⟩`

Crucially, **neither qubit has a definite state on its own**. The state of each qubit is
fundamentally undefined until measured — but once one is measured, the other's state is
instantly determined, regardless of the distance between them.

### The EPR Paradox

In 1935, Einstein, Podolsky, and Rosen (EPR) argued that quantum mechanics must be
incomplete. Their reasoning:

1. If measuring qubit A instantly determines qubit B's state, then either:
   - Information travels faster than light (violating special relativity), or
   - Qubit B's outcome was **predetermined** by some hidden variable

2. Since faster-than-light communication seemed absurd, EPR concluded there must be
   **local hidden variables** — pre-existing properties that determine measurement
   outcomes, which quantum mechanics simply fails to describe.

This was the state of debate for nearly 30 years — until John Bell changed everything.

---

## Bell's Theorem

In 1964, John Stewart Bell proved a remarkable theorem: **no theory of local hidden
variables can reproduce all the predictions of quantum mechanics.**

### The Setup

Consider an entangled pair shared between two experimenters, Alice and Bob:

- Alice chooses to measure along one of two directions: **a** or **a'**
- Bob chooses to measure along one of two directions: **b** or **b'**
- Each measurement yields +1 or -1

### The CHSH Inequality

Clauser, Horne, Shimony, and Holt (1969) formulated a concrete, experimentally testable
version of Bell's inequality. Define the **CHSH parameter**:

```
S = E(a,b) - E(a,b') + E(a',b) + E(a',b')
```

where `E(x,y)` is the correlation between Alice's measurement along direction `x` and
Bob's along direction `y`:

```
E(x,y) = P(same|x,y) - P(different|x,y)
```

### The Classical Bound

**If local hidden variables govern the system**, then regardless of what hidden variables
exist and what strategies they encode:

```
|S| ≤ 2    (Classical / Local Hidden Variable bound)
```

This is the CHSH inequality. It must hold for ANY local realistic theory — no matter how
clever the hidden variable scheme.

**Proof sketch**: In a local hidden variable model, each particle carries predetermined
answers. For any given hidden state λ, Alice's result `A(a,λ)` depends only on her
setting and λ (locality), and similarly `B(b,λ)` for Bob. One can show algebraically
that for each λ:

```
A(a,λ)·B(b,λ) - A(a,λ)·B(b',λ) + A(a',λ)·B(b,λ) + A(a',λ)·B(b',λ) ∈ {-2, +2}
```

Since each term is ±1, and A(a,λ) is common to the first two terms, we can factor:

```
A(a,λ)[B(b,λ) - B(b',λ)] + A(a',λ)[B(b,λ) + B(b',λ)]
```

Since B(b,λ) and B(b',λ) are each ±1, one of the bracketed terms is 0 and the other
is ±2, making the whole expression ±2. Averaging over λ gives |S| ≤ 2.

### The Quantum Violation

Quantum mechanics predicts that with the **optimal measurement angles**:

- Alice: a = 0°, a' = 45°
- Bob: b = 22.5°, b' = -22.5° (equivalently 337.5°)

The quantum correlation for the singlet/Bell state when measuring at angles θ_A and θ_B
is:

```
E(θ_A, θ_B) = cos(2(θ_A - θ_B))    [for |Φ⁺⟩ state]
```

Plugging in:
```
E(a,b)   = cos(2 × (-22.5°)) = cos(-45°)  =  1/√2
E(a,b')  = cos(2 × (22.5°))  = cos(45°)   =  1/√2  → but subtracted
E(a',b)  = cos(2 × (22.5°))  = cos(45°)   =  1/√2
E(a',b') = cos(2 × (67.5°))  = cos(135°)  = -1/√2

S = 1/√2 - 1/√2 + 1/√2 + (-(-1/√2))
  Wait — let's be careful with the sign convention...
```

Actually, using the standard CHSH form `S = E(a,b) - E(a,b') + E(a',b) + E(a',b')`:

```
S = cos(-45°) - cos(45°) + cos(45°) + cos(135°)
```

Hmm, let me use the more standard derivation. For the Bell state |Φ⁺⟩, the correlation
when Alice measures at angle α and Bob at angle β is:

```
E(α, β) = cos(2(α - β))
```

With optimal angles α₁=0, α₂=π/4, β₁=π/8, β₂=-π/8 (i.e., 0°, 45°, 22.5°, -22.5°):

```
E(α₁,β₁) = cos(2(0 - π/8))     = cos(-π/4)  = 1/√2 ≈ 0.707
E(α₁,β₂) = cos(2(0 - (-π/8)))  = cos(π/4)   = 1/√2 ≈ 0.707
E(α₂,β₁) = cos(2(π/4 - π/8))   = cos(π/4)   = 1/√2 ≈ 0.707
E(α₂,β₂) = cos(2(π/4 - (-π/8)))= cos(3π/4)  = -1/√2 ≈ -0.707

S = E(α₁,β₁) - E(α₁,β₂) + E(α₂,β₁) + E(α₂,β₂)
  = 1/√2 - 1/√2 + 1/√2 + (-1/√2)
  = 0  ???
```

That can't be right. The issue is in the sign convention. The standard CHSH uses:

```
S = E(a,b) - E(a,b') + E(a',b) + E(a',b')
```

Let me recalculate with the correct angles. The key is that the angles must be chosen
so that three of the correlations are positive and large, while the fourth (the
subtracted one) is negative and large. The optimal choice is:

- α₁ = 0, α₂ = π/4 (Alice's two measurement angles)
- β₁ = π/8, β₂ = 3π/8 (Bob's two measurement angles)

```
E(α₁,β₁) = cos(2(0 - π/8))      = cos(-π/4)  =  1/√2
E(α₁,β₂) = cos(2(0 - 3π/8))     = cos(-3π/4) = -1/√2
E(α₂,β₁) = cos(2(π/4 - π/8))    = cos(π/4)   =  1/√2
E(α₂,β₂) = cos(2(π/4 - 3π/8))   = cos(-π/4)  =  1/√2

S = E(α₁,β₁) - E(α₁,β₂) + E(α₂,β₁) + E(α₂,β₂)
  = 1/√2 - (-1/√2) + 1/√2 + 1/√2
  = 1/√2 + 1/√2 + 1/√2 + 1/√2
  = 4/√2
  = 2√2 ≈ 2.828
```

This is the **Tsirelson bound** — the maximum CHSH value achievable by quantum mechanics.

### Why This Matters

```
|S| ≤ 2          Local hidden variable theories (classical bound)
|S| ≤ 2√2 ≈ 2.83  Quantum mechanics (Tsirelson bound)
|S| ≤ 4          Algebraic maximum (PR boxes, not physical)
```

Since 2√2 > 2, **quantum mechanics violates the CHSH inequality**. This means:

1. **Local hidden variables cannot explain quantum correlations.** No pre-programmed
   strategy can achieve S > 2.
2. **Nature is fundamentally non-local** (in the sense of Bell non-locality — though
   this cannot be used for faster-than-light communication).
3. **Quantum randomness is irreducible** — it cannot be explained as ignorance of
   deeper deterministic variables.

This has been confirmed in numerous experiments, most notably the loophole-free tests
by Hensen et al. (2015), Giustina et al. (2015), and Shalm et al. (2015), which
earned the 2022 Nobel Prize in Physics for Aspect, Clauser, and Zeilinger.

---

## Running the Simulation

### Prerequisites

```bash
pip install qiskit qiskit-aer numpy
```

### Usage

```bash
python chsh_simulation.py
```

The simulation:
1. Creates Bell state |Φ⁺⟩ = (1/√2)(|00⟩ + |11⟩)
2. Measures at optimal CHSH angles for all four (Alice, Bob) setting combinations
3. Computes correlations E(a,b) from measurement statistics
4. Calculates the CHSH parameter S and compares to classical bound (2) and Tsirelson bound (2√2)
5. Runs a classical local hidden variable simulation for comparison

### Expected Output

- **Quantum S ≈ 2.83** (approaching 2√2, the Tsirelson bound)
- **Classical S ≤ 2.00** (respecting the CHSH inequality)
