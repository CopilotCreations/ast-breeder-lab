"""Tests for the MutationEngine."""

import pytest
from darwincode.core.genome import Genome
from darwincode.mutations.engine import MutationEngine
from darwincode.mutations.operators import (
    RenameVariableMutation,
    ConstantMutation,
)


class TestMutationEngineInit:
    """Test mutation engine initialization."""
    
    def test_default_init(self):
        """Test default initialization.

        Verifies that a MutationEngine created without arguments has
        the expected default values for mutation_rate, max_mutations,
        and operators.
        """
        engine = MutationEngine()
        
        assert engine.mutation_rate == 0.3
        assert engine.max_mutations == 3
        assert len(engine.operators) > 0
    
    def test_custom_init(self):
        """Test custom initialization.

        Verifies that a MutationEngine can be initialized with custom
        operators, mutation_rate, and max_mutations values.
        """
        operators = [RenameVariableMutation()]
        engine = MutationEngine(
            operators=operators,
            mutation_rate=0.5,
            max_mutations=2
        )
        
        assert engine.mutation_rate == 0.5
        assert engine.max_mutations == 2
        assert len(engine.operators) == 1
    
    def test_mutation_rate_clamped(self):
        """Test mutation rate is clamped to [0, 1].

        Verifies that mutation rates outside the valid range are
        clamped to the nearest boundary (0.0 or 1.0).
        """
        engine1 = MutationEngine(mutation_rate=1.5)
        engine2 = MutationEngine(mutation_rate=-0.5)
        
        assert engine1.mutation_rate == 1.0
        assert engine2.mutation_rate == 0.0


class TestMutationEngineOperators:
    """Test operator management."""
    
    def test_add_operator(self):
        """Test adding an operator.

        Verifies that a mutation operator can be added to an engine
        that was initialized with an empty operator list.
        """
        engine = MutationEngine(operators=[])
        engine.add_operator(RenameVariableMutation())
        
        assert len(engine.operators) == 1
    
    def test_remove_operator(self):
        """Test removing an operator.

        Verifies that an operator can be successfully removed by name
        and the engine's operator list is updated accordingly.
        """
        engine = MutationEngine(operators=[
            RenameVariableMutation(),
            ConstantMutation()
        ])
        
        removed = engine.remove_operator("rename_variable")
        
        assert removed
        assert len(engine.operators) == 1
    
    def test_remove_nonexistent_operator(self):
        """Test removing non-existent operator.

        Verifies that attempting to remove an operator that doesn't
        exist returns False and doesn't raise an exception.
        """
        engine = MutationEngine(operators=[])
        removed = engine.remove_operator("nonexistent")
        
        assert not removed
    
    def test_get_applicable_operators(self, simple_source):
        """Test getting applicable operators.

        Args:
            simple_source: Pytest fixture providing simple Python source code.

        Verifies that the engine can identify which operators are
        applicable to a given genome based on its structure.
        """
        genome = Genome(source_code=simple_source)
        engine = MutationEngine()
        
        applicable = engine.get_applicable_operators(genome)
        
        assert len(applicable) > 0


class TestMutationEngineMutate:
    """Test genome mutation."""
    
    def test_mutate_basic(self, simple_source):
        """Test basic mutation.

        Args:
            simple_source: Pytest fixture providing simple Python source code.

        Verifies that mutating a genome creates a new genome with a
        different ID, correct parent reference, incremented generation,
        and at least one mutation applied.
        """
        genome = Genome(source_code=simple_source)
        engine = MutationEngine(mutation_rate=1.0)  # Always mutate
        
        new_genome, mutations = engine.mutate(genome, force=True)
        
        assert new_genome is not genome
        assert new_genome.genome_id != genome.genome_id
        assert new_genome.parent_id == genome.genome_id
        assert new_genome.generation == genome.generation + 1
        assert len(mutations) > 0
    
    def test_mutate_force(self, simple_source):
        """Test forced mutation.

        Args:
            simple_source: Pytest fixture providing simple Python source code.

        Verifies that setting force=True causes mutation even when
        the mutation_rate is 0.
        """
        genome = Genome(source_code=simple_source)
        engine = MutationEngine(mutation_rate=0.0)  # Never mutate normally
        
        new_genome, mutations = engine.mutate(genome, force=True)
        
        # Should still mutate when forced
        assert len(mutations) > 0
    
    def test_mutate_preserves_validity(self, complex_source):
        """Test that mutation produces valid genome.

        Args:
            complex_source: Pytest fixture providing complex Python source code.

        Verifies that after multiple mutation attempts, the resulting
        genomes remain syntactically valid Python code.
        """
        genome = Genome(source_code=complex_source)
        engine = MutationEngine(mutation_rate=1.0)
        
        for _ in range(10):  # Multiple attempts
            new_genome, _ = engine.mutate(genome, force=True)
            assert new_genome.is_valid()
    
    def test_mutation_history(self, simple_source):
        """Test mutation history tracking.

        Args:
            simple_source: Pytest fixture providing simple Python source code.

        Verifies that the engine tracks mutation history and can
        report the correct number of mutations performed.
        """
        genome = Genome(source_code=simple_source)
        engine = MutationEngine()
        engine.clear_history()
        
        engine.mutate(genome, force=True)
        engine.mutate(genome, force=True)
        
        history = engine.get_history()
        assert len(history) == 2


class TestMutationEnginePopulation:
    """Test population mutation."""
    
    def test_mutate_population(self, simple_source):
        """Test mutating a population.

        Args:
            simple_source: Pytest fixture providing simple Python source code.

        Verifies that mutating a population returns a new population
        of the same size with the expected number of elite genomes
        preserved.
        """
        population = [
            Genome(source_code=simple_source) for _ in range(5)
        ]
        for i, g in enumerate(population):
            g.fitness_score = i * 0.2
        
        engine = MutationEngine(mutation_rate=1.0)
        
        new_pop, stats = engine.mutate_population(population, elite_count=1)
        
        assert len(new_pop) == len(population)
        assert stats["elite_preserved"] == 1
    
    def test_elite_preservation(self, simple_source):
        """Test that elite genomes are preserved.

        Args:
            simple_source: Pytest fixture providing simple Python source code.

        Verifies that the specified number of elite genomes are
        preserved during population mutation and marked with the
        'elite' metadata flag.
        """
        population = [
            Genome(source_code=simple_source) for _ in range(5)
        ]
        # Best genome
        population[0].fitness_score = 1.0
        for i, g in enumerate(population[1:], 1):
            g.fitness_score = 0.1 * i
        
        engine = MutationEngine()
        new_pop, stats = engine.mutate_population(population, elite_count=2)
        
        # Elite should be marked
        elite_count = sum(1 for g in new_pop if g.metadata.get("elite"))
        assert elite_count == 2
    
    def test_empty_population(self):
        """Test handling empty population.

        Verifies that mutating an empty population returns an empty
        list and stats indicating zero mutations performed.
        """
        engine = MutationEngine()
        new_pop, stats = engine.mutate_population([])
        
        assert new_pop == []
        assert stats["total_mutations"] == 0
