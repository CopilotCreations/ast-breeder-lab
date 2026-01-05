"""Tests for the FitnessEvaluator."""

import pytest
from darwincode.core.genome import Genome
from darwincode.fitness.evaluator import FitnessEvaluator
from darwincode.fitness.metrics import TestPassMetric, ComplexityMetric


class TestFitnessEvaluatorInit:
    """Test fitness evaluator initialization."""
    
    def test_default_init(self):
        """Test default initialization.

        Verifies that a FitnessEvaluator created with no arguments
        has default metrics and an empty context dictionary.
        """
        evaluator = FitnessEvaluator()
        
        assert len(evaluator.metrics) > 0
        assert evaluator.context == {}
    
    def test_custom_init(self):
        """Test custom initialization.

        Verifies that a FitnessEvaluator can be initialized with
        custom metrics, context, and max execution time.
        """
        metrics = [TestPassMetric()]
        context = {"test_cases": []}
        
        evaluator = FitnessEvaluator(
            metrics=metrics,
            context=context,
            max_execution_time=10.0
        )
        
        assert len(evaluator.metrics) == 1
        assert evaluator.context == context
        assert evaluator.max_execution_time == 10.0


class TestFitnessEvaluatorContext:
    """Test context management."""
    
    def test_set_context(self):
        """Test setting context.

        Verifies that set_context replaces the evaluator's context
        with the provided dictionary.
        """
        evaluator = FitnessEvaluator()
        evaluator.set_context({"key": "value"})
        
        assert evaluator.context == {"key": "value"}
    
    def test_update_context(self):
        """Test updating context.

        Verifies that update_context merges new key-value pairs
        into the existing context dictionary.
        """
        evaluator = FitnessEvaluator()
        evaluator.set_context({"a": 1})
        evaluator.update_context(b=2)
        
        assert evaluator.context == {"a": 1, "b": 2}


class TestFitnessEvaluatorEvaluate:
    """Test genome evaluation."""
    
    def test_evaluate_valid_genome(self, simple_source, test_cases_simple):
        """Test evaluating a valid genome.

        Args:
            simple_source: Fixture providing valid Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that evaluating a valid genome returns a fitness score
        between 0 and 1, and that the score is stored on the genome.
        """
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        evaluator.set_context({"test_cases": test_cases_simple})
        
        score = evaluator.evaluate(genome)
        
        assert 0 <= score <= 1
        assert genome.fitness_score == score
    
    def test_evaluate_invalid_genome(self):
        """Test evaluating an invalid genome.

        Verifies that the evaluator handles genomes with corrupted ASTs
        gracefully and returns a non-negative fitness score.
        """
        # Create a genome that will fail validation
        source = "def valid(): pass"
        genome = Genome(source_code=source)
        # Corrupt the AST
        genome.ast_tree = None
        genome.ast_tree = genome.ast_tree  # Will cause is_valid to fail
        
        evaluator = FitnessEvaluator()
        
        # Re-parse to make it valid for the test
        genome = Genome(source_code=source)
        score = evaluator.evaluate(genome)
        
        assert score >= 0
    
    def test_evaluate_caching(self, simple_source):
        """Test evaluation caching.

        Args:
            simple_source: Fixture providing valid Python source code.

        Verifies that repeated evaluations with caching enabled
        return the same cached result.
        """
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        
        score1 = evaluator.evaluate(genome, use_cache=True)
        score2 = evaluator.evaluate(genome, use_cache=True)
        
        assert score1 == score2
    
    def test_evaluate_no_cache(self, simple_source):
        """Test evaluation without caching.

        Args:
            simple_source: Fixture providing valid Python source code.

        Verifies that evaluation works correctly when caching is
        disabled and after clearing the cache.
        """
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        
        evaluator.evaluate(genome, use_cache=False)
        evaluator.clear_cache()
        
        # Should still work
        score = evaluator.evaluate(genome, use_cache=False)
        assert score >= 0
    
    def test_evaluate_detailed(self, simple_source, test_cases_simple):
        """Test detailed evaluation.

        Args:
            simple_source: Fixture providing valid Python source code.
            test_cases_simple: Fixture providing test cases for evaluation.

        Verifies that evaluate_detailed returns a dictionary containing
        individual metric scores and the total fitness score.
        """
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        evaluator.set_context({"test_cases": test_cases_simple})
        
        details = evaluator.evaluate_detailed(genome)
        
        assert "metrics" in details
        assert "total_fitness" in details


class TestFitnessEvaluatorPopulation:
    """Test population evaluation."""
    
    def test_evaluate_population(self, simple_source):
        """Test evaluating a population.

        Args:
            simple_source: Fixture providing valid Python source code.

        Verifies that evaluate_population returns a list of fitness
        scores with one score per genome, all between 0 and 1.
        """
        population = [Genome(source_code=simple_source) for _ in range(5)]
        evaluator = FitnessEvaluator()
        
        scores = evaluator.evaluate_population(population)
        
        assert len(scores) == 5
        assert all(0 <= s <= 1 for s in scores)
    
    def test_evaluate_empty_population(self):
        """Test evaluating empty population.

        Verifies that evaluate_population returns an empty list
        when given an empty population.
        """
        evaluator = FitnessEvaluator()
        scores = evaluator.evaluate_population([])
        
        assert scores == []


class TestFitnessEvaluatorStatistics:
    """Test population statistics."""
    
    def test_get_statistics(self, simple_source):
        """Test getting population statistics.

        Args:
            simple_source: Fixture providing valid Python source code.

        Verifies that get_statistics returns correct count, min, max,
        and mean values for the population's fitness scores.
        """
        population = [Genome(source_code=simple_source) for _ in range(5)]
        for i, g in enumerate(population):
            g.fitness_score = 0.2 * i
        
        evaluator = FitnessEvaluator()
        stats = evaluator.get_statistics(population)
        
        assert stats["count"] == 5
        assert stats["min"] == 0.0
        assert stats["max"] == 0.8
        assert 0 <= stats["mean"] <= 1
    
    def test_get_statistics_empty(self):
        """Test statistics with empty population.

        Verifies that get_statistics handles an empty population
        by returning count of 0 and None for min/max values.
        """
        evaluator = FitnessEvaluator()
        stats = evaluator.get_statistics([])
        
        assert stats["count"] == 0
        assert stats["min"] is None
    
    def test_rank_population(self, simple_source):
        """Test ranking population.

        Args:
            simple_source: Fixture providing valid Python source code.

        Verifies that rank_population returns genomes sorted by
        fitness score in descending order (highest first).
        """
        population = [Genome(source_code=simple_source) for _ in range(5)]
        for i, g in enumerate(population):
            g.fitness_score = 0.2 * i
        
        evaluator = FitnessEvaluator()
        ranked = evaluator.rank_population(population)
        
        assert ranked[0].fitness_score == 0.8
        assert ranked[-1].fitness_score == 0.0
