# Genome: 2d777db4
# Generation: 2
# Fitness: 0.6666666666666666

"""
Example evolving program: Simple math function optimization.

This example demonstrates DarwinCode evolving a simple math function
to optimize for correctness and efficiency.
"""


def calculate(x, y):
    """A simple function that can be evolved.

    Args:
        x: First number to add.
        y: Second number to add.

    Returns:
        The sum of x and y, multiplied by 2.
    """
    result = x + y
    result = result * 2
    return result


def fibonacci(n):
    """Calculate fibonacci number (evolvable).

    Args:
        n: The index of the fibonacci number to calculate (0-indexed).

    Returns:
        The nth fibonacci number.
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
    """Check if a number is prime (evolvable).

    Args:
        n: The number to check for primality.

    Returns:
        True if n is prime, False otherwise.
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
    """Sum a list of numbers (evolvable).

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
    """Calculate factorial (evolvable).

    Args:
        n: The non-negative integer to calculate factorial for.

    Returns:
        The factorial of n (n!).
    """
    if n <= 1:
        return 1
    result = 1
    for i in range(2, n + 1):
        result = result * i
    return result
