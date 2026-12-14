# Documento de projeto — API REST de uma máquina de café

Engenharia de Sistemas de Informação · Sistemas de Informação · EACH-USP

## 1. Introdução e objetivo

O sistema implementa o processamento de uma máquina automática de café por meio de uma API REST. O escopo compreende cinco bebidas, seleção de açúcar, crédito, cobrança, estoque, preparo simulado, cancelamento, troco, manutenção, limpeza e relatórios de vendas. O painel físico é representado pelo cliente HTTP; não há interface gráfica, hardware ou processamento financeiro externo. A solução atende a uma máquina com crédito compartilhado no painel, conforme as regras RN01–RN12 do enunciado.

## 2. Tecnologias e justificativas

Python 3.12+ permite expressar as entidades com dataclasses, os estados com StrEnum e os valores monetários em centavos inteiros. FastAPI fornece roteamento, injeção de dependências HTTP e documentação OpenAPI; Pydantic valida entradas e serializa respostas. Uvicorn executa a aplicação. SQLite, acessado pelo módulo sqlite3, oferece persistência transacional em arquivo, sem servidor adicional, adequada ao volume de uma máquina. python-dotenv carrega a configuração local, complementando as variáveis de ambiente. pytest, coverage.py, Ruff, Pylint e Radon apoiam a verificação, descrita no relatório de qualidade.

## 3. Arquitetura e responsabilidades

A aplicação é um monólito organizado em camadas lógicas. As funções de rota exercem o papel de controllers: validam contratos, recebem dependências e convertem resultados em HTTP. Não há uma classe Controller. O serviço coordena os casos de uso e as transações; o domínio concentra as regras; a persistência encapsula o SQL. Os oito módulos Python e o esquema SQL foram inspecionados para construir a visão de componentes da Figura 1.

| Componente/arquivo | Elementos reais | Responsabilidade |
|---|---|---|
| `main.py`, `config.py` | `criar_app`, `Configuracao` | Compor dependências no ciclo de vida, carregar ambiente, inicializar o banco e padronizar erros. |
| `api.py` | `registrar_rotas`, `_registrar_cliente`, `_registrar_operador`, modelos de entrada/saída | Registrar 14 operações, validar dados, proteger rotas e adaptar respostas. |
| `servico.py` | `ServicoMaquina` | Coordenar domínio, relógio, reconciliação temporal e sessão transacional. |
| `dominio.py` | `Maquina`, `Estoque`, `Produto`, `Pedido`, `Reservatorio`, `Estado`, `StatusPedido`, `ErroNegocio` | Aplicar regras de compra, consumo, crédito, cancelamento, limpeza e transições. |
| `persistencia.py`, `schema.sql` | `RepositorioSQLite`, `SessaoSQLite`; tabelas `maquina`, `estoque`, `produtos`, `pedidos` | Abrir conexões, inicializar registros, mapear entidades e executar consultas e atualizações. |
| `seguranca.py` | `Autenticacao` | Validar credenciais, emitir tokens aleatórios e controlar expiração de sessões em memória. |

<!-- quebra-pagina -->

## 4. Modelagem dos estados e consistência

`Estado` distingue PRONTA, PREPARANDO, AGUARDANDO_LIMPEZA e MANUTENCAO. Uma compra aceita passa de PRONTA a PREPARANDO, debitando crédito e consumindo ingredientes e um copo. Cancelar durante o preparo retorna a PRONTA e reembolsa o preço histórico, sem recompor estoque. A conclusão retorna a PRONTA ou, na 30ª conclusão desde a limpeza, a AGUARDANDO_LIMPEZA. A manutenção admite entrada a partir de PRONTA ou AGUARDANDO_LIMPEZA; a saída considera o contador. A limpeza zera o contador e mantém MANUTENCAO até a saída explícita. O troco é permitido em todos os estados. Os estados do pedido, definidos separadamente em `StatusPedido`, são EM_PREPARO, CONCLUIDO e CANCELADO.

`ServicoMaquina._operar` consulta o pedido ativo e reconcilia o prazo persistido antes da ação solicitada. Não há temporizador em segundo plano: a conclusão é materializada na primeira operação posterior ao prazo, inclusive após reinício. O horário efetivo da venda é a previsão de término. Cada operação inicia `BEGIN IMMEDIATE` antes da leitura e confirma conjuntamente pedido, crédito e estoque; exceções provocam rollback. Um índice único parcial impede dois pedidos em preparo. A inicialização insere apenas registros ausentes e preserva o estado existente.

## 5. Decisões sobre padrões de projeto

### Repository: separação entre regras e armazenamento

O problema concreto é persistir compras, estoque e crédito de modo consistente, sem inserir SQL nas rotas ou nas regras da máquina. O padrão Repository organiza o acesso por operações relativas ao domínio, enquanto o armazenamento permanece encapsulado. Na implementação, `RepositorioSQLite.transacao`, em `persistencia.py`, fornece uma `SessaoSQLite`, cujos métodos incluem `maquina`, `produto`, `pedido`, `salvar_maquina` e `salvar_pedido`. `ServicoMaquina`, em `servico.py`, utiliza essas operações; não executa SQL. A identificação do padrão decorre dessa separação efetiva de comportamento.

Os benefícios são a localização das consultas, o isolamento do mapeamento entre linhas e entidades e a delimitação uniforme das transações. O custo é manter manualmente o SQL e o mapeamento, além de duas classes de persistência. A abstração é concreta: o serviço conhece os tipos SQLite, e substituir o banco exige adaptar essa dependência. Uma interface abstrata e um ORM foram dispensados diante da existência de uma única implementação de armazenamento. O contexto transacional coordena commit e rollback; não existe uma classe adicional denominada UnitOfWork.

<!-- quebra-pagina -->

### State: alternativa considerada e solução adotada

O problema concreto é que a aceitação de pedidos, a manutenção e a conclusão dependem do estado atual e do contador de preparos. O padrão State poderia delegar o comportamento a objetos específicos de cada estado, evitando que novas variações ampliassem as condicionais de uma classe central.

Foi adotada uma solução mais simples: `Estado` enumera quatro estados fixos, e `Maquina`, em `dominio.py`, concentra as guardas e transições nos métodos `exigir_pronta`, `pedir`, `concluir_vencido`, `cancelar`, `manutencao` e `limpar`. `ServicoMaquina._operar` fornece o instante e coordena a atualização. Não há hierarquia de estados nem delegação polimórfica, portanto não se caracteriza uma implementação de State.

Essa escolha reduz classes e indireções em operações curtas, mantendo o comportamento observável em testes de fronteiras e estados. O custo é modificar a classe `Maquina` quando surgem estados ou transições. A complexidade ciclomática máxima medida é 6 em `manutencao`; sua evolução deve ser acompanhada caso o domínio cresça. Classes de estado seriam justificadas por comportamentos mais extensos ou variáveis. A alternativa é compatível com a exigência das páginas 4–5 do enunciado, que admite justificar a solução simples.

## 6. Princípios aplicados, benefícios e limitações

A separação entre transporte, coordenação, regras e SQL favorece coesão e responsabilidade única, princípio de SOLID observável nas funções de rota e nos componentes especializados. `Maquina` e `Estoque` aplicam o princípio GRASP Information Expert ao decidir sobre os dados que detêm. O acoplamento é reduzido pela ausência de imports FastAPI e sqlite3 no domínio, mas não é eliminado: `ErroNegocio` contém metadado de status HTTP e o serviço depende da persistência concreta. Não se reivindica inversão completa de dependências nem aplicação integral de SOLID.

Centavos inteiros evitam arredondamentos no cálculo de negócio, e cada pedido conserva o preço cobrado. Relatórios incluem somente pedidos concluídos no intervalo [início, fim), com datas normalizadas para UTC. O cardápio informa disponibilidade pela receita sem açúcar e um copo; o açúcar é validado na compra. Crédito só é inserido em PRONTA, evitando ultrapassar seu teto após reembolso. Essas são decisões explícitas da solução.

SQLite serializa também consultas de negócio para permitir reconciliação segura, limitando paralelismo. Tokens são guardados por resumo SHA-256 em memória, expiram após uma hora e são perdidos no reinício; a execução utiliza um único processo. O relógio injetável permite testes determinísticos, mas o sistema não contém agendamento autônomo nem gerenciamento de uma frota.

## 7. Conclusão

A arquitetura separa as responsabilidades exigidas pelo enunciado e mantém as regras verificáveis sem infraestrutura adicional. Repository isola o acesso a dados, enquanto a alternativa a State é proporcional aos quatro estados existentes. As decisões favorecem compreensão e consistência transacional, com limites explícitos de escalabilidade e autenticação local. O relatório de qualidade apresenta os resultados medidos; a Figura 1 sintetiza as dependências efetivamente implementadas.

Referência: EACH-USP. Projeto da disciplina de Engenharia de Sistemas de Informação: API REST de uma máquina de café, pp. 1–5.

<!-- quebra-pagina -->

## Figura 1. Diagrama UML de componentes da implementação

![Diagrama UML de componentes](diagramas/componentes.png)

As setas tracejadas representam dependências UML, apontando do componente consumidor para o fornecedor. A visão agrupa classes do mesmo módulo e omite bibliotecas externas, detalhes internos e modelos individuais de transporte. `main.py` compõe os componentes indicados; a ligação de `Autenticacao` com o serviço refere-se apenas à função de relógio `agora_utc`. O banco recebe acesso exclusivamente pela persistência. A fonte editável é `diagramas/componentes.puml`; as versões SVG e PDF são fornecidas separadamente, em uma página. O diagrama comportamental complementar encontra-se em `diagramas/estados.puml`.
