"""
Mutation engine for coordinating AST mutations.

The MutationEngine selects and applies mutations to genomes
based on configuration and randomization.
"""

import random
from typing import Optional

from darwincode.core.genome import Genome
from darwincode.mutations.operators import (
    MutationOperator,
    RenameVariableMutation,
    ReplaceExpressionMutation,
    InlineFunctionMutation,
    ExtractFunctionMutation,
    SwapOperatorMutation,
    ConstantMutation,
)


class MutationEngine:
    """
    Coordinates mutation operations on genomes.
    
    Attributes:
        operators: List of available mutation operators
        mutation_rate: Probability of applying a mutation (0.0 to 1.0)
        max_mutations: Maximum mutations to apply per generation
    """
    
    DEFAULT_OPERATORS = [
        RenameVariableMutation(),
        ReplaceExpressionMutation(),
        SwapOperatorMutation(),
        ConstantMutation(),
        InlineFunctionMutation(),
        ExtractFunctionMutation(),
    ]
    
    def __init__(
        self,
        operators: Optional[list[MutationOperator]] = None,
        mutation_rate: float = 0.3,
        max_mutations: int = 3
    ):
        """
        Initialize the mutation engine.
        
        Args:
            operators: List of mutation operators to use
            mutation_rate: Probability of mutation (0.0 to 1.0)
            max_mutations: Maximum mutations per generation
        """
        self.operators = operators if operators is not None else self.DEFAULT_OPERATORS.copy()
        self.mutation_rate = max(0.0, min(1.0, mutation_rate))
        self.max_mutations = max(1, max_mutations)
        self._mutation_history: list[dict] = []
    
    def add_operator(self, operator: MutationOperator) -> None:
        """Add a mutation operator to the engine.

        Args:
            operator: The mutation operator to add to the available operators.
        """
        self.operators.append(operator)
    
    def remove_operator(self, operator_name: str) -> bool:
        """Remove an operator by name.

        Args:
            operator_name: The name of the operator to remove.

        Returns:
            True if the operator was found and removed, False otherwise.
        """
        for i, op in enumerate(self.operators):
            if op.name == operator_name:
                self.operators.pop(i)
                return True
        return False
    
    def get_applicable_operators(self, genome: Genome) -> list[MutationOperator]:
        """Get operators that can be applied to the given genome.

        Args:
            genome: The genome to check for applicable operators.

        Returns:
            A list of mutation operators that can be applied to the genome.
        """
        return [op for op in self.operators if op.can_apply(genome.ast_tree)]
    
    def mutate(self, genome: Genome, force: bool = False) -> tuple[Genome, list[str]]:
        """
        Apply mutations to a genome.
        
        Args:
            genome: The genome to mutate
            force: If True, apply at least one mutation regardless of rate
            
        Returns:
            A tuple of (mutated_genome, list_of_mutation_descriptions)
        """
        mutations_applied = []
        
        # Check if we should mutate
        if not force and random.random() > self.mutation_rate:
            return genome.clone(), []
        
        # Get applicable operators
        applicable = self.get_applicable_operators(genome)
        
        if not applicable:
            return genome.clone(), ["No applicable mutations"]
        
        # Determine number of mutations
        num_mutations = random.randint(1, min(self.max_mutations, len(applicable)))
        
        # Apply mutations
        current_tree = genome.ast_tree
        for _ in range(num_mutations):
            if not applicable:
                break
            
            operator = random.choice(applicable)
            current_tree, description = operator.apply(current_tree)
            mutations_applied.append(description)
            
            # Refresh applicable operators for new tree
            temp_genome = Genome.from_ast(current_tree, genome.genome_id, genome.generation)
            applicable = self.get_applicable_operators(temp_genome)
        
        # Create new genome from mutated tree
        new_genome = Genome.from_ast(
            current_tree,
            parent_id=genome.genome_id,
            generation=genome.generation + 1
        )
        new_genome.metadata["mutations"] = mutations_applied
        
        # Record history
        self._mutation_history.append({
            "parent_id": genome.genome_id,
            "child_id": new_genome.genome_id,
            "mutations": mutations_applied,
            "generation": new_genome.generation
        })
        
        return new_genome, mutations_applied
    
    def mutate_population(
        self, 
        population: list[Genome],
        elite_count: int = 0
    ) -> tuple[list[Genome], dict]:
        """
        Apply mutations to a population of genomes.
        
        Args:
            population: List of genomes to mutate
            elite_count: Number of top genomes to preserve unchanged
            
        Returns:
            Tuple of (new_population, mutation_stats)
        """
        if not population:
            return [], {"total_mutations": 0, "mutated_count": 0}
        
        # Sort by fitness (best first)
        sorted_pop = sorted(
            population, 
            key=lambda g: g.fitness_score if g.fitness_score is not None else float("-inf"),
            reverse=True
        )
        
        new_population = []
        total_mutations = 0
        mutated_count = 0
        
        # Preserve elite genomes
        for genome in sorted_pop[:elite_count]:
            cloned = genome.clone()
            cloned.metadata["elite"] = True
            new_population.append(cloned)
        
        # Mutate the rest
        for genome in sorted_pop[elite_count:]:
            mutated, mutations = self.mutate(genome)
            new_population.append(mutated)
            if mutations:
                mutated_count += 1
                total_mutations += len(mutations)
        
        stats = {
            "total_mutations": total_mutations,
            "mutated_count": mutated_count,
            "elite_preserved": min(elite_count, len(population))
        }
        
        return new_population, stats
    
    def get_history(self) -> list[dict]:
        """Get the mutation history.

        Returns:
            A copy of the list containing mutation history records.
        """
        return self._mutation_history.copy()
    
    def clear_history(self) -> None:
        """Clear the mutation history.

        Removes all records from the internal mutation history list.
        """
        self._mutation_history.clear()
