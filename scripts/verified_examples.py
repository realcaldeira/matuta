import argparse
import json
import sys


OPERATIONS = {
    "floor-mean": ("a média inteira arredondada para baixo de", lambda a, b: (a + b) // 2),
    "sum": ("a soma de", lambda a, b: a + b),
    "product": ("o produto de", lambda a, b: a * b),
    "minimum": ("o mínimo entre", min),
    "maximum": ("o máximo entre", max),
}


def verified_pairs(rows, operation):
    _, reference = OPERATIONS[operation]
    seen = set()
    for row in rows:
        if isinstance(row, dict) and set(row) == {"a", "b", "result"}:
            row = [row["a"], row["b"], row["result"]]
        if not isinstance(row, list) or len(row) != 3 or any(type(n) is not int for n in row):
            continue
        a, b, result = row
        if not all(-(2 ** 31) <= n < 2 ** 31 for n in (a, b)):
            continue
        key = tuple(sorted((a, b)))
        if key not in seen and result == reference(a, b):
            seen.add(key)
            yield a, b, result


def main():
    parser = argparse.ArgumentParser(description="Verify teacher examples from standard input and export training JSONL.")
    parser.add_argument("operation", choices=OPERATIONS)
    args = parser.parse_args()
    rows = json.load(sys.stdin)
    if not isinstance(rows, list):
        parser.error("Expected a JSON array of triples or objects with a, b, result")
    label, _ = OPERATIONS[args.operation]
    count = 0
    for a, b, result in verified_pairs(rows, args.operation):
        messages = [dict(role="user", content=f"Calcule {label} {a} e {b}. Responda só o número."),
                    dict(role="assistant", content=str(result))]
        print(json.dumps(dict(messages=messages), ensure_ascii=False))
        count += 1
    print(f"Accepted {count} of {len(rows)} examples", file=sys.stderr)
    if not count:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
