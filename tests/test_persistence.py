"""Tests for the SpecimenPersistence class."""

import json
import os
import tempfile
import pytest
from darwincode.core.genome import Genome
from darwincode.core.lineage import LineageTracker
from darwincode.evolution.persistence import SpecimenPersistence


class TestPersistenceInit:
    """Test persistence initialization."""
    
    def test_default_init(self):
        """Test default initialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            
            assert persistence.run_id is not None
            assert os.path.exists(persistence.run_dir)
    
    def test_custom_run_id(self):
        """Test with custom run ID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir, run_id="test_run")
            
            assert persistence.run_id == "test_run"
            assert "test_run" in str(persistence.run_dir)
    
    def test_directories_created(self):
        """Test that directories are created."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            
            assert os.path.exists(persistence.run_dir / "genomes")
            assert os.path.exists(persistence.run_dir / "generations")


class TestGenomePersistence:
    """Test genome saving and loading."""
    
    def test_save_genome(self, simple_source):
        """Test saving a genome."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            genome = Genome(source_code=simple_source)
            genome.fitness_score = 0.75
            
            filepath = persistence.save_genome(genome)
            
            assert os.path.exists(filepath)
            
            # Also check .py file was created
            py_path = persistence.run_dir / "genomes" / f"{genome.genome_id}.py"
            assert os.path.exists(py_path)
    
    def test_load_genome(self, simple_source):
        """Test loading a genome."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            original = Genome(source_code=simple_source)
            original.fitness_score = 0.8
            
            persistence.save_genome(original)
            loaded = persistence.load_genome(original.genome_id)
            
            assert loaded is not None
            assert loaded.genome_id == original.genome_id
            assert loaded.fitness_score == 0.8
    
    def test_load_nonexistent_genome(self):
        """Test loading non-existent genome."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            
            loaded = persistence.load_genome("nonexistent")
            
            assert loaded is None
    
    def test_save_genome_custom_filename(self, simple_source):
        """Test saving genome with custom filename."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            genome = Genome(source_code=simple_source)
            
            filepath = persistence.save_genome(genome, filename="custom.json")
            
            assert filepath.endswith("custom.json")
            assert os.path.exists(filepath)


class TestGenerationPersistence:
    """Test generation saving."""
    
    def test_save_generation(self, simple_source):
        """Test saving a generation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            population = [Genome(source_code=simple_source) for _ in range(3)]
            for i, g in enumerate(population):
                g.fitness_score = i * 0.3
            
            stats = {"avg_fitness": 0.3, "best_fitness": 0.6}
            
            filepath = persistence.save_generation(5, population, stats)
            
            assert os.path.exists(filepath)
            
            # Verify content
            with open(filepath) as f:
                data = json.load(f)
            
            assert data["generation"] == 5
            assert len(data["population"]) == 3
            assert data["statistics"]["avg_fitness"] == 0.3


class TestLineagePersistence:
    """Test lineage saving."""
    
    def test_save_lineage(self):
        """Test saving lineage."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            
            tracker = LineageTracker()
            tracker.add_genome("root", parent_id=None, generation=0, fitness_score=0.5)
            tracker.add_genome("child", parent_id="root", generation=1, fitness_score=0.7)
            
            filepath = persistence.save_lineage(tracker)
            
            assert os.path.exists(filepath)
            
            # Tree file should also exist
            tree_path = persistence.run_dir / "lineage_tree.txt"
            assert os.path.exists(tree_path)


class TestSummaryPersistence:
    """Test evolution summary saving."""
    
    def test_save_evolution_summary(self, simple_source):
        """Test saving evolution summary."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            
            best = Genome(source_code=simple_source)
            best.fitness_score = 0.95
            
            config = {"population_size": 20, "max_generations": 50}
            stats = {"avg_fitness": 0.7, "best_fitness": 0.95}
            history = [{"generation": 1, "best_fitness": 0.5}]
            
            filepath = persistence.save_evolution_summary(config, best, stats, history)
            
            assert os.path.exists(filepath)
            
            with open(filepath) as f:
                data = json.load(f)
            
            assert data["best_genome"]["fitness"] == 0.95
            assert data["configuration"]["population_size"] == 20


class TestListOperations:
    """Test listing operations."""
    
    def test_list_genomes(self, simple_source):
        """Test listing saved genomes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            
            for i in range(3):
                g = Genome(source_code=simple_source)
                persistence.save_genome(g)
            
            genomes = persistence.list_genomes()
            
            assert len(genomes) == 3
    
    def test_list_generations(self, simple_source):
        """Test listing saved generations."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir)
            
            population = [Genome(source_code=simple_source)]
            population[0].fitness_score = 0.5
            
            persistence.save_generation(1, population, {})
            persistence.save_generation(2, population, {})
            persistence.save_generation(5, population, {})
            
            generations = persistence.list_generations()
            
            assert generations == [1, 2, 5]
    
    def test_get_run_dir(self):
        """Test getting run directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence = SpecimenPersistence(base_dir=tmpdir, run_id="test")
            
            run_dir = persistence.get_run_dir()
            
            assert "test" in run_dir
