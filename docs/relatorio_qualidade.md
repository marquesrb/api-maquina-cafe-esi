# Relatório final de qualidade — API REST de uma máquina de café

Engenharia de Sistemas de Informação · Sistemas de Informação · EACH-USP

## 1. Objetivo e metodologia

A avaliação verifica a qualidade da implementação das regras RN01–RN12 e o atendimento ao mínimo
de 75% de cobertura estabelecido no enunciado, páginas 4–5. Foram inspecionados os oito módulos
Python e o esquema SQL da aplicação, executados todos os testes existentes e comparadas medições
anteriores e posteriores à refatoração. A execução final ocorreu em 13/12/2026, 21:22 (UTC-3) , com Python
3.12.6 e Windows. Os comandos, versões, códigos de saída e resumos SHA-256 dos
arquivos avaliados constam em `evidencias/final/`.

Foram utilizados pytest 9.2.0 , pytest-cov
7.1.0 e coverage.py 7.18.0 para testes e
cobertura; TestClient e SQLite para integração; Ruff 0.17.6 para lint e
formatação; Pylint 4.2.0 para similaridade e indícios de complexidade
excessiva; e Radon 6.0.1 para complexidade ciclomática, tamanho, índice
de manutenibilidade e Halstead. As ferramentas operam diretamente sobre Python, sem conversão da
implementação.

## 2. Estratégia de testes

Os testes unitários isolam regras de crédito, receitas, estoque, estados, cancelamento e
configuração. Os testes de integração exercitam HTTP, validação, autenticação, relatórios e
SQLite real em arquivos temporários. Incluem reinicialização, reversão após falha de gravação,
dois pedidos concorrentes e vinte inserções concorrentes de crédito. Um relógio controlado
permite verificar fronteiras temporais sem esperas. Adicionalmente, o cenário do enunciado foi
executado em servidor Uvicorn real, aguardando os 12 segundos do cappuccino; foram conferidas
10 chamadas registradas, além do login, omitido do registro para preservar
credenciais e token.

O particionamento e os valores-limite correspondem aos dados presentes nos testes, conforme a
síntese seguinte. A matriz detalhada encontra-se em `casos_teste.md`.

| Entrada/regra | Classes exercitadas | Valores-limite e evidência |
|---|---|---|
| Crédito | Seis denominações aceitas; valores não aceitos e tipos inválidos | Saldo 4.950 → 5.000 centavos; rejeição de mais 50 (CT01–03) |
| Açúcar | Inteiros 0–3; negativos, excesso, fração, texto e booleano | −1, 0, 3 e 4; cinco receitas × quatro porções (CT04) |
| Estoque/reposição | Suficiente, insuficiente; reposição válida e inválida | Consumo exato e uma unidade a menos; capacidade e uma a mais nos seis reservatórios (CT05, CT14–15) |
| Tempo e estados | Preparo, conclusão, cancelamento e bloqueio | 4,999/5 segundos; 29/30 conclusões; expiração em 3.600 segundos (CT08–12, CT20) |
| Relatórios e alertas | Períodos válidos/inválidos; vendas e cancelamentos | Intervalo [início, fim); alerta de água em 399/400 ml (CT16, CT21–23) |

| Testes executados | Aprovados | Falhas/erros | Ignorados |
|---|---|---|---|
| Unitários | 69 | 0/0 | 0 |
| Integração | 53 | 0/0 | 0 |
| Total | 122 | 0/0 | 0 |

<!-- quebra-pagina -->

## 3. Cobertura e análise estática

A cobertura inclui todo o pacote `src/maquina_cafe`, sem exclusões de linhas; testes,
bibliotecas e scripts auxiliares não integram seu denominador. A métrica combinada é a razão
entre linhas e destinos de desvios cobertos e o total desses elementos. Linhas e desvios são
também apresentados separadamente.

| Indicador | Resultado final |
|---|---|
| Linhas executáveis cobertas | 546/546 — 100,00% |
| Destinos de desvios cobertos | 58/58 — 100,00% |
| Cobertura combinada / mínimo exigido | 100,00% / 75,00% — atendido |
| Linhas excluídas / desvios parciais | 0 / 0 |
| Ruff: achados / falhas de formato | 0 / 0 |
| Pylint: indícios nas regras selecionadas | 0 |
| Pylint: duplicações R0801 | 0 ; limiar configurado de seis linhas similares |
| Complexidade ciclomática: média / máxima | 1,77 / 6 , em 177 blocos Radon |
| Tamanho do pacote Python | 988 linhas físicas; 786 de código; 661 lógicas |
| Índice de manutenibilidade, módulos com código | 26,33 –61,37, escala 0–100; todos na faixa A do Radon |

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
Após a refatoração, os 122 testes voltaram a passar e o achado deixou de ocorrer,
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
