"""Authored written work. Expected first mismatch, or explicit review without a mark."""

from ngt.diagnosis import assess

TRACES = [
    ("4x-7=9", "4x=16 | +7\nx=-4", 2),
    ("x²-25=0", "x²=25\nx=5", 2),
    ("x²=x", "x=1 | /(x)", 1),
    ("5x=35", "x=7 | /4", 1),
    ("x²=0", "x=0 | /(x)", 1),
    ("2x+8=0", "2x=8\nx=4\nx=-4", 1),
    ("3x+1=13", "3x=12\nx=5", 2),
    ("4x-1=2x+9", "2x-1=9 | -(2x)\n2x=10 | +1\nx=6", 3),
    ("2x²=32", "x²=16 | /2\nx=4 or x=-4", None),
    ("x²+x-6=0", "(x+3)(x-2)=0\nx=2 또는 x=-3", None),
    ("8x-3=5", "8x=8 | +3\nx=1 | /8", None),
    ("x+8=19", "x=??", "review"),
    ("x²=4", "x=2 or x=…", "review"),
    ("2x+5=9", "x=2", "review"),
]

if __name__ == "__main__":
    counts = {}
    for problem, steps, target in TRACES:
        report = assess(problem, steps)
        actual = "review" if report.score is None else report.first
        group = (
            "first"
            if isinstance(target, int)
            else "valid"
            if target is None
            else "review"
        )
        result = counts.setdefault(group, [0, 0])
        result[0] += int(actual == target and (target is not None or report.score == 2))
        result[1] += 1
    print(counts)
