# Roteiro: conversor Markdown → PDF

Roteiro em fases, de modo que cada etapa termine com algo funcionando.
Legenda: ✅ concluída · ⬜ pendente

## Visão geral

| Fase | Entrega | Status |
|---|---|---|
| **0** | Preparação | ✅ |
| **1** | MD → HTML → PDF mínimo | ✅ |
| **2** | Estilo com CSS | ✅ |
| **3** | Linha de comando e recursos extras | ✅ |
| **3.5** | Arrumar a casa | ✅ |
| **4** | CSS do usuário | ✅ |
| **5** | Slides | ✅ |
| **6** | Suporte a LaTeX | ⬜ |
| **7** | Qualidade e polimento | ⬜ |

## ✅ Fase 0: Preparação
- Crie um ambiente virtual e instale `markdown-it-py`, `mdit-py-plugins` e `weasyprint`.
- Crie uma pasta com um `exemplo.md` que cresça junto com o projeto (títulos, listas, tabelas, código, imagens e, depois, fórmulas). Ele vira seu "teste manual".

Uma observação sobre o WeasyPrint: ele não executa JavaScript e não renderiza MathML. Isso afeta a escolha da estratégia de LaTeX, que aparece na Fase 6.

## ✅ Fase 1: MD → HTML → PDF mínimo
Objetivo: converter um arquivo em PDF com o mínimo de código.

```python
from markdown_it import MarkdownIt
from weasyprint import HTML

md = MarkdownIt("commonmark").enable("table")

def converter(entrada: str, saida: str) -> None:
    with open(entrada, encoding="utf-8") as f:
        corpo = md.render(f.read())
    html = f"<html><head><meta charset='utf-8'></head><body>{corpo}</body></html>"
    HTML(string=html).write_pdf(saida)

converter("exemplo.md", "saida.pdf")
```

## ✅ Fase 2: Estilo com CSS
- Crie um `estilo.css` e passe para o WeasyPrint com `CSS(filename="estilo.css")` no `write_pdf(stylesheets=[...])`.
- Estude `@page` (tamanho A4, margens, numeração de página no rodapé), fontes, estilo de código e tabelas.
- Evite quebras ruins com `page-break-inside: avoid` em tabelas, imagens e blocos de código.

## ✅ Fase 3: Linha de comando e recursos extras
- Use `argparse` para aceitar o arquivo de entrada, o estilo, o tema escuro e o arquivo de saída.
- Resolva caminhos relativos de imagens com `HTML(string=..., base_url=pasta_do_md)`.
- Adicione destaque de sintaxe com `Pygments`.
- Índice automático a partir dos títulos (`--toc`), com número de página.

**Extras entregues além do roteiro original:**
- Estilo de artigo inspirado no template da SBC.
- Tema escuro selecionável, via variáveis de cor compartilhadas entre os estilos.
- Hierarquia própria de exceções.
- Código dividido em módulos (`md_to_pdf.py`, `render.py`, `exceptions.py`) e pasta `styles/`.

## ✅ Fase 3.5: Arrumar a casa

**Objetivo:** que a lista de estilos de cada PDF seja montada de forma previsível, e não por casos especiais espalhados.

**Pendências encontradas no código atual:**
- A mensagem de uso do `NoFileError` está desatualizada em relação às flags.
- "Error:" aparece duplicado nos erros de estilo (confira o texto da exceção e o que o `main` imprime).
- O CSS do sumário só existe no `base.css`, então `-s sbc --toc` sai sem estilo.
- O HTML gerado não declara o idioma, o que impede a hifenização automática do estilo SBC.
- A leitura do `.md` não define a codificação do arquivo.
- Código morto: a lista `exceptions` no topo do `exceptions.py` e o `dataclass` importado sem uso no `render.py`.

**O que deve existir no final:**
- O CSS do sumário em arquivo próprio, valendo para qualquer estilo.
- Uma ordem de aplicação bem definida dos CSS (estilo, sumário, tema escuro...), já que em CSS quem vem por último ganha.
- Todos os arquivos de CSS validados, com erro claro quando faltarem, inclusive o escuro.

**Perguntas para resolver:**
- Que ordem faz sentido entre estilo, sumário e tema escuro? O que quebraria se invertesse?
- Dá para ter uma única função responsável por montar essa lista?

**Pronto quando:** `-s sbc --toc --dark` gera um PDF com sumário estilizado e tema escuro, e apagar qualquer CSS da pasta resulta em uma mensagem de erro limpa.

## ✅ Fase 4: CSS do usuário

**Objetivo:** permitir que quem usa o programa aplique um CSS próprio, sem mexer nos arquivos do projeto.

**Comportamento esperado:**
- Aceitar um ou mais arquivos de CSS pela linha de comando.
- Eles são aplicados por último, para poderem sobrescrever o resto.
- Arquivo inexistente gera erro claro, no padrão das suas exceções.
- Funciona junto com os demais recursos (`--dark`, `--toc`).

**Decisões de projeto para tomar:**
- O CSS do usuário **soma** ao estilo escolhido ou o **substitui**? Quais as consequências de cada escolha?
- O caminho é resolvido relativo a que pasta: a do script ou a de onde se roda o comando?
- Quais variáveis de cor os estilos têm em comum? Elas formam um "contrato" que um CSS de terceiros pode usar para ganhar o tema escuro de graça. Vale documentar.
- O que acontece com `url(...)` e fontes dentro do CSS do usuário?

**Para estudar:** como o `argparse` lida com uma opção repetida várias vezes; como o WeasyPrint resolve caminhos dentro de um CSS carregado por arquivo.

**Pronto quando:** um CSS de poucas linhas que troca só a cor de destaque funciona tanto no tema claro quanto no escuro.

## ✅ Fase 5: Slides

**Objetivo:** transformar um Markdown em PDF de apresentação, onde cada página é um slide.

**Comportamento esperado:**
- Uma linha `---` separa os slides.
- Cada slide ocupa uma página 16:9, com tipografia grande.
- Não sobra página em branco no final.
- Tema escuro funciona.
- Pedir slides junto com sumário não faz sentido e deve resultar em um erro específico (uma exceção nova na hierarquia).

**Perguntas para investigar:**
- Dá para dividir o texto cru pelo `---`? Pense em um bloco de código que contenha esse trecho. Qual a alternativa, já que você viu como o parser enxerga o documento?
- O que acontece se um `---` aparecer dentro de uma lista ou de uma citação? E se vier colado logo abaixo de uma linha de texto, sem linha em branco?
- Como se define o tamanho da página em CSS? Como forçar uma quebra de página entre elementos?
- Slides mudam a estrutura, o estilo, ou os dois? Isso influencia como expor a opção no CLI (um estilo normal ou uma flag própria).

**Para estudar:** `@page` e `size` no WeasyPrint, propriedades de quebra de página, e a documentação de tokens do `markdown-it-py`, que já foi usada no sumário.

**Refinamentos opcionais:** slide de título diferente, duas colunas, numeração dos slides.

**Pronto quando:** um `.md` de 5 slides gera um PDF de 5 páginas 16:9, que dá para apresentar em tela cheia no leitor de PDF.

## ⬜ Fase 6: Suporte a LaTeX

Aqui há duas partes: **reconhecer** as fórmulas no Markdown e **renderizá-las** no PDF.

**Reconhecer:** use o plugin `dollarmath_plugin` do `mdit-py-plugins` para identificar `$inline$` e `$$bloco$$` sem que o Markdown estrague símbolos como `_` e `*`. Ele marca as fórmulas como nós especiais, e você decide como renderizá-las.

**Restrição importante:** o WeasyPrint não executa JavaScript e não suporta MathML. Isso elimina soluções que dependem de um navegador rodando script dentro do próprio WeasyPrint.

**Renderizar:** estas são as estratégias, da mais simples à mais trabalhosa.

1. **Trocar o motor de PDF por Playwright (Chromium headless)** nesta fase. Você insere KaTeX ou MathJax no HTML e o navegador executa o JavaScript antes de gerar o PDF. É o caminho mais simples e confiável, ao custo de uma dependência maior e de perder o WeasyPrint nessa etapa.
2. **Pré-renderizar com KaTeX via Node** (`katex` CLI ou chamada com `subprocess`) para gerar HTML+CSS estático, e depois passar ao WeasyPrint. Evita JavaScript no PDF, mas o suporte do WeasyPrint ao CSS complexo do KaTeX pode dar resultados irregulares, então teste bastante.
3. **Pré-renderizar cada fórmula como SVG ou imagem** e embuti-la no HTML. O `matplotlib` (mathtext) cobre um subconjunto de LaTeX, sem ambientes como `align` ou matrizes, e fórmulas inline viram imagem sem informação de linha de base, o que desalinha com o texto. Para cobertura completa, use um LaTeX real (`pdflatex` + `dvisvgm`), que exige instalar uma distribuição TeX.

**Experimento antes de decidir:** escolha três fórmulas (uma simples, uma com fração e somatório, uma com matriz) e teste as estratégias acima. Compare por:
- cobertura do LaTeX (o que cada uma não consegue desenhar);
- dependências externas que exige instalar;
- alinhamento de fórmulas inline com o texto ao redor;
- velocidade e esforço de implementação.

Implemente primeiro a opção 1 ou a 3, conforme a vontade de instalar dependências, e compare com as outras depois. Fica até um bom ponto de comparação para documentar no projeto.

**Pronto quando:** as três fórmulas de teste aparecem no PDF, e a ausência de uma dependência necessária gera um erro claro (outra exceção da hierarquia).

## ⬜ Fase 7: Qualidade e polimento

- **Testes com `pytest`:** pense em quais funções são "puras" (entram dados, saem dados) e portanto fáceis de testar; teste também que o PDF é gerado e tem páginas, e que cada exceção específica é levantada no caso certo.
- **Tratamento de erros:** além dos que já existem, imagem ausente e fórmula inválida, com mensagens claras.
- **Mais estilos selecionáveis por flag:** por exemplo ABNT, além dos que já existem (base, SBC, slides e o tema escuro).
- **README:** exemplos de uso, capturas de cada estilo, tema e modo, e a lista de variáveis de cor que formam o "contrato" de CSS.
- **Instalável como comando:** pesquise empacotamento com `pyproject.toml` e *entry points*, para rodar `md2pdf -f x.md` de qualquer pasta.

## 💡 Ideias para depois
- **Site no github**
- **Suporte a diagramas (Mermaid)**.
- Modo "watch" que reconverte ao salvar o arquivo.
- Metadados do documento via front matter YAML (título, autor, data), inclusive para **escolher o estilo dentro do próprio `.md`**.
- Uma opção para listar os estilos disponíveis.
- Estilos novos: cheat sheet em colunas, sépia, editorial com capitular, relatório com capa e cabeçalho corrente.
- Notas de rodapé e índice mais elaborado.

## Ordem sugerida
1. Pendências e organização dos CSS (rápido).
2. CSS do usuário (pequeno, dá a sensação de recurso novo).
3. Slides (o mais divertido).
4. LaTeX, começando pelo experimento comparativo.
5. Qualidade e polimento.