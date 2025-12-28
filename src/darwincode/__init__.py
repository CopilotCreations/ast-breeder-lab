"""
DarwinCode - Evolutionary Code Framework

A Python framework where code evolves through mutation and selection.
"""

__version__ = "1.0.0"
__author__ = "DarwinCode Team"

from darwincode.core.genome import Genome
from darwincode.mutations.engine import MutationEngine
from darwincode.fitness.evaluator import FitnessEvaluator
from darwincode.selection.engine import SelectionEngine
from darwincode.evolution.loop import EvolutionLoop

__all__ = [
    "Genome",
    "MutationEngine",
    "FitnessEvaluator",
    "SelectionEngine",
    "EvolutionLoop",
]
