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

from exceptions import LatexCompilationError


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

# TODO 6.1: incluir também os tokens math_inline; hoje a fórmula
#           some do sumário (como o S² do seu título)

def heading_text(inline: Token) -> str:
    ''' Gets the text of the `inline` title without the use of bold text '''
    return "".join(
        t.content for t in (inline.children or [])
        if t.type in ("text", "math_inline", "code_inline")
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


# -- LaTeX Text -- #

# TODO 3.1: tirar o \color{white} e o parâmetro dark (a cor entra depois)
# TODO 4.1: procurar o SVG e as medidas em disco antes de compilar (chave: fórmula + modo)
@lru_cache(maxsize=256)
def latex_to_svg(tex: str, display_mode: bool, dark: bool) -> tuple[bytes, dict]:
    ''' Compiles `tex` and return the generated SVG '''
    colored_tex = (
        rf"{{\color{{white}} {tex}}}" if dark else tex
    )
    math = rf"\[{colored_tex}\]" if display_mode else rf"\({colored_tex}\)"
    document = rf'''
\documentclass{{article}}
\usepackage{{xcolor}}
\usepackage{{amsmath, amssymb}}
\usepackage[active,tightpage]{{preview}}
\pagestyle{{empty}}
\begin{{document}}
\begin{{preview}}
    {math}
\end{{preview}}
\end{{document}}'''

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
            raise LatexCompilationError("Error when compiling LaTeX formula\n" 
                             + latex.stdout[-2000:]
                             + latex.stderr[-2000:]
                             )
        conversion = subprocess.run(
            [
                "dvisvgm",
                "--no-fonts",
                "--exact-bbox",
                "--bbox=preview",
                # TODO 3.2: acrescentar --currentcolor
                f"--output={svg}",
                str(dvi),
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )

        number = r"-?(?:\d+(?:\.\d+)?|\.\d+)"
        search = re.search(
            rf"width=({number})pt,\s*height=({number})pt,\s*depth=({number})pt", 
            conversion.stderr
        )
        if not search:
            raise LatexCompilationError(
                    f"Error while extracting the dimensions for the SVG: \
                    \n{conversion.stderr}"
                    )

        dimensions = {
            "width" : float(search.group(1)),
            "height" : float(search.group(2)),
            "depth" : float(search.group(3))
        }

        if conversion.returncode != 0:
            raise LatexCompilationError("Error when converting DVI into SVG\n"
                             + conversion.stdout[-2000:]
                             + conversion.stderr[-2000:]
                             )

        # TODO 4.2: gravar o resultado em disco
        
        return svg.read_bytes(), dimensions

# TODO 2.2: função que recebe TODAS as fórmulas, gera um .tex com um preview
#           por página e converte com --page=1- (liste os arquivos gerados em
#           vez de presumir os nomes); se falhar, compilar uma a uma
# TODO 5.1: só se o lote não bastar, paralelizar com threads

def render_math(dark: bool):
    # TODO 2.3: buscar o resultado do lote em vez de compilar aqui
    def render (tex: str, options: dict) -> str:
        display_mode = options["display_mode"]
        svg_bytes, dimensions = latex_to_svg(tex.strip(), display_mode, dark)
        svg_b64 = base64.b64encode(svg_bytes).decode("ascii")

        height = dimensions["height"] + dimensions["depth"]
        align = -dimensions["depth"]

        kind = "block" if display_mode else "inline"
        alt = html.escape(tex.strip(), quote=True)

        # TODO 3.5: escrever a cor do contexto na tag <svg>, antes do base64

        return (
            f'<img class="math-svg {kind}" alt="{alt}" '
            f'style="height: {height}pt; vertical-align: {align}pt;" '
            f'src="data:image/svg+xml;base64,{svg_b64}">'
        )
    return render
