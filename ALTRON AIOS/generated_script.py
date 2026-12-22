import json


def get_first_n_primes(n):
    """Generate a list of the first n prime numbers."""
    primes = []
    candidate = 2

    while len(primes) < n:
        is_prime = True
        for p in primes:
            if p * p > candidate:
                break
            if candidate % p == 0:
                is_prime = False
                break

        if is_prime:
            primes.append(candidate)

        candidate += 1

    return primes


def main():
    target_count = 50
    filename = "primes.json"

    primes = get_first_n_primes(target_count)

    data = {"count": len(primes), "primes": primes}

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    print(f"Successfully calculated {target_count} primes and saved to {filename}")


if __name__ == "__main__":
    main()