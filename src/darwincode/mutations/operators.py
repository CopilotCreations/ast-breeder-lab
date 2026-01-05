"""
Mutation operators for AST-level code evolution.

Each operator implements a specific type of mutation that can be
applied to a genome's AST to create genetic variation.
"""

import ast
import copy
import random
import string
from abc import ABC, abstractmethod
from typing import Optional


class MutationOperator(ABC):
    """Base class for all mutation operators."""
    
    name: str = "base_mutation"
    
    @abstractmethod
    def can_apply(self, tree: ast.AST) -> bool:
        """Check if this mutation can be applied to the given AST.

        Args:
            tree: The abstract syntax tree to check for applicability.

        Returns:
            True if the mutation can be applied, False otherwise.
        """
        pass
    
    @abstractmethod
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        """Apply the mutation to the AST.

        Args:
            tree: The abstract syntax tree to mutate.

        Returns:
            A tuple of (mutated_tree, description) where mutated_tree is the
            modified AST and description explains the mutation applied.
        """
        pass
    
    def _generate_random_name(self, prefix: str = "var") -> str:
        """Generate a random variable name.

        Args:
            prefix: The prefix for the generated name. Defaults to "var".

        Returns:
            A random variable name in the format "{prefix}_{random_suffix}".
        """
        suffix = "".join(random.choices(string.ascii_lowercase, k=4))
        return f"{prefix}_{suffix}"


class RenameVariableMutation(MutationOperator):
    """Rename a randomly selected variable throughout the code."""
    
    name = "rename_variable"
    
    def can_apply(self, tree: ast.AST) -> bool:
        """Check if there are variables to rename.

        Args:
            tree: The abstract syntax tree to check.

        Returns:
            True if there are stored variable names that can be renamed.
        """
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                return True
        return False
    
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        """Rename a variable throughout the code.

        Selects a random stored variable name and renames all occurrences
        to a new randomly generated name.

        Args:
            tree: The abstract syntax tree to mutate.

        Returns:
            A tuple of (mutated_tree, description) with the renamed variable.
        """
        tree = copy.deepcopy(tree)
        
        # Find all stored variable names
        stored_names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                # Skip common built-in names and parameters
                if not node.id.startswith("_"):
                    stored_names.add(node.id)
        
        if not stored_names:
            return tree, "No variables to rename"
        
        old_name = random.choice(list(stored_names))
        new_name = self._generate_random_name()
        
        # Rename all occurrences
        class RenameTransformer(ast.NodeTransformer):
            def visit_Name(self, node):
                if node.id == old_name:
                    node.id = new_name
                return node
            
            def visit_arg(self, node):
                if node.arg == old_name:
                    node.arg = new_name
                return node
        
        tree = RenameTransformer().visit(tree)
        ast.fix_missing_locations(tree)
        
        return tree, f"Renamed '{old_name}' to '{new_name}'"


class ReplaceExpressionMutation(MutationOperator):
    """Replace a binary operation with an equivalent or alternative expression."""
    
    name = "replace_expression"
    
    # Mapping of operators that can be swapped
    SWAPPABLE_OPS = {
        ast.Add: [ast.Sub, ast.Mult],
        ast.Sub: [ast.Add, ast.Mult],
        ast.Mult: [ast.Add, ast.Div],
        ast.Div: [ast.Mult, ast.FloorDiv],
        ast.FloorDiv: [ast.Div, ast.Mod],
    }
    
    def can_apply(self, tree: ast.AST) -> bool:
        """Check if there are binary operations to replace.

        Args:
            tree: The abstract syntax tree to check.

        Returns:
            True if there are binary operations with swappable operators.
        """
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp):
                if type(node.op) in self.SWAPPABLE_OPS:
                    return True
        return False
    
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        """Replace a binary operation with an alternative operator.

        Selects a random binary operation and replaces its operator with
        a different one from the SWAPPABLE_OPS mapping.

        Args:
            tree: The abstract syntax tree to mutate.

        Returns:
            A tuple of (mutated_tree, description) with the replaced operator.
        """
        tree = copy.deepcopy(tree)
        
        # Find all swappable binary operations
        binops = []
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp):
                if type(node.op) in self.SWAPPABLE_OPS:
                    binops.append(node)
        
        if not binops:
            return tree, "No expressions to replace"
        
        target = random.choice(binops)
        old_op = type(target.op).__name__
        new_op_class = random.choice(self.SWAPPABLE_OPS[type(target.op)])
        target.op = new_op_class()
        
        ast.fix_missing_locations(tree)
        
        return tree, f"Replaced {old_op} with {new_op_class.__name__}"


class SwapOperatorMutation(MutationOperator):
    """Swap comparison or boolean operators."""
    
    name = "swap_operator"
    
    COMPARISON_SWAPS = {
        ast.Lt: [ast.LtE, ast.Gt],
        ast.LtE: [ast.Lt, ast.GtE],
        ast.Gt: [ast.GtE, ast.Lt],
        ast.GtE: [ast.Gt, ast.LtE],
        ast.Eq: [ast.NotEq],
        ast.NotEq: [ast.Eq],
    }
    
    BOOL_SWAPS = {
        ast.And: [ast.Or],
        ast.Or: [ast.And],
    }
    
    def can_apply(self, tree: ast.AST) -> bool:
        """Check if there are operators to swap.

        Args:
            tree: The abstract syntax tree to check.

        Returns:
            True if there are comparison or boolean operators that can be swapped.
        """
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                for op in node.ops:
                    if type(op) in self.COMPARISON_SWAPS:
                        return True
            if isinstance(node, ast.BoolOp):
                if type(node.op) in self.BOOL_SWAPS:
                    return True
        return False
    
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        """Swap a comparison or boolean operator.

        Selects a random comparison or boolean operator and replaces it
        with an alternative from the corresponding swap mapping.

        Args:
            tree: The abstract syntax tree to mutate.

        Returns:
            A tuple of (mutated_tree, description) with the swapped operator.
        """
        tree = copy.deepcopy(tree)
        
        # Collect swappable operators
        targets = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                for i, op in enumerate(node.ops):
                    if type(op) in self.COMPARISON_SWAPS:
                        targets.append(("compare", node, i, op))
            if isinstance(node, ast.BoolOp):
                if type(node.op) in self.BOOL_SWAPS:
                    targets.append(("bool", node, None, node.op))
        
        if not targets:
            return tree, "No operators to swap"
        
        kind, node, idx, old_op = random.choice(targets)
        old_name = type(old_op).__name__
        
        if kind == "compare":
            new_op_class = random.choice(self.COMPARISON_SWAPS[type(old_op)])
            node.ops[idx] = new_op_class()
        else:
            new_op_class = random.choice(self.BOOL_SWAPS[type(old_op)])
            node.op = new_op_class()
        
        ast.fix_missing_locations(tree)
        
        return tree, f"Swapped {old_name} with {new_op_class.__name__}"


class ConstantMutation(MutationOperator):
    """Mutate numeric constants by small amounts."""
    
    name = "constant_mutation"
    
    def can_apply(self, tree: ast.AST) -> bool:
        """Check if there are numeric constants to mutate.

        Args:
            tree: The abstract syntax tree to check.

        Returns:
            True if there are integer or float constants in the tree.
        """
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return True
        return False
    
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        """Mutate a numeric constant by a small amount.

        For integers, adds or subtracts 1 or 2. For floats, multiplies
        by a random factor between 0.8 and 1.2.

        Args:
            tree: The abstract syntax tree to mutate.

        Returns:
            A tuple of (mutated_tree, description) with the changed constant.
        """
        tree = copy.deepcopy(tree)
        
        # Find all numeric constants
        constants = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                constants.append(node)
        
        if not constants:
            return tree, "No constants to mutate"
        
        target = random.choice(constants)
        old_value = target.value
        
        # Apply mutation
        if isinstance(old_value, int):
            delta = random.choice([-2, -1, 1, 2])
            target.value = old_value + delta
        else:
            factor = random.uniform(0.8, 1.2)
            target.value = old_value * factor
        
        ast.fix_missing_locations(tree)
        
        return tree, f"Changed constant {old_value} to {target.value}"


class InlineFunctionMutation(MutationOperator):
    """Inline a simple function call (replace call with function body)."""
    
    name = "inline_function"
    
    def can_apply(self, tree: ast.AST) -> bool:
        """Check if there are simple functions that can be inlined.

        A function is considered inlineable if it has a single return
        statement with a value, and is called somewhere in the tree.

        Args:
            tree: The abstract syntax tree to check.

        Returns:
            True if there are inlineable function calls.
        """
        # Find functions with single return statement
        functions = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if len(node.body) == 1 and isinstance(node.body[0], ast.Return):
                    if node.body[0].value is not None:
                        functions[node.name] = node
        
        if not functions:
            return False
        
        # Check if any of these functions are called
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in functions:
                        return True
        return False
    
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        """Inline a function call by replacing it with the function body.

        Finds a simple function (single return statement) and replaces
        a call to it with the return expression, substituting arguments.

        Args:
            tree: The abstract syntax tree to mutate.

        Returns:
            A tuple of (mutated_tree, description) with the inlined call.
        """
        tree = copy.deepcopy(tree)
        
        # Find simple functions (single return statement)
        functions = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if len(node.body) == 1 and isinstance(node.body[0], ast.Return):
                    if node.body[0].value is not None:
                        functions[node.name] = node
        
        if not functions:
            return tree, "No functions to inline"
        
        # Find a call to inline
        call_target = None
        func_def = None
        
        class CallFinder(ast.NodeVisitor):
            def __init__(self):
                self.calls = []
            
            def visit_Call(self, node):
                if isinstance(node.func, ast.Name):
                    if node.func.id in functions:
                        self.calls.append((node, functions[node.func.id]))
                self.generic_visit(node)
        
        finder = CallFinder()
        finder.visit(tree)
        
        if not finder.calls:
            return tree, "No function calls to inline"
        
        call_target, func_def = random.choice(finder.calls)
        
        # Create a simple inline: replace call with the return expression
        class CallInliner(ast.NodeTransformer):
            def __init__(self, target_call, func):
                self.target_call = target_call
                self.func = func
                self.inlined = False
            
            def visit_Call(self, node):
                if node is self.target_call and not self.inlined:
                    self.inlined = True
                    # Get the return value expression
                    return_expr = copy.deepcopy(self.func.body[0].value)
                    
                    # Simple substitution for arguments
                    if self.func.args.args and node.args:
                        subs = {}
                        for param, arg in zip(self.func.args.args, node.args):
                            subs[param.arg] = arg
                        
                        class ArgSubstituter(ast.NodeTransformer):
                            def visit_Name(self, n):
                                if n.id in subs:
                                    return copy.deepcopy(subs[n.id])
                                return n
                        
                        return_expr = ArgSubstituter().visit(return_expr)
                    
                    return return_expr
                return self.generic_visit(node)
        
        inliner = CallInliner(call_target, func_def)
        tree = inliner.visit(tree)
        ast.fix_missing_locations(tree)
        
        return tree, f"Inlined call to '{func_def.name}'"


class ExtractFunctionMutation(MutationOperator):
    """Extract an expression into a new function."""
    
    name = "extract_function"
    
    def can_apply(self, tree: ast.AST) -> bool:
        """Check if there are expressions that can be extracted.

        Args:
            tree: The abstract syntax tree to check.

        Returns:
            True if there are binary operations that can be extracted.
        """
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp):
                return True
        return False
    
    def apply(self, tree: ast.AST) -> tuple[ast.AST, str]:
        """Extract a binary expression into a new function.

        Creates a new function containing the expression and replaces
        the original expression with a call to that function.

        Args:
            tree: The abstract syntax tree to mutate.

        Returns:
            A tuple of (mutated_tree, description) with the extracted function.
        """
        tree = copy.deepcopy(tree)
        
        # Find binary operations to extract
        binops = []
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp):
                binops.append(node)
        
        if not binops:
            return tree, "No expressions to extract"
        
        target = random.choice(binops)
        func_name = self._generate_random_name("compute")
        
        # Collect variable references in the expression
        var_refs = set()
        for node in ast.walk(target):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                var_refs.add(node.id)
        
        var_list = sorted(var_refs)
        
        # Create new function
        args = [ast.arg(arg=v, annotation=None) for v in var_list]
        func_def = ast.FunctionDef(
            name=func_name,
            args=ast.arguments(
                posonlyargs=[],
                args=args,
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[]
            ),
            body=[ast.Return(value=copy.deepcopy(target))],
            decorator_list=[],
            returns=None
        )
        
        # Add function at the beginning of the module
        if isinstance(tree, ast.Module):
            tree.body.insert(0, func_def)
        
        # Replace the expression with a call
        call = ast.Call(
            func=ast.Name(id=func_name, ctx=ast.Load()),
            args=[ast.Name(id=v, ctx=ast.Load()) for v in var_list],
            keywords=[]
        )
        
        class ExpressionReplacer(ast.NodeTransformer):
            def __init__(self, old_expr, new_call):
                self.old_expr = old_expr
                self.new_call = new_call
                self.replaced = False
            
            def visit_BinOp(self, node):
                if node is self.old_expr and not self.replaced:
                    self.replaced = True
                    return self.new_call
                return self.generic_visit(node)
        
        tree = ExpressionReplacer(target, call).visit(tree)
        ast.fix_missing_locations(tree)
        
        return tree, f"Extracted expression into '{func_name}'"
