// Factorial: computes n! iteratively and recursively

int factorial_iter(int n) {
    int result = 1;
    int i = 1;
    while (i <= n) {
        result = result * i;
        i = i + 1;
    }
    return result;
}

int factorial_rec(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial_rec(n - 1);
}

int main() {
    // Print factorials 0! through 10!
    int i = 0;
    while (i <= 10) {
        print_int(factorial_iter(i));
        i = i + 1;
    }

    // Verify recursive matches iterative
    int j = 0;
    while (j <= 10) {
        print_int(factorial_rec(j));
        j = j + 1;
    }
    return 0;
}
