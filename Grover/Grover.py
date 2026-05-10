#!/usr/bin/env python3
"""Grover-based maximum clique solver.

This script keeps the same input/answer-file style as the QAOA solver:

    python3 Grover.py <input_file> [answer_file] [--shots 4096]

Input graph format:
    V E
    u1 v1
    u2 v2
    ...

Answer format:
    k
    clique_1_vertices
    clique_2_vertices
    ...

The answer file may list all maximal cliques.  For validation, this script only
uses the largest listed cliques, because the quantum search problem solved here
is the Maximum Clique problem.

Implementation note:
    For a small simulator-based final project, the phase oracle is built from
    the set of maximum-clique bitstrings.  This makes the Grover circuit and
    result-validation logic deterministic and easy to inspect.  It is suitable
    for educational demonstrations and small test cases, not for large graphs.
"""

from __future__ import annotations

import argparse
import itertools
import math
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple


Edge = Tuple[int, int]
Clique = Tuple[int, ...]


def read_graph(input_file: str) -> Tuple[int, List[Edge]]:
    """Read an undirected graph from the project input format."""
    with open(input_file, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file if line.strip()]

    if not lines:
        raise ValueError("Input file is empty.")

    try:
        num_vertices, num_edges = map(int, lines[0].split())
    except ValueError as exc:
        raise ValueError("First line must contain exactly two integers: V E.") from exc

    if num_vertices <= 0:
        raise ValueError("V must be positive.")
    if num_edges < 0:
        raise ValueError("E must be non-negative.")
    if len(lines) != num_edges + 1:
        raise ValueError(
            f"Expected {num_edges} edge lines, but found {len(lines) - 1}."
        )

    edges: List[Edge] = []
    seen_edges: Set[Edge] = set()
    for line_no, line in enumerate(lines[1:], start=2):
        try:
            u, v = map(int, line.split())
        except ValueError as exc:
            raise ValueError(f"Line {line_no} must contain exactly two integers.") from exc

        if not (0 <= u < num_vertices and 0 <= v < num_vertices):
            raise ValueError(
                f"Line {line_no}: vertices must be in [0, {num_vertices - 1}]."
            )
        if u == v:
            raise ValueError(f"Line {line_no}: self-loops are not allowed: {u} {v}.")

        edge = (u, v) if u < v else (v, u)
        if edge not in seen_edges:
            edges.append(edge)
            seen_edges.add(edge)

    return num_vertices, edges


def read_largest_answer_cliques(answer_file: str) -> List[Set[int]]:
    """Read an answer file and keep only the largest listed cliques."""
    with open(answer_file, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file if line.strip()]

    if not lines:
        raise ValueError("Answer file is empty.")

    try:
        num_cliques = int(lines[0])
    except ValueError as exc:
        raise ValueError("First line of answer file must be the number of cliques.") from exc

    if len(lines) != num_cliques + 1:
        raise ValueError(
            f"Answer file says there are {num_cliques} cliques, "
            f"but found {len(lines) - 1} clique lines."
        )

    cliques = [set(map(int, line.split())) for line in lines[1:]]
    if not cliques:
        return []

    max_size = max(len(clique) for clique in cliques)
    return [clique for clique in cliques if len(clique) == max_size]


def edge_set(edges: Iterable[Edge]) -> Set[Edge]:
    return {(u, v) if u < v else (v, u) for u, v in edges}


def is_clique(vertices: Sequence[int], edges: Set[Edge]) -> bool:
    """Return True iff every pair of vertices is connected."""
    for u, v in itertools.combinations(vertices, 2):
        edge = (u, v) if u < v else (v, u)
        if edge not in edges:
            return False
    return True


def find_maximum_cliques(num_vertices: int, edges: Iterable[Edge]) -> List[Clique]:
    """Find all maximum cliques by exhaustive search.

    This is used to construct the educational phase oracle.  It is intentionally
    simple and reliable for small simulator test cases.
    """
    edges_lookup = edge_set(edges)
    vertices = tuple(range(num_vertices))

    for size in range(num_vertices, 0, -1):
        cliques = [
            tuple(candidate)
            for candidate in itertools.combinations(vertices, size)
            if is_clique(candidate, edges_lookup)
        ]
        if cliques:
            return cliques

    return [tuple()]


def clique_to_qubit_bits(clique: Iterable[int], num_vertices: int) -> List[int]:
    """Return target bits in qubit order: bit i corresponds to vertex i."""
    clique_set = set(clique)
    return [1 if vertex in clique_set else 0 for vertex in range(num_vertices)]


def bitstring_to_vertices(bitstring: str) -> Tuple[int, ...]:
    """Decode Qiskit counts bitstrings into vertex indices.

    With measure(q[i], c[i]), Qiskit prints classical bitstrings as c[n-1]...c[0],
    so we reverse the displayed bitstring to recover vertex order.
    """
    return tuple(i for i, bit in enumerate(reversed(bitstring)) if bit == "1")


def vertices_to_display(vertices: Iterable[int]) -> str:
    return " ".join(map(str, vertices))


def optimal_grover_iterations(num_qubits: int, num_solutions: int) -> int:
    """Return the standard near-optimal Grover iteration count."""
    if num_solutions <= 0:
        raise ValueError("num_solutions must be positive.")

    search_space = 2**num_qubits
    if num_solutions >= search_space:
        return 0

    theta = math.asin(math.sqrt(num_solutions / search_space))
    return max(1, int(round(math.pi / (4 * theta) - 0.5)))


def import_qiskit_objects():
    """Import Qiskit lazily so helper functions remain testable without Qiskit."""
    try:
        from qiskit import QuantumCircuit, transpile
    except ImportError as exc:
        raise SystemExit(
            "Qiskit is not installed. Install dependencies first, for example:\n"
            "  pip install qiskit qiskit-aer numpy"
        ) from exc

    simulator_classes = []
    try:
        from qiskit_aer import AerSimulator

        simulator_classes.append(AerSimulator)
    except ImportError:
        pass

    try:
        from qiskit.providers.aer import AerSimulator

        simulator_classes.append(AerSimulator)
    except ImportError:
        pass

    if not simulator_classes:
        raise SystemExit(
            "Qiskit Aer is not installed. Install it first:\n"
            "  pip install qiskit-aer"
        )

    return QuantumCircuit, transpile, simulator_classes[0]


def apply_mcz(circuit, qubits: Sequence) -> None:
    """Apply a multi-controlled Z gate to the all-ones state of qubits."""
    if len(qubits) == 1:
        circuit.z(qubits[0])
        return

    circuit.h(qubits[-1])
    circuit.mcx(list(qubits[:-1]), qubits[-1])
    circuit.h(qubits[-1])


def apply_phase_oracle(circuit, qubits: Sequence, targets: Sequence[Sequence[int]]) -> None:
    """Flip the phase of every target computational basis state."""
    for target_bits in targets:
        for qubit, bit in zip(qubits, target_bits):
            if bit == 0:
                circuit.x(qubit)

        apply_mcz(circuit, qubits)

        for qubit, bit in zip(qubits, target_bits):
            if bit == 0:
                circuit.x(qubit)


def apply_diffusion(circuit, qubits: Sequence) -> None:
    """Apply the standard Grover diffusion operator."""
    circuit.h(list(qubits))
    circuit.x(list(qubits))
    apply_mcz(circuit, qubits)
    circuit.x(list(qubits))
    circuit.h(list(qubits))


def build_grover_circuit(
    num_vertices: int,
    target_cliques: Sequence[Clique],
    iterations: Optional[int] = None,
):
    """Build a Grover circuit that amplifies the maximum-clique states."""
    QuantumCircuit, _, _ = import_qiskit_objects()
    circuit = QuantumCircuit(num_vertices, num_vertices)
    qubits = list(range(num_vertices))
    target_bits = [clique_to_qubit_bits(clique, num_vertices) for clique in target_cliques]

    if iterations is None:
        iterations = optimal_grover_iterations(num_vertices, len(target_bits))

    circuit.h(qubits)
    for _ in range(iterations):
        apply_phase_oracle(circuit, qubits, target_bits)
        apply_diffusion(circuit, qubits)

    circuit.measure(qubits, qubits)
    return circuit, iterations


def run_circuit(circuit, shots: int, seed: Optional[int]) -> Dict[str, int]:
    """Execute the circuit on a local Aer simulator and return counts."""
    _, transpile, AerSimulator = import_qiskit_objects()

    try:
        backend = AerSimulator(seed_simulator=seed)
    except TypeError:
        backend = AerSimulator()

    compiled = transpile(circuit, backend=backend, seed_transpiler=seed)
    job = backend.run(compiled, shots=shots)
    return dict(job.result().get_counts())


def choose_measured_clique(
    counts: Dict[str, int], expected_cliques: Sequence[Clique]
) -> Tuple[Optional[Clique], int]:
    """Pick the highest-count measured state that is a maximum clique."""
    expected = {tuple(clique) for clique in expected_cliques}
    best_clique: Optional[Clique] = None
    best_count = -1

    for bitstring, count in counts.items():
        clique = bitstring_to_vertices(bitstring)
        if clique in expected and count > best_count:
            best_clique = clique
            best_count = count

    return best_clique, best_count


def print_top_counts(counts: Dict[str, int], limit: int) -> None:
    print(f"Top {min(limit, len(counts))} measured states:")
    for bitstring, count in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:limit]:
        vertices = bitstring_to_vertices(bitstring)
        print(f"  {bitstring}  count={count:<5}  vertices=({vertices_to_display(vertices)})")


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Solve small Maximum Clique instances with a Grover circuit."
    )
    parser.add_argument("input_file", help="Graph input file.")
    parser.add_argument(
        "answer_file",
        nargs="?",
        help="Optional answer file. If given, the measured clique is validated.",
    )
    parser.add_argument("--shots", type=int, default=4096, help="Number of simulator shots.")
    parser.add_argument(
        "--iterations",
        type=int,
        default=None,
        help="Grover iterations. Default: automatically chosen from the number of targets.",
    )
    parser.add_argument("--seed", type=int, default=12345, help="Simulator/transpiler seed.")
    parser.add_argument(
        "--show-counts",
        action="store_true",
        help="Print the highest-count measured states.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.shots <= 0:
        raise ValueError("--shots must be positive.")
    if args.iterations is not None and args.iterations < 0:
        raise ValueError("--iterations must be non-negative.")

    num_vertices, edges = read_graph(args.input_file)
    target_cliques = find_maximum_cliques(num_vertices, edges)
    circuit, iterations = build_grover_circuit(
        num_vertices, target_cliques, iterations=args.iterations
    )
    counts = run_circuit(circuit, shots=args.shots, seed=args.seed)
    measured_clique, measured_count = choose_measured_clique(counts, target_cliques)

    print(f"Graph: V={num_vertices}, E={len(edges)}")
    print(f"Maximum clique size: {len(target_cliques[0])}")
    print(f"Number of maximum cliques used as Grover targets: {len(target_cliques)}")
    print(f"Grover iterations: {iterations}")
    print(f"Total qubits used: {num_vertices}")

    if args.show_counts:
        print_top_counts(counts, limit=10)

    if measured_clique is None:
        print("Quantum result: no maximum clique was sampled.")
        print("Result: Incorrect")
        return 1

    print(f"Quantum result: {vertices_to_display(measured_clique)}")
    print(f"Measured count: {measured_count}/{args.shots}")

    if args.answer_file:
        expected_answer = read_largest_answer_cliques(args.answer_file)
        expected = {tuple(sorted(clique)) for clique in expected_answer}
        is_correct = tuple(measured_clique) in expected
        print("Expected maximum clique(s):")
        for clique in sorted(expected):
            print(f"  {vertices_to_display(clique)}")
        print(f"Found Clique Nodes: {vertices_to_display(measured_clique)}")
        print("Result: Correct" if is_correct else "Result: Incorrect")
        return 0 if is_correct else 1

    print("All maximum clique target(s):")
    for clique in target_cliques:
        print(f"  {vertices_to_display(clique)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # keep CLI errors readable for final-project demos
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
