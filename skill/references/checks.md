# Independent checks
Requires Python 3.11+ and SymPy 1.14 for automatic checks. Pass arguments as a list, never as an interpolated shell command. Run scripts/check.py as supplied, using its temporary path. One positional string, for example "2*x+1=7", "x^2-4=0", "force 2 kg -3 m/s²", "energy 2 kg 3 m/s", "voltage 2 A 5 Ω" or "power 5 V 2 A". Optional --lang ko, --level advanced, --hint, --answer "-6 N". For rational roots use comma-separated values. Do not send arbitrary expressions. Confirm constant mass, one signed axis, nonnegative ohmic resistance and consistent passive sign convention as applicable. For unsupported problems show assumptions and a manual substitution with limitations. Delete temporary code after use.

## Equation feedback
Use only with permission and local Python 3.11+ and SymPy 1.14. Run scripts/diagnose.py independently with a list of arguments. Example using JSON escapes for actual newlines

    ["3x²=27", "x²=9 | /3\nx=3", "--retry", "x²=9 | /3\nx=±3", "--lang", "en"]

Expect a missing branch at step 2 and a provisional change from 1/2 to 2/2. Accept up to 12 short real linear or quadratic equation lines with small rational coefficients. A vertical bar introduces a claimed operation on both sides with an integer or a parenthesized polynomial, such as -(x) or /(x+2). Check the zero case before division. Use swap for exchanging sides. The labels expand and factor check equality on each side only. Use "or" for final alternatives. A dash means no score. Verify the transcription and domain first. Never infer an error from uncertain handwriting. If the script fails or is unavailable, stop automatic grading, explain the limitation and ask for review. Do not install dependencies or retry a paid action. Remove temporary code when finished.

Start with --hint to omit the computed root sets. For a teacher-defined rubric pass --points 5 --partial 2 for example. Require 0 ≤ partial < points ≤ 100. Compare the recalculated score only when both attempts are assessable. Local consistency after an error is not proof of the student's intent.
