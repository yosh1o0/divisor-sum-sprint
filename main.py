"""Sum of divisors for up to 128 integers below 2^62, as fast as possible.

Strategy: strip small prime factors by trial division, prove primality
with a deterministic Miller-Rabin base set for 64-bit integers, and split
what remains with Brent's variant of Pollard's rho using batched gcd.
The divisor sum then falls out of the prime factorisation. Input comes
from the single file in /input and answers go to the matching file in
/output; with no /input directory the program falls back to stdin/stdout
so it can be exercised locally.
"""

import os
import sys
from math import gcd, isqrt


def _small_primes(limit=1000):
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = b"\x00" * ((limit - i * i) // i + 1)
    return [i for i, is_p in enumerate(sieve) if is_p]


SMALL_PRIMES = _small_primes()

# Deterministic for every n < 2^64 (well-known seven-base set).
_MR_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    for a in _MR_BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _pollard_brent(n):
    """Return a nontrivial factor of composite n."""
    if n % 2 == 0:
        return 2
    # Deterministic seeds derived from n keep runs reproducible.
    seed = (n ^ 0x9E3779B97F4A7C15) & ((1 << 64) - 1)
    while True:
        seed = (seed * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        y = seed % n
        c = (seed >> 17) % (n - 1) + 1
        m = 128
        g = r = q = 1
        x = ys = 0
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(m, r - k)):
                    y = (y * y + c) % n
                    q = q * (x - y) % n
                g = gcd(q, n)
                k += m
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g
        # Degenerate polynomial for this n: retry with the next seed.


def _factor_into(n, out):
    if n == 1:
        return
    # Perfect squares (prime squares especially) split instantly here
    # instead of sending Pollard's rho after a repeated factor.
    root = isqrt(n)
    if root * root == n:
        _factor_into(root, out)
        _factor_into(root, out)
        return
    if is_prime(n):
        out[n] = out.get(n, 0) + 1
        return
    d = _pollard_brent(n)
    _factor_into(d, out)
    _factor_into(n // d, out)


def sigma(x):
    """Sum of all positive divisors of x."""
    if x == 1:
        return 1
    factors = {}
    n = x
    for p in SMALL_PRIMES:
        if p * p > n:
            break
        if n % p == 0:
            e = 0
            while n % p == 0:
                n //= p
                e += 1
            factors[p] = e
            if n == 1:
                break
    if n > 1:
        _factor_into(n, factors)
    total = 1
    for p, e in factors.items():
        # 1 + p + ... + p^e, built iteratively to stay in exact integers.
        term = 1
        power = 1
        for _ in range(e):
            power *= p
            term += power
        total *= term
    return total


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    count = nums[0]
    values = nums[1 : 1 + count]
    cache = {}
    lines = []
    for v in values:
        ans = cache.get(v)
        if ans is None:
            ans = sigma(v)
            cache[v] = ans
        lines.append(str(ans))
    return ("\n".join(lines) + "\n").encode()


def main():
    try:
        names = [name for name in os.listdir("/input") if name.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = sorted(names)[0]
        with open(os.path.join("/input", name), "rb") as fh:
            data = fh.read()
        os.makedirs("/output", exist_ok=True)
        out_path = os.path.join("/output", name[:-3] + ".out")
        with open(out_path, "wb") as fh:
            fh.write(solve(data))
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
