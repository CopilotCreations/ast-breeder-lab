"""
Lineage tracking for evolutionary history.

Tracks the genealogy of genomes through generations,
enabling analysis of evolutionary paths and common ancestors.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class LineageNode:
    """A node in the lineage tree."""
    genome_id: str
    parent_id: Optional[str]
    generation: int
    fitness_score: Optional[float]
    created_at: datetime = field(default_factory=datetime.now)
    mutation_type: Optional[str] = None
    children: list[str] = field(default_factory=list)


class LineageTracker:
    """
    Tracks the evolutionary lineage of genomes.
    
    Maintains a tree structure of genome ancestry and provides
    methods for analyzing evolutionary history.
    """
    
    def __init__(self):
        """Initialize an empty lineage tracker."""
        self._nodes: dict[str, LineageNode] = {}
        self._roots: list[str] = []
    
    def add_genome(self, genome_id: str, parent_id: Optional[str] = None,
                   generation: int = 0, fitness_score: Optional[float] = None,
                   mutation_type: Optional[str] = None) -> LineageNode:
        """
        Add a genome to the lineage tree.
        
        Args:
            genome_id: Unique identifier for the genome
            parent_id: ID of the parent genome (None for root genomes)
            generation: Generation number
            fitness_score: Fitness score of the genome
            mutation_type: Type of mutation that created this genome
            
        Returns:
            The created LineageNode
        """
        node = LineageNode(
            genome_id=genome_id,
            parent_id=parent_id,
            generation=generation,
            fitness_score=fitness_score,
            mutation_type=mutation_type
        )
        
        self._nodes[genome_id] = node
        
        if parent_id is None:
            self._roots.append(genome_id)
        elif parent_id in self._nodes:
            self._nodes[parent_id].children.append(genome_id)
        
        return node
    
    def get_node(self, genome_id: str) -> Optional[LineageNode]:
        """Get a lineage node by genome ID.

        Args:
            genome_id: Unique identifier of the genome to retrieve.

        Returns:
            The LineageNode if found, None otherwise.
        """
        return self._nodes.get(genome_id)
    
    def update_fitness(self, genome_id: str, fitness_score: float) -> None:
        """Update the fitness score of a genome.

        Args:
            genome_id: Unique identifier of the genome to update.
            fitness_score: New fitness score to assign.
        """
        if genome_id in self._nodes:
            self._nodes[genome_id].fitness_score = fitness_score
    
    def get_ancestors(self, genome_id: str) -> list[LineageNode]:
        """Get all ancestors of a genome in order from parent to root.

        Args:
            genome_id: Unique identifier of the genome.

        Returns:
            List of ancestor LineageNodes from immediate parent to root.
        """
        ancestors = []
        current_id = genome_id
        
        while current_id is not None:
            node = self._nodes.get(current_id)
            if node is None:
                break
            if current_id != genome_id:
                ancestors.append(node)
            current_id = node.parent_id
        
        return ancestors
    
    def get_descendants(self, genome_id: str) -> list[LineageNode]:
        """Get all descendants of a genome.

        Args:
            genome_id: Unique identifier of the genome.

        Returns:
            List of all descendant LineageNodes in breadth-first order.
        """
        descendants = []
        queue = [genome_id]
        
        while queue:
            current_id = queue.pop(0)
            node = self._nodes.get(current_id)
            if node is None:
                continue
            
            for child_id in node.children:
                child_node = self._nodes.get(child_id)
                if child_node:
                    descendants.append(child_node)
                    queue.append(child_id)
        
        return descendants
    
    def get_generation(self, generation: int) -> list[LineageNode]:
        """Get all genomes from a specific generation.

        Args:
            generation: The generation number to filter by.

        Returns:
            List of LineageNodes belonging to the specified generation.
        """
        return [
            node for node in self._nodes.values()
            if node.generation == generation
        ]
    
    def get_best_in_generation(self, generation: int) -> Optional[LineageNode]:
        """Get the genome with the highest fitness in a generation.

        Args:
            generation: The generation number to search.

        Returns:
            The LineageNode with highest fitness, or None if no valid nodes exist.
        """
        gen_nodes = self.get_generation(generation)
        if not gen_nodes:
            return None
        
        valid_nodes = [n for n in gen_nodes if n.fitness_score is not None]
        if not valid_nodes:
            return None
        
        return max(valid_nodes, key=lambda n: n.fitness_score)
    
    def get_lineage_path(self, genome_id: str) -> list[LineageNode]:
        """Get the full lineage path from root to the specified genome.

        Args:
            genome_id: Unique identifier of the genome.

        Returns:
            List of LineageNodes from root ancestor to the specified genome.
        """
        ancestors = self.get_ancestors(genome_id)
        node = self._nodes.get(genome_id)
        
        if node is None:
            return []
        
        path = list(reversed(ancestors))
        path.append(node)
        return path
    
    def get_statistics(self) -> dict:
        """Get statistics about the lineage.

        Returns:
            Dictionary containing total_genomes, total_generations,
            avg_fitness, best_fitness, and worst_fitness.
        """
        if not self._nodes:
            return {
                "total_genomes": 0,
                "total_generations": 0,
                "avg_fitness": None,
                "best_fitness": None,
                "worst_fitness": None
            }
        
        fitness_scores = [
            n.fitness_score for n in self._nodes.values()
            if n.fitness_score is not None
        ]
        
        generations = set(n.generation for n in self._nodes.values())
        
        return {
            "total_genomes": len(self._nodes),
            "total_generations": len(generations),
            "avg_fitness": sum(fitness_scores) / len(fitness_scores) if fitness_scores else None,
            "best_fitness": max(fitness_scores) if fitness_scores else None,
            "worst_fitness": min(fitness_scores) if fitness_scores else None
        }
    
    def to_dict(self) -> dict:
        """Serialize the lineage to a dictionary.

        Returns:
            Dictionary representation of the lineage including nodes,
            roots, and statistics.
        """
        return {
            "nodes": {
                genome_id: {
                    "genome_id": node.genome_id,
                    "parent_id": node.parent_id,
                    "generation": node.generation,
                    "fitness_score": node.fitness_score,
                    "created_at": node.created_at.isoformat(),
                    "mutation_type": node.mutation_type,
                    "children": node.children
                }
                for genome_id, node in self._nodes.items()
            },
            "roots": self._roots,
            "statistics": self.get_statistics()
        }
    
    def format_tree(self, genome_id: Optional[str] = None, indent: int = 0) -> str:
        """Format the lineage as a tree string.

        Args:
            genome_id: Starting genome ID. If None, formats all root trees.
            indent: Current indentation level for recursive formatting.

        Returns:
            String representation of the lineage tree structure.
        """
        lines = []
        
        if genome_id is None:
            for root_id in self._roots:
                lines.append(self.format_tree(root_id, 0))
            return "\n".join(lines)
        
        node = self._nodes.get(genome_id)
        if node is None:
            return ""
        
        prefix = "  " * indent + ("└─ " if indent > 0 else "")
        fitness_str = f"fitness={node.fitness_score:.4f}" if node.fitness_score else "fitness=?"
        mutation_str = f" [{node.mutation_type}]" if node.mutation_type else ""
        
        lines.append(f"{prefix}{node.genome_id} (gen={node.generation}, {fitness_str}){mutation_str}")
        
        for child_id in node.children:
            lines.append(self.format_tree(child_id, indent + 1))
        
        return "\n".join(lines)
