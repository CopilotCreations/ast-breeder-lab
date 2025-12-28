"""Tests for the Genome class."""

import ast
import pytest
from darwincode.core.genome import Genome


class TestGenomeCreation:
    """Test genome creation and initialization."""
    
    def test_create_from_source(self, simple_source):
        """Test creating genome from source code."""
        genome = Genome(source_code=simple_source)
        
        assert genome.source_code == simple_source
        assert genome.ast_tree is not None
        assert isinstance(genome.ast_tree, ast.AST)
        assert genome.genome_id is not None
        assert genome.parent_id is None
        assert genome.generation == 0
        assert genome.fitness_score is None
    
    def test_create_from_file(self, tmp_path):
        """Test creating genome from file."""
        source = "def test(): return 42"
        file_path = tmp_path / "test.py"
        file_path.write_text(source)
        
        genome = Genome.from_file(str(file_path))
        
        assert genome.source_code == source
        assert genome.is_valid()
    
    def test_create_from_ast(self, simple_source):
        """Test creating genome from AST."""
        tree = ast.parse(simple_source)
        genome = Genome.from_ast(tree, parent_id="parent123", generation=5)
        
        assert genome.ast_tree is tree
        assert genome.parent_id == "parent123"
        assert genome.generation == 5
    
    def test_genome_id_unique(self, simple_source):
        """Test that each genome gets a unique ID."""
        genome1 = Genome(source_code=simple_source)
        genome2 = Genome(source_code=simple_source)
        
        assert genome1.genome_id != genome2.genome_id


class TestGenomeOperations:
    """Test genome operations."""
    
    def test_clone(self, simple_source):
        """Test cloning a genome."""
        original = Genome(source_code=simple_source, generation=3)
        original.fitness_score = 0.8
        
        clone = original.clone()
        
        assert clone.genome_id != original.genome_id
        assert clone.parent_id == original.genome_id
        assert clone.generation == 4
        assert clone.fitness_score is None
    
    def test_to_source(self, simple_source):
        """Test converting genome back to source."""
        genome = Genome(source_code=simple_source)
        source = genome.to_source()
        
        # Should produce valid Python
        compile(source, "<test>", "exec")
        assert "def add" in source
        assert "def multiply" in source
    
    def test_get_hash(self, simple_source):
        """Test genome hashing."""
        genome1 = Genome(source_code=simple_source)
        genome2 = Genome(source_code=simple_source)
        
        # Same source should produce same hash
        assert genome1.get_hash() == genome2.get_hash()
        
        # Different source should produce different hash
        genome3 = Genome(source_code="def x(): pass")
        assert genome1.get_hash() != genome3.get_hash()
    
    def test_get_complexity(self, simple_source, complex_source):
        """Test complexity measurement."""
        simple_genome = Genome(source_code=simple_source)
        complex_genome = Genome(source_code=complex_source)
        
        assert simple_genome.get_complexity() > 0
        assert complex_genome.get_complexity() > simple_genome.get_complexity()
    
    def test_get_functions(self, simple_source):
        """Test extracting functions."""
        genome = Genome(source_code=simple_source)
        functions = genome.get_functions()
        
        assert len(functions) == 2
        names = {f.name for f in functions}
        assert names == {"add", "multiply"}
    
    def test_get_variables(self, simple_source):
        """Test extracting variables."""
        genome = Genome(source_code=simple_source)
        variables = genome.get_variables()
        
        assert "a" in variables
        assert "b" in variables
        assert "x" in variables
        assert "y" in variables
        assert "result" in variables


class TestGenomeValidation:
    """Test genome validation."""
    
    def test_valid_genome(self, simple_source):
        """Test that valid source is recognized as valid."""
        genome = Genome(source_code=simple_source)
        assert genome.is_valid()
    
    def test_invalid_genome(self):
        """Test that invalid source is caught during creation."""
        with pytest.raises(SyntaxError):
            Genome(source_code="def invalid(: pass")


class TestGenomeExecution:
    """Test genome execution."""
    
    def test_execute(self, simple_source):
        """Test executing genome code."""
        genome = Genome(source_code=simple_source)
        namespace = genome.execute()
        
        assert "add" in namespace
        assert "multiply" in namespace
        assert namespace["add"](2, 3) == 5
        assert namespace["multiply"](4, 5) == 20
    
    def test_execute_with_globals(self):
        """Test execution with custom globals."""
        source = "result = external_func(5)"
        genome = Genome(source_code=source)
        
        globals_dict = {
            "__builtins__": __builtins__,
            "external_func": lambda x: x * 2
        }
        namespace = genome.execute(globals_dict=globals_dict)
        
        assert namespace["result"] == 10


class TestGenomeSerialization:
    """Test genome serialization."""
    
    def test_to_dict(self, simple_source):
        """Test serializing genome to dictionary."""
        genome = Genome(source_code=simple_source)
        genome.fitness_score = 0.75
        genome.metadata["test"] = "value"
        
        data = genome.to_dict()
        
        assert data["genome_id"] == genome.genome_id
        assert data["fitness_score"] == 0.75
        assert data["complexity"] > 0
        assert "hash" in data
        assert data["metadata"]["test"] == "value"
    
    def test_str_repr(self, simple_source):
        """Test string representation."""
        genome = Genome(source_code=simple_source)
        genome.fitness_score = 0.5
        
        str_repr = str(genome)
        assert genome.genome_id in str_repr
        assert "0.5" in str_repr
