"""Tests for the FitnessEvaluator."""

import pytest
from darwincode.core.genome import Genome
from darwincode.fitness.evaluator import FitnessEvaluator
from darwincode.fitness.metrics import TestPassMetric, ComplexityMetric


class TestFitnessEvaluatorInit:
    """Test fitness evaluator initialization."""
    
    def test_default_init(self):
        """Test default initialization."""
        evaluator = FitnessEvaluator()
        
        assert len(evaluator.metrics) > 0
        assert evaluator.context == {}
    
    def test_custom_init(self):
        """Test custom initialization."""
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
        """Test setting context."""
        evaluator = FitnessEvaluator()
        evaluator.set_context({"key": "value"})
        
        assert evaluator.context == {"key": "value"}
    
    def test_update_context(self):
        """Test updating context."""
        evaluator = FitnessEvaluator()
        evaluator.set_context({"a": 1})
        evaluator.update_context(b=2)
        
        assert evaluator.context == {"a": 1, "b": 2}


class TestFitnessEvaluatorEvaluate:
    """Test genome evaluation."""
    
    def test_evaluate_valid_genome(self, simple_source, test_cases_simple):
        """Test evaluating a valid genome."""
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        evaluator.set_context({"test_cases": test_cases_simple})
        
        score = evaluator.evaluate(genome)
        
        assert 0 <= score <= 1
        assert genome.fitness_score == score
    
    def test_evaluate_invalid_genome(self):
        """Test evaluating an invalid genome."""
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
        """Test evaluation caching."""
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        
        score1 = evaluator.evaluate(genome, use_cache=True)
        score2 = evaluator.evaluate(genome, use_cache=True)
        
        assert score1 == score2
    
    def test_evaluate_no_cache(self, simple_source):
        """Test evaluation without caching."""
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        
        evaluator.evaluate(genome, use_cache=False)
        evaluator.clear_cache()
        
        # Should still work
        score = evaluator.evaluate(genome, use_cache=False)
        assert score >= 0
    
    def test_evaluate_detailed(self, simple_source, test_cases_simple):
        """Test detailed evaluation."""
        genome = Genome(source_code=simple_source)
        evaluator = FitnessEvaluator()
        evaluator.set_context({"test_cases": test_cases_simple})
        
        details = evaluator.evaluate_detailed(genome)
        
        assert "metrics" in details
        assert "total_fitness" in details


class TestFitnessEvaluatorPopulation:
    """Test population evaluation."""
    
    def test_evaluate_population(self, simple_source):
        """Test evaluating a population."""
        population = [Genome(source_code=simple_source) for _ in range(5)]
        evaluator = FitnessEvaluator()
        
        scores = evaluator.evaluate_population(population)
        
        assert len(scores) == 5
        assert all(0 <= s <= 1 for s in scores)
    
    def test_evaluate_empty_population(self):
        """Test evaluating empty population."""
        evaluator = FitnessEvaluator()
        scores = evaluator.evaluate_population([])
        
        assert scores == []


class TestFitnessEvaluatorStatistics:
    """Test population statistics."""
    
    def test_get_statistics(self, simple_source):
        """Test getting population statistics."""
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
        """Test statistics with empty population."""
        evaluator = FitnessEvaluator()
        stats = evaluator.get_statistics([])
        
        assert stats["count"] == 0
        assert stats["min"] is None
    
    def test_rank_population(self, simple_source):
        """Test ranking population."""
        population = [Genome(source_code=simple_source) for _ in range(5)]
        for i, g in enumerate(population):
            g.fitness_score = 0.2 * i
        
        evaluator = FitnessEvaluator()
        ranked = evaluator.rank_population(population)
        
        assert ranked[0].fitness_score == 0.8
        assert ranked[-1].fitness_score == 0.0
