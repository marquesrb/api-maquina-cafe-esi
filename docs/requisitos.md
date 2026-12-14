# Requisitos e critérios de aceitação

Fonte principal: enunciado `ESI - projeto maquina-cafe.pdf`, sete páginas. As referências
de página abaixo usam a numeração do PDF. Requisitos são separados de escolhas da solução.

| ID e origem | Requisito | Critério de aceitação |
|---|---|---|
| RF01, p. 1 e RN10 | Cinco bebidas e cardápio | Retornar ids 1–5, receitas, preços e tempos da tabela; a API retorna preço, tempo e disponibilidade. Receitas são verificadas pelo consumo. |
| RF02, p. 2 | Açúcar e copos | Para 0–3 porções inteiras, consumir 0, 5, 10 ou 15 g de açúcar e sempre um copo, sem alterar preço. |
| RF03/RN01, p. 2 | Crédito | Aceitar somente 50, 100, 200, 500, 1000 e 2000 centavos; saldo máximo 5000. Recusar sem alterar saldo. |
| RF04/RN02, p. 2 | Condições do pedido | Aceitar somente em PRONTA, com saldo e todos os recursos suficientes. |
| RF05/RN03, p. 2 | Débito e consumo | Na aceitação, persistir pedido, saldo e consumo juntos; conservar saldo restante. |
| RF06/RN04, p. 2 | Preparo | Criar EM_PREPARO/PREPARANDO e concluir no prazo da receita. |
| RF07/RN05, p. 2 | Cancelamento | Reembolsar exatamente uma vez durante preparo; manter consumo e não incrementar conclusões. |
| RF08/RN06, p. 2 | Troco | Retornar todo o saldo, inclusive zero, em qualquer estado. |
| RF09/RN07, p. 2 | Limpeza | A 30ª conclusão bloqueia novos pedidos; limpeza em manutenção zera contador. |
| RF10/RN08, p. 2 | Manutenção | Entrar somente de PRONTA ou AGUARDANDO_LIMPEZA e sair preservando pendência de limpeza. |
| RF11/RN09, p. 3 | Reabastecimento | Repor somente em manutenção e nunca exceder capacidade. |
| RF12/RN10, p. 3 | Alteração de preço | Operador altera para valor positivo; vendas e reembolsos anteriores preservam o valor cobrado. |
| RF13/RN11, p. 3 | Operador | Login com variáveis de ambiente produz token; todas as demais operações de operador recusam token ausente, inválido ou expirado. |
| RF14/RN12, p. 3 | Relatório | Retornar quantidades e receitas totais e por bebida; cancelar não representa venda no relatório. |
| RF15, p. 2 | Estoque inicial e alertas | Começar cheio somente na primeira execução; alertar estritamente abaixo dos limiares. |
| ENG01, p. 4 | Persistência | Reinício mantém estoque, crédito, estado e pedidos. A solução mantém também preços e contador. |
| ENG02, p. 4 | Arquitetura | Separar API, domínio/serviço e acesso ao banco. |
| ENG03, p. 4 | Testes | Executar testes unitários e de integração derivados de critérios funcionais, com cobertura mínima de 75%. |
| ENG04, p. 4 | Análise estática | Entregar resultados de análise e métricas efetivamente medidas. |
| ENG05, pp. 4–5 | Padrões e UML | Identificar problema e avaliar padrão; aplicar ou justificar alternativa; entregar diagrama simples em até uma página. |
| ENT01, p. 5 | Reprodutibilidade | README e documentação OpenAPI com fluxo demonstrável. |
| ENT02, pp. 1, 4–5 | Grupo e Git | 3–5 participantes, repositório compartilhado, histórico real e declarações. |
| ENT03, p. 5 | Qualidade e vídeo | Relatório de 1–2 páginas e vídeo; 10–15 minutos é duração sugerida. |

As capacidades e receitas literais estão em `dominio.py` e nos testes parametrizados.
O enunciado não define metas de latência, disponibilidade, hospedagem ou quantidade mínima
de padrões. A proteção por token é comportamento funcional com objetivo de segurança;
versionamento e relatórios são exigências de processo/entrega, não novas funcionalidades
de negócio (Valente, cap. 3, pp. 2–3).

## Histórias para organizar o escopo

| História | Regras | Confirmação |
|---|---|---|
| Como cliente, quero consultar bebidas e inserir crédito para comprar. | RN01, RN02, RN10 | Dado estado PRONTA e crédito R$ 10, quando peço cappuccino com duas porções, então o pedido é aceito e restam R$ 3,50. |
| Como cliente, quero acompanhar e cancelar meu preparo quando permitido. | RN04, RN05 | Dado um pedido antes do término, quando cancelo, então recupero o preço e o estoque consumido permanece reduzido. |
| Como cliente, quero recuperar meu crédito restante. | RN06 | Dado saldo positivo em qualquer estado, quando peço troco, então recebo o saldo inteiro e ele passa a zero. |
| Como operador, quero repor e limpar a máquina para retomar o atendimento. | RN07–RN09, RN11 | Dado bloqueio após 30 conclusões, quando entro, limpo e saio da manutenção, então o contador é zero e a máquina está PRONTA. |
| Como operador, quero alterar preços e consultar vendas. | RN10–RN12 | Dadas vendas e cancelamentos no período, quando consulto, então somente conclusões entram e os preços históricos permanecem. |

Histórias são uma forma de organizar requisitos existentes, sem substituir as RN e as
conversas necessárias para esclarecer ambiguidades (Valente, cap. 3, pp. 9–12).
