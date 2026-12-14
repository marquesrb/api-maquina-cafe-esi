# Plano e casos de teste

Os casos são derivados do enunciado, não somente das estruturas do código. A suíte usa
pytest, SQLite em arquivos temporários e TestClient com ciclo de vida da aplicação ativo.
Testes temporais recebem um relógio controlado; o cenário HTTP real espera o tempo da receita.

**Oráculo esperado:** requisitos, tabelas e exemplos do professor. **Resultado obtido:**
`evidencias/final/junit.xml`, `pytest.txt`, `coverage.json` e
`evidencias/http/demonstracao_http.json`. A tabela abaixo
especifica expectativas; somente as evidências de execução permitem afirmar aprovação.

| ID / regra | Precondições | Entradas/ações | Resultado esperado | Técnica e justificativa | Evidência automatizada |
|---|---|---|---|---|---|
| CT01/RN01 | PRONTA, saldo 0 | Cada uma das 6 denominações | Acumular o valor informado | Uma classe válida por valor enumerado | `test_todas_as_denominacoes_validas` |
| CT02/RN01 | PRONTA, saldo 0 | Valores -50, 0, 25, 51, 300 e 5000 centavos | Recusar sem mudar saldo | Classes inválidas, inclusive valor fora da lista entre extremos | `test_credito_invalido_nao_altera_saldo` |
| CT03/RN01 | PRONTA, saldo 4950 | Inserir 50, depois tentar mais 50 | Aceitar exatamente 5000 e recusar excesso | Fronteira do crédito | `test_limite_credito_exato_e_acima` |
| CT04/RN02 | Saldo suficiente | Açúcar -1, 0, 1, 2, 3, 4; fração, booleano e texto | Aceitar inteiros 0–3; consumir 5 g por porção | Limites e classes de tipo inválido | `test_receitas_e_acucar`, `test_acucar_invalido_na_api` |
| CT05/RN02 | Cada reservatório isolado no limite | Quantidade exata e uma unidade insuficiente | Aceitar no limite; recusar insuficiência sem débito | Fronteira por ingrediente e copo | `test_estoque_exato_e_uma_unidade_insuficiente` |
| CT06/RN02 | PRONTA, 399 centavos | Pedir expresso de 400 | Erro 402, sem consumo | Classe de saldo insuficiente | `test_credito_insuficiente_nao_consome_estoque` |
| CT07/RN03 | Estoque cheio, R$ 10 | Cappuccino, açúcar 2 | Estoque 1960/492/900/395/290/49; saldo R$ 3,50 | Exemplo independente do professor | `test_fluxo_completo_do_enunciado` |
| CT08/RN04 | Expresso em preparo | Consultar em t+4,999 e t+5 segundos | EM_PREPARO antes e CONCLUIDO no limite; contar uma vez | Fronteira temporal | `test_fronteira_temporal_e_contagem_sem_duplicacao` |
| CT09/RN05 | Cappuccino em preparo | Cancelar e repetir | Reembolso único; sem reposição e sem conclusão contabilizada | Sequência válida seguida de operação inválida | `test_cancelamento_nao_devolve_ingredientes_nem_conta_preparo` |
| CT10/RN05 | Pedido no instante de término | Cancelar | Recusar cancelamento; reconhecer conclusão | Fronteira temporal entre ações incompatíveis | `test_cancelamento_repetido_e_no_instante_de_conclusao` |
| CT11/RN06 | Saldo 350; cada estado | Pedir troco duas vezes | Devolver 350 e depois zero | Partição pelos quatro estados | `test_troco_disponivel_em_todos_os_estados` |
| CT12/RN07 | 29 preparos concluídos | Concluir mais um; entrar e sair sem limpar; limpar corretamente | Bloquear em 30, preservar pendência e liberar após limpeza | Estados, transições e contador-limite | `test_trigesimo_preparo_bloqueia_ate_limpeza`, `test_trinta_preparos_e_limpeza_pela_api` |
| CT13/RN08 | Estados distintos | Transições de manutenção válidas e inválidas | Impedir entrada durante preparo e operações inconsistentes | Cobertura de estados e guardas | `test_manutencao_invalida_e_limpeza_fora_do_modo`, CT28 |
| CT14/RN09 | MANUTENCAO, capacidade menos 1 | Repor 1 e depois mais 1 | Aceitar até capacidade; excesso 422 | Fronteira de cada reservatório | `test_reposicao_respeita_capacidade` |
| CT15/RN09 | Modo inadequado ou entrada inválida | Repor fora do modo; quantidade zero/negativa/booleana, item desconhecido | Recusar sem alterar estoque | Classes inválidas | `test_reposicao_invalida`, `test_reabastecimento_manutencao_e_alerta_exato` |
| CT16/RN10 | Água 399 e depois 400 ml | Consultar estoque | Alerta verdadeiro e depois falso | Comparação estrita do limiar | `test_reabastecimento_manutencao_e_alerta_exato` |
| CT17/RN10 | Açúcar zero; depois copos zero | Consultar cardápio | Disponível sem açúcar; indisponível sem copo | Interpretação explícita do cardápio | `test_disponibilidade_considera_copo_mas_nao_acucar` |
| CT18/RN10 | Operador autenticado | Alterar preço para zero, negativo, fração de centavo, booleano ou texto | Recusar; preço válido persiste | Classes inválidas e precisão | `test_preco_invalido`, `test_reinicio_preserva_estoque_credito_pedido_preco_e_contador` |
| CT19/RN11 | Sem autenticação | Chamar cada operação de operador | 401 e desafio Bearer | Partição das operações protegidas | `test_todas_as_operacoes_de_operador_exigem_token` |
| CT20/RN11 | Credenciais/token inválidos; token no vencimento | Login e consulta | Recusar; novo login volta a funcionar | Classes inválidas e fronteira de 1 hora | `test_login_invalido_token_invalido_e_expirado` |
| CT21/RN12 | Vendas a R$ 4 e R$ 6 e cancelamento | Consultar período | Quantidade 2 e faturamento R$ 10 | Histórico de preço e exclusão de cancelamento | `test_relatorio_periodo_precos_historicos_e_cancelamento` |
| CT22/RN12 | Conclusões exatamente nos limites | Consultar [t+5, t+10) | Incluir primeira; excluir segunda | Valores-limite de tempo | Mesmo teste CT21 |
| CT23/RN12 | Token válido | Datas inválidas, sem fuso, iguais e invertidas | 400 | Classes de período inválido | `test_periodo_invalido` |
| CT24/ENG01 | Pedido em preparo e preço alterado | Encerrar e criar três instâncias sobre o mesmo banco | Preservar saldo, estoque, preço e pedido; concluir e contar uma vez | Recuperação e integração | `test_reinicio_preserva_estoque_credito_pedido_preco_e_contador` |
| CT25/ENG01 | R$ 10; falha ao salvar máquina após inserir pedido | Tentar compra com falha simulada de banco | 503, sem pedido, débito ou consumo parcial | Cenário excepcional e rollback | `test_falha_de_gravacao_reverte_pedido_credito_e_consumo` |
| CT26/RN02–03 | R$ 10, PRONTA | Dois pedidos concorrentes | Um aceito e um 409; um único consumo | Concorrência sincronizada | `test_pedidos_concorrentes_cobram_uma_unica_vez` |
| CT27/RN01 | Saldo zero | 20 inserções concorrentes de 50 centavos | Saldo final 1000 | Atualizações perdidas | `test_creditos_concorrentes_nao_perdem_atualizacoes` |
| CT28/RN08 | Pedido em preparo | Entrar em manutenção | 409, permanecer PREPARANDO | Transição proibida | `test_nao_entra_em_manutencao_durante_preparo` |

A tabela organiza famílias de casos; parametrizações produzem mais testes executáveis que
linhas da tabela. Validações HTTP, recurso inexistente, JSON malformado, configuração e
OpenAPI também estão na suíte. Não há pretensão de teste exaustivo ou cobertura MC/DC.

## Critérios e limites

Classes de equivalência e análise de valores-limite seguem os slides 14, pp. 44–47 e
59–63. Estados e transições seguem os slides 16, pp. 38–42. As sequências cobrem os quatro
estados, conclusão, cancelamento, entrada/saída de manutenção e limpeza pendente ou realizada.

Cobertura de linhas e desvios segue os slides 15, pp. 12–19, e Valente, cap. 8,
pp. 18 e 21–22. Cobertura de desvios do código não é a mesma métrica que cobertura das
transições de uma máquina de estados. Testes unitários podem ser derivados tanto de
requisitos quanto da estrutura; unidade/integração e caixa-preta/branca são classificações
distintas (Valente, cap. 8, pp. 41–43).

O piso de 75% vem do enunciado. O resultado medido está no relatório de qualidade; nenhum
percentual assegura ausência de defeitos. Não foi executada análise de mutantes. Também
não se afirma TDD a partir da mera existência de testes automatizados. O foco adotado é
a verificação funcional, estrutural e de estados necessária para esta máquina.
