import base64
import re
import subprocess
import tempfile
import html

from functools import lru_cache
from pathlib import Path

from markdown_it import MarkdownIt
from markdown_it.token import Token
from html import escape

from config import LANGS


# -- Table of Contents -- #
def slugify(s: str) -> str:
    '''
    Transforms `s` lowering every letter, removing every symbol and changing 
    spaces into hyphens

    Examples
    >>> slugify("Abcdé the rest 0L4$")
    'abcdé-the-rest-0l4'
    '''
    slug = re.sub(r"[^\w\s-]", "", s.lower()).strip()
    return re.sub(r"[\s_]+", "-", slug)

def heading_text(inline: Token) -> str:
    ''' Gets the text of the `inline` title without the use of bold text '''
    return "".join(
        t.content for t in (inline.children or [])
        if t.type in ("text", "code_inline")
    )

def render_with_toc(
        md: MarkdownIt, 
        content: str, 
        lang: str,
        max_level: int = 3
    ) -> tuple[str, str]:
    tokens = md.parse(content)
    entries: list[tuple[int, str, str]] = []
    used: dict[str, int] = {}

    for i, tok in enumerate(tokens):
        if tok.type != "heading_open":
            continue
        level = int(tok.tag[1])
        if level > max_level:
            continue

        text = heading_text(tokens[i + 1])
        slug = slugify(text) or "section"
        n = used.get(slug, 0)
        used[slug] = n + 1
        if n:
            slug = f"{slug}-{n}"

        tok.attrSet("id", slug)
        entries.append((level, text, slug))

    body = md.renderer.render(tokens, md.options, {})

    return body, build_toc(entries, lang)

def build_toc(entries: list[tuple[int, str, str]], lang: str) -> str:
    if not entries:
        return ""

    itens = "\n".join(
        f'<li class="level-{lvl}"><a href="#{slug}">{escape(text)}</a></li>'
        for lvl, text, slug in entries
    )
    return f'<nav class="toc"><div class="toc-title">{LANGS[lang]}</div><ul>\n{itens}\n</ul></nav>'


# -- Slides -- #
def render_slides(md: MarkdownIt, content: str) -> str:
    tokens = md.parse(content)
    slides: list[list[Token]] = [[]]

    for tok in tokens:
        if tok.type == "hr" and tok.level == 0:
            slides.append([])
        else:
            slides[-1].append(tok)

    return "\n".join(
        f'<section class="slide">{md.renderer.render(chunk, md.options, {})}</section>'
        for chunk in slides if chunk      # Ignore empty slides
    )


# -- Matemática -- #
@lru_cache(maxsize=256)
def latex_to_svg(tex: str, display_mode: bool, dark: bool) -> bytes:
    ''' Compila uma fórmula LaTeX e retorna o SVG gerado '''
    colored_tex = (
        rf"{{\color{{white}} {tex}}}" if dark else tex
    )
    math = rf"\[{colored_tex}\]" if display_mode else rf"\({colored_tex}\)"
    document = rf'''
\documentclass{{article}}
\usepackage{{xcolor}}
\usepackage{{amsmath, amssymb}}
\pagestyle{{empty}}
\begin{{document}}
{math}
\end{{document}}
'''

    with tempfile.TemporaryDirectory(prefix="markie-math-") as temp:
        folder = Path(temp)
        source = folder / "formula.tex"
        dvi = folder / "formula.dvi"
        svg = folder / "formula.svg"
        source.write_text(document, encoding="utf-8")

        latex = subprocess.run(
            [
                "latex",
                "-no-shell-escape",
                "-interaction=nonstopmode",
                "-halt-on-error",
                f"-output-directory={folder}",
                str(source),
            ],
            capture_output=True,
            text=True,
            timeout=20.
        )
        if latex.returncode != 0:
            raise ValueError("Erro ao compilar a forma LaTeX: \n" 
                             + latex.stdout[-2000:]
                             + latex.stderr[-2000:]
                             )
        conversion = subprocess.run(
            [
                "dvisvgm",
                "--no-fonts",
                "--exact-bbox",
                "--bbox=min",
                f"--output={svg}",
                str(dvi),
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if conversion.returncode != 0:
            raise ValueError("Error ao converter DVI para SVG\n"
                             + conversion.stdout[-2000:]
                             + conversion.stderr[-2000:]
                             )
        return svg.read_bytes()

def render_math(dark: bool):
    def render (tex: str, options: dict) -> str:
        display_mode = options["display_mode"]
        svg_bytes = latex_to_svg(tex.strip(), display_mode, dark)
        svg_b64 = base64.b64encode(svg_bytes).decode("ascii")

        kind = "block" if display_mode else "inline"
        alt = html.escape(tex.strip(), quote=True)

        return (
            f'<img class="math-svg {kind}" alt="{alt}" '
            f'src="data:image/svg+xml;base64,{svg_b64}">'
        )
    return render