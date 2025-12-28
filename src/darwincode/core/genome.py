"""
Genome representation using Python AST.

The Genome class encapsulates a Python program as an Abstract Syntax Tree,
enabling evolutionary operations like mutation and crossover.
"""

import ast
import copy
import hashlib
import uuid
from dataclasses import dataclass, field
from typing import Optional

import astor


@dataclass
class Genome:
    """
    Represents a program's genetic code as a Python AST.
    
    Attributes:
        source_code: Original source code string
        ast_tree: Parsed AST representation
        genome_id: Unique identifier for this genome
        parent_id: ID of the parent genome (None if original)
        generation: Generation number in the evolutionary lineage
        fitness_score: Evaluated fitness (None if not evaluated)
        metadata: Additional metadata about the genome
    """
    
    source_code: str
    ast_tree: ast.AST = field(default=None, repr=False)
    genome_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    parent_id: Optional[str] = None
    generation: int = 0
    fitness_score: Optional[float] = None
    metadata: dict = field(default_factory=dict)
    
    def __post_init__(self):
        """Parse source code into AST if not provided."""
        if self.ast_tree is None:
            self.ast_tree = ast.parse(self.source_code)
    
    @classmethod
    def from_file(cls, filepath: str) -> "Genome":
        """Create a Genome from a Python source file."""
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
        return cls(source_code=source)
    
    @classmethod
    def from_ast(cls, tree: ast.AST, parent_id: Optional[str] = None, 
                 generation: int = 0) -> "Genome":
        """Create a Genome from an existing AST."""
        source = astor.to_source(tree)
        genome = cls(
            source_code=source,
            ast_tree=tree,
            parent_id=parent_id,
            generation=generation
        )
        return genome
    
    def clone(self) -> "Genome":
        """Create a deep copy of this genome."""
        new_tree = copy.deepcopy(self.ast_tree)
        return Genome(
            source_code=self.to_source(),
            ast_tree=new_tree,
            parent_id=self.genome_id,
            generation=self.generation + 1,
            metadata=copy.deepcopy(self.metadata)
        )
    
    def to_source(self) -> str:
        """Convert AST back to source code."""
        return astor.to_source(self.ast_tree)
    
    def get_hash(self) -> str:
        """Generate a hash of the source code for comparison."""
        source = self.to_source()
        return hashlib.md5(source.encode()).hexdigest()[:12]
    
    def get_complexity(self) -> int:
        """
        Calculate the complexity of the genome.
        
        Complexity is measured as the total number of AST nodes.
        """
        return sum(1 for _ in ast.walk(self.ast_tree))
    
    def get_functions(self) -> list[ast.FunctionDef]:
        """Extract all function definitions from the genome."""
        return [
            node for node in ast.walk(self.ast_tree)
            if isinstance(node, ast.FunctionDef)
        ]
    
    def get_variables(self) -> set[str]:
        """Extract all variable names from the genome."""
        variables = set()
        for node in ast.walk(self.ast_tree):
            if isinstance(node, ast.Name):
                variables.add(node.id)
            elif isinstance(node, ast.arg):
                variables.add(node.arg)
        return variables
    
    def is_valid(self) -> bool:
        """Check if the genome represents valid Python code."""
        try:
            compile(self.ast_tree, "<genome>", "exec")
            return True
        except (SyntaxError, ValueError, TypeError):
            return False
    
    def execute(self, globals_dict: Optional[dict] = None, 
                locals_dict: Optional[dict] = None) -> dict:
        """
        Execute the genome code and return the resulting namespace.
        
        Args:
            globals_dict: Global namespace for execution
            locals_dict: Local namespace for execution
            
        Returns:
            The local namespace after execution
        """
        if globals_dict is None:
            globals_dict = {"__builtins__": __builtins__}
        if locals_dict is None:
            locals_dict = {}
        
        code = compile(self.ast_tree, "<genome>", "exec")
        exec(code, globals_dict, locals_dict)
        return locals_dict
    
    def __str__(self) -> str:
        return f"Genome({self.genome_id}, gen={self.generation}, fitness={self.fitness_score})"
    
    def __repr__(self) -> str:
        return self.__str__()
    
    def to_dict(self) -> dict:
        """Serialize genome to dictionary."""
        return {
            "genome_id": self.genome_id,
            "parent_id": self.parent_id,
            "generation": self.generation,
            "fitness_score": self.fitness_score,
            "source_code": self.to_source(),
            "complexity": self.get_complexity(),
            "hash": self.get_hash(),
            "metadata": self.metadata
        }
