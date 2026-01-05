"""
Selection strategies for evolutionary algorithms.

Different strategies for selecting genomes for reproduction
based on their fitness scores.
"""

import random
from abc import ABC, abstractmethod
from typing import Optional

from darwincode.core.genome import Genome


class SelectionStrategy(ABC):
    """Base class for selection strategies."""
    
    name: str = "base_selection"
    
    @abstractmethod
    def select(self, population: list[Genome], count: int) -> list[Genome]:
        """
        Select genomes from the population.
        
        Args:
            population: List of genomes with fitness scores
            count: Number of genomes to select
            
        Returns:
            List of selected genomes
        """
        pass


class TournamentSelection(SelectionStrategy):
    """
    Tournament selection strategy.
    
    Randomly selects k individuals and picks the fittest among them.
    """
    
    name = "tournament"
    
    def __init__(self, tournament_size: int = 3):
        """
        Initialize tournament selection.
        
        Args:
            tournament_size: Number of individuals in each tournament
        """
        self.tournament_size = max(2, tournament_size)
    
    def select(self, population: list[Genome], count: int) -> list[Genome]:
        """Select genomes using tournament selection.

        Randomly samples tournament_size individuals and picks the fittest
        among them. Repeats until count genomes are selected.

        Args:
            population: List of genomes with fitness scores.
            count: Number of genomes to select.

        Returns:
            List of selected genomes. May contain duplicates.
        """
        if not population:
            return []
        
        selected = []
        for _ in range(count):
            # Select random participants
            participants = random.sample(
                population, 
                min(self.tournament_size, len(population))
            )
            
            # Pick the fittest
            winner = max(
                participants,
                key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf")
            )
            selected.append(winner)
        
        return selected


class RouletteSelection(SelectionStrategy):
    """
    Roulette wheel (fitness proportionate) selection.
    
    Selection probability is proportional to fitness.
    """
    
    name = "roulette"
    
    def __init__(self, min_fitness: float = 0.001):
        """
        Initialize roulette selection.
        
        Args:
            min_fitness: Minimum fitness to avoid division by zero
        """
        self.min_fitness = min_fitness
    
    def select(self, population: list[Genome], count: int) -> list[Genome]:
        """Select genomes using roulette wheel selection.

        Selection probability for each genome is proportional to its fitness.
        Genomes with higher fitness have a higher chance of being selected.

        Args:
            population: List of genomes with fitness scores.
            count: Number of genomes to select.

        Returns:
            List of selected genomes. May contain duplicates.
        """
        if not population:
            return []
        
        # Calculate selection probabilities
        fitnesses = [
            max(g.fitness_score if g.fitness_score is not None else 0, self.min_fitness)
            for g in population
        ]
        total_fitness = sum(fitnesses)
        
        if total_fitness == 0:
            # All have zero fitness, select randomly
            return random.choices(population, k=count)
        
        probabilities = [f / total_fitness for f in fitnesses]
        
        # Select using weighted random
        selected = random.choices(population, weights=probabilities, k=count)
        return selected


class RankSelection(SelectionStrategy):
    """
    Rank-based selection.
    
    Selection probability is based on rank rather than raw fitness.
    """
    
    name = "rank"
    
    def __init__(self, selection_pressure: float = 1.5):
        """
        Initialize rank selection.
        
        Args:
            selection_pressure: Controls selection intensity (1.0 to 2.0)
        """
        self.selection_pressure = max(1.0, min(2.0, selection_pressure))
    
    def select(self, population: list[Genome], count: int) -> list[Genome]:
        """Select genomes using rank-based selection.

        Selection probability is based on rank rather than raw fitness,
        which reduces selection pressure and prevents premature convergence.

        Args:
            population: List of genomes with fitness scores.
            count: Number of genomes to select.

        Returns:
            List of selected genomes. May contain duplicates.
        """
        if not population:
            return []
        
        n = len(population)
        
        # Sort by fitness (worst first for rank assignment)
        sorted_pop = sorted(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf")
        )
        
        # Assign ranks (1 = worst, n = best)
        ranks = list(range(1, n + 1))
        
        # Calculate probabilities using linear ranking
        sp = self.selection_pressure
        probabilities = [
            (2 - sp + 2 * (sp - 1) * (rank - 1) / (n - 1)) / n if n > 1 else 1.0
            for rank in ranks
        ]
        
        # Normalize probabilities
        total = sum(probabilities)
        probabilities = [p / total for p in probabilities]
        
        # Select
        selected = random.choices(sorted_pop, weights=probabilities, k=count)
        return selected


class ElitistSelection(SelectionStrategy):
    """
    Elitist selection with remainder.
    
    Always keeps the top performers and fills the rest with another strategy.
    """
    
    name = "elitist"
    
    def __init__(
        self, 
        elite_count: int = 2,
        remainder_strategy: Optional[SelectionStrategy] = None
    ):
        """
        Initialize elitist selection.
        
        Args:
            elite_count: Number of elite genomes to preserve
            remainder_strategy: Strategy for selecting remaining genomes
        """
        self.elite_count = max(0, elite_count)
        self.remainder_strategy = remainder_strategy or TournamentSelection()
    
    def select(self, population: list[Genome], count: int) -> list[Genome]:
        """Select genomes using elitist selection with remainder.

        Preserves the top elite_count genomes and fills the remaining
        slots using the configured remainder_strategy.

        Args:
            population: List of genomes with fitness scores.
            count: Number of genomes to select.

        Returns:
            List of selected genomes with elites first.
        """
        if not population:
            return []
        
        # Sort by fitness (best first)
        sorted_pop = sorted(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf"),
            reverse=True
        )
        
        # Select elite
        elite_count = min(self.elite_count, count, len(population))
        selected = sorted_pop[:elite_count]
        
        # Fill remainder with the other strategy
        remaining = count - elite_count
        if remaining > 0:
            selected.extend(self.remainder_strategy.select(population, remaining))
        
        return selected


class TruncationSelection(SelectionStrategy):
    """
    Truncation selection.
    
    Only the top fraction of the population is selected.
    """
    
    name = "truncation"
    
    def __init__(self, truncation_ratio: float = 0.5):
        """
        Initialize truncation selection.
        
        Args:
            truncation_ratio: Fraction of population to consider (0.0 to 1.0)
        """
        self.truncation_ratio = max(0.1, min(1.0, truncation_ratio))
    
    def select(self, population: list[Genome], count: int) -> list[Genome]:
        """Select genomes using truncation selection.

        Only considers the top truncation_ratio fraction of the population.
        Selects randomly from eligible genomes.

        Args:
            population: List of genomes with fitness scores.
            count: Number of genomes to select.

        Returns:
            List of selected genomes from the top fraction.
        """
        if not population:
            return []
        
        # Sort by fitness (best first)
        sorted_pop = sorted(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf"),
            reverse=True
        )
        
        # Truncate
        cutoff = max(1, int(len(population) * self.truncation_ratio))
        eligible = sorted_pop[:cutoff]
        
        # Select randomly from eligible
        selected = random.choices(eligible, k=count)
        return selected
