"""Tests for the EvolutionLoop."""

import pytest
import tempfile
import os
from darwincode.core.genome import Genome
from darwincode.evolution.loop import EvolutionLoop, EvolutionConfig, EvolutionResult
from darwincode.evolution.persistence import SpecimenPersistence


class TestEvolutionConfig:
    """Test evolution configuration."""
    
    def test_default_config(self):
        """Test default configuration values.

        Verifies that EvolutionConfig initializes with expected defaults
        for population size, generations, mutation rate, elite count,
        target fitness, and stagnation limit.
        """
        config = EvolutionConfig()
        
        assert config.population_size == 20
        assert config.max_generations == 50
        assert config.mutation_rate == 0.3
        assert config.elite_count == 2
        assert config.target_fitness is None
        assert config.stagnation_limit == 10


class TestEvolutionLoopInit:
    """Test evolution loop initialization."""
    
    def test_default_init(self):
        """Test default initialization.

        Verifies that EvolutionLoop initializes with default config
        and creates required engine components (mutation, fitness, selection).
        """
        loop = EvolutionLoop()
        
        assert loop.config.population_size == 20
        assert loop.mutation_engine is not None
        assert loop.fitness_evaluator is not None
        assert loop.selection_engine is not None
    
    def test_custom_config(self):
        """Test with custom configuration.

        Verifies that EvolutionLoop correctly applies custom configuration
        settings for population size, max generations, and mutation rate.
        """
        config = EvolutionConfig(
            population_size=10,
            max_generations=5,
            mutation_rate=0.5
        )
        loop = EvolutionLoop(config=config)
        
        assert loop.config.population_size == 10
        assert loop.config.max_generations == 5


class TestEvolutionLoopPopulation:
    """Test population creation."""
    
    def test_create_initial_population(self, simple_source):
        """Test creating initial population.

        Args:
            simple_source: Fixture providing simple Python source code.

        Verifies that population is created with correct size and all
        genomes are valid.
        """
        seed = Genome(source_code=simple_source)
        loop = EvolutionLoop()
        
        population = loop.create_initial_population(seed, size=10)
        
        assert len(population) == 10
        assert all(g.is_valid() for g in population)
    
    def test_population_includes_seed(self, simple_source):
        """Test that seed genome is in population.

        Args:
            simple_source: Fixture providing simple Python source code.

        Verifies that the original seed genome is included in the
        created population.
        """
        seed = Genome(source_code=simple_source)
        loop = EvolutionLoop()
        
        population = loop.create_initial_population(seed, size=5)
        
        assert seed in population


class TestEvolutionLoopGeneration:
    """Test running generations."""
    
    def test_run_generation(self, simple_source, test_cases_simple):
        """Test running a single generation.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that running a generation returns a new population of
        correct size and generation statistics including fitness and mutations.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(population_size=5)
        loop = EvolutionLoop(config=config)
        loop.fitness_evaluator.update_context(test_cases=test_cases_simple)
        
        population = loop.create_initial_population(seed, size=5)
        loop.fitness_evaluator.evaluate_population(population)
        
        new_pop, stats = loop.run_generation(population, generation=1)
        
        assert len(new_pop) == 5
        assert stats["generation"] == 1
        assert "fitness" in stats
        assert "mutations" in stats
    
    def test_generation_fitness_evaluated(self, simple_source, test_cases_simple):
        """Test that fitness is evaluated after generation.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that all genomes in the population have their fitness
        scores evaluated after running a generation.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(population_size=5)
        loop = EvolutionLoop(config=config)
        loop.fitness_evaluator.update_context(test_cases=test_cases_simple)
        
        population = loop.create_initial_population(seed, size=5)
        loop.fitness_evaluator.evaluate_population(population)
        new_pop, _ = loop.run_generation(population, generation=1)
        
        # All genomes should have fitness evaluated
        assert all(g.fitness_score is not None for g in population)


class TestEvolutionLoopCallbacks:
    """Test callback functionality."""
    
    def test_add_callback(self, simple_source, test_cases_simple):
        """Test adding and invoking callbacks.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that callbacks are properly registered and invoked
        for each generation during evolution.
        """
        callback_data = []
        
        def on_generation(gen, pop, stats):
            callback_data.append((gen, len(pop), stats["generation"]))
        
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(population_size=5, max_generations=2)
        loop = EvolutionLoop(config=config)
        loop.fitness_evaluator.update_context(test_cases=test_cases_simple)
        loop.add_callback(on_generation)
        
        loop.evolve(seed, test_cases=test_cases_simple)
        
        assert len(callback_data) == 2


class TestEvolutionLoopEvolve:
    """Test the main evolution process."""
    
    def test_evolve_basic(self, simple_source, test_cases_simple):
        """Test basic evolution.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that the evolve method returns an EvolutionResult with
        a best genome, generation count, timing info, and history.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(
            population_size=5,
            max_generations=3,
            log_level="WARNING"
        )
        loop = EvolutionLoop(config=config)
        
        result = loop.evolve(seed, test_cases=test_cases_simple)
        
        assert isinstance(result, EvolutionResult)
        assert result.best_genome is not None
        assert result.generations_run <= 3
        assert result.total_time > 0
        assert len(result.history) > 0
    
    def test_evolve_with_target_fitness(self, simple_source, test_cases_simple):
        """Test evolution with target fitness.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that evolution stops early when the target fitness
        threshold is reached and reports the correct termination reason.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(
            population_size=5,
            max_generations=10,
            target_fitness=0.1,  # Low target to reach quickly
            log_level="WARNING"
        )
        loop = EvolutionLoop(config=config)
        
        result = loop.evolve(seed, test_cases=test_cases_simple)
        
        # Should stop early if target reached
        if result.best_genome.fitness_score >= 0.1:
            assert result.termination_reason == "target_fitness_reached"
    
    def test_evolve_stagnation(self, simple_source, test_cases_simple):
        """Test evolution stagnation detection.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that evolution stops early when fitness improvement
        stagnates beyond the configured stagnation limit.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(
            population_size=5,
            max_generations=50,
            stagnation_limit=2,
            log_level="WARNING"
        )
        loop = EvolutionLoop(config=config)
        
        result = loop.evolve(seed, test_cases=test_cases_simple)
        
        # With low stagnation limit, should stop early
        assert result.generations_run < 50


class TestEvolutionLoopPersistence:
    """Test persistence integration."""
    
    def test_evolve_with_persistence(self, simple_source, test_cases_simple):
        """Test evolution with persistence enabled.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that evolution creates persistence files including
        run directory and summary.json when persist_best is enabled.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            seed = Genome(source_code=simple_source)
            config = EvolutionConfig(
                population_size=5,
                max_generations=2,
                persist_best=True,
                log_level="WARNING"
            )
            persistence = SpecimenPersistence(base_dir=tmpdir)
            loop = EvolutionLoop(config=config, persistence=persistence)
            
            result = loop.evolve(seed, test_cases=test_cases_simple)
            
            # Check that files were created
            run_dir = persistence.get_run_dir()
            assert os.path.exists(run_dir)
            assert os.path.exists(os.path.join(run_dir, "summary.json"))


class TestEvolutionLoopHistory:
    """Test history and lineage."""
    
    def test_get_history(self, simple_source, test_cases_simple):
        """Test getting evolution history.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that get_history returns records for each generation
        that was run during evolution.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(population_size=5, max_generations=2, log_level="WARNING")
        loop = EvolutionLoop(config=config)
        
        loop.evolve(seed, test_cases=test_cases_simple)
        
        history = loop.get_history()
        assert len(history) == 2
    
    def test_format_history_log(self, simple_source, test_cases_simple):
        """Test formatting history as log.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that format_history_log returns a formatted string
        containing evolution history header and generation info.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(population_size=5, max_generations=2, log_level="WARNING")
        loop = EvolutionLoop(config=config)
        
        loop.evolve(seed, test_cases=test_cases_simple)
        
        log = loop.format_history_log()
        
        assert "EVOLUTION HISTORY" in log
        assert "Gen" in log
    
    def test_get_lineage(self, simple_source, test_cases_simple):
        """Test getting lineage tracker.

        Args:
            simple_source: Fixture providing simple Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that get_lineage returns a lineage tracker with
        statistics showing genomes were tracked during evolution.
        """
        seed = Genome(source_code=simple_source)
        config = EvolutionConfig(population_size=5, max_generations=2, log_level="WARNING")
        loop = EvolutionLoop(config=config)
        
        loop.evolve(seed, test_cases=test_cases_simple)
        
        lineage = loop.get_lineage()
        
        assert lineage is not None
        stats = lineage.get_statistics()
        assert stats["total_genomes"] > 0
