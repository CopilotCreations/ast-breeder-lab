"""Tests for mutation operators."""

import ast
import pytest
from darwincode.core.genome import Genome
from darwincode.mutations.operators import (
    RenameVariableMutation,
    ReplaceExpressionMutation,
    SwapOperatorMutation,
    ConstantMutation,
    InlineFunctionMutation,
    ExtractFunctionMutation,
)


class TestRenameVariableMutation:
    """Test variable renaming mutation."""
    
    def test_can_apply(self, simple_source):
        """Test detection of renameable variables."""
        tree = ast.parse(simple_source)
        mutation = RenameVariableMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_empty(self):
        """Test that empty source has no variables."""
        tree = ast.parse("")
        mutation = RenameVariableMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply(self):
        """Test applying rename mutation."""
        source = "x = 5\ny = x + 1"
        tree = ast.parse(source)
        mutation = RenameVariableMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert new_tree is not tree  # Should be a copy
        assert "Renamed" in description


class TestReplaceExpressionMutation:
    """Test expression replacement mutation."""
    
    def test_can_apply(self):
        """Test detection of replaceable expressions."""
        source = "result = a + b"
        tree = ast.parse(source)
        mutation = ReplaceExpressionMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_no_binop(self):
        """Test source without binary operations."""
        source = "x = 5"
        tree = ast.parse(source)
        mutation = ReplaceExpressionMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply(self):
        """Test applying expression replacement."""
        source = "result = a + b"
        tree = ast.parse(source)
        mutation = ReplaceExpressionMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Replaced" in description


class TestSwapOperatorMutation:
    """Test operator swapping mutation."""
    
    def test_can_apply_comparison(self):
        """Test detection of swappable comparisons."""
        source = "if x < 5: pass"
        tree = ast.parse(source)
        mutation = SwapOperatorMutation()
        
        assert mutation.can_apply(tree)
    
    def test_can_apply_boolean(self):
        """Test detection of swappable boolean ops."""
        source = "if x and y: pass"
        tree = ast.parse(source)
        mutation = SwapOperatorMutation()
        
        assert mutation.can_apply(tree)
    
    def test_apply_comparison(self):
        """Test swapping comparison operator."""
        source = "result = x < y"
        tree = ast.parse(source)
        mutation = SwapOperatorMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Swapped" in description


class TestConstantMutation:
    """Test constant mutation."""
    
    def test_can_apply(self):
        """Test detection of numeric constants."""
        source = "x = 42"
        tree = ast.parse(source)
        mutation = ConstantMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_no_constants(self):
        """Test source without numeric constants."""
        source = "x = y"
        tree = ast.parse(source)
        mutation = ConstantMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply_int(self):
        """Test mutating integer constant."""
        source = "x = 10"
        tree = ast.parse(source)
        mutation = ConstantMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Changed constant" in description


class TestInlineFunctionMutation:
    """Test function inlining mutation."""
    
    def test_can_apply(self, inline_source):
        """Test detection of inlineable functions."""
        tree = ast.parse(inline_source)
        mutation = InlineFunctionMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_complex_function(self):
        """Test that complex functions are not inlineable."""
        source = """
def complex_func(x):
    if x > 0:
        return x
    return -x
    
result = complex_func(5)
"""
        tree = ast.parse(source)
        mutation = InlineFunctionMutation()
        
        # Complex function with multiple statements
        assert not mutation.can_apply(tree)
    
    def test_apply(self, inline_source):
        """Test applying inline mutation."""
        tree = ast.parse(inline_source)
        mutation = InlineFunctionMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Inlined" in description


class TestExtractFunctionMutation:
    """Test function extraction mutation."""
    
    def test_can_apply(self):
        """Test detection of extractable expressions."""
        source = "result = a + b * c"
        tree = ast.parse(source)
        mutation = ExtractFunctionMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_no_expression(self):
        """Test source without extractable expressions."""
        source = "x = 5"
        tree = ast.parse(source)
        mutation = ExtractFunctionMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply(self):
        """Test applying extraction mutation."""
        source = "result = a + b"
        tree = ast.parse(source)
        mutation = ExtractFunctionMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Extracted" in description
        # New function should be added
        assert isinstance(new_tree, ast.Module)


class TestMutationValidity:
    """Test that mutations produce valid code."""
    
    @pytest.fixture
    def mutations(self):
        """Get all mutation operators."""
        return [
            RenameVariableMutation(),
            ReplaceExpressionMutation(),
            SwapOperatorMutation(),
            ConstantMutation(),
            InlineFunctionMutation(),
            ExtractFunctionMutation(),
        ]
    
    def test_mutations_produce_valid_ast(self, complex_source, mutations):
        """Test that all mutations produce compilable code."""
        tree = ast.parse(complex_source)
        
        for mutation in mutations:
            if mutation.can_apply(tree):
                new_tree, _ = mutation.apply(tree)
                # Should be compilable
                try:
                    compile(new_tree, "<test>", "exec")
                except Exception as e:
                    pytest.fail(f"{mutation.name} produced invalid code: {e}")
