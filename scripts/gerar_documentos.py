"""Publica PDFs a partir dos Markdown finais e valida paginação e integridade."""

import hashlib
import json
import re
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

import pymupdf
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from maquina_cafe.main import criar_app

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
EVIDENCIAS = DOCS / "evidencias"


def numero(valor, casas=2):
    return f"{valor:.{casas}f}".replace(".", ",")


def qualidade(resumo, demo):
    c = resumo["cobertura"]
    u, i = (resumo["testes_por_tipo"][t] for t in ["unitarios", "integracao"])
    linhas = 100 * c["covered_lines"] / c["num_statements"]
    desvios = 100 * c["covered_branches"] / c["num_branches"]
    data = (datetime.fromisoformat(resumo["executado_em_utc"]) - timedelta(hours=3)).strftime(
        "%d/%m/%Y, %H:%M (UTC−3)"
    )
    mi = json.loads((EVIDENCIAS / "final/manutenibilidade.json").read_text("utf-8"))
    mi_validos = [v["mi"] for p, v in mi.items() if not p.endswith("__init__.py")]
    texto = f"""# Relatório final de qualidade — API REST de uma máquina de café

Engenharia de Sistemas de Informação · Sistemas de Informação · EACH-USP

## 1. Objetivo e metodologia

A avaliação verifica a qualidade da implementação das regras RN01–RN12 e o atendimento ao mínimo
de 75% de cobertura estabelecido no enunciado, páginas 4–5. Foram inspecionados os oito módulos
Python e o esquema SQL da aplicação, executados todos os testes existentes e comparadas medições
anteriores e posteriores à refatoração. A execução final ocorreu em {data} , com Python
{resumo["python"]} e Windows. Os comandos, versões, códigos de saída e resumos SHA-256 dos
arquivos avaliados constam em `evidencias/final/`.

Foram utilizados pytest {resumo["versoes"]["pytest"]} , pytest-cov
{resumo["versoes"]["pytest-cov"]} e coverage.py {resumo["versoes"]["coverage"]} para testes e
cobertura; TestClient e SQLite para integração; Ruff {resumo["versoes"]["ruff"]} para lint e
formatação; Pylint {resumo["versoes"]["pylint"]} para similaridade e indícios de complexidade
excessiva; e Radon {resumo["versoes"]["radon"]} para complexidade ciclomática, tamanho, índice
de manutenibilidade e Halstead. As ferramentas operam diretamente sobre Python, sem conversão da
implementação.

## 2. Estratégia de testes

Os testes unitários isolam regras de crédito, receitas, estoque, estados, cancelamento e
configuração. Os testes de integração exercitam HTTP, validação, autenticação, relatórios e
SQLite real em arquivos temporários. Incluem reinicialização, reversão após falha de gravação,
dois pedidos concorrentes e vinte inserções concorrentes de crédito. Um relógio controlado
permite verificar fronteiras temporais sem esperas. Adicionalmente, o cenário do enunciado foi
executado em servidor Uvicorn real, aguardando os 12 segundos do cappuccino; foram conferidas
{len(demo["chamadas"])} chamadas registradas, além do login, omitido do registro para preservar
credenciais e token.

O particionamento e os valores-limite correspondem aos dados presentes nos testes, conforme a
síntese seguinte. A matriz detalhada encontra-se em `casos_teste.md`.

| Entrada/regra | Classes exercitadas | Valores-limite e evidência |
|---|---|---|
| Crédito | Seis denominações aceitas; valores não aceitos e tipos inválidos | Saldo 4.950 → \
5.000 centavos; rejeição de mais 50 (CT01–03) |
| Açúcar | Inteiros 0–3; negativos, excesso, fração, texto e booleano | −1, 0, 3 e 4; cinco \
receitas × quatro porções (CT04) |
| Estoque/reposição | Suficiente, insuficiente; reposição válida e inválida | Consumo exato e \
uma unidade a menos; capacidade e uma a mais nos seis reservatórios (CT05, CT14–15) |
| Tempo e estados | Preparo, conclusão, cancelamento e bloqueio | 4,999/5 segundos; 29/30 \
conclusões; expiração em 3.600 segundos (CT08–12, CT20) |
| Relatórios e alertas | Períodos válidos/inválidos; vendas e cancelamentos | Intervalo \
[início, fim); alerta de água em 399/400 ml (CT16, CT21–23) |

| Testes executados | Aprovados | Falhas/erros | Ignorados |
|---|---|---|---|
| Unitários | {u["total"]} | {u["falhas"]}/{u["erros"]} | {u["ignorados"]} |
| Integração | {i["total"]} | {i["falhas"]}/{i["erros"]} | {i["ignorados"]} |
| Total | {resumo["testes"]} | 0/0 | 0 |

<!-- quebra-pagina -->

## 3. Cobertura e análise estática

A cobertura inclui todo o pacote `src/maquina_cafe`, sem exclusões de linhas; testes,
bibliotecas e scripts auxiliares não integram seu denominador. A métrica combinada é a razão
entre linhas e destinos de desvios cobertos e o total desses elementos. Linhas e desvios são
também apresentados separadamente.

| Indicador | Resultado final |
|---|---|
| Linhas executáveis cobertas | {c["covered_lines"]}/{c["num_statements"]} — {numero(linhas)}% |
| Destinos de desvios cobertos | {c["covered_branches"]}/{c["num_branches"]} — {numero(desvios)}% |
| Cobertura combinada / mínimo exigido | {numero(c["percent_covered"])}% / 75,00% — atendido |
| Linhas excluídas / desvios parciais | {c["excluded_lines"]} / {c["num_partial_branches"]} |
| Ruff: achados / falhas de formato | 0 / 0 |
| Pylint: indícios nas regras selecionadas | {resumo["pylint_achados"]} |
| Pylint: duplicações R0801 | {resumo["duplicacoes_R0801"]} ; limiar configurado de seis \
linhas similares |
| Complexidade ciclomática: média / máxima | {numero(resumo["complexidade_media"])} / \
{resumo["complexidade_maxima"]} , em {resumo["blocos_radon"]} blocos Radon |
| Tamanho do pacote Python | {resumo["tamanho"]["loc"]} linhas físicas; \
{resumo["tamanho"]["sloc"]} de código; {resumo["tamanho"]["lloc"]} lógicas |
| Índice de manutenibilidade, módulos com código | {numero(min(mi_validos))} \
–{numero(max(mi_validos))}, escala 0–100; todos na faixa A do Radon |

As regras Pylint selecionadas verificam duplicação, excesso de argumentos, variáveis locais,
ramos, instruções e aninhamento. A similaridade usa o pré-processamento padrão da ferramenta e
não equivale a uma porcentagem global de código duplicado. A média ciclomática inclui classes,
funções, métodos e funções internas reportados pelo Radon. O máximo, 6, ocorre em
`Maquina.manutencao`; o método permanece pequeno, mas concentra as guardas de transição. O
índice de manutenibilidade é um indicador heurístico: sua faixa A não equivale a certificação.
Métricas Halstead por módulo e função foram preservadas em `halstead.json`; suas estimativas de
esforço e defeitos não são tratadas como tempos ou falhas observados.

## 4. Problemas identificados e correções

O Pylint identificou inicialmente o indício R0914 em `api.py`: `registrar_rotas` reunia 17
variáveis locais, acima do limite padrão de 15. O registro foi dividido em `_registrar_cliente`
e `_registrar_operador`, mantendo `registrar_rotas` como composição dos dois grupos. A alteração
reduziu a concentração de responsabilidades e preservou as 14 operações HTTP e seus contratos.
Após a refatoração, os {resumo["testes"]} testes voltaram a passar e o achado deixou de ocorrer,
sem desativar a regra. As evidências em `evidencias/antes/` e `evidencias/final/` permitem
comparar as versões.

A documentação anterior apresentava PDFs e Markdown com conteúdos diferentes, nomes de entrega
divergentes e instruções operacionais no arquivo de contribuições. Foram unificados os textos
editáveis e os PDFs gerados, atualizados os nomes e links, e separadas as orientações
operacionais. Essas correções documentais não representam funcionalidades adicionais. Não foi
observada falha funcional nos cenários executados.

## 5. Conclusão

Os resultados sustentam a adequação da implementação ao escopo de uma máquina local: testes
aprovados, persistência e concorrência verificadas, cobertura superior ao piso e ausência de
achados nas regras estáticas selecionadas após a correção. Cobertura elevada não comprova
ausência de defeitos. Não foram medidos mutação, MC/DC, carga sustentada ou segurança ofensiva.
Permanecem como limitações de projeto a serialização de operações SQLite e as sessões de
operador em memória, que exigem novo login após reinício e execução em um único processo.

Referência: EACH-USP, enunciado “API REST de uma máquina de café”, pp. 4–5. Evidências:
`evidencias/final/resumo.json`, `junit.xml`, `coverage.json`, `pylint.json`, `ruff.json` e
`evidencias/http/demonstracao_http.json`.
"""
    (DOCS / "relatorio_qualidade.md").write_text(texto, "utf-8")


def estilos(compacto=False):
    fonte, negrito, mono = "Helvetica", "Helvetica-Bold", "Courier"
    fontes = Path("C:/Windows/Fonts")
    if (fontes / "arial.ttf").exists():
        for nome, arquivo in [
            ("ESI", "arial.ttf"),
            ("ESI-Bold", "arialbd.ttf"),
            ("ESI-Mono", "consola.ttf"),
        ]:
            pdfmetrics.registerFont(TTFont(nome, str(fontes / arquivo)))
        fonte, negrito, mono = "ESI", "ESI-Bold", "ESI-Mono"
        pdfmetrics.registerFontFamily(
            fonte, normal=fonte, bold=negrito, italic=fonte, boldItalic=negrito
        )
    corpo = 9.1 if compacto else 10
    return {
        "body": ParagraphStyle(
            "body", fontName=fonte, fontSize=corpo, leading=corpo * 1.35, spaceAfter=7
        ),
        "title": ParagraphStyle(
            "title", fontName=negrito, fontSize=16, leading=20, spaceAfter=10, alignment=TA_CENTER
        ),
        "h2": ParagraphStyle(
            "h2",
            fontName=negrito,
            fontSize=11,
            leading=14,
            spaceBefore=7,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "h3",
            fontName=negrito,
            fontSize=10,
            leading=13,
            spaceBefore=5,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "cell": ParagraphStyle(
            "cell",
            fontName=fonte,
            fontSize=8.2 if compacto else 8.8,
            leading=10.4 if compacto else 11.5,
        ),
        "mono": mono,
    }


def inline(texto, estilo):
    texto = escape(texto)
    texto = re.sub(
        r"`([^`]+)`", lambda m: f'<font name="{estilo["mono"]}" size="8">{m[1]}</font>', texto
    )
    texto = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", texto)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", texto)


def rodape(canvas, documento):
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#53606b"))
    canvas.drawString(43, 25, "EACH-USP | Engenharia de Sistemas de Informação | Máquina de café")
    canvas.drawRightString(documento.pagesize[0] - 43, 25, str(documento.page))


def exportar(markdown, maximo, compacto=False):
    estilo = estilos(compacto)
    linhas = markdown.read_text("utf-8").splitlines()
    elementos = []
    largura = A4[0] - 86
    pos = 0
    while pos < len(linhas):
        linha = linhas[pos].strip()
        pos += 1
        if not linha:
            continue
        if linha == "<!-- quebra-pagina -->":
            elementos.append(PageBreak())
        elif linha.startswith("#"):
            nivel = len(linha) - len(linha.lstrip("#"))
            chave = "title" if nivel == 1 else "h2" if nivel == 2 else "h3"
            elementos.append(Paragraph(inline(linha[nivel:].strip(), estilo), estilo[chave]))
        elif linha.startswith("!["):
            caminho = re.search(r"\]\(([^)]+)\)", linha)[1]
            imagem = Image(str(markdown.parent / caminho))
            escala = min(largura / imagem.imageWidth, 660 / imagem.imageHeight)
            imagem.drawWidth = imagem.imageWidth * escala
            imagem.drawHeight = imagem.imageHeight * escala
            elementos.extend([Spacer(1, 8), imagem, Spacer(1, 9)])
        elif linha.startswith("|"):
            tabela = [linha]
            while pos < len(linhas) and linhas[pos].strip().startswith("|"):
                tabela.append(linhas[pos].strip())
                pos += 1
            dados = []
            for registro in tabela:
                celulas = [c.strip() for c in registro.strip("|").split("|")]
                if all(re.fullmatch(r":?-+:?", c) for c in celulas):
                    continue
                dados.append([Paragraph(inline(c, estilo), estilo["cell"]) for c in celulas])
            pesos = {2: [0.47, 0.53], 3: [0.23, 0.35, 0.42], 4: [0.40, 0.20, 0.20, 0.20]}
            pesos_colunas = pesos.get(len(dados[0]), [1 / len(dados[0])] * len(dados[0]))
            obj = Table(
                dados, colWidths=[largura * p for p in pesos_colunas], repeatRows=1, hAlign="LEFT"
            )
            obj.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#edf0f3")),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b8c0c8")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elementos.extend([obj, Spacer(1, 8)])
        else:
            paragrafo = [linha]
            while (
                pos < len(linhas)
                and linhas[pos].strip()
                and not linhas[pos].startswith(("#", "|", "![", "<!--"))
            ):
                paragrafo.append(linhas[pos].strip())
                pos += 1
            elementos.append(Paragraph(inline(" ".join(paragrafo), estilo), estilo["body"]))
    pdf = markdown.with_suffix(".pdf")
    documento = SimpleDocTemplate(
        str(pdf),
        pagesize=A4,
        leftMargin=43,
        rightMargin=43,
        topMargin=38,
        bottomMargin=42,
        title=linhas[0].lstrip("# "),
        author="Projeto ESI — EACH-USP",
    )
    documento.build(elementos, onFirstPage=rodape, onLaterPages=rodape)
    with pymupdf.open(pdf) as d:
        if len(d) > maximo:
            raise RuntimeError(f"{pdf.name}: {len(d)} páginas; limite {maximo}.")
    return pdf


def main():
    resumo = json.loads((EVIDENCIAS / "final/resumo.json").read_text("utf-8"))
    if any(resumo["codigos_saida"].values()):
        raise RuntimeError("As verificações finais precisam passar antes da publicação.")
    for nome, esperado in resumo["sha256_fontes"].items():
        if hashlib.sha256((RAIZ / nome).read_bytes()).hexdigest() != esperado:
            raise RuntimeError(f"Arquivo mudou após a avaliação: {nome}.")
    demo = json.loads((EVIDENCIAS / "http/demonstracao_http.json").read_text("utf-8"))
    qualidade(resumo, demo)
    pdfs = [
        exportar(DOCS / "relatorio_qualidade.md", 2, compacto=True),
        exportar(DOCS / "documento_projeto.md", 4),
        exportar(DOCS / "historico_contribuicoes_git.md", 2),
    ]
    # Declarações somente quando houver identificação e contribuições informadas pelo usuário.
    contribuicoes = DOCS / "contribuicoes_individuais.md"
    if contribuicoes.exists():
        pdfs.append(exportar(contribuicoes, 3))
    imagem = Image(str(DOCS / "diagramas/componentes.png"))
    escala = min((A4[0] - 60) / imagem.imageWidth, (A4[1] - 95) / imagem.imageHeight)
    imagem.drawWidth, imagem.drawHeight = imagem.imageWidth * escala, imagem.imageHeight * escala
    standalone = DOCS / "diagramas/componentes.pdf"
    SimpleDocTemplate(
        str(standalone), pagesize=A4, leftMargin=30, rightMargin=30, topMargin=30, bottomMargin=30
    ).build([imagem])
    pdfs.append(standalone)
    (DOCS / "openapi.json").write_text(
        json.dumps(criar_app().openapi(), indent=2, ensure_ascii=False), "utf-8"
    )
    destino = EVIDENCIAS / "documentos"
    destino.mkdir(exist_ok=True)
    manifesto = []
    for pdf in pdfs:
        with pymupdf.open(pdf) as d:
            if pdf == standalone and len(d) != 1:
                raise RuntimeError("O diagrama deve ocupar exatamente uma página.")
            paginas = []
            for n, pagina in enumerate(d, 1):
                preview = destino / f"{pdf.stem}_{n}.png"
                pagina.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(preview)
                (destino / f"{pdf.stem}_{n}.txt").write_text(pagina.get_text(), "utf-8")
                paginas.append({"pagina": n, "imagem": preview.relative_to(RAIZ).as_posix()})
            manifesto.append(
                {
                    "arquivo": pdf.relative_to(RAIZ).as_posix(),
                    "paginas": len(d),
                    "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
                    "previews": paginas,
                }
            )
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, indent=2, ensure_ascii=False), "utf-8"
    )
    print(json.dumps(manifesto, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
