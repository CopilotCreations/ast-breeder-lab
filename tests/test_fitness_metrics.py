"""Tests for fitness metrics."""

import pytest
from darwincode.core.genome import Genome
from darwincode.fitness.metrics import (
    TestPassMetric,
    ExecutionTimeMetric,
    ComplexityMetric,
    CorrectnessMetric,
)


class TestTestPassMetric:
    """Test the test pass metric."""
    
    def test_all_tests_pass(self, simple_source, test_cases_simple):
        """Test when all tests pass."""
        genome = Genome(source_code=simple_source)
        metric = TestPassMetric()
        
        context = {"test_cases": test_cases_simple}
        result = metric.evaluate(genome, context)
        
        assert result.score == 1.0
        assert result.raw_value["passed"] == 3
        assert result.raw_value["total"] == 3
    
    def test_some_tests_fail(self, simple_source):
        """Test when some tests fail."""
        genome = Genome(source_code=simple_source)
        metric = TestPassMetric()
        
        # One correct, one incorrect
        test_cases = [
            ("add", (2, 3), 5),   # Pass
            ("add", (2, 3), 10),  # Fail
        ]
        
        context = {"test_cases": test_cases}
        result = metric.evaluate(genome, context)
        
        assert result.score == 0.5
    
    def test_no_test_cases(self, simple_source):
        """Test with no test cases."""
        genome = Genome(source_code=simple_source)
        metric = TestPassMetric()
        
        result = metric.evaluate(genome, {})
        
        assert result.score == 0.5  # Default neutral score
    
    def test_invalid_genome(self):
        """Test with genome that fails to execute."""
        source = "def broken(): raise ValueError('oops')\nbroken()"
        genome = Genome(source_code=source)
        metric = TestPassMetric()
        
        context = {"test_cases": [("broken", (), None)]}
        result = metric.evaluate(genome, context)
        
        assert result.score == 0.0
    
    def test_callable_test_case(self, simple_source):
        """Test with callable test cases."""
        genome = Genome(source_code=simple_source)
        metric = TestPassMetric()
        
        def test_func(namespace):
            return namespace["add"](1, 1) == 2
        
        context = {"test_cases": [test_func]}
        result = metric.evaluate(genome, context)
        
        assert result.score == 1.0


class TestExecutionTimeMetric:
    """Test the execution time metric."""
    
    def test_fast_execution(self, simple_source):
        """Test fast execution gets high score."""
        genome = Genome(source_code=simple_source)
        metric = ExecutionTimeMetric(target_time=0.1, max_time=5.0)
        
        result = metric.evaluate(genome, {})
        
        assert result.score > 0.9  # Should be very fast
        assert result.raw_value["time"] < 0.1
    
    def test_with_benchmark_func(self, complex_source):
        """Test with benchmark function."""
        genome = Genome(source_code=complex_source)
        metric = ExecutionTimeMetric()
        
        context = {
            "benchmark_func": "fibonacci",
            "benchmark_args": (10,),
            "benchmark_iterations": 5
        }
        result = metric.evaluate(genome, context)
        
        assert result.score > 0
        assert "time" in result.raw_value
    
    def test_execution_error(self):
        """Test handling execution error."""
        source = "raise RuntimeError('error')"
        genome = Genome(source_code=source)
        metric = ExecutionTimeMetric()
        
        result = metric.evaluate(genome, {})
        
        assert result.score == 0.0
        assert "error" in result.raw_value


class TestComplexityMetric:
    """Test the complexity metric."""
    
    def test_simple_code(self):
        """Test simple code gets high score."""
        source = "x = 1"
        genome = Genome(source_code=source)
        metric = ComplexityMetric(target_complexity=10, max_complexity=100)
        
        result = metric.evaluate(genome, {})
        
        assert result.score > 0.8
    
    def test_complex_code(self, complex_source):
        """Test complex code gets lower score."""
        genome = Genome(source_code=complex_source)
        metric = ComplexityMetric(target_complexity=10, max_complexity=100)
        
        result = metric.evaluate(genome, {})
        
        assert 0 <= result.score <= 1
        assert result.raw_value["ast_nodes"] > 10
    
    def test_cyclomatic_complexity(self, complex_source):
        """Test cyclomatic complexity estimation."""
        genome = Genome(source_code=complex_source)
        metric = ComplexityMetric()
        
        result = metric.evaluate(genome, {})
        
        # Complex source has if statements and loops
        assert result.raw_value["cyclomatic"] > 1


class TestCorrectnessMetric:
    """Test the correctness metric."""
    
    def test_all_correct(self, simple_source):
        """Test when all outputs are correct."""
        genome = Genome(source_code=simple_source)
        metric = CorrectnessMetric()
        
        expected_outputs = {
            "add": [((1, 2), 3), ((5, 5), 10)],
            "multiply": [((2, 3), 6)]
        }
        
        context = {"expected_outputs": expected_outputs}
        result = metric.evaluate(genome, context)
        
        assert result.score == 1.0
        assert result.raw_value["correct"] == 3
    
    def test_some_incorrect(self, simple_source):
        """Test when some outputs are incorrect."""
        genome = Genome(source_code=simple_source)
        metric = CorrectnessMetric()
        
        expected_outputs = {
            "add": [((1, 2), 3), ((5, 5), 99)],  # Second is wrong
        }
        
        context = {"expected_outputs": expected_outputs}
        result = metric.evaluate(genome, context)
        
        assert result.score == 0.5
    
    def test_missing_function(self, simple_source):
        """Test when function is missing."""
        genome = Genome(source_code=simple_source)
        metric = CorrectnessMetric()
        
        expected_outputs = {
            "nonexistent": [((1,), 1)]
        }
        
        context = {"expected_outputs": expected_outputs}
        result = metric.evaluate(genome, context)
        
        assert result.score == 0.0
    
    def test_no_expected_outputs(self, simple_source):
        """Test with no expected outputs."""
        genome = Genome(source_code=simple_source)
        metric = CorrectnessMetric()
        
        result = metric.evaluate(genome, {})
        
        assert result.score == 0.5  # Neutral
