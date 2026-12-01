import io

FAIL = "\U0000274c"
PASS = "\U00002705"


def sub(path, old, new, expect=1):
    s = io.open(path, encoding="utf-8", newline="").read()
    n = s.count(old)
    assert n == expect, "%s: found %d occurrences of %r" % (path, n, old[:50])
    s = s.replace(old, new)
    io.open(path, "w", encoding="utf-8", newline="").write(s)
    print("  %s: %r -> %r (%d)" % (path, old[:32], new[:32], n))
    return s


sub("tests/test_logic.py", PASS + " All logic tests passed!", "PASS: all logic tests passed")
sub("tests/test_logic.py", FAIL + " Test failed: {e}", "FAIL: {e}")

# make the failure path exit non-zero: insert after the FAIL print
path = "tests/test_logic.py"
lines = io.open(path, encoding="utf-8", newline="").read().splitlines(keepends=True)
out = []
inserted = False
for line in lines:
    out.append(line)
    if "FAIL: {e}" in line and not inserted:
        indent = line[:len(line) - len(line.lstrip())]
        newline = "\r\n" if line.endswith("\r\n") else "\n"
        out.append(indent + "raise SystemExit(1)" + newline)
        inserted = True
assert inserted, "failure branch not found"
io.open(path, "w", encoding="utf-8", newline="").write("".join(out))
print("  tests/test_logic.py: failure path now exits 1")

sub("tests/test_snowflake_overflow.py", PASS + " Snowflake Overflow Test Passed!",
    "PASS: snowflake overflow test passed")

print("\nremaining non-ASCII bytes in app/ and tests/:")
import os
bad = 0
for root in ("app", "tests"):
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name)
        if not os.path.isfile(p) or not name.endswith(".py"):
            continue
        data = io.open(p, "rb").read()
        non_ascii = [(i, b) for i, b in enumerate(data) if b > 127]
        if non_ascii:
            bad += 1
            print("  %s: %d non-ASCII bytes" % (p, len(non_ascii)))
print("  none" if bad == 0 else "  (%d files)" % bad)
