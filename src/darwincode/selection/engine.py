"""
Selection engine for managing evolutionary selection.

Coordinates selection strategies to produce the next generation
of genomes while tracking lineage and population dynamics.
"""

import logging
from typing import Optional

from darwincode.core.genome import Genome
from darwincode.core.lineage import LineageTracker
from darwincode.selection.strategies import (
    SelectionStrategy,
    TournamentSelection,
    ElitistSelection,
)

logger = logging.getLogger(__name__)


class SelectionEngine:
    """
    Manages selection of genomes for the next generation.
    
    Attributes:
        strategy: The selection strategy to use
        population_size: Target population size
        elite_count: Number of elite genomes to preserve
        lineage_tracker: Tracks genome ancestry
    """
    
    def __init__(
        self,
        strategy: Optional[SelectionStrategy] = None,
        population_size: int = 20,
        elite_count: int = 2,
        lineage_tracker: Optional[LineageTracker] = None
    ):
        """
        Initialize the selection engine.
        
        Args:
            strategy: Selection strategy (default: Tournament)
            population_size: Target population size
            elite_count: Number of elite genomes to preserve
            lineage_tracker: Optional lineage tracker
        """
        self.strategy = strategy or TournamentSelection(tournament_size=3)
        self.population_size = max(2, population_size)
        self.elite_count = max(0, min(elite_count, population_size))
        self.lineage_tracker = lineage_tracker or LineageTracker()
        self._generation_history: list[dict] = []
    
    def set_strategy(self, strategy: SelectionStrategy) -> None:
        """Set the selection strategy.

        Args:
            strategy: The new selection strategy to use.
        """
        self.strategy = strategy
    
    def select_survivors(self, population: list[Genome]) -> list[Genome]:
        """
        Select genomes that survive to the next generation.
        
        Args:
            population: Current population with fitness scores
            
        Returns:
            Selected survivors
        """
        if not population:
            return []
        
        # Always preserve elites
        sorted_pop = sorted(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf"),
            reverse=True
        )
        
        elite = sorted_pop[:self.elite_count]
        
        # Select remaining using strategy
        remaining_count = self.population_size - len(elite)
        if remaining_count > 0:
            selected = self.strategy.select(population, remaining_count)
        else:
            selected = []
        
        survivors = elite + selected
        
        # Track in lineage
        for genome in survivors:
            if self.lineage_tracker.get_node(genome.genome_id) is None:
                self.lineage_tracker.add_genome(
                    genome_id=genome.genome_id,
                    parent_id=genome.parent_id,
                    generation=genome.generation,
                    fitness_score=genome.fitness_score
                )
        
        return survivors
    
    def cull_weak(self, population: list[Genome], cull_ratio: float = 0.5) -> list[Genome]:
        """
        Remove the weakest genomes from the population.
        
        Args:
            population: Current population
            cull_ratio: Fraction of population to cull (0.0 to 1.0)
            
        Returns:
            Remaining population after culling
        """
        if not population:
            return []
        
        cull_ratio = max(0.0, min(1.0, cull_ratio))
        cull_count = int(len(population) * cull_ratio)
        keep_count = len(population) - cull_count
        
        # Sort by fitness (best first)
        sorted_pop = sorted(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf"),
            reverse=True
        )
        
        # Keep the best
        survivors = sorted_pop[:keep_count]
        
        logger.debug(f"Culled {cull_count} weak genomes, {len(survivors)} remaining")
        
        return survivors
    
    def promote_strong(self, population: list[Genome], top_count: int = 5) -> list[Genome]:
        """
        Identify and return the strongest genomes.
        
        Args:
            population: Current population
            top_count: Number of top genomes to return
            
        Returns:
            List of top genomes
        """
        if not population:
            return []
        
        sorted_pop = sorted(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf"),
            reverse=True
        )
        
        return sorted_pop[:min(top_count, len(population))]
    
    def select_for_reproduction(
        self, 
        population: list[Genome],
        offspring_count: Optional[int] = None
    ) -> list[Genome]:
        """
        Select parent genomes for reproduction.
        
        Args:
            population: Current population
            offspring_count: Number of offspring to produce
            
        Returns:
            List of selected parent genomes
        """
        if not population:
            return []
        
        count = offspring_count or self.population_size
        return self.strategy.select(population, count)
    
    def apply_selection_pressure(
        self, 
        population: list[Genome],
        generation: int
    ) -> tuple[list[Genome], dict]:
        """
        Apply full selection pressure to produce next generation base.
        
        Args:
            population: Current population
            generation: Current generation number
            
        Returns:
            Tuple of (survivors, statistics)
        """
        if not population:
            return [], {"survivors": 0, "culled": 0}
        
        initial_count = len(population)
        
        # Cull weak variants
        survivors = self.cull_weak(population, cull_ratio=0.4)
        culled_count = initial_count - len(survivors)
        
        # Select for next generation
        survivors = self.select_survivors(survivors)
        
        # Track generation stats
        stats = {
            "generation": generation,
            "initial_count": initial_count,
            "survivors": len(survivors),
            "culled": culled_count,
            "elite_preserved": min(self.elite_count, len(survivors)),
            "avg_fitness": sum(
                g.fitness_score for g in survivors if g.fitness_score is not None
            ) / len(survivors) if survivors else 0
        }
        
        self._generation_history.append(stats)
        
        # Update lineage tracker fitness scores
        for genome in survivors:
            self.lineage_tracker.update_fitness(genome.genome_id, genome.fitness_score)
        
        return survivors, stats
    
    def get_best_genome(self, population: list[Genome]) -> Optional[Genome]:
        """Get the genome with the highest fitness.

        Args:
            population: Current population to search.

        Returns:
            The genome with the highest fitness score, or None if population
            is empty.
        """
        if not population:
            return None
        
        return max(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf")
        )
    
    def get_generation_history(self) -> list[dict]:
        """Get the history of generation statistics.

        Returns:
            A copy of the list containing statistics dictionaries for each
            generation that has been processed.
        """
        return self._generation_history.copy()
    
    def get_lineage_statistics(self) -> dict:
        """Get statistics from the lineage tracker.

        Returns:
            A dictionary containing lineage statistics such as total nodes,
            depth, and branching information.
        """
        return self.lineage_tracker.get_statistics()
    
    def format_lineage_tree(self) -> str:
        """Format the lineage as a tree string.

        Returns:
            A string representation of the lineage tree showing ancestor
            and descendant relationships.
        """
        return self.lineage_tracker.format_tree()
