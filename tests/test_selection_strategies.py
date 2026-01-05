"""Tests for selection strategies."""

import pytest
from darwincode.core.genome import Genome
from darwincode.selection.strategies import (
    TournamentSelection,
    RouletteSelection,
    RankSelection,
    ElitistSelection,
    TruncationSelection,
)


@pytest.fixture
def population(simple_source):
    """Create a test population with varying fitness.

    Args:
        simple_source: Fixture providing simple source code for genome creation.

    Returns:
        list[Genome]: A list of 10 genomes with fitness scores from 0.0 to 0.9.
    """
    pop = []
    for i in range(10):
        g = Genome(source_code=simple_source)
        g.fitness_score = i * 0.1  # 0.0 to 0.9
        pop.append(g)
    return pop


class TestTournamentSelection:
    """Test tournament selection strategy."""
    
    def test_select(self, population):
        """Test basic selection returns correct number of individuals.

        Args:
            population: Fixture providing a test population of genomes.
        """
        strategy = TournamentSelection(tournament_size=3)
        selected = strategy.select(population, 5)
        
        assert len(selected) == 5
        assert all(g in population for g in selected)
    
    def test_empty_population(self):
        """Test that selection from empty population returns empty list."""
        strategy = TournamentSelection()
        selected = strategy.select([], 5)
        
        assert selected == []
    
    def test_tournament_size_clamped(self):
        """Test that tournament size is clamped to minimum value of 2."""
        strategy = TournamentSelection(tournament_size=1)
        
        assert strategy.tournament_size == 2
    
    def test_bias_toward_fitter(self, population):
        """Test that fitter individuals are selected more frequently.

        Args:
            population: Fixture providing a test population of genomes.

        Note:
            This test verifies selection pressure by comparing selection
            frequencies of best vs worst individuals over many iterations.
        """
        strategy = TournamentSelection(tournament_size=5)
        
        # Select many times
        selection_counts = {g.genome_id: 0 for g in population}
        for _ in range(100):
            selected = strategy.select(population, 10)
            for g in selected:
                selection_counts[g.genome_id] += 1
        
        # Best genome should be selected most often
        best_genome = max(population, key=lambda g: g.fitness_score)
        worst_genome = min(population, key=lambda g: g.fitness_score)
        
        assert selection_counts[best_genome.genome_id] > selection_counts[worst_genome.genome_id]


class TestRouletteSelection:
    """Test roulette wheel selection strategy."""
    
    def test_select(self, population):
        """Test basic selection returns correct number of individuals.

        Args:
            population: Fixture providing a test population of genomes.
        """
        strategy = RouletteSelection()
        selected = strategy.select(population, 5)
        
        assert len(selected) == 5
    
    def test_empty_population(self):
        """Test that selection from empty population returns empty list."""
        strategy = RouletteSelection()
        selected = strategy.select([], 5)
        
        assert selected == []
    
    def test_all_zero_fitness(self, simple_source):
        """Test selection handles population where all individuals have zero fitness.

        Args:
            simple_source: Fixture providing simple source code for genome creation.
        """
        pop = [Genome(source_code=simple_source) for _ in range(5)]
        for g in pop:
            g.fitness_score = 0.0
        
        strategy = RouletteSelection()
        selected = strategy.select(pop, 3)
        
        assert len(selected) == 3


class TestRankSelection:
    """Test rank-based selection strategy."""
    
    def test_select(self, population):
        """Test basic selection returns correct number of individuals.

        Args:
            population: Fixture providing a test population of genomes.
        """
        strategy = RankSelection()
        selected = strategy.select(population, 5)
        
        assert len(selected) == 5
    
    def test_selection_pressure(self, population):
        """Test that different selection pressure values produce valid results.

        Args:
            population: Fixture providing a test population of genomes.
        """
        low_pressure = RankSelection(selection_pressure=1.0)
        high_pressure = RankSelection(selection_pressure=2.0)
        
        # Both should work
        selected_low = low_pressure.select(population, 5)
        selected_high = high_pressure.select(population, 5)
        
        assert len(selected_low) == 5
        assert len(selected_high) == 5
    
    def test_pressure_clamped(self):
        """Test that selection pressure is clamped to valid range [1.0, 2.0]."""
        strategy1 = RankSelection(selection_pressure=0.5)
        strategy2 = RankSelection(selection_pressure=3.0)
        
        assert strategy1.selection_pressure == 1.0
        assert strategy2.selection_pressure == 2.0


class TestElitistSelection:
    """Test elitist selection strategy."""
    
    def test_select(self, population):
        """Test basic selection returns correct number of individuals.

        Args:
            population: Fixture providing a test population of genomes.
        """
        strategy = ElitistSelection(elite_count=2)
        selected = strategy.select(population, 5)
        
        assert len(selected) == 5
    
    def test_elite_preserved(self, population):
        """Test that elite individuals are always included in selection.

        Args:
            population: Fixture providing a test population of genomes.
        """
        strategy = ElitistSelection(elite_count=2)
        
        # Get the two best genomes
        sorted_pop = sorted(population, key=lambda g: g.fitness_score, reverse=True)
        best_two = set(g.genome_id for g in sorted_pop[:2])
        
        # They should always be in selection
        selected = strategy.select(population, 5)
        selected_ids = set(g.genome_id for g in selected)
        
        assert best_two.issubset(selected_ids)
    
    def test_elite_count_exceeds_selection(self, population):
        """Test behavior when elite count exceeds requested selection size.

        Args:
            population: Fixture providing a test population of genomes.
        """
        strategy = ElitistSelection(elite_count=10)
        selected = strategy.select(population, 5)
        
        # Should still return only 5
        assert len(selected) == 5


class TestTruncationSelection:
    """Test truncation selection strategy."""
    
    def test_select(self, population):
        """Test basic selection returns correct number of individuals.

        Args:
            population: Fixture providing a test population of genomes.
        """
        strategy = TruncationSelection(truncation_ratio=0.5)
        selected = strategy.select(population, 5)
        
        assert len(selected) == 5
    
    def test_only_top_half_selected(self, population):
        """Test that only top portion of population is eligible for selection.

        Args:
            population: Fixture providing a test population of genomes.

        Note:
            With truncation_ratio=0.5, only the top 50% of individuals
            should ever be selected across multiple selection rounds.
        """
        strategy = TruncationSelection(truncation_ratio=0.5)
        
        # Select many times
        all_selected_ids = set()
        for _ in range(50):
            selected = strategy.select(population, 5)
            all_selected_ids.update(g.genome_id for g in selected)
        
        # Bottom half should never be selected
        sorted_pop = sorted(population, key=lambda g: g.fitness_score, reverse=True)
        top_half = set(g.genome_id for g in sorted_pop[:5])
        
        assert all_selected_ids.issubset(top_half)
    
    def test_truncation_ratio_clamped(self):
        """Test that truncation ratio is clamped to valid range [0.1, 1.0]."""
        strategy1 = TruncationSelection(truncation_ratio=0.05)
        strategy2 = TruncationSelection(truncation_ratio=1.5)
        
        assert strategy1.truncation_ratio == 0.1
        assert strategy2.truncation_ratio == 1.0
