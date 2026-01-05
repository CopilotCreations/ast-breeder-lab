"""
Persistence layer for saving and loading genome specimens.

Handles serialization and deserialization of genomes and
evolution history to disk.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from darwincode.core.genome import Genome
from darwincode.core.lineage import LineageTracker


class SpecimenPersistence:
    """
    Handles persistence of genomes and evolution data.
    
    Attributes:
        base_dir: Base directory for storing specimens
        run_id: Unique identifier for this evolution run
    """
    
    def __init__(self, base_dir: str = "specimens", run_id: Optional[str] = None):
        """
        Initialize persistence layer.
        
        Args:
            base_dir: Directory for storing specimens
            run_id: Unique run identifier (auto-generated if None)
        """
        self.base_dir = Path(base_dir)
        self.run_id = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = self.base_dir / self.run_id
        self._ensure_directories()
    
    def _ensure_directories(self) -> None:
        """Create necessary directories for storing specimens and generations."""
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "genomes").mkdir(exist_ok=True)
        (self.run_dir / "generations").mkdir(exist_ok=True)
    
    def save_genome(self, genome: Genome, filename: Optional[str] = None) -> str:
        """
        Save a genome to disk.
        
        Args:
            genome: Genome to save
            filename: Optional custom filename
            
        Returns:
            Path to saved file
        """
        if filename is None:
            filename = f"{genome.genome_id}.json"
        
        filepath = self.run_dir / "genomes" / filename
        
        data = genome.to_dict()
        data["saved_at"] = datetime.now().isoformat()
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        
        # Also save source code as .py file
        source_path = self.run_dir / "genomes" / f"{genome.genome_id}.py"
        with open(source_path, "w", encoding="utf-8") as f:
            f.write(f"# Genome: {genome.genome_id}\n")
            f.write(f"# Generation: {genome.generation}\n")
            f.write(f"# Fitness: {genome.fitness_score}\n\n")
            f.write(genome.to_source())
        
        return str(filepath)
    
    def load_genome(self, genome_id: str) -> Optional[Genome]:
        """
        Load a genome from disk.
        
        Args:
            genome_id: ID of the genome to load
            
        Returns:
            Loaded Genome or None if not found
        """
        filepath = self.run_dir / "genomes" / f"{genome_id}.json"
        
        if not filepath.exists():
            return None
        
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        genome = Genome(
            source_code=data["source_code"],
            genome_id=data["genome_id"],
            parent_id=data.get("parent_id"),
            generation=data.get("generation", 0),
            fitness_score=data.get("fitness_score"),
            metadata=data.get("metadata", {})
        )
        
        return genome
    
    def save_generation(
        self, 
        generation: int,
        population: list[Genome],
        stats: dict
    ) -> str:
        """
        Save a generation snapshot.
        
        Args:
            generation: Generation number
            population: List of genomes in the generation
            stats: Generation statistics
            
        Returns:
            Path to saved file
        """
        filepath = self.run_dir / "generations" / f"gen_{generation:04d}.json"
        
        data = {
            "generation": generation,
            "timestamp": datetime.now().isoformat(),
            "statistics": stats,
            "population": [
                {
                    "genome_id": g.genome_id,
                    "parent_id": g.parent_id,
                    "fitness": g.fitness_score,
                    "complexity": g.get_complexity()
                }
                for g in population
            ]
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        
        return str(filepath)
    
    def save_lineage(self, tracker: LineageTracker) -> str:
        """
        Save lineage data.
        
        Args:
            tracker: LineageTracker to save
            
        Returns:
            Path to saved file
        """
        filepath = self.run_dir / "lineage.json"
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(tracker.to_dict(), f, indent=2)
        
        # Also save tree visualization
        tree_path = self.run_dir / "lineage_tree.txt"
        with open(tree_path, "w", encoding="utf-8") as f:
            f.write(tracker.format_tree())
        
        return str(filepath)
    
    def save_evolution_summary(
        self,
        config: dict,
        best_genome: Genome,
        stats: dict,
        history: list[dict]
    ) -> str:
        """
        Save a summary of the evolution run.
        
        Args:
            config: Evolution configuration
            best_genome: Best genome found
            stats: Final statistics
            history: Generation history
            
        Returns:
            Path to saved file
        """
        filepath = self.run_dir / "summary.json"
        
        data = {
            "run_id": self.run_id,
            "completed_at": datetime.now().isoformat(),
            "configuration": config,
            "best_genome": {
                "id": best_genome.genome_id,
                "fitness": best_genome.fitness_score,
                "generation": best_genome.generation,
                "source": best_genome.to_source()
            },
            "final_statistics": stats,
            "generation_history": history
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        
        return str(filepath)
    
    def get_run_dir(self) -> str:
        """Get the path to the run directory.
        
        Returns:
            Absolute path to the run directory as a string.
        """
        return str(self.run_dir)
    
    def list_genomes(self) -> list[str]:
        """List all saved genome IDs in the current run.
        
        Returns:
            List of genome ID strings found in the genomes directory.
        """
        genome_dir = self.run_dir / "genomes"
        return [
            f.stem for f in genome_dir.glob("*.json")
        ]
    
    def list_generations(self) -> list[int]:
        """List all saved generation numbers in the current run.
        
        Returns:
            Sorted list of generation numbers found in the generations directory.
        """
        gen_dir = self.run_dir / "generations"
        generations = []
        for f in gen_dir.glob("gen_*.json"):
            try:
                gen_num = int(f.stem.split("_")[1])
                generations.append(gen_num)
            except (IndexError, ValueError):
                pass
        return sorted(generations)
