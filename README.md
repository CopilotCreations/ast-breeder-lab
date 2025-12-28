# DarwinCode

**Evolutionary Code Framework - Where Code Evolves Through Mutation and Selection**

DarwinCode is a Python 3.11+ framework that implements evolutionary algorithms to evolve Python code at the AST (Abstract Syntax Tree) level. Programs can reproduce, mutate, and undergo natural selection based on fitness criteria.

## Features

- 🧬 **AST-Based Evolution**: Code is represented as Abstract Syntax Trees, enabling sophisticated mutations
- 🔄 **Multiple Mutation Operators**: Variable renaming, expression replacement, function inlining, and more
- 📊 **Flexible Fitness Evaluation**: Test pass rate, execution time, complexity metrics
- 🎯 **Selection Strategies**: Tournament, roulette wheel, rank-based, and elitist selection
- 📜 **Lineage Tracking**: Complete evolutionary history and genealogy
- 💾 **Persistence**: Save and load genomes, generations, and evolution summaries

## Quick Start

### Installation

```bash
git clone <repository-url>
cd ast-breeder-lab
pip install -r requirements.txt
```

### Run Example Evolution

```bash
python run.py
```

### Basic Usage

```python
from darwincode import Genome, EvolutionLoop
from darwincode.evolution.loop import EvolutionConfig

# Define seed program
seed = Genome(source_code='''
def add(a, b):
    return a + b
''')

# Define test cases
test_cases = [
    ("add", (2, 3), 5),
    ("add", (0, 0), 0),
]

# Configure and run evolution
config = EvolutionConfig(population_size=20, max_generations=50)
loop = EvolutionLoop(config=config)
result = loop.evolve(seed, test_cases=test_cases)

print(f"Best fitness: {result.best_genome.fitness_score}")
```

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md) - System design and components
- [Usage Guide](docs/USAGE.md) - Detailed usage instructions
- [Improvement Suggestions](docs/SUGGESTIONS.md) - Future enhancements

## Project Structure

```
ast-breeder-lab/
├── run.py                 # Application entry point
├── requirements.txt       # Python dependencies
├── src/darwincode/        # Main source code
│   ├── core/              # Genome and lineage
│   ├── mutations/         # Mutation operators
│   ├── fitness/           # Fitness evaluation
│   ├── selection/         # Selection strategies
│   └── evolution/         # Evolution loop
├── tests/                 # Unit tests
├── examples/              # Example programs
├── docs/                  # Documentation
└── .github/workflows/     # CI/CD pipeline
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src/darwincode --cov-report=html
```

## How It Works

1. **Genome Representation**: Python code is parsed into an AST
2. **Population Creation**: Seed genome is cloned and mutated to create initial population
3. **Fitness Evaluation**: Each genome is tested against defined test cases
4. **Selection**: Fittest genomes are selected for reproduction
5. **Mutation**: Selected genomes are mutated to create new variations
6. **Iteration**: Process repeats until termination criteria are met

## Mutation Operators

| Operator | Description |
|----------|-------------|
| Rename Variable | Renames variables throughout code |
| Replace Expression | Swaps binary operators (+, -, *, /) |
| Swap Operator | Changes comparison operators (<, >, ==) |
| Constant Mutation | Modifies numeric constants |
| Inline Function | Inlines simple function calls |
| Extract Function | Extracts expressions to new functions |

## Configuration

```python
config = EvolutionConfig(
    population_size=20,      # Number of genomes per generation
    max_generations=50,      # Maximum evolution cycles
    mutation_rate=0.3,       # Probability of mutation
    elite_count=2,           # Top genomes to preserve
    target_fitness=0.95,     # Stop when reached
    stagnation_limit=10,     # Stop if no improvement
)
```

## License

MIT License

## Contributing

Contributions are welcome! Please read the documentation and submit pull requests.
