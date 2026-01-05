"""
Fitness metrics for genome evaluation.

Each metric implements a specific aspect of fitness measurement
that contributes to the overall fitness score.
"""

import ast
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Optional

from darwincode.core.genome import Genome


@dataclass
class MetricResult:
    """Result of a fitness metric evaluation."""
    name: str
    score: float
    weight: float
    raw_value: Any
    details: Optional[str] = None
    
    @property
    def weighted_score(self) -> float:
        """Calculate the weighted score.
        
        Returns:
            float: The score multiplied by the weight.
        """
        return self.score * self.weight


class FitnessMetric(ABC):
    """Base class for fitness metrics."""
    
    name: str = "base_metric"
    weight: float = 1.0
    
    @abstractmethod
    def evaluate(self, genome: Genome, context: dict) -> MetricResult:
        """
        Evaluate the metric for a genome.
        
        Args:
            genome: The genome to evaluate
            context: Evaluation context (test functions, etc.)
            
        Returns:
            MetricResult with the evaluation results
        """
        pass


class TestPassMetric(FitnessMetric):
    """Measures fitness based on test suite pass rate."""
    
    name = "test_pass"
    weight = 1.0
    
    def __init__(self, weight: float = 1.0):
        """Initialize with optional weight.
        
        Args:
            weight: The weight to apply to this metric's score. Defaults to 1.0.
        """
        self.weight = weight
    
    def evaluate(self, genome: Genome, context: dict) -> MetricResult:
        """Evaluate based on test pass rate.
        
        Args:
            genome: The genome to evaluate.
            context: Evaluation context. Should contain:
                - test_cases: List of (test_func, expected_result) or callable
                  test functions that take a namespace and return bool.
        
        Returns:
            MetricResult: Contains pass rate score and details about failures.
        """
        test_cases = context.get("test_cases", [])
        
        if not test_cases:
            return MetricResult(
                name=self.name,
                score=0.5,
                weight=self.weight,
                raw_value={"passed": 0, "total": 0},
                details="No test cases provided"
            )
        
        # Execute genome and get namespace
        try:
            namespace = genome.execute()
        except Exception as e:
            return MetricResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                raw_value={"error": str(e)},
                details=f"Execution failed: {e}"
            )
        
        passed = 0
        total = len(test_cases)
        failures = []
        
        for i, test_case in enumerate(test_cases):
            try:
                if callable(test_case):
                    # Test function that takes namespace
                    result = test_case(namespace)
                    if result:
                        passed += 1
                    else:
                        failures.append(f"Test {i+1}: assertion failed")
                elif isinstance(test_case, tuple) and len(test_case) == 3:
                    # (function_name, args, expected)
                    func_name, args, expected = test_case
                    if func_name in namespace:
                        actual = namespace[func_name](*args)
                        if actual == expected:
                            passed += 1
                        else:
                            failures.append(f"Test {i+1}: expected {expected}, got {actual}")
                    else:
                        failures.append(f"Test {i+1}: function '{func_name}' not found")
                else:
                    failures.append(f"Test {i+1}: invalid test case format")
            except Exception as e:
                failures.append(f"Test {i+1}: {e}")
        
        score = passed / total if total > 0 else 0.0
        
        return MetricResult(
            name=self.name,
            score=score,
            weight=self.weight,
            raw_value={"passed": passed, "total": total, "failures": failures},
            details=f"Passed {passed}/{total} tests"
        )


class ExecutionTimeMetric(FitnessMetric):
    """Measures fitness based on execution time (lower is better)."""
    
    name = "execution_time"
    weight = 0.3
    
    def __init__(self, weight: float = 0.3, max_time: float = 5.0, target_time: float = 0.01):
        """
        Initialize with optional parameters.
        
        Args:
            weight: Metric weight
            max_time: Maximum allowed execution time
            target_time: Target execution time for max score
        """
        self.weight = weight
        self.max_time = max_time
        self.target_time = target_time
    
    def evaluate(self, genome: Genome, context: dict) -> MetricResult:
        """Evaluate based on execution time.
        
        Args:
            genome: The genome to evaluate.
            context: Evaluation context. May contain:
                - benchmark_func: Optional function name to benchmark.
                - benchmark_args: Optional arguments for benchmark function.
                - benchmark_iterations: Number of iterations for timing. Defaults to 10.
        
        Returns:
            MetricResult: Contains time-based score (faster is better) and timing details.
        """
        benchmark_func = context.get("benchmark_func")
        benchmark_args = context.get("benchmark_args", ())
        iterations = context.get("benchmark_iterations", 10)
        
        try:
            # Time the execution
            start = time.perf_counter()
            namespace = genome.execute()
            base_time = time.perf_counter() - start
            
            # If benchmark function specified, time it separately
            if benchmark_func and benchmark_func in namespace:
                func = namespace[benchmark_func]
                times = []
                for _ in range(iterations):
                    start = time.perf_counter()
                    func(*benchmark_args)
                    times.append(time.perf_counter() - start)
                execution_time = sum(times) / len(times)
            else:
                execution_time = base_time
            
        except Exception as e:
            return MetricResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                raw_value={"error": str(e)},
                details=f"Execution failed: {e}"
            )
        
        # Calculate score (faster is better)
        if execution_time >= self.max_time:
            score = 0.0
        elif execution_time <= self.target_time:
            score = 1.0
        else:
            # Linear interpolation between target and max
            score = 1.0 - (execution_time - self.target_time) / (self.max_time - self.target_time)
        
        return MetricResult(
            name=self.name,
            score=score,
            weight=self.weight,
            raw_value={"time": execution_time},
            details=f"Execution time: {execution_time:.4f}s"
        )


class ComplexityMetric(FitnessMetric):
    """Measures fitness based on code complexity (lower is better)."""
    
    name = "complexity"
    weight = 0.2
    
    def __init__(self, weight: float = 0.2, max_complexity: int = 200, target_complexity: int = 20):
        """
        Initialize with optional parameters.
        
        Args:
            weight: Metric weight
            max_complexity: Maximum acceptable complexity
            target_complexity: Target complexity for max score
        """
        self.weight = weight
        self.max_complexity = max_complexity
        self.target_complexity = target_complexity
    
    def evaluate(self, genome: Genome, context: dict) -> MetricResult:
        """Evaluate based on AST complexity.
        
        Args:
            genome: The genome to evaluate.
            context: Evaluation context (not used by this metric).
        
        Returns:
            MetricResult: Contains complexity score (less complex is better) and
                detailed metrics including node count, function count, and
                cyclomatic complexity estimate.
        """
        complexity = genome.get_complexity()
        
        # Calculate score (less complex is better)
        if complexity >= self.max_complexity:
            score = 0.0
        elif complexity <= self.target_complexity:
            score = 1.0
        else:
            score = 1.0 - (complexity - self.target_complexity) / (self.max_complexity - self.target_complexity)
        
        # Additional complexity measures
        num_functions = len(genome.get_functions())
        num_variables = len(genome.get_variables())
        
        # Calculate cyclomatic complexity approximation
        cyclomatic = self._estimate_cyclomatic(genome.ast_tree)
        
        return MetricResult(
            name=self.name,
            score=score,
            weight=self.weight,
            raw_value={
                "ast_nodes": complexity,
                "functions": num_functions,
                "variables": num_variables,
                "cyclomatic": cyclomatic
            },
            details=f"Complexity: {complexity} nodes, cyclomatic: {cyclomatic}"
        )
    
    def _estimate_cyclomatic(self, tree: ast.AST) -> int:
        """Estimate cyclomatic complexity from AST.
        
        Counts decision points (if, while, for, except, boolean operators,
        comprehensions) to approximate McCabe cyclomatic complexity.
        
        Args:
            tree: The AST node to analyze.
        
        Returns:
            int: Estimated cyclomatic complexity (1 + number of decision points).
        """
        complexity = 1  # Base complexity
        
        for node in ast.walk(tree):
            # Each decision point adds 1
            if isinstance(node, (ast.If, ast.While, ast.For)):
                complexity += 1
            elif isinstance(node, ast.ExceptHandler):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                # Each 'and'/'or' adds 1
                complexity += len(node.values) - 1
            elif isinstance(node, ast.comprehension):
                complexity += 1
                if node.ifs:
                    complexity += len(node.ifs)
        
        return complexity


class CorrectnessMetric(FitnessMetric):
    """Measures fitness based on correctness of output values."""
    
    name = "correctness"
    weight = 1.0
    
    def __init__(self, weight: float = 1.0):
        """Initialize with optional weight.
        
        Args:
            weight: The weight to apply to this metric's score. Defaults to 1.0.
        """
        self.weight = weight
    
    def evaluate(self, genome: Genome, context: dict) -> MetricResult:
        """Evaluate based on output correctness.
        
        Args:
            genome: The genome to evaluate.
            context: Evaluation context. Should contain:
                - expected_outputs: Dict mapping function names to lists of
                  (args, expected_result) tuples.
        
        Returns:
            MetricResult: Contains correctness score (correct/total) and error details.
        """
        expected_outputs = context.get("expected_outputs", {})
        
        if not expected_outputs:
            return MetricResult(
                name=self.name,
                score=0.5,
                weight=self.weight,
                raw_value={},
                details="No expected outputs provided"
            )
        
        try:
            namespace = genome.execute()
        except Exception as e:
            return MetricResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                raw_value={"error": str(e)},
                details=f"Execution failed: {e}"
            )
        
        total_tests = 0
        correct = 0
        errors = []
        
        for func_name, test_cases in expected_outputs.items():
            if func_name not in namespace:
                errors.append(f"Function '{func_name}' not found")
                total_tests += len(test_cases)
                continue
            
            func = namespace[func_name]
            for args, expected in test_cases:
                total_tests += 1
                try:
                    actual = func(*args)
                    if actual == expected:
                        correct += 1
                    else:
                        errors.append(f"{func_name}{args} = {actual}, expected {expected}")
                except Exception as e:
                    errors.append(f"{func_name}{args} raised {e}")
        
        score = correct / total_tests if total_tests > 0 else 0.0
        
        return MetricResult(
            name=self.name,
            score=score,
            weight=self.weight,
            raw_value={"correct": correct, "total": total_tests, "errors": errors[:5]},
            details=f"Correct: {correct}/{total_tests}"
        )
