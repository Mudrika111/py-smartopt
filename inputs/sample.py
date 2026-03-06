# inputs/sample.py
# ─────────────────────────────────────────────
# This is your INPUT file.
# Write any Python code here and the optimizer
# will process it and save the result to outputs/
# ─────────────────────────────────────────────

# 1. Constant Folding examples
x = 2 + 3
y = 10 * 4 - 2
z = 2 ** 8
is_valid = True and False
is_open  = False or True

# 2. Loop Unrolling example
for i in range(4):
    result = i * 2
    print(result)

# 3. Normal code (won't be changed)
name = "Mudrik"
print("Hello", name)