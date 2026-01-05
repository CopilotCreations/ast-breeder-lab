"""
DarwinCode - Evolutionary Code Framework

Application entry point for running evolution experiments.
"""

import argparse
import logging
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from darwincode import Genome, EvolutionLoop
from darwincode.evolution import SpecimenPersistence
from darwincode.evolution.loop import EvolutionConfig


def setup_logging(log_level: str = "INFO", log_file: str = None) -> None:
    """Configure logging for the application.

    Sets up logging handlers for stdout and optionally a file. Creates
    the log file directory if it doesn't exist.

    Args:
        log_level: The logging level as a string (e.g., "DEBUG", "INFO",
            "WARNING", "ERROR"). Defaults to "INFO".
        log_file: Optional path to a log file. If provided, logs will be
            written to both stdout and this file.

    Returns:
        None
    """
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers
    )


def run_example_evolution() -> None:
    """Run an example evolution with the simple math program.

    Loads a seed genome from the examples directory (or creates one inline
    if the file doesn't exist), configures evolution parameters, and runs
    the evolutionary loop. Prints results including the best genome, fitness
    scores, and lineage tree.

    Returns:
        None
    """
    logger = logging.getLogger(__name__)
    
    # Load the example program
    example_path = os.path.join(os.path.dirname(__file__), "examples", "simple_math.py")
    
    if not os.path.exists(example_path):
        # Create inline if file doesn't exist
        seed_source = '''
def calculate(x, y):
    """A simple function that can be evolved."""
    result = x + y
    result = result * 2
    return result


def fibonacci(n):
    """Calculate fibonacci number."""
    if n <= 1:
        return n
    a = 0
    b = 1
    for i in range(2, n + 1):
        temp = a + b
        a = b
        b = temp
    return b
'''
        seed_genome = Genome(source_code=seed_source)
    else:
        seed_genome = Genome.from_file(example_path)
    
    logger.info("Loaded seed genome")
    logger.info(f"Genome ID: {seed_genome.genome_id}")
    logger.info(f"Complexity: {seed_genome.get_complexity()} AST nodes")
    
    # Define test cases for fitness evaluation
    test_cases = [
        # (function_name, args, expected_result)
        ("calculate", (2, 3), 10),
        ("calculate", (0, 0), 0),
        ("calculate", (5, 5), 20),
        ("fibonacci", (0,), 0),
        ("fibonacci", (1,), 1),
        ("fibonacci", (5,), 5),
        ("fibonacci", (10,), 55),
    ]
    
    # Configure evolution
    config = EvolutionConfig(
        population_size=15,
        max_generations=20,
        mutation_rate=0.4,
        elite_count=2,
        target_fitness=0.9,
        stagnation_limit=8,
        persist_best=True,
        log_level="INFO"
    )
    
    # Setup persistence
    persistence = SpecimenPersistence(base_dir="evolution_logs")
    
    # Create evolution loop
    evolution = EvolutionLoop(
        config=config,
        persistence=persistence
    )
    
    # Add progress callback
    def on_generation(gen, population, stats):
        """Log progress after each generation completes.

        Args:
            gen: The current generation number.
            population: The current population of genomes.
            stats: Dictionary containing generation statistics including
                "best_fitness".
        """
        best = stats.get("best_fitness", 0)
        logger.info(f"Generation {gen} complete - Best fitness: {best:.4f}")
    
    evolution.add_callback(on_generation)
    
    # Run evolution
    logger.info("=" * 60)
    logger.info("Starting DarwinCode Evolution")
    logger.info("=" * 60)
    
    result = evolution.evolve(
        seed_genome=seed_genome,
        test_cases=test_cases,
        benchmark_func="fibonacci"
    )
    
    # Print results
    print("\n" + "=" * 60)
    print("EVOLUTION COMPLETE")
    print("=" * 60)
    print(f"Generations run: {result.generations_run}")
    print(f"Total time: {result.total_time:.2f} seconds")
    print(f"Termination reason: {result.termination_reason}")
    print(f"Success: {result.success}")
    
    if result.best_genome:
        print(f"\nBest Genome: {result.best_genome.genome_id}")
        print(f"Fitness: {result.best_genome.fitness_score:.4f}")
        print(f"Generation: {result.best_genome.generation}")
        print(f"\nEvolved Code:")
        print("-" * 40)
        print(result.best_genome.to_source())
    
    # Print evolution history
    print("\n" + evolution.format_history_log())
    
    # Print lineage
    print("\nLINEAGE TREE:")
    print("-" * 40)
    print(evolution.get_lineage().format_tree())
    
    print(f"\nResults saved to: {persistence.get_run_dir()}")


def main():
    """Main entry point for the DarwinCode evolution framework.

    Parses command-line arguments and either runs the example evolution
    or evolves a custom source file based on the provided arguments.
    Configures logging, sets up persistence, and executes the evolution loop.

    Returns:
        None
    """
    parser = argparse.ArgumentParser(
        description="DarwinCode - Evolutionary Code Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py                    Run example evolution
  python run.py --generations 50   Run with 50 generations
  python run.py --population 30    Run with population of 30
  python run.py --source my_code.py  Evolve custom code
        """
    )
    
    parser.add_argument(
        "--source", "-s",
        help="Path to Python source file to evolve"
    )
    parser.add_argument(
        "--generations", "-g",
        type=int,
        default=20,
        help="Maximum generations to run (default: 20)"
    )
    parser.add_argument(
        "--population", "-p",
        type=int,
        default=15,
        help="Population size (default: 15)"
    )
    parser.add_argument(
        "--mutation-rate", "-m",
        type=float,
        default=0.4,
        help="Mutation rate 0.0-1.0 (default: 0.4)"
    )
    parser.add_argument(
        "--target-fitness", "-t",
        type=float,
        default=None,
        help="Target fitness to stop evolution (default: None)"
    )
    parser.add_argument(
        "--log-level", "-l",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)"
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="evolution_logs",
        help="Directory for output files (default: evolution_logs)"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    log_file = os.path.join(args.output_dir, "evolution.log")
    setup_logging(args.log_level, log_file)
    
    logger = logging.getLogger(__name__)
    
    if args.source:
        # Evolve custom source file
        if not os.path.exists(args.source):
            logger.error(f"Source file not found: {args.source}")
            sys.exit(1)
        
        seed_genome = Genome.from_file(args.source)
        
        config = EvolutionConfig(
            population_size=args.population,
            max_generations=args.generations,
            mutation_rate=args.mutation_rate,
            target_fitness=args.target_fitness,
            log_level=args.log_level
        )
        
        persistence = SpecimenPersistence(base_dir=args.output_dir)
        
        evolution = EvolutionLoop(config=config, persistence=persistence)
        
        result = evolution.evolve(seed_genome=seed_genome)
        
        print(f"\nEvolution complete!")
        print(f"Best fitness: {result.best_genome.fitness_score if result.best_genome else 'N/A'}")
        print(f"Results saved to: {persistence.get_run_dir()}")
    else:
        # Run example evolution
        run_example_evolution()


if __name__ == "__main__":
    main()
