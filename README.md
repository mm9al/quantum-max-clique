# Solving CLIQUE using Quantum Computing

> **Course project notice.**  
> This repository contains a final project for the course **Quantum Computation and Information**.  
> The project was completed collaboratively with classmates. This GitHub copy is maintained for portfolio, reference, and reproducibility purposes.

## Project Overview

This project studies three quantum-computing approaches for solving graph clique-related problems:

1. **Grover Search**  
   Uses Grover-style amplitude amplification to search for a maximum clique on a local simulator.

2. **SAT / 3-SAT Oracle**  
   Encodes a Boolean satisfiability problem and solves it using Qiskit's Grover and `PhaseOracle` workflow.

3. **QAOA**  
   Converts the clique problem into a quadratic optimization problem and solves it using QAOA through `qiskit-optimization`.

The Grover and QAOA implementations use graph testcase files.  
The SAT implementation uses a DIMACS CNF file.

---

## Environment Setup

A virtual environment is recommended.

```bash
python3.9 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
```

If the repository contains a `requirements.txt`, install dependencies with:

```bash
pip install -r requirements.txt
```

Otherwise, install the required packages manually:

```bash
pip install qiskit qiskit-aer qiskit-optimization networkx numpy matplotlib pylatexenc
```

> Note: Some scripts use older Qiskit APIs such as `qiskit.algorithms`, `qiskit.utils`, and `PhaseOracle`. If the newest Qiskit version causes import errors, use a Python 3.9 environment and install versions compatible with these APIs.

---

# Running the Three Algorithms

## 1. Grover Search

Run the Grover implementation from the project root directory:

```bash
python3 Grover.py [input_file] [answer_file]
```

Example:

```bash
python3 Grover.py testcases/maximal_custom_testcases/[input_file] testcases/maximal_custom_testcases/[answer_file]
```

You may also specify the number of shots:

```bash
python3 Grover.py testcases/maximal_custom_testcases/[input_file] testcases/maximal_custom_testcases/[answer_file] --shots 4096
```

To print measurement counts:

```bash
python3 Grover.py testcases/maximal_custom_testcases/[input_file] testcases/maximal_custom_testcases/[answer_file] --shots 4096 --show-counts
```

The Grover implementation is intended for small simulator-based examples. It searches for maximum-clique states and validates the measured result against the largest cliques in the answer file.

---

## 2. SAT / 3-SAT Solver

The SAT implementation uses a DIMACS CNF file.

The current script reads the file:

```text
3sat3-5.cnf
```

Place the CNF file in the project root directory, then run:

```bash
python3 3_SAT_solver.py
```

Expected output includes:

- the CNF formula,
- Grover measurement results,
- the resulting assignment,
- the number of Grover iterations,
- high-probability measured states,
- the number of qubits used by the oracle.

---

## 3. QAOA Setup and Execution Guide

### Step 1: Navigate to the `QAOA/` Folder

Open a terminal and move to the `QAOA/` directory where the QAOA implementation is located:

```bash
cd QAOA/
```

### Step 2: Create a Virtual Environment

Ensure that `python3.9` is installed. Create an isolated Python environment to manage dependencies:

```bash
python3.9 -m venv .venv
```

### Step 3: Activate the Virtual Environment

Activate the environment to ensure all installations and executions are contained within it. For example, in **Linux/macOS**:

```bash
source .venv/bin/activate
```

### Step 4: Install Required Packages

Use `pip` to install all necessary dependencies from the `requirements.txt` file:

```bash
pip install -r requirements.txt
```

If `requirements.txt` is not available, install the required packages manually:

```bash
pip install qiskit qiskit-aer qiskit-optimization networkx numpy matplotlib pylatexenc
```

### Step 5: Run Test Cases and Validate Results

Use the `clique_QAOA.py` script to run test cases. Replace the placeholders `[inputfile]`, `[answerfile]`, and `[reps]` with your input data:

```bash
python3 clique_QAOA.py [inputfile] [answerfile] [reps]
```

where:

- **`[inputfile]`**: The path to the file containing the graph data.
- **`[answerfile]`**: The file containing the expected clique results.
- **`[reps]`**: The number of repetitions, or QAOA layers \(p\).

Since the QAOA script is executed inside the `QAOA/` directory, testcase paths should usually start with `../testcases/`.

Example:

```bash
python3 clique_QAOA.py ../testcases/maximal_custom_testcases/[input_file] ../testcases/maximal_custom_testcases/[answer_file] 1
```

The script prints the QAOA result, the NetworkX reference result, the found clique nodes, and whether the result is correct.

Example output format:

```text
Quantum result:  {0, 1, 2}
NetworkX result: [0, 1, 2]
Found Clique Nodes: 0 1 2
Result: Correct
```

### Step 6: Conducting Experiments

A script `run.sh` is provided to conduct experiments automatically.

The script tests selected files from:

```text
../testcases/maximal_normal_testcases/
```

It tries several QAOA repetition values:

```text
1, 2, 4, 6, 8, 10, 12, 16, 20, 24, 28, 32, 36, 40
```

For each testcase and repetition value, the script runs the QAOA solver multiple times and records whether the result is correct.

Before executing the script, make sure that execution permission is granted:

```bash
chmod +x run.sh
```

Then run:

```bash
./run.sh
```

The experiment results will be written to:

```text
results.txt
```

### Step 7: Deactivating the Virtual Environment

Once finished, deactivate the virtual environment to return to your default Python environment:

```bash
deactivate
```

---

## Testcases

### Input Format

The first line contains two integers:

```text
V E
```

where:

- `V` is the number of vertices in the graph.
- `E` is the number of edges in the graph.
- The vertices are numbered from `0` to `V - 1`.

The next `E` lines each contain two integers:

```text
v1 v2
```

indicating that there is an undirected edge between `v1` and `v2`.

### Output Format

The first line contains one integer `k`, indicating the number of cliques listed in the answer file.

The next `k` lines each represent a clique, with each line listing all vertices in that clique. The vertices within a line are ordered lexicographically, and the lines themselves are also ordered lexicographically.

### Sample Input/Output

**Input**

```text
6 7
0 1
1 2
0 2
3 4
4 5
3 5
1 4
```

This describes a graph with six vertices and seven edges. Vertices `0`, `1`, and `2` form a fully connected subgraph. Similarly, vertices `3`, `4`, and `5` form another fully connected subgraph. Additionally, there is an edge between vertices `1` and `4`.

**Output**

```text
3
0 1 2
1 4
3 4 5
```

This indicates that there are three maximal cliques:

```text
0 1 2
1 4
3 4 5
```

For maximal-clique testcases, the answer file may list all maximal cliques.  
For Grover and QAOA validation, the scripts compare the result against the largest listed cliques, because these implementations are used to solve the **Maximum Clique** problem.

---

## Testcase Directories

The `testcases/` directory contains both maximal-clique and k-clique testcases.

```text
testcases/
├── gen_k_clique.py
├── gen_k_clique.sh
├── gen_maximal.py
├── gen_maximal.sh
├── k_clique_all_connected_testcases/
├── k_clique_normal_testcases/
├── maximal_all_connected_testcases/
├── maximal_custom_testcases/
└── maximal_normal_testcases/
```

### Maximal-clique testcases

Use these folders for Grover and QAOA experiments:

```text
testcases/maximal_custom_testcases/
testcases/maximal_normal_testcases/
testcases/maximal_all_connected_testcases/
```

These testcases are suitable for algorithms that try to find the maximum clique.

### K-clique testcases

Use these folders for k-clique-style or decision-problem experiments:

```text
testcases/k_clique_normal_testcases/
testcases/k_clique_all_connected_testcases/
```

### Testcase Generators

The testcase folder also contains generator scripts:

```bash
cd testcases
chmod +x gen_k_clique.sh gen_maximal.sh
./gen_k_clique.sh
./gen_maximal.sh
```

---

## Example Workflow

A typical workflow is:

```bash
# 1. Activate environment
source .venv/bin/activate

# 2. Run Grover from the project root
python3 Grover.py testcases/maximal_custom_testcases/[input_file] testcases/maximal_custom_testcases/[answer_file]

# 3. Run SAT / 3-SAT from the project root
python3 3_SAT_solver.py

# 4. Run QAOA
cd QAOA
source .venv/bin/activate
python3 clique_QAOA.py ../testcases/maximal_custom_testcases/[input_file] ../testcases/maximal_custom_testcases/[answer_file] 1

# 5. Run QAOA experiments
chmod +x run.sh
./run.sh
```

Replace `[input_file]` and `[answer_file]` with the actual filenames inside the testcase folders.