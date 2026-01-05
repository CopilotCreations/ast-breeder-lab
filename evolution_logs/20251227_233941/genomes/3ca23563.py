# Genome: 3ca23563
# Generation: 3
# Fitness: 0.6666666666666666

"""
Example evolving program: Simple math function optimization.

This example demonstrates DarwinCode evolving a simple math function
to optimize for correctness and efficiency.
"""


def calculate(x, y):
    """Calculate a simple arithmetic result from two inputs.

    A simple function that can be evolved. Adds two numbers and doubles the result.

    Args:
        x: The first number to add.
        y: The second number to add.

    Returns:
        The sum of x and y, multiplied by 2.
    """
    result = x + y
    result = result * 2
    return result


def fibonacci(n):
    """Calculate the nth Fibonacci number.

    Calculate fibonacci number (evolvable). Uses an iterative approach
    for efficiency.

    Args:
        n: The position in the Fibonacci sequence (0-indexed).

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

    Check if a number is prime (evolvable). Uses trial division with
    optimization for even numbers.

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

    Sum a list of numbers (evolvable). Iterates through the list and
    accumulates the total.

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

    Calculate factorial (evolvable). Uses an iterative approach to
    compute n! = 1 * 2 * ... * n.

    Args:
        n: A non-negative integer.

    Returns:
        The factorial of n (n!). Returns 1 for n <= 1.
    """
    if n <= 1:
        return 1
    result = 1
    for i in range(2, n + 1):
        result = result * i
    return result
