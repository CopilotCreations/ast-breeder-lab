# DarwinCode Architecture

## Overview

DarwinCode is a Python framework that implements evolutionary algorithms to evolve Python code at the AST (Abstract Syntax Tree) level. The framework treats Python source code as "genetic material" that can mutate, reproduce, and be subject to natural selection based on fitness criteria.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        EvolutionLoop                             │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                   Evolution Controller                       │ │
│  │  • Orchestrates evolution process                           │ │
│  │  • Manages generations                                       │ │
│  │  • Tracks termination conditions                            │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                              │                                   │
│         ┌────────────────────┼────────────────────┐              │
│         ▼                    ▼                    ▼              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │ Mutation     │    │ Fitness      │    │ Selection    │       │
│  │ Engine       │    │ Evaluator    │    │ Engine       │       │
│  │              │    │              │    │              │       │
│  │ • Apply      │    │ • Test pass  │    │ • Tournament │       │
│  │   mutations  │    │ • Exec time  │    │ • Roulette   │       │
│  │ • Track      │    │ • Complexity │    │ • Rank       │       │
│  │   history    │    │ • Correctness│    │ • Elitist    │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│         │                    │                    │              │
│         └────────────────────┼────────────────────┘              │
│                              │                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                        Core                                  │ │
│  │  ┌────────────────┐         ┌────────────────┐              │ │
│  │  │    Genome      │         │ LineageTracker │              │ │
│  │  │                │         │                │              │ │
│  │  │ • AST tree     │◄───────►│ • Family tree  │              │ │
│  │  │ • Source code  │         │ • Statistics   │              │ │
│  │  │ • Fitness      │         │ • History      │              │ │
│  │  └────────────────┘         └────────────────┘              │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                              │                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    Persistence                               │ │
│  │  • Save/load genomes                                         │ │
│  │  • Generation snapshots                                      │ │
│  │  • Evolution summaries                                       │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Genome (`darwincode.core.genome`)

The `Genome` class is the fundamental unit of evolution. It encapsulates:

- **Source Code**: The original Python source as a string
- **AST Tree**: Parsed Abstract Syntax Tree representation
- **Metadata**: Fitness score, generation, parent ID, etc.

Key capabilities:
- Parse source code to AST
- Convert AST back to source
- Clone with mutation tracking
- Execute code and capture results
- Calculate complexity metrics

```python
genome = Genome(source_code="def add(a, b): return a + b")
genome.get_complexity()  # Number of AST nodes
genome.get_functions()   # List of function definitions
genome.is_valid()        # Check if code compiles
```

### 2. Lineage Tracker (`darwincode.core.lineage`)

Tracks the evolutionary history of genomes:

- Parent-child relationships
- Generation numbers
- Fitness progression
- Mutation history

```python
tracker = LineageTracker()
tracker.add_genome("child1", parent_id="parent1", generation=1)
tracker.get_ancestors("child1")  # Get parent chain
tracker.format_tree()  # Visualize genealogy
```

### 3. Mutation Engine (`darwincode.mutations.engine`)

Coordinates mutation operations on genomes. Supports multiple mutation operators:

| Operator | Description |
|----------|-------------|
| `RenameVariableMutation` | Renames variables throughout code |
| `ReplaceExpressionMutation` | Swaps binary operators |
| `SwapOperatorMutation` | Changes comparison/boolean operators |
| `ConstantMutation` | Modifies numeric constants |
| `InlineFunctionMutation` | Inlines simple function calls |
| `ExtractFunctionMutation` | Extracts expressions to functions |

```python
engine = MutationEngine(mutation_rate=0.3)
new_genome, mutations = engine.mutate(genome, force=True)
```

### 4. Fitness Evaluator (`darwincode.fitness.evaluator`)

Evaluates genome fitness using multiple weighted metrics:

| Metric | Weight | Description |
|--------|--------|-------------|
| `TestPassMetric` | 1.0 | Percentage of tests passed |
| `ExecutionTimeMetric` | 0.3 | Execution speed |
| `ComplexityMetric` | 0.2 | Code complexity penalty |

```python
evaluator = FitnessEvaluator()
evaluator.set_context({"test_cases": test_cases})
score = evaluator.evaluate(genome)  # Returns 0.0 to 1.0
```

### 5. Selection Engine (`darwincode.selection.engine`)

Manages population selection with pluggable strategies:

| Strategy | Description |
|----------|-------------|
| `TournamentSelection` | Random tournaments, best wins |
| `RouletteSelection` | Fitness-proportionate probability |
| `RankSelection` | Rank-based probability |
| `ElitistSelection` | Preserve top performers |
| `TruncationSelection` | Only top fraction eligible |

```python
engine = SelectionEngine(strategy=TournamentSelection(tournament_size=3))
survivors = engine.select_survivors(population)
```

### 6. Evolution Loop (`darwincode.evolution.loop`)

Orchestrates the complete evolutionary process:

```python
config = EvolutionConfig(
    population_size=20,
    max_generations=50,
    mutation_rate=0.3,
    target_fitness=0.95
)

loop = EvolutionLoop(config=config)
result = loop.evolve(seed_genome, test_cases=test_cases)
```

## Data Flow

```
┌──────────────┐
│ Seed Genome  │
└──────┬───────┘
       │
       ▼
┌──────────────────────┐
│ Create Population    │
│ (clone + mutate)     │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐
│ Evaluate Fitness     │◄────────────────────┐
│ (run tests, measure) │                     │
└──────┬───────────────┘                     │
       │                                     │
       ▼                                     │
┌──────────────────────┐                     │
│ Selection            │                     │
│ (cull weak, promote) │                     │
└──────┬───────────────┘                     │
       │                                     │
       ▼                                     │
┌──────────────────────┐                     │
│ Mutation             │                     │
│ (vary survivors)     │                     │
└──────┬───────────────┘                     │
       │                                     │
       ▼                                     │
┌──────────────────────┐    No              │
│ Termination?         │─────────────────────┘
│ (target/stagnation)  │
└──────┬───────────────┘
       │ Yes
       ▼
┌──────────────────────┐
│ Best Genome          │
└──────────────────────┘
```

## Extension Points

### Custom Mutation Operators

```python
class MyMutation(MutationOperator):
    name = "my_mutation"
    
    def can_apply(self, tree: ast.AST) -> bool:
        # Check if mutation is applicable
        return True
    
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        # Apply mutation and return (new_tree, description)
        return tree, "Applied my mutation"

engine.add_operator(MyMutation())
```

### Custom Fitness Metrics

```python
class MyMetric(FitnessMetric):
    name = "my_metric"
    weight = 0.5
    
    def evaluate(self, genome: Genome, context: dict) -> MetricResult:
        score = calculate_custom_score(genome)
        return MetricResult(
            name=self.name,
            score=score,
            weight=self.weight,
            raw_value={"custom": score}
        )

evaluator.add_metric(MyMetric())
```

### Custom Selection Strategies

```python
class MySelection(SelectionStrategy):
    name = "my_selection"
    
    def select(self, population: list[Genome], count: int) -> list[Genome]:
        # Implement selection logic
        return selected_genomes

engine.set_strategy(MySelection())
```

## File Structure

```
darwincode/
├── __init__.py          # Package exports
├── core/
│   ├── __init__.py
│   ├── genome.py        # Genome representation
│   └── lineage.py       # Lineage tracking
├── mutations/
│   ├── __init__.py
│   ├── engine.py        # Mutation coordination
│   └── operators.py     # Mutation operators
├── fitness/
│   ├── __init__.py
│   ├── evaluator.py     # Fitness evaluation
│   └── metrics.py       # Fitness metrics
├── selection/
│   ├── __init__.py
│   ├── engine.py        # Selection coordination
│   └── strategies.py    # Selection strategies
└── evolution/
    ├── __init__.py
    ├── loop.py          # Main evolution loop
    └── persistence.py   # Save/load operations
```

## Design Principles

1. **Modularity**: Each component is independently testable and replaceable
2. **Extensibility**: Easy to add new mutations, metrics, and strategies
3. **Immutability**: Genomes are cloned, not modified in place
4. **Traceability**: Complete lineage tracking for analysis
5. **Robustness**: Invalid mutations are detected and rejected
