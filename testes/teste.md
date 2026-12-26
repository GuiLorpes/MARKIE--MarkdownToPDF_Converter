# Testes MARKIE

Nesse arquivo são registradas todas as funcionalidades do `MARKIE`, o conversor de markdown para PDF.

Os testes feitos são os seguintes:

  1. Teste de Tabela
  2. Teste de Bloco de Código
  3. Teste de Listas e Lista Aninhada
  4. Teste de Fórmulas Matemáticas Usando LaTeX
  5. Teste de Diagrama Usando Mermaid

## Testes ($ \sqrt[2]{4} $)

1. Teste de Tabela

    | Month    | Savings |
    | -------- | ------- |
    | January  | $250    |
    | February | $80     |
    | March    | $420    |


2. Teste de Bloco de Código

    ```python
    from dataclasses import dataclass

    @dataclass
    class Teste:
        teste1: int
        teste2: float
    ```

3. Teste de Lista Aninhada
    1. Funciona :D

4. Testes de Matemática

    Na álgebra, uma equação do segundo grau é expressa na forma $ax^2 + bx + c = 0$, onde $a$, $b$ e $c$ são coeficientes reais e $a \neq 0$. O valor que determina a quantidade de raízes reais dessa equação é o discriminante, representado por $\Delta = b^2 - 4ac$.

    Para encontrar os valores de $x$ que satisfazem a igualdade, utilizamos a fórmula de Bhaskara:

    $$x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}$$

    Se $\Delta > 0$, a equação possui duas raízes reais e distintas; se $\Delta = 0$, há apenas uma raiz real; e se $\Delta < 0$, as soluções pertencem ao conjunto dos números complexos $\mathbb{C}$.
