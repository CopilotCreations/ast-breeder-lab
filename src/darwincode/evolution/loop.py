"""
Main evolution loop for running genetic programming.

The EvolutionLoop orchestrates the entire evolutionary process,
coordinating mutation, fitness evaluation, and selection across
multiple generations.
"""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Optional

from darwincode.core.genome import Genome
from darwincode.core.lineage import LineageTracker
from darwincode.mutations.engine import MutationEngine
from darwincode.fitness.evaluator import FitnessEvaluator
from darwincode.selection.engine import SelectionEngine
from darwincode.evolution.persistence import SpecimenPersistence

logger = logging.getLogger(__name__)


@dataclass
class EvolutionConfig:
    """Configuration for evolution runs."""
    population_size: int = 20
    max_generations: int = 50
    mutation_rate: float = 0.3
    elite_count: int = 2
    target_fitness: Optional[float] = None
    stagnation_limit: int = 10
    persist_best: bool = True
    persist_all_generations: bool = False
    log_level: str = "INFO"


@dataclass
class EvolutionResult:
    """Result of an evolution run."""
    best_genome: Genome
    final_population: list[Genome]
    generations_run: int
    total_time: float
    history: list[dict]
    success: bool
    termination_reason: str


class EvolutionLoop:
    """
    Orchestrates the evolutionary process.
    
    Coordinates mutation, fitness evaluation, and selection
    to evolve programs across multiple generations.
    """
    
    def __init__(
        self,
        config: Optional[EvolutionConfig] = None,
        mutation_engine: Optional[MutationEngine] = None,
        fitness_evaluator: Optional[FitnessEvaluator] = None,
        selection_engine: Optional[SelectionEngine] = None,
        persistence: Optional[SpecimenPersistence] = None
    ):
        """
        Initialize the evolution loop.
        
        Args:
            config: Evolution configuration
            mutation_engine: Engine for mutations
            fitness_evaluator: Evaluator for fitness
            selection_engine: Engine for selection
            persistence: Persistence layer for saving specimens
        """
        self.config = config or EvolutionConfig()
        self.lineage_tracker = LineageTracker()
        
        self.mutation_engine = mutation_engine or MutationEngine(
            mutation_rate=self.config.mutation_rate
        )
        
        self.fitness_evaluator = fitness_evaluator or FitnessEvaluator()
        
        self.selection_engine = selection_engine or SelectionEngine(
            population_size=self.config.population_size,
            elite_count=self.config.elite_count,
            lineage_tracker=self.lineage_tracker
        )
        
        self.persistence = persistence
        
        self._history: list[dict] = []
        self._callbacks: list[Callable] = []
        self._best_ever: Optional[Genome] = None
        self._stagnation_counter = 0
    
    def add_callback(self, callback: Callable[[int, list[Genome], dict], None]) -> None:
        """
        Add a callback to be called after each generation.
        
        Callback receives: (generation, population, stats)
        """
        self._callbacks.append(callback)
    
    def _invoke_callbacks(self, generation: int, population: list[Genome], stats: dict) -> None:
        """Invoke all registered callbacks.

        Args:
            generation: The current generation number.
            population: The current population of genomes.
            stats: Statistics dictionary for the current generation.
        """
        for callback in self._callbacks:
            try:
                callback(generation, population, stats)
            except Exception as e:
                logger.warning(f"Callback error: {e}")
    
    def create_initial_population(
        self, 
        seed_genome: Genome,
        size: Optional[int] = None
    ) -> list[Genome]:
        """
        Create an initial population from a seed genome.
        
        Args:
            seed_genome: The original genome to evolve from
            size: Population size (uses config if None)
            
        Returns:
            List of genomes forming the initial population
        """
        size = size or self.config.population_size
        population = [seed_genome]
        
        # Add seed to lineage
        self.lineage_tracker.add_genome(
            genome_id=seed_genome.genome_id,
            parent_id=None,
            generation=0,
            fitness_score=seed_genome.fitness_score
        )
        
        # Create variations through mutation
        while len(population) < size:
            parent = population[len(population) % len(population)]
            child, mutations = self.mutation_engine.mutate(parent, force=True)
            
            # Ensure valid genome
            if child.is_valid():
                population.append(child)
                
                # Track lineage
                mutation_desc = ", ".join(mutations) if mutations else "clone"
                self.lineage_tracker.add_genome(
                    genome_id=child.genome_id,
                    parent_id=parent.genome_id,
                    generation=0,
                    mutation_type=mutation_desc
                )
        
        return population
    
    def run_generation(
        self, 
        population: list[Genome],
        generation: int
    ) -> tuple[list[Genome], dict]:
        """
        Run a single generation of evolution.
        
        Args:
            population: Current population
            generation: Generation number
            
        Returns:
            Tuple of (new_population, generation_stats)
        """
        gen_start = time.perf_counter()
        
        # Evaluate fitness
        self.fitness_evaluator.evaluate_population(population)
        
        # Get statistics
        fitness_stats = self.fitness_evaluator.get_statistics(population)
        
        # Apply selection pressure
        survivors, selection_stats = self.selection_engine.apply_selection_pressure(
            population, generation
        )
        
        # Apply mutations to create next generation
        new_population, mutation_stats = self.mutation_engine.mutate_population(
            survivors, 
            elite_count=self.config.elite_count
        )
        
        # Track lineage for new genomes
        for genome in new_population:
            if self.lineage_tracker.get_node(genome.genome_id) is None:
                mutations = genome.metadata.get("mutations", [])
                mutation_desc = ", ".join(mutations) if mutations else None
                self.lineage_tracker.add_genome(
                    genome_id=genome.genome_id,
                    parent_id=genome.parent_id,
                    generation=genome.generation,
                    mutation_type=mutation_desc
                )
        
        gen_time = time.perf_counter() - gen_start
        
        # Compile statistics
        best = self.selection_engine.get_best_genome(population)
        stats = {
            "generation": generation,
            "time": gen_time,
            "fitness": fitness_stats,
            "selection": selection_stats,
            "mutations": mutation_stats,
            "best_fitness": best.fitness_score if best else None,
            "best_id": best.genome_id if best else None,
            "population_size": len(new_population)
        }
        
        self._history.append(stats)
        
        # Check for improvement
        if best and (self._best_ever is None or 
                     (best.fitness_score or 0) > (self._best_ever.fitness_score or 0)):
            self._best_ever = best
            self._stagnation_counter = 0
        else:
            self._stagnation_counter += 1
        
        # Persist if configured
        if self.persistence:
            if self.config.persist_best and best:
                self.persistence.save_genome(best)
            if self.config.persist_all_generations:
                self.persistence.save_generation(generation, population, stats)
        
        return new_population, stats
    
    def evolve(
        self,
        seed_genome: Genome,
        test_cases: Optional[list] = None,
        benchmark_func: Optional[str] = None
    ) -> EvolutionResult:
        """
        Run the full evolution process.
        
        Args:
            seed_genome: Initial genome to evolve from
            test_cases: Test cases for fitness evaluation
            benchmark_func: Function name for performance benchmarking
            
        Returns:
            EvolutionResult with evolution outcomes
        """
        start_time = time.perf_counter()
        
        # Setup logging
        logging.basicConfig(level=getattr(logging, self.config.log_level))
        
        # Configure fitness evaluator
        if test_cases:
            self.fitness_evaluator.update_context(test_cases=test_cases)
        if benchmark_func:
            self.fitness_evaluator.update_context(benchmark_func=benchmark_func)
        
        logger.info(f"Starting evolution with population size {self.config.population_size}")
        logger.info(f"Seed genome: {seed_genome.genome_id}")
        
        # Create initial population
        population = self.create_initial_population(seed_genome)
        logger.info(f"Created initial population of {len(population)} genomes")
        
        # Evaluate initial population
        self.fitness_evaluator.evaluate_population(population)
        initial_best = self.selection_engine.get_best_genome(population)
        self._best_ever = initial_best
        
        logger.info(f"Initial best fitness: {initial_best.fitness_score if initial_best else 'N/A'}")
        
        termination_reason = "max_generations_reached"
        
        # Evolution loop
        for generation in range(1, self.config.max_generations + 1):
            population, stats = self.run_generation(population, generation)
            
            # Log progress
            best_fitness = stats.get("best_fitness", 0)
            avg_fitness = stats['fitness']['mean'] if stats['fitness']['mean'] else 0
            logger.info(
                f"Generation {generation}: "
                f"best_fitness={best_fitness:.4f}, "
                f"avg_fitness={avg_fitness:.4f}, "
                f"mutations={stats['mutations']['total_mutations']}"
            )
            
            # Invoke callbacks
            self._invoke_callbacks(generation, population, stats)
            
            # Check termination conditions
            if self.config.target_fitness and best_fitness >= self.config.target_fitness:
                termination_reason = "target_fitness_reached"
                logger.info(f"Target fitness {self.config.target_fitness} reached!")
                break
            
            if self._stagnation_counter >= self.config.stagnation_limit:
                termination_reason = "stagnation_limit_reached"
                logger.info(f"Stagnation limit reached after {self._stagnation_counter} generations")
                break
        
        total_time = time.perf_counter() - start_time
        
        # Final evaluation
        self.fitness_evaluator.evaluate_population(population)
        final_best = self.selection_engine.get_best_genome(population)
        
        # Use best ever if better than final best
        if self._best_ever and (final_best is None or 
                                (self._best_ever.fitness_score or 0) > (final_best.fitness_score or 0)):
            best_genome = self._best_ever
        else:
            best_genome = final_best
        
        # Persist final results
        if self.persistence and best_genome:
            self.persistence.save_genome(best_genome, "best_genome.json")
            self.persistence.save_lineage(self.lineage_tracker)
            self.persistence.save_evolution_summary(
                config={
                    "population_size": self.config.population_size,
                    "max_generations": self.config.max_generations,
                    "mutation_rate": self.config.mutation_rate,
                    "elite_count": self.config.elite_count
                },
                best_genome=best_genome,
                stats=self.fitness_evaluator.get_statistics(population),
                history=self._history
            )
        
        logger.info(f"Evolution complete in {total_time:.2f}s")
        logger.info(f"Best genome: {best_genome.genome_id if best_genome else 'N/A'} "
                   f"with fitness {best_genome.fitness_score if best_genome else 'N/A'}")
        
        success = (
            self.config.target_fitness is None or 
            (best_genome and best_genome.fitness_score and 
             best_genome.fitness_score >= self.config.target_fitness)
        )
        
        return EvolutionResult(
            best_genome=best_genome,
            final_population=population,
            generations_run=generation,
            total_time=total_time,
            history=self._history,
            success=success,
            termination_reason=termination_reason
        )
    
    def get_history(self) -> list[dict]:
        """Get the evolution history.

        Returns:
            A copy of the history list containing statistics for each generation.
        """
        return self._history.copy()
    
    def get_lineage(self) -> LineageTracker:
        """Get the lineage tracker.

        Returns:
            The LineageTracker instance tracking genome ancestry.
        """
        return self.lineage_tracker
    
    def format_history_log(self) -> str:
        """Format evolution history as a log string.

        Returns:
            A formatted string containing the evolution history with
            per-generation statistics and best genome information.
        """
        lines = ["=" * 60, "EVOLUTION HISTORY", "=" * 60, ""]
        
        for entry in self._history:
            gen = entry.get("generation", "?")
            best = entry.get("best_fitness", 0) or 0
            avg = entry.get("fitness", {}).get("mean", 0) or 0
            mutations = entry.get("mutations", {}).get("total_mutations", 0)
            time_taken = entry.get("time", 0)
            
            lines.append(
                f"Gen {gen:3d} | Best: {best:6.4f} | Avg: {avg:6.4f} | "
                f"Mutations: {mutations:2d} | Time: {time_taken:.3f}s"
            )
        
        lines.extend(["", "=" * 60])
        
        if self._best_ever:
            lines.append(f"BEST EVER: {self._best_ever.genome_id}")
            lines.append(f"Fitness: {self._best_ever.fitness_score}")
            lines.append(f"Generation: {self._best_ever.generation}")
        
        return "\n".join(lines)
