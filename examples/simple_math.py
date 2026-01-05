"""
Example evolving program: Simple math function optimization.

This example demonstrates DarwinCode evolving a simple math function
to optimize for correctness and efficiency.
"""


def calculate(x, y):
    """Calculate a simple arithmetic expression.

    A simple function that can be evolved.

    Args:
        x: The first number.
        y: The second number.

    Returns:
        The result of (x + y) * 2.
    """
    result = x + y
    result = result * 2
    return result


def fibonacci(n):
    """Calculate the nth Fibonacci number.

    This function is evolvable and computes Fibonacci numbers iteratively.

    Args:
        n: The index of the Fibonacci number to calculate (0-indexed).

    Returns:
        The nth Fibonacci number.
    """
    if n <= 1:
        return n
    a = 0
    b = 1
    for i in range(2, n + 1):
        temp = a + b
        a = b
        b = temp
    return b


def is_prime(n):
    """Check if a number is prime.

    This function is evolvable and uses trial division to check primality.

    Args:
        n: The integer to check for primality.

    Returns:
        True if n is a prime number, False otherwise.
    """
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i = i + 2
    return True


def sum_list(numbers):
    """Sum all numbers in a list.

    This function is evolvable and computes the sum iteratively.

    Args:
        numbers: A list of numbers to sum.

    Returns:
        The sum of all numbers in the list.
    """
    total = 0
    for num in numbers:
        total = total + num
    return total


def factorial(n):
    """Calculate the factorial of a number.

    This function is evolvable and computes factorial iteratively.

    Args:
        n: A non-negative integer.

    Returns:
        The factorial of n (n!).
    """
    if n <= 1:
        return 1
    result = 1
    for i in range(2, n + 1):
        result = result * i
    return result
