"""Tests for the SelectionEngine."""

import pytest
from darwincode.core.genome import Genome
from darwincode.core.lineage import LineageTracker
from darwincode.selection.engine import SelectionEngine
from darwincode.selection.strategies import TournamentSelection, RouletteSelection


@pytest.fixture
def population(simple_source):
    """Create a test population with varying fitness.

    Args:
        simple_source: Fixture providing simple Python source code.

    Returns:
        list[Genome]: A list of 10 genomes with fitness scores from 0.0 to 0.9.
    """
    pop = []
    for i in range(10):
        g = Genome(source_code=simple_source)
        g.fitness_score = i * 0.1  # 0.0 to 0.9
        pop.append(g)
    return pop


class TestSelectionEngineInit:
    """Test selection engine initialization."""
    
    def test_default_init(self):
        """Test default initialization.

        Verifies that SelectionEngine initializes with expected default values
        including population size, elite count, and tournament selection strategy.
        """
        engine = SelectionEngine()
        
        assert engine.population_size == 20
        assert engine.elite_count == 2
        assert isinstance(engine.strategy, TournamentSelection)
    
    def test_custom_init(self):
        """Test custom initialization.

        Verifies that SelectionEngine correctly accepts and stores custom
        configuration including strategy, population size, elite count,
        and lineage tracker.
        """
        tracker = LineageTracker()
        engine = SelectionEngine(
            strategy=RouletteSelection(),
            population_size=30,
            elite_count=5,
            lineage_tracker=tracker
        )
        
        assert engine.population_size == 30
        assert engine.elite_count == 5
        assert isinstance(engine.strategy, RouletteSelection)
        assert engine.lineage_tracker is tracker


class TestSelectionEngineSurvivors:
    """Test survivor selection."""
    
    def test_select_survivors(self, population):
        """Test selecting survivors.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that select_survivors returns the expected number of genomes
        based on population_size configuration.
        """
        engine = SelectionEngine(population_size=5, elite_count=2)
        survivors = engine.select_survivors(population)
        
        assert len(survivors) == 5
    
    def test_elite_preservation(self, population):
        """Test that elite are preserved.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that the top-performing genomes (elite) are always included
        in the survivor selection regardless of selection strategy.
        """
        engine = SelectionEngine(population_size=5, elite_count=2)
        
        # Get the two best genomes
        sorted_pop = sorted(population, key=lambda g: g.fitness_score, reverse=True)
        best_two = set(g.genome_id for g in sorted_pop[:2])
        
        survivors = engine.select_survivors(population)
        survivor_ids = set(g.genome_id for g in survivors)
        
        assert best_two.issubset(survivor_ids)
    
    def test_empty_population(self):
        """Test with empty population.

        Verifies that select_survivors handles an empty population gracefully
        by returning an empty list.
        """
        engine = SelectionEngine()
        survivors = engine.select_survivors([])
        
        assert survivors == []


class TestSelectionEngineCulling:
    """Test culling weak genomes."""
    
    def test_cull_weak(self, population):
        """Test culling weak genomes.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that cull_weak removes the specified ratio of lowest-fitness
        genomes and retains only the fittest individuals.
        """
        engine = SelectionEngine()
        remaining = engine.cull_weak(population, cull_ratio=0.5)
        
        assert len(remaining) == 5
        
        # Remaining should be the fittest
        min_fitness = min(g.fitness_score for g in remaining)
        max_culled_fitness = max(g.fitness_score for g in population if g not in remaining)
        
        assert min_fitness >= max_culled_fitness
    
    def test_cull_ratio_clamped(self, population):
        """Test cull ratio is clamped.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that cull_ratio values outside [0, 1] are clamped to valid
        range, with negative values resulting in no culling and values > 1
        resulting in all genomes being culled.
        """
        engine = SelectionEngine()
        
        remaining1 = engine.cull_weak(population, cull_ratio=-0.5)
        remaining2 = engine.cull_weak(population, cull_ratio=1.5)
        
        assert len(remaining1) == 10  # No culling
        assert len(remaining2) == 0   # All culled


class TestSelectionEnginePromotion:
    """Test promoting strong genomes."""
    
    def test_promote_strong(self, population):
        """Test promoting strong genomes.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that promote_strong correctly identifies and returns the
        top N genomes with highest fitness scores.
        """
        engine = SelectionEngine()
        top = engine.promote_strong(population, top_count=3)
        
        assert len(top) == 3
        
        # Should be the three highest fitness
        sorted_pop = sorted(population, key=lambda g: g.fitness_score, reverse=True)
        expected_ids = set(g.genome_id for g in sorted_pop[:3])
        actual_ids = set(g.genome_id for g in top)
        
        assert actual_ids == expected_ids
    
    def test_get_best_genome(self, population):
        """Test getting best genome.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that get_best_genome returns the genome with the highest
        fitness score from the population.
        """
        engine = SelectionEngine()
        best = engine.get_best_genome(population)
        
        assert best.fitness_score == 0.9


class TestSelectionEngineReproduction:
    """Test selection for reproduction."""
    
    def test_select_for_reproduction(self, population):
        """Test selecting parents for reproduction.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that select_for_reproduction returns the requested number
        of parent genomes for creating offspring.
        """
        engine = SelectionEngine()
        parents = engine.select_for_reproduction(population, offspring_count=15)
        
        assert len(parents) == 15


class TestSelectionEnginePressure:
    """Test applying selection pressure."""
    
    def test_apply_selection_pressure(self, population):
        """Test full selection pressure application.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that apply_selection_pressure correctly culls weak genomes,
        preserves elites, and returns both survivors and generation statistics.
        """
        engine = SelectionEngine(population_size=5, elite_count=1)
        survivors, stats = engine.apply_selection_pressure(population, generation=1)
        
        assert len(survivors) == 5
        assert stats["generation"] == 1
        assert stats["initial_count"] == 10
        assert stats["culled"] > 0
        assert stats["elite_preserved"] == 1
    
    def test_generation_history(self, population):
        """Test generation history tracking.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that selection engine correctly tracks and returns the
        history of selection operations across multiple generations.
        """
        engine = SelectionEngine(population_size=5)
        
        engine.apply_selection_pressure(population, generation=1)
        engine.apply_selection_pressure(population, generation=2)
        
        history = engine.get_generation_history()
        
        assert len(history) == 2
        assert history[0]["generation"] == 1
        assert history[1]["generation"] == 2


class TestSelectionEngineLineage:
    """Test lineage tracking integration."""
    
    def test_lineage_statistics(self, population):
        """Test getting lineage statistics.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that get_lineage_statistics returns valid statistics about
        the tracked genome lineages after selection operations.
        """
        engine = SelectionEngine()
        engine.select_survivors(population)
        
        stats = engine.get_lineage_statistics()
        
        assert stats["total_genomes"] > 0
    
    def test_format_lineage_tree(self, population):
        """Test formatting lineage tree.

        Args:
            population: Fixture providing test population of genomes.

        Verifies that format_lineage_tree returns a string representation
        of the genome lineage relationships.
        """
        engine = SelectionEngine()
        engine.select_survivors(population)
        
        tree = engine.format_lineage_tree()
        
        assert isinstance(tree, str)
