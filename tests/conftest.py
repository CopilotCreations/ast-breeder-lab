"""Test configuration and fixtures for DarwinCode tests."""

import os
import sys

import pytest

# Add src to path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture
def simple_source():
    """Simple Python source code for testing."""
    return '''
def add(a, b):
    return a + b

def multiply(x, y):
    result = x * y
    return result
'''


@pytest.fixture
def complex_source():
    """More complex source code with various AST elements."""
    return '''
def fibonacci(n):
    if n <= 1:
        return n
    a = 0
    b = 1
    for i in range(2, n + 1):
        temp = a + b
        a = b
        b = temp
    return b

def is_even(num):
    return num % 2 == 0

def calculate(x, y, op):
    if op == "add":
        return x + y
    elif op == "sub":
        return x - y
    else:
        return x * y
'''


@pytest.fixture
def inline_source():
    """Source code suitable for inline mutation testing."""
    return '''
def helper(x):
    return x * 2

def main(a, b):
    c = helper(a)
    d = helper(b)
    return c + d
'''


@pytest.fixture
def test_cases_simple():
    """Test cases for simple_source."""
    return [
        ("add", (2, 3), 5),
        ("add", (0, 0), 0),
        ("multiply", (3, 4), 12),
    ]


@pytest.fixture
def test_cases_complex():
    """Test cases for complex_source."""
    return [
        ("fibonacci", (0,), 0),
        ("fibonacci", (1,), 1),
        ("fibonacci", (5,), 5),
        ("fibonacci", (10,), 55),
        ("is_even", (4,), True),
        ("is_even", (3,), False),
    ]
