"""
Fitness evaluator for genome assessment.

The FitnessEvaluator combines multiple metrics to produce
an overall fitness score for each genome.
"""

import concurrent.futures
import logging
from typing import Optional

from darwincode.core.genome import Genome
from darwincode.fitness.metrics import (
    FitnessMetric,
    MetricResult,
    TestPassMetric,
    ExecutionTimeMetric,
    ComplexityMetric,
)

logger = logging.getLogger(__name__)


class FitnessEvaluator:
    """
    Evaluates genome fitness using multiple metrics.
    
    Attributes:
        metrics: List of fitness metrics to evaluate
        context: Evaluation context (test cases, benchmarks, etc.)
        max_execution_time: Maximum time allowed for evaluation
    """
    
    DEFAULT_METRICS = [
        TestPassMetric(weight=1.0),
        ExecutionTimeMetric(weight=0.3),
        ComplexityMetric(weight=0.2),
    ]
    
    def __init__(
        self,
        metrics: Optional[list[FitnessMetric]] = None,
        context: Optional[dict] = None,
        max_execution_time: float = 5.0,
        parallel: bool = False,
        max_workers: int = 4
    ):
        """
        Initialize the fitness evaluator.
        
        Args:
            metrics: List of fitness metrics (uses defaults if None)
            context: Evaluation context with test cases etc.
            max_execution_time: Maximum time for single evaluation
            parallel: Enable parallel evaluation
            max_workers: Number of parallel workers
        """
        self.metrics = metrics or self.DEFAULT_METRICS.copy()
        self.context = context or {}
        self.max_execution_time = max_execution_time
        self.parallel = parallel
        self.max_workers = max_workers
        self._evaluation_cache: dict[str, float] = {}
    
    def add_metric(self, metric: FitnessMetric) -> None:
        """Add a fitness metric to the evaluator.

        Args:
            metric: The fitness metric to add to the evaluation pipeline.
        """
        self.metrics.append(metric)
    
    def set_context(self, context: dict) -> None:
        """Set the evaluation context.

        Args:
            context: Dictionary containing evaluation context such as test cases,
                benchmarks, and other data needed by metrics.
        """
        self.context = context
    
    def update_context(self, **kwargs) -> None:
        """Update specific context values.

        Args:
            **kwargs: Key-value pairs to update in the evaluation context.
        """
        self.context.update(kwargs)
    
    def evaluate(self, genome: Genome, use_cache: bool = True) -> float:
        """
        Evaluate a genome and return its fitness score.
        
        Args:
            genome: The genome to evaluate
            use_cache: Whether to use cached results
            
        Returns:
            The fitness score (0.0 to 1.0)
        """
        # Check cache
        genome_hash = genome.get_hash()
        if use_cache and genome_hash in self._evaluation_cache:
            genome.fitness_score = self._evaluation_cache[genome_hash]
            return genome.fitness_score
        
        # Check validity
        if not genome.is_valid():
            genome.fitness_score = 0.0
            genome.metadata["fitness_details"] = {"error": "Invalid genome"}
            return 0.0
        
        # Evaluate all metrics
        results: list[MetricResult] = []
        for metric in self.metrics:
            try:
                result = metric.evaluate(genome, self.context)
                results.append(result)
            except Exception as e:
                logger.warning(f"Metric {metric.name} failed: {e}")
                results.append(MetricResult(
                    name=metric.name,
                    score=0.0,
                    weight=metric.weight,
                    raw_value={"error": str(e)},
                    details=f"Evaluation error: {e}"
                ))
        
        # Calculate weighted average
        total_weight = sum(r.weight for r in results)
        if total_weight > 0:
            fitness = sum(r.weighted_score for r in results) / total_weight
        else:
            fitness = 0.0
        
        # Clamp to [0, 1]
        fitness = max(0.0, min(1.0, fitness))
        
        # Store results
        genome.fitness_score = fitness
        genome.metadata["fitness_details"] = {
            "metrics": {r.name: {"score": r.score, "details": r.details} for r in results},
            "total_fitness": fitness
        }
        
        # Cache result
        if use_cache:
            self._evaluation_cache[genome_hash] = fitness
        
        return fitness
    
    def evaluate_detailed(self, genome: Genome) -> dict:
        """Evaluate a genome and return detailed results.

        Args:
            genome: The genome to evaluate.

        Returns:
            Dictionary with detailed metric results including individual metric
            scores, details, and the total fitness score.
        """
        self.evaluate(genome, use_cache=False)
        return genome.metadata.get("fitness_details", {})
    
    def evaluate_population(
        self, 
        population: list[Genome],
        use_cache: bool = True
    ) -> list[float]:
        """
        Evaluate all genomes in a population.
        
        Args:
            population: List of genomes to evaluate
            use_cache: Whether to use cached results
            
        Returns:
            List of fitness scores
        """
        if self.parallel and len(population) > 1:
            return self._evaluate_parallel(population, use_cache)
        else:
            return [self.evaluate(g, use_cache) for g in population]
    
    def _evaluate_parallel(
        self, 
        population: list[Genome],
        use_cache: bool
    ) -> list[float]:
        """Evaluate population in parallel using a thread pool.

        Args:
            population: List of genomes to evaluate.
            use_cache: Whether to use cached results for previously evaluated genomes.

        Returns:
            List of fitness scores in the same order as the input population.
        """
        scores = [None] * len(population)
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_idx = {
                executor.submit(self.evaluate, genome, use_cache): idx
                for idx, genome in enumerate(population)
            }
            
            for future in concurrent.futures.as_completed(future_to_idx):
                idx = future_to_idx[future]
                try:
                    scores[idx] = future.result()
                except Exception as e:
                    logger.error(f"Parallel evaluation failed: {e}")
                    scores[idx] = 0.0
        
        return scores
    
    def get_statistics(self, population: list[Genome]) -> dict:
        """
        Get fitness statistics for a population.
        
        Args:
            population: List of evaluated genomes
            
        Returns:
            Dictionary with statistics
        """
        scores = [g.fitness_score for g in population if g.fitness_score is not None]
        
        if not scores:
            return {
                "count": 0,
                "min": None,
                "max": None,
                "mean": None,
                "median": None
            }
        
        sorted_scores = sorted(scores)
        n = len(scores)
        
        return {
            "count": n,
            "min": min(scores),
            "max": max(scores),
            "mean": sum(scores) / n,
            "median": sorted_scores[n // 2] if n % 2 else (sorted_scores[n // 2 - 1] + sorted_scores[n // 2]) / 2
        }
    
    def clear_cache(self) -> None:
        """Clear the evaluation cache.

        Removes all cached fitness scores, forcing re-evaluation of genomes
        on subsequent calls to evaluate().
        """
        self._evaluation_cache.clear()
    
    def rank_population(self, population: list[Genome]) -> list[Genome]:
        """
        Return population sorted by fitness (highest first).
        
        Args:
            population: List of evaluated genomes
            
        Returns:
            Sorted list of genomes
        """
        return sorted(
            population,
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf"),
            reverse=True
        )
