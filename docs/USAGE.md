# DarwinCode Usage Guide

## Installation

### Prerequisites

- Python 3.10 or higher
- pip package manager

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd ast-breeder-lab
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### Running the Example Evolution

The simplest way to see DarwinCode in action:

```bash
python run.py
```

This runs an example evolution with a simple math program, demonstrating:
- Population creation from a seed genome
- Multiple generations of evolution
- Fitness evaluation and selection
- Mutation and variation
- Lineage tracking

### Command Line Options

```bash
python run.py --help

Options:
  --source, -s      Path to Python source file to evolve
  --generations, -g Maximum generations (default: 20)
  --population, -p  Population size (default: 15)
  --mutation-rate   Mutation rate 0.0-1.0 (default: 0.4)
  --target-fitness  Target fitness to stop evolution
  --log-level       DEBUG, INFO, WARNING, ERROR (default: INFO)
  --output-dir      Directory for output files (default: evolution_logs)
```

### Examples

```bash
# Run with more generations
python run.py --generations 100

# Run with larger population
python run.py --population 50

# Evolve custom code
python run.py --source my_program.py

# High mutation rate for exploration
python run.py --mutation-rate 0.7

# Stop when target fitness reached
python run.py --target-fitness 0.95
```

## Programmatic Usage

### Basic Evolution

```python
from darwincode import Genome, EvolutionLoop
from darwincode.evolution.loop import EvolutionConfig

# Define your seed program
source_code = '''
def add(a, b):
    return a + b

def multiply(x, y):
    return x * y
'''

# Create seed genome
seed = Genome(source_code=source_code)

# Define test cases for fitness evaluation
test_cases = [
    ("add", (2, 3), 5),       # (function_name, args, expected)
    ("add", (0, 0), 0),
    ("multiply", (4, 5), 20),
]

# Configure evolution
config = EvolutionConfig(
    population_size=20,
    max_generations=50,
    mutation_rate=0.3,
    elite_count=2,
    target_fitness=0.95
)

# Run evolution
loop = EvolutionLoop(config=config)
result = loop.evolve(seed, test_cases=test_cases)

# Access results
print(f"Best fitness: {result.best_genome.fitness_score}")
print(f"Generations: {result.generations_run}")
print(f"Best code:\n{result.best_genome.to_source()}")
```

### Working with Genomes

```python
from darwincode import Genome

# Create from source code
genome = Genome(source_code="def f(x): return x * 2")

# Create from file
genome = Genome.from_file("my_program.py")

# Get information
print(f"Complexity: {genome.get_complexity()} AST nodes")
print(f"Functions: {[f.name for f in genome.get_functions()]}")
print(f"Variables: {genome.get_variables()}")

# Clone for modification
child = genome.clone()
print(f"Parent: {child.parent_id}")
print(f"Generation: {child.generation}")

# Execute code
namespace = genome.execute()
result = namespace["f"](5)  # Returns 10
```

### Custom Fitness Evaluation

```python
from darwincode import FitnessEvaluator
from darwincode.fitness.metrics import TestPassMetric, ComplexityMetric

# Create evaluator with custom metrics
evaluator = FitnessEvaluator(
    metrics=[
        TestPassMetric(weight=1.0),
        ComplexityMetric(weight=0.5),
    ]
)

# Define test cases
test_cases = [
    lambda ns: ns["add"](1, 1) == 2,
    lambda ns: ns["add"](5, 5) == 10,
]

evaluator.set_context({"test_cases": test_cases})

# Evaluate a genome
score = evaluator.evaluate(genome)
details = evaluator.evaluate_detailed(genome)
```

### Custom Mutations

```python
from darwincode import MutationEngine
from darwincode.mutations.operators import (
    RenameVariableMutation,
    ConstantMutation,
)

# Create engine with specific operators
engine = MutationEngine(
    operators=[
        RenameVariableMutation(),
        ConstantMutation(),
    ],
    mutation_rate=0.5,
    max_mutations=2
)

# Mutate a genome
mutated, descriptions = engine.mutate(genome, force=True)
print(f"Applied mutations: {descriptions}")
```

### Selection Strategies

```python
from darwincode import SelectionEngine
from darwincode.selection.strategies import (
    TournamentSelection,
    RouletteSelection,
    ElitistSelection,
)

# Tournament selection (default)
engine = SelectionEngine(
    strategy=TournamentSelection(tournament_size=5),
    population_size=20,
    elite_count=2
)

# Roulette wheel selection
engine = SelectionEngine(
    strategy=RouletteSelection()
)

# Elitist with tournament remainder
engine = SelectionEngine(
    strategy=ElitistSelection(
        elite_count=5,
        remainder_strategy=TournamentSelection()
    )
)
```

### Tracking Lineage

```python
from darwincode.core.lineage import LineageTracker

# Create and use tracker
tracker = LineageTracker()

# Add genomes during evolution
tracker.add_genome("gen0_1", parent_id=None, generation=0, fitness_score=0.5)
tracker.add_genome("gen1_1", parent_id="gen0_1", generation=1, fitness_score=0.7)

# Query ancestry
ancestors = tracker.get_ancestors("gen1_1")
descendants = tracker.get_descendants("gen0_1")

# Get best in generation
best = tracker.get_best_in_generation(1)

# Print family tree
print(tracker.format_tree())
```

### Persistence

```python
from darwincode.evolution.persistence import SpecimenPersistence

# Setup persistence
persistence = SpecimenPersistence(
    base_dir="evolution_logs",
    run_id="experiment_001"
)

# Save genome
persistence.save_genome(genome)

# Save generation snapshot
persistence.save_generation(
    generation=5,
    population=population,
    stats={"avg_fitness": 0.7}
)

# Save final summary
persistence.save_evolution_summary(
    config={"population_size": 20},
    best_genome=best_genome,
    stats=final_stats,
    history=history
)

# Load genome
loaded = persistence.load_genome("abc123")
```

### Evolution Callbacks

```python
def on_generation(generation, population, stats):
    best = stats.get("best_fitness", 0)
    print(f"Gen {generation}: best={best:.4f}")
    
    # Save checkpoint
    if generation % 10 == 0:
        persistence.save_generation(generation, population, stats)

loop = EvolutionLoop(config=config)
loop.add_callback(on_generation)
result = loop.evolve(seed)
```

## Output Files

After evolution, check the output directory:

```
evolution_logs/
└── 20231215_143022/          # Run ID (timestamp)
    ├── genomes/
    │   ├── abc123.json       # Genome data
    │   ├── abc123.py         # Source code
    │   └── best_genome.json  # Best genome
    ├── generations/
    │   ├── gen_0001.json     # Generation snapshots
    │   └── gen_0002.json
    ├── lineage.json          # Full lineage data
    ├── lineage_tree.txt      # Visual tree
    └── summary.json          # Evolution summary
```

## Best Practices

### 1. Define Clear Test Cases

Good test cases are essential for meaningful fitness evaluation:

```python
# Good: Comprehensive test coverage
test_cases = [
    ("func", (0,), 0),           # Edge case: zero
    ("func", (-1,), -1),         # Edge case: negative
    ("func", (1,), 1),           # Base case
    ("func", (100,), 100),       # Larger values
]

# Bad: Incomplete coverage
test_cases = [
    ("func", (5,), 5),           # Only one case
]
```

### 2. Balance Exploration vs Exploitation

- Higher mutation rate → more exploration
- Lower mutation rate → more exploitation
- Adjust based on fitness landscape

```python
# Exploration phase
config = EvolutionConfig(mutation_rate=0.7, population_size=50)

# Refinement phase
config = EvolutionConfig(mutation_rate=0.1, population_size=20)
```

### 3. Use Elite Preservation

Keep top performers to prevent losing good solutions:

```python
config = EvolutionConfig(elite_count=3)  # Keep top 3
```

### 4. Set Stagnation Limits

Stop early if evolution isn't progressing:

```python
config = EvolutionConfig(stagnation_limit=15)  # Stop after 15 gens without improvement
```

### 5. Monitor Progress

Use callbacks and logs to track evolution:

```python
config = EvolutionConfig(log_level="DEBUG")
```

## Troubleshooting

### Evolution Stagnates Quickly

- Increase mutation rate
- Increase population size
- Add more mutation operators
- Reduce selection pressure

### Invalid Genomes

- Mutations are validated before acceptance
- Check that source code is syntactically correct
- Complex code may have fewer applicable mutations

### Slow Execution

- Reduce test case complexity
- Use parallel evaluation
- Reduce population size
- Set execution time limits

### Memory Issues

- Reduce population size
- Clear evaluation cache periodically
- Limit generation history retention
