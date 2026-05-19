// Fibonacci: computes fib(n) iteratively, recursively, and with arrays

int fib_rec(int n) {
    if (n <= 0) {
        return 0;
    }
    if (n == 1) {
        return 1;
    }
    return fib_rec(n - 1) + fib_rec(n - 2);
}

int fib_iter(int n) {
    if (n <= 0) {
        return 0;
    }
    if (n == 1) {
        return 1;
    }
    int a = 0;
    int b = 1;
    int i = 2;
    while (i <= n) {
        int temp = a + b;
        a = b;
        b = temp;
        i = i + 1;
    }
    return b;
}

int fib_array(int n) {
    // Uses an array to store all fib values
    int arr[50];
    arr[0] = 0;
    arr[1] = 1;
    int i = 2;
    while (i <= n) {
        arr[i] = arr[i - 1] + arr[i - 2];
        i = i + 1;
    }
    return arr[n];
}

int main() {
    // Print first 20 fibonacci numbers (iterative)
    int i = 0;
    while (i < 20) {
        print_int(fib_iter(i));
        i = i + 1;
    }

    // Verify recursive matches for first 15 (slow beyond that)
    int j = 0;
    while (j < 15) {
        print_int(fib_rec(j));
        j = j + 1;
    }

    // Verify array version
    int k = 0;
    while (k < 20) {
        print_int(fib_array(k));
        k = k + 1;
    }

    return 0;
}
