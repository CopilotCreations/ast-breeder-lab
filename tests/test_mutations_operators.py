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
        """Test detection of renameable variables.

        Args:
            simple_source: Pytest fixture providing simple Python source code.
        """
        tree = ast.parse(simple_source)
        mutation = RenameVariableMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_empty(self):
        """Test that empty source has no variables.

        Verifies that RenameVariableMutation correctly returns False
        when there are no variables to rename in empty source code.
        """
        tree = ast.parse("")
        mutation = RenameVariableMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply(self):
        """Test applying rename mutation.

        Verifies that applying the mutation returns a new AST tree
        (not modifying the original) and includes 'Renamed' in the description.
        """
        source = "x = 5\ny = x + 1"
        tree = ast.parse(source)
        mutation = RenameVariableMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert new_tree is not tree  # Should be a copy
        assert "Renamed" in description


class TestReplaceExpressionMutation:
    """Test expression replacement mutation."""
    
    def test_can_apply(self):
        """Test detection of replaceable expressions.

        Verifies that ReplaceExpressionMutation can detect binary
        operations that are candidates for replacement.
        """
        source = "result = a + b"
        tree = ast.parse(source)
        mutation = ReplaceExpressionMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_no_binop(self):
        """Test source without binary operations.

        Verifies that ReplaceExpressionMutation correctly returns False
        when there are no binary operations to replace.
        """
        source = "x = 5"
        tree = ast.parse(source)
        mutation = ReplaceExpressionMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply(self):
        """Test applying expression replacement.

        Verifies that applying the mutation includes 'Replaced'
        in the description indicating successful expression replacement.
        """
        source = "result = a + b"
        tree = ast.parse(source)
        mutation = ReplaceExpressionMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Replaced" in description


class TestSwapOperatorMutation:
    """Test operator swapping mutation."""
    
    def test_can_apply_comparison(self):
        """Test detection of swappable comparisons.

        Verifies that SwapOperatorMutation can detect comparison
        operators that are candidates for swapping.
        """
        source = "if x < 5: pass"
        tree = ast.parse(source)
        mutation = SwapOperatorMutation()
        
        assert mutation.can_apply(tree)
    
    def test_can_apply_boolean(self):
        """Test detection of swappable boolean ops.

        Verifies that SwapOperatorMutation can detect boolean
        operators (and/or) that are candidates for swapping.
        """
        source = "if x and y: pass"
        tree = ast.parse(source)
        mutation = SwapOperatorMutation()
        
        assert mutation.can_apply(tree)
    
    def test_apply_comparison(self):
        """Test swapping comparison operator.

        Verifies that applying the mutation includes 'Swapped'
        in the description indicating successful operator swap.
        """
        source = "result = x < y"
        tree = ast.parse(source)
        mutation = SwapOperatorMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Swapped" in description


class TestConstantMutation:
    """Test constant mutation."""
    
    def test_can_apply(self):
        """Test detection of numeric constants.

        Verifies that ConstantMutation can detect numeric constants
        that are candidates for mutation.
        """
        source = "x = 42"
        tree = ast.parse(source)
        mutation = ConstantMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_no_constants(self):
        """Test source without numeric constants.

        Verifies that ConstantMutation correctly returns False
        when there are no numeric constants to mutate.
        """
        source = "x = y"
        tree = ast.parse(source)
        mutation = ConstantMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply_int(self):
        """Test mutating integer constant.

        Verifies that applying the mutation includes 'Changed constant'
        in the description indicating successful constant mutation.
        """
        source = "x = 10"
        tree = ast.parse(source)
        mutation = ConstantMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Changed constant" in description


class TestInlineFunctionMutation:
    """Test function inlining mutation."""
    
    def test_can_apply(self, inline_source):
        """Test detection of inlineable functions.

        Args:
            inline_source: Pytest fixture providing source code with
                a simple function suitable for inlining.
        """
        tree = ast.parse(inline_source)
        mutation = InlineFunctionMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_complex_function(self):
        """Test that complex functions are not inlineable.

        Verifies that InlineFunctionMutation correctly returns False
        for functions with multiple statements or control flow.
        """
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
        """Test applying inline mutation.

        Args:
            inline_source: Pytest fixture providing source code with
                a simple function suitable for inlining.
        """
        tree = ast.parse(inline_source)
        mutation = InlineFunctionMutation()
        
        new_tree, description = mutation.apply(tree)
        
        assert "Inlined" in description


class TestExtractFunctionMutation:
    """Test function extraction mutation."""
    
    def test_can_apply(self):
        """Test detection of extractable expressions.

        Verifies that ExtractFunctionMutation can detect complex
        expressions that are candidates for extraction into a function.
        """
        source = "result = a + b * c"
        tree = ast.parse(source)
        mutation = ExtractFunctionMutation()
        
        assert mutation.can_apply(tree)
    
    def test_cannot_apply_no_expression(self):
        """Test source without extractable expressions.

        Verifies that ExtractFunctionMutation correctly returns False
        when there are no complex expressions to extract.
        """
        source = "x = 5"
        tree = ast.parse(source)
        mutation = ExtractFunctionMutation()
        
        assert not mutation.can_apply(tree)
    
    def test_apply(self):
        """Test applying extraction mutation.

        Verifies that applying the mutation extracts the expression
        into a new function and returns a valid ast.Module.
        """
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
        """Get all mutation operators.

        Returns:
            list: A list of all mutation operator instances to test.
        """
        return [
            RenameVariableMutation(),
            ReplaceExpressionMutation(),
            SwapOperatorMutation(),
            ConstantMutation(),
            InlineFunctionMutation(),
            ExtractFunctionMutation(),
        ]
    
    def test_mutations_produce_valid_ast(self, complex_source, mutations):
        """Test that all mutations produce compilable code.

        Args:
            complex_source: Pytest fixture providing complex Python source
                code that exercises multiple mutation types.
            mutations: Pytest fixture providing list of mutation operators.

        Raises:
            pytest.fail: If any mutation produces code that cannot be compiled.
        """
        tree = ast.parse(complex_source)
        
        for mutation in mutations:
            if mutation.can_apply(tree):
                new_tree, _ = mutation.apply(tree)
                # Should be compilable
                try:
                    compile(new_tree, "<test>", "exec")
                except Exception as e:
                    pytest.fail(f"{mutation.name} produced invalid code: {e}")
