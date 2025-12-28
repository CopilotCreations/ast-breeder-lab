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
        """Test default initialization."""
        engine = MutationEngine()
        
        assert engine.mutation_rate == 0.3
        assert engine.max_mutations == 3
        assert len(engine.operators) > 0
    
    def test_custom_init(self):
        """Test custom initialization."""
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
        """Test mutation rate is clamped to [0, 1]."""
        engine1 = MutationEngine(mutation_rate=1.5)
        engine2 = MutationEngine(mutation_rate=-0.5)
        
        assert engine1.mutation_rate == 1.0
        assert engine2.mutation_rate == 0.0


class TestMutationEngineOperators:
    """Test operator management."""
    
    def test_add_operator(self):
        """Test adding an operator."""
        engine = MutationEngine(operators=[])
        engine.add_operator(RenameVariableMutation())
        
        assert len(engine.operators) == 1
    
    def test_remove_operator(self):
        """Test removing an operator."""
        engine = MutationEngine(operators=[
            RenameVariableMutation(),
            ConstantMutation()
        ])
        
        removed = engine.remove_operator("rename_variable")
        
        assert removed
        assert len(engine.operators) == 1
    
    def test_remove_nonexistent_operator(self):
        """Test removing non-existent operator."""
        engine = MutationEngine(operators=[])
        removed = engine.remove_operator("nonexistent")
        
        assert not removed
    
    def test_get_applicable_operators(self, simple_source):
        """Test getting applicable operators."""
        genome = Genome(source_code=simple_source)
        engine = MutationEngine()
        
        applicable = engine.get_applicable_operators(genome)
        
        assert len(applicable) > 0


class TestMutationEngineMutate:
    """Test genome mutation."""
    
    def test_mutate_basic(self, simple_source):
        """Test basic mutation."""
        genome = Genome(source_code=simple_source)
        engine = MutationEngine(mutation_rate=1.0)  # Always mutate
        
        new_genome, mutations = engine.mutate(genome, force=True)
        
        assert new_genome is not genome
        assert new_genome.genome_id != genome.genome_id
        assert new_genome.parent_id == genome.genome_id
        assert new_genome.generation == genome.generation + 1
        assert len(mutations) > 0
    
    def test_mutate_force(self, simple_source):
        """Test forced mutation."""
        genome = Genome(source_code=simple_source)
        engine = MutationEngine(mutation_rate=0.0)  # Never mutate normally
        
        new_genome, mutations = engine.mutate(genome, force=True)
        
        # Should still mutate when forced
        assert len(mutations) > 0
    
    def test_mutate_preserves_validity(self, complex_source):
        """Test that mutation produces valid genome."""
        genome = Genome(source_code=complex_source)
        engine = MutationEngine(mutation_rate=1.0)
        
        for _ in range(10):  # Multiple attempts
            new_genome, _ = engine.mutate(genome, force=True)
            assert new_genome.is_valid()
    
    def test_mutation_history(self, simple_source):
        """Test mutation history tracking."""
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
        """Test mutating a population."""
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
        """Test that elite genomes are preserved."""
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
        """Test handling empty population."""
        engine = MutationEngine()
        new_pop, stats = engine.mutate_population([])
        
        assert new_pop == []
        assert stats["total_mutations"] == 0
