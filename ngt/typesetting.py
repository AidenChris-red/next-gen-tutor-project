"""Bounded, offline TeX fragments. No TeX compiler, document macros or shell."""

import base64
import json
import os
import re
import subprocess
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).parent
MARK = re.compile(r"\[\[(.{1,240}?)\]\]")
MATH = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
ERROR = "수식 확인 / Math error"
COMMANDS = {
    r"frac",
    r"dfrac",
    r"tfrac",
    r"sqrt",
    r"vec",
    r"overrightarrow",
    r"hat",
    r"bar",
    r"overline",
    r"left",
    r"right",
    r"big",
    r"Big",
    r"Bigg",
    r"bigg",
    r"int",
    r"iint",
    r"oint",
    r"sum",
    r"prod",
    r"lim",
    r"to",
    r"infty",
    r"partial",
    r"nabla",
    r"cdot",
    r"times",
    r"div",
    r"pm",
    r"mp",
    r"le",
    r"ge",
    r"leq",
    r"geq",
    r"neq",
    r"approx",
    r"equiv",
    r"sin",
    r"cos",
    r"tan",
    r"ln",
    r"log",
    r"exp",
    r"pi",
    r"theta",
    r"alpha",
    r"beta",
    r"gamma",
    r"delta",
    r"epsilon",
    r"lambda",
    r"mu",
    r"rho",
    r"omega",
    r"sigma",
    r"phi",
    r"Delta",
    r"Omega",
    r"mathbb",
    r"mathrm",
    r"mathbf",
    r"mathit",
    r"mathcal",
    r"text",
    r"operatorname",
    r"in",
    r"notin",
    r"cup",
    r"cap",
    r"emptyset",
    r"subset",
    r"subseteq",
    r"rightarrow",
    r"Rightarrow",
    r"implies",
    r"iff",
    r"begin",
    r"end",
    r"vert",
    r"Vert",
    r"lvert",
    r"rvert",
    r"lVert",
    r"rVert",
    r"langle",
    r"rangle",
    r"quad",
    r"qquad",
    r"dots",
    r"ldots",
    r"cdots",
    r"vdots",
    r"ddots",
    r"…",
}
ENV = {"matrix", "pmatrix", "bmatrix", "vmatrix", "cases", "aligned", "gathered"}


def allowed(tex):
    if (
        len(tex) > 240
        or not tex.strip()
        or re.search(r"[^a-zA-Z0-9+.,:;= /|!()\[\]{}^_\\&*-]", tex)
    ):
        return False
    if any(
        cmd not in COMMANDS
        for cmd in re.findall(r"\\([a-zA-Z]+)", tex.replace(r"\\", " "))
    ):
        return False
    if any(name not in ENV for name in re.findall(r"\\(?:begin|end)\{([^}]+)\}", tex)):
        return False
    depth = 0
    for c in re.sub(r"\\[{}]", "", tex):
        depth += (c == "{") - (c == "}")
        if not 0 <= depth <= 12:
            return False
    return depth == 0


def normalize(raw):
    # Convert only a complete numeric ratio. In particular 1/2x is ambiguous.
    ratio = re.fullmatch(r"(-?)([0-9]{1,12})/([0-9]{1,12})", raw)
    if ratio:
        return ratio[1] + r"\frac{" + ratio[2] + "}{" + ratio[3] + "}"
    return (
        raw.replace("²", "^{2}")
        .replace("³", "^{3}")
        .replace("−", "-")
        .replace("×", r"\times ")
        .replace("·", r"\cdot ")
        .replace("±", r"\pm ")
    )


def fragments(line):
    """(source, TeX) pairs. Preserve every literal for fallback and editing."""
    if "[[" in line:
        pos = 0
        for match in MARK.finditer(line):
            if match.start() > pos:
                literal = line[pos : match.start()]
                yield literal, "" if "[[" in literal else None
            yield match[0], normalize(match[1])
            pos = match.end()
        if pos < len(line):
            yield line[pos:], "" if "[[" in line[pos:] else None
        return
    # Preserve the printable source. These are the solver's own output forms.
    if line == "x = (−b ± √D) / (2a)":
        yield line, r"x=\frac{-b\pm\sqrt{D}}{2a}"
        return
    roots = re.fullmatch(r"x ∈ \{ ([-0-9/, ]+) \}", line)
    if roots and all(re.fullmatch(r"-?\d+(?:/\d+)?", v) for v in roots[1].split(", ")):
        yield (
            line,
            r"x\in\{" + ", ".join(normalize(v) for v in roots[1].split(", ")) + r"\}",
        )
        return
    quotient = re.fullmatch(r"(-?\d*x = -?\d+) +→ +x = \((-?\d+)\) / \((-?\d+)\)", line)
    if quotient:
        yield (
            line,
            quotient[1]
            + r"\quad\rightarrow\quad x=\frac{"
            + quotient[2]
            + "}{"
            + quotient[3]
            + "}",
        )
        return
    # Complete lines produced by the relation solver. Keep the source alongside
    # the typeset form so the renderer can show the original on any error.
    radius = re.fullmatch(r"R=√\(([0-9]+\+[0-9]+)\)=([0-9]+)", line)
    if radius:
        yield line, rf"R=\sqrt{{{radius[1]}}}={radius[2]}"
        return
    point = re.fullmatch(
        r"\(sin x, cos x\)=\((-?\d+(?:/\d+)?), (-?\d+(?:/\d+)?)\)", line
    )
    if point:
        yield (
            line,
            rf"(\sin x,\cos x)=\left({normalize(point[1])},{normalize(point[2])}\right)",
        )
        return
    if re.fullmatch(r"F\(-?\d+\) − F\(-?\d+\)", line):
        yield line, normalize(line)
        return
    if line == "4(a·b)=|a+b|²−|a−b|²":
        yield line, normalize(line)
        return
    if len(line) <= 200 and re.fullmatch(
        r"a_\d+=-?\d+(?:/\d+)?(?:, a_\d+=-?\d+(?:/\d+)?)*", line
    ):
        yield (
            line,
            ", ".join(
                "a_{" + part.split("=")[0][2:] + "}=" + normalize(part.split("=")[1])
                for part in line.split(", ")
            ),
        )
        return
    if (
        len(line) <= 160
        and "a_" in line
        and line.count("=") == 1
        and re.fullmatch(r"(?:a_(?:n|\{n\+[12]\})|[0-9n=+-])+", line)
    ):
        yield line, line
        return
    # Only unambiguous, complete algebra lines are typeset implicitly.
    match = re.fullmatch(
        r"((?:\d+\. )?(?:\[\d+\] )?(?:ℝ · )?)([0-9a-zA-Z²³^ .()+*×·±−=-]{1,95})", line
    )
    if (
        match
        and "=" in match[2]
        and re.search(r"\d", match[2])
        and not re.search(r"[a-zA-Z]{2}|\*\*", match[2])
    ):
        yield match[1], None
        tex = normalize(match[2]).replace("*", r"\cdot ")
        yield match[2], re.sub(r"\^(\d{2,})", r"^{\1}", tex)
    else:
        yield line, None


def worker(command, data):
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"NODE_OPTIONS", "NODE_PATH", "PANDOC_DATA_DIR"}
    }
    return subprocess.run(
        command,
        input=json.dumps(data).encode(),
        capture_output=True,
        timeout=10,
        check=True,
        env=env,
    ).stdout


def vectors(formulas):
    if not formulas:
        return {}
    try:
        raw = worker(
            ["node", "--max-old-space-size=128", str(ROOT / "typeset.cjs")], formulas
        )
        output = {}
        for tex, item in zip(formulas, json.loads(raw), strict=True):
            if not item:
                continue
            # SVG is isolated in an image document and has no external references.
            svg = item["svg"].replace("currentColor", "#182e2b")
            output[tex] = {
                "src": "data:image/svg+xml;base64,"
                + base64.b64encode(svg.encode()).decode(),
                "width": item["width"],
                "height": item["height"],
            }
        return output
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


@lru_cache(maxsize=1)
def pandoc_api():
    return json.loads(worker(["pandoc", "-f", "markdown", "-t", "json"], ""))[
        "pandoc-api-version"
    ]


def word_math(formulas):
    if not formulas:
        return {}
    # Feed only math nodes. No Markdown reader, media loading, filters or TeX execution.
    blocks = [
        {"t": "Para", "c": [{"t": "Math", "c": [{"t": "InlineMath"}, tex]}]}
        for tex in formulas
    ]
    try:
        data = worker(
            ["pandoc", "-f", "json", "-t", "docx"],
            {"pandoc-api-version": pandoc_api(), "meta": {}, "blocks": blocks},
        )
        with ZipFile(BytesIO(data)) as z:
            body = ET.fromstring(z.read("word/document.xml")).find("{*}body")
        paragraphs = body.findall("{*}p")
        if len(paragraphs) != len(formulas):
            return {}
        output = {}
        for tex, p in zip(formulas, paragraphs):
            obj = p.find(MATH + "oMath")
            if obj is not None and len(p.findall(MATH + "oMath")) == 1:
                # A lower limit is a limit object, not a subscript on a word.
                for sub in obj.iter(MATH + "sSub"):
                    name = sub.find(MATH + "e")
                    if name is not None and "".join(name.itertext()) == "lim":
                        sub.tag = MATH + "limLow"
                        sub.find(MATH + "sub").tag = MATH + "lim"
                output[tex] = ET.tostring(obj)
        return output
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


class Sheet:
    def __init__(self, lines, fmt):
        self.rows = {line: list(fragments(line)) for line in lines}
        formulas = list(
            dict.fromkeys(
                tex
                for parts in self.rows.values()
                for _, tex in parts
                if tex and allowed(tex)
            )
        )[:64]
        self.svg = vectors(formulas)
        # Cap repeated SVG expansion as well as distinct formulas.
        from collections import Counter

        uses = Counter(tex for line in lines for _, tex in self.rows[line])
        remaining = 6_000_000
        for tex, item in list(self.svg.items()):
            cost = uses[tex] * len(item["src"])
            if cost > remaining:
                del self.svg[tex]
            else:
                remaining -= cost
        self.word = word_math(list(self.svg)) if fmt == "docx" else {}
        self.fmt = fmt

    def preview(self, line):
        for raw, tex in self.rows[line]:
            if tex is None:
                yield {"raw": raw}
            elif tex not in self.svg:
                yield {"raw": raw, "error": ERROR}
            else:
                result = {"raw": raw, **self.svg[tex]}
                if self.fmt == "docx" and tex not in self.word:
                    result["error"] = "Word · " + ERROR
                yield result
