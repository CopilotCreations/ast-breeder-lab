"""Tests for the LineageTracker class."""

import pytest
from darwincode.core.lineage import LineageTracker, LineageNode


class TestLineageTrackerBasic:
    """Test basic lineage tracking functionality."""
    
    def test_add_root_genome(self):
        """Test adding a root genome with no parent.

        Verifies that a root genome can be added to the tracker and that
        all properties are correctly set including genome_id, parent_id,
        generation, and fitness_score.
        """
        tracker = LineageTracker()
        node = tracker.add_genome("genome1", parent_id=None, generation=0, fitness_score=0.5)
        
        assert node.genome_id == "genome1"
        assert node.parent_id is None
        assert node.generation == 0
        assert node.fitness_score == 0.5
    
    def test_add_child_genome(self):
        """Test adding a child genome with a parent reference.

        Verifies that a child genome correctly references its parent and
        that the parent's children list is updated to include the child.
        """
        tracker = LineageTracker()
        tracker.add_genome("parent", parent_id=None, generation=0)
        node = tracker.add_genome("child", parent_id="parent", generation=1)
        
        assert node.parent_id == "parent"
        parent = tracker.get_node("parent")
        assert "child" in parent.children
    
    def test_get_node(self):
        """Test retrieving a node by genome ID.

        Verifies that existing nodes can be retrieved with correct data
        and that non-existent nodes return None.
        """
        tracker = LineageTracker()
        tracker.add_genome("test", parent_id=None, generation=0, fitness_score=0.8)
        
        node = tracker.get_node("test")
        assert node is not None
        assert node.fitness_score == 0.8
        
        missing = tracker.get_node("nonexistent")
        assert missing is None
    
    def test_update_fitness(self):
        """Test updating the fitness score of an existing genome.

        Verifies that the fitness score can be updated after initial
        creation and the new value is correctly stored.
        """
        tracker = LineageTracker()
        tracker.add_genome("genome1", parent_id=None, generation=0, fitness_score=0.3)
        
        tracker.update_fitness("genome1", 0.9)
        
        node = tracker.get_node("genome1")
        assert node.fitness_score == 0.9


class TestLineageTrackerNavigation:
    """Test lineage navigation methods."""
    
    @pytest.fixture
    def family_tree(self):
        """Create a multi-generation family tree for testing.

        Creates a lineage tracker with three generations:
        - Generation 0: root
        - Generation 1: child1, child2
        - Generation 2: grandchild1, grandchild2, grandchild3

        Returns:
            LineageTracker: A tracker populated with the family tree.
        """
        tracker = LineageTracker()
        tracker.add_genome("root", parent_id=None, generation=0, fitness_score=0.1)
        tracker.add_genome("child1", parent_id="root", generation=1, fitness_score=0.3)
        tracker.add_genome("child2", parent_id="root", generation=1, fitness_score=0.2)
        tracker.add_genome("grandchild1", parent_id="child1", generation=2, fitness_score=0.5)
        tracker.add_genome("grandchild2", parent_id="child1", generation=2, fitness_score=0.4)
        tracker.add_genome("grandchild3", parent_id="child2", generation=2, fitness_score=0.6)
        return tracker
    
    def test_get_ancestors(self, family_tree):
        """Test getting all ancestors of a genome.

        Args:
            family_tree: Pytest fixture providing the family tree tracker.

        Verifies that get_ancestors returns all parent nodes up to the root.
        """
        ancestors = family_tree.get_ancestors("grandchild1")
        
        assert len(ancestors) == 2
        ancestor_ids = [a.genome_id for a in ancestors]
        assert "child1" in ancestor_ids
        assert "root" in ancestor_ids
    
    def test_get_descendants(self, family_tree):
        """Test getting all descendants of a genome.

        Args:
            family_tree: Pytest fixture providing the family tree tracker.

        Verifies that get_descendants returns all child nodes recursively.
        """
        descendants = family_tree.get_descendants("root")
        
        assert len(descendants) == 5  # 2 children + 3 grandchildren
    
    def test_get_generation(self, family_tree):
        """Test getting all genomes in a specific generation.

        Args:
            family_tree: Pytest fixture providing the family tree tracker.

        Verifies that get_generation returns the correct number of genomes
        for each generation level.
        """
        gen0 = family_tree.get_generation(0)
        gen1 = family_tree.get_generation(1)
        gen2 = family_tree.get_generation(2)
        
        assert len(gen0) == 1
        assert len(gen1) == 2
        assert len(gen2) == 3
    
    def test_get_best_in_generation(self, family_tree):
        """Test getting the genome with highest fitness in a generation.

        Args:
            family_tree: Pytest fixture providing the family tree tracker.

        Verifies that get_best_in_generation returns the genome with the
        highest fitness score in the specified generation.
        """
        best_gen2 = family_tree.get_best_in_generation(2)
        
        assert best_gen2.genome_id == "grandchild3"
        assert best_gen2.fitness_score == 0.6
    
    def test_get_lineage_path(self, family_tree):
        """Test getting the full lineage path from root to a genome.

        Args:
            family_tree: Pytest fixture providing the family tree tracker.

        Verifies that get_lineage_path returns an ordered list from
        the root ancestor down to the specified genome.
        """
        path = family_tree.get_lineage_path("grandchild2")
        
        assert len(path) == 3
        assert path[0].genome_id == "root"
        assert path[1].genome_id == "child1"
        assert path[2].genome_id == "grandchild2"


class TestLineageTrackerStatistics:
    """Test lineage statistics."""
    
    def test_get_statistics_empty(self):
        """Test statistics calculation on an empty tracker.

        Verifies that get_statistics handles an empty tracker gracefully,
        returning zero genomes and None for average fitness.
        """
        tracker = LineageTracker()
        stats = tracker.get_statistics()
        
        assert stats["total_genomes"] == 0
        assert stats["avg_fitness"] is None
    
    def test_get_statistics(self):
        """Test statistics calculation with populated tracker.

        Verifies that get_statistics correctly computes total genomes,
        generations, average fitness, best fitness, and worst fitness.
        """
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
        """Test serializing lineage tracker to a dictionary.

        Verifies that to_dict returns a dictionary containing nodes,
        roots, and statistics, with all genomes correctly represented.
        """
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
        """Test formatting the lineage as a tree string.

        Verifies that format_tree returns a string representation
        containing genome IDs and generation information.
        """
        tracker = LineageTracker()
        tracker.add_genome("root", parent_id=None, generation=0, fitness_score=0.5)
        tracker.add_genome("child", parent_id="root", generation=1, fitness_score=0.7)
        
        tree_str = tracker.format_tree()
        
        assert "root" in tree_str
        assert "child" in tree_str
        assert "gen=0" in tree_str
        assert "gen=1" in tree_str
