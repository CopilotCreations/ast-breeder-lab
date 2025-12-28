"""Tests for the LineageTracker class."""

import pytest
from darwincode.core.lineage import LineageTracker, LineageNode


class TestLineageTrackerBasic:
    """Test basic lineage tracking functionality."""
    
    def test_add_root_genome(self):
        """Test adding a root genome."""
        tracker = LineageTracker()
        node = tracker.add_genome("genome1", parent_id=None, generation=0, fitness_score=0.5)
        
        assert node.genome_id == "genome1"
        assert node.parent_id is None
        assert node.generation == 0
        assert node.fitness_score == 0.5
    
    def test_add_child_genome(self):
        """Test adding a child genome."""
        tracker = LineageTracker()
        tracker.add_genome("parent", parent_id=None, generation=0)
        node = tracker.add_genome("child", parent_id="parent", generation=1)
        
        assert node.parent_id == "parent"
        parent = tracker.get_node("parent")
        assert "child" in parent.children
    
    def test_get_node(self):
        """Test retrieving a node."""
        tracker = LineageTracker()
        tracker.add_genome("test", parent_id=None, generation=0, fitness_score=0.8)
        
        node = tracker.get_node("test")
        assert node is not None
        assert node.fitness_score == 0.8
        
        missing = tracker.get_node("nonexistent")
        assert missing is None
    
    def test_update_fitness(self):
        """Test updating fitness score."""
        tracker = LineageTracker()
        tracker.add_genome("genome1", parent_id=None, generation=0, fitness_score=0.3)
        
        tracker.update_fitness("genome1", 0.9)
        
        node = tracker.get_node("genome1")
        assert node.fitness_score == 0.9


class TestLineageTrackerNavigation:
    """Test lineage navigation methods."""
    
    @pytest.fixture
    def family_tree(self):
        """Create a multi-generation family tree."""
        tracker = LineageTracker()
        tracker.add_genome("root", parent_id=None, generation=0, fitness_score=0.1)
        tracker.add_genome("child1", parent_id="root", generation=1, fitness_score=0.3)
        tracker.add_genome("child2", parent_id="root", generation=1, fitness_score=0.2)
        tracker.add_genome("grandchild1", parent_id="child1", generation=2, fitness_score=0.5)
        tracker.add_genome("grandchild2", parent_id="child1", generation=2, fitness_score=0.4)
        tracker.add_genome("grandchild3", parent_id="child2", generation=2, fitness_score=0.6)
        return tracker
    
    def test_get_ancestors(self, family_tree):
        """Test getting ancestors."""
        ancestors = family_tree.get_ancestors("grandchild1")
        
        assert len(ancestors) == 2
        ancestor_ids = [a.genome_id for a in ancestors]
        assert "child1" in ancestor_ids
        assert "root" in ancestor_ids
    
    def test_get_descendants(self, family_tree):
        """Test getting descendants."""
        descendants = family_tree.get_descendants("root")
        
        assert len(descendants) == 5  # 2 children + 3 grandchildren
    
    def test_get_generation(self, family_tree):
        """Test getting genomes by generation."""
        gen0 = family_tree.get_generation(0)
        gen1 = family_tree.get_generation(1)
        gen2 = family_tree.get_generation(2)
        
        assert len(gen0) == 1
        assert len(gen1) == 2
        assert len(gen2) == 3
    
    def test_get_best_in_generation(self, family_tree):
        """Test getting best genome in generation."""
        best_gen2 = family_tree.get_best_in_generation(2)
        
        assert best_gen2.genome_id == "grandchild3"
        assert best_gen2.fitness_score == 0.6
    
    def test_get_lineage_path(self, family_tree):
        """Test getting full lineage path."""
        path = family_tree.get_lineage_path("grandchild2")
        
        assert len(path) == 3
        assert path[0].genome_id == "root"
        assert path[1].genome_id == "child1"
        assert path[2].genome_id == "grandchild2"


class TestLineageTrackerStatistics:
    """Test lineage statistics."""
    
    def test_get_statistics_empty(self):
        """Test statistics on empty tracker."""
        tracker = LineageTracker()
        stats = tracker.get_statistics()
        
        assert stats["total_genomes"] == 0
        assert stats["avg_fitness"] is None
    
    def test_get_statistics(self):
        """Test statistics calculation."""
        tracker = LineageTracker()
        tracker.add_genome("g1", parent_id=None, generation=0, fitness_score=0.2)
        tracker.add_genome("g2", parent_id="g1", generation=1, fitness_score=0.4)
        tracker.add_genome("g3", parent_id="g1", generation=1, fitness_score=0.6)
        
        stats = tracker.get_statistics()
        
        assert stats["total_genomes"] == 3
        assert stats["total_generations"] == 2
        assert stats["avg_fitness"] == pytest.approx(0.4, rel=1e-2)
        assert stats["best_fitness"] == 0.6
        assert stats["worst_fitness"] == 0.2


class TestLineageTrackerSerialization:
    """Test lineage serialization."""
    
    def test_to_dict(self):
        """Test serializing lineage to dictionary."""
        tracker = LineageTracker()
        tracker.add_genome("g1", parent_id=None, generation=0, fitness_score=0.5)
        tracker.add_genome("g2", parent_id="g1", generation=1, fitness_score=0.7)
        
        data = tracker.to_dict()
        
        assert "nodes" in data
        assert "roots" in data
        assert "statistics" in data
        assert "g1" in data["nodes"]
        assert "g2" in data["nodes"]
    
    def test_format_tree(self):
        """Test tree formatting."""
        tracker = LineageTracker()
        tracker.add_genome("root", parent_id=None, generation=0, fitness_score=0.5)
        tracker.add_genome("child", parent_id="root", generation=1, fitness_score=0.7)
        
        tree_str = tracker.format_tree()
        
        assert "root" in tree_str
        assert "child" in tree_str
        assert "gen=0" in tree_str
        assert "gen=1" in tree_str
