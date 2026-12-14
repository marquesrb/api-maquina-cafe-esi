# Síntese de verificação da entrega

Os resultados abaixo referem-se à implementação local inspecionada e às evidências
preservadas, sem equivaler a certificação de ausência de defeitos.

| Exigência | Resultado verificável | Evidência |
|---|---|---|
| Regras RN01–RN12 | Cardápio, crédito, preparo, cancelamento, troco, operação e relatórios implementados | Código e [casos de teste](casos_teste.md) |
| Persistência | SQLite mantém máquina, crédito, estoque, preços, contador e pedidos | Testes de reinicialização e rollback |
| Separação de responsabilidades | Rotas HTTP, serviço, domínio e persistência em módulos distintos | [Documento de projeto](documento_projeto.pdf) |
| Decisão sobre padrões | Repository no acesso a dados; alternativa a State justificada | Documento de projeto e código |
| UML em uma página | Componentes reais, dependências e banco | [Diagrama](diagramas/componentes.pdf) |
| Testes unitários e integração | 69 unitários e 53 de integração aprovados | `evidencias/final/junit.xml` |
| Cobertura mínima de 75% | 100% de 546 linhas executáveis e 58 destinos de desvios | `evidencias/final/coverage.json` |
| Análise estática | Ruff e Pylint sem achados nas regras selecionadas após refatoração; métricas Radon preservadas | `evidencias/final/` |
| Relatório de qualidade de 1–2 páginas | Duas páginas conferidas por PyMuPDF e revisão visual | [Relatório](relatorio_qualidade.pdf) e manifesto |
| Documentação de API | Swagger e 14 operações no OpenAPI | `openapi.json` e teste de contrato |
| Reprodução | Instalação e cenário HTTP real executados em Windows/Python 3.12.6 | README e `evidencias/http/` |
| Contribuições individuais | Identificação e contribuição integral informadas por Beatriz; assistência de IA explicitada | [Declaração](contribuicoes_individuais.pdf) |
| Histórico de autoria | Ausência inicial de commits preservada; novos registros com datas reais e corte de coleta explícito | [Histórico Git](historico_contribuicoes_git.pdf) |

Foi identificada somente uma integrante, Beatriz Marques Ramos Bezerra, nº USP 11932334.
O enunciado prevê grupos de três a cinco pessoas; a documentação não comprova esse requisito
nem presume dispensa pelo docente. A auditoria também não comprova gravação de vídeo ou
submissão no canal da disciplina. Essas condições não alteram os resultados técnicos medidos.
