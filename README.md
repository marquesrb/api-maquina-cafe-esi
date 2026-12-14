# API REST de uma máquina de café

Projeto da disciplina **Engenharia de Sistemas de Informação**, do Bacharelado em
**Sistemas de Informação da EACH-USP**. Implementa as regras de uma máquina automática
com cinco bebidas, estoque persistente, crédito compartilhado no painel e operações de operador.

## Funcionalidades

- Cardápio com preço, tempo de preparo e disponibilidade por ingredientes e copo.
- Crédito nas denominações de R$ 0,50, 1,00, 2,00, 5,00, 10,00 e 20,00, até R$ 50,00.
- Compra com zero a três porções de açúcar; cobrança e consumo na mesma transação.
- Preparo simulado por prazo persistido, consulta, cancelamento durante preparo e troco.
- Bloqueio após 30 conclusões, manutenção, limpeza e reposição limitada à capacidade.
- Login de operador, token Bearer com duração de uma hora, alteração de preços e relatório
  de vendas concluídas por período, total e por bebida.
- Preservação de estoque, crédito, estado, contador, preços e pedidos após reinício.

## Tecnologias e arquitetura

Python 3.12+, FastAPI, Pydantic, Uvicorn, python-dotenv e SQLite. As versões verificadas
estão em [requirements.lock](requirements.lock). pytest/pytest-cov medem testes e cobertura;
Ruff verifica lint e formato; Pylint procura duplicações e indícios de complexidade excessiva;
Radon calcula complexidade, tamanho, índice de manutenibilidade e Halstead.

A aplicação separa rotas HTTP, serviço de aplicação, domínio e persistência.
`main.py` compõe as dependências; `api.py` contém funções de rota e contratos Pydantic.
`ServicoMaquina` coordena relógio e transações; `Maquina` e `Estoque` aplicam as regras.
`RepositorioSQLite` e `SessaoSQLite` encapsulam SQL e mapeamento de entidades.

```text
src/maquina_cafe/
  main.py             # composição, ciclo de vida e erros HTTP
  api.py              # rotas, autenticação das rotas e contratos
  dominio.py          # entidades, receitas, reservatórios e estados
  servico.py          # casos de uso e reconciliação de preparo
  persistencia.py     # repositório e sessão SQLite
  schema.sql          # tabelas, restrições e índices
  config.py           # configuração por ambiente
  seguranca.py        # credenciais e sessões do operador
tests/
  unitarios/          # domínio e configuração
  integracao/         # API, SQLite, recuperação, falhas e concorrência
scripts/              # auditoria, demonstração HTTP e publicação dos PDFs
docs/
  diagramas/          # fontes PlantUML, SVG, PNG e PDF
  evidencias/         # medições anteriores/finais, HTTP e validação dos PDFs
operacao/             # orientações de colaboração, fora dos documentos acadêmicos
preparar.ps1          # preparação do ambiente Windows
iniciar.ps1           # execução local da API
```

## Pré-requisitos e instalação

São necessários Python 3.12 ou superior e pip. A execução verificada utiliza Windows,
PowerShell e Python 3.12.6. Java e PlantUML são necessários apenas para regenerar diagramas.
Não é necessário instalar um servidor de banco de dados.

O [repositório GitHub](https://github.com/marquesrb/api-maquina-cafe-esi) é privado;
a conta utilizada para clonar precisa ter acesso autorizado.

```powershell
git clone https://github.com/marquesrb/api-maquina-cafe-esi.git
Set-Location api-maquina-cafe-esi
```

Na raiz de uma cópia do repositório, execute:

```powershell
powershell -ExecutionPolicy Bypass -File .\preparar.ps1
```

O script cria `.venv`, instala o projeto e as dependências de desenvolvimento com as
versões fixadas e copia `.env.example` para `.env` se este não existir. A instalação manual
equivalente é:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c requirements.lock -e ".[dev]"
```

O interpretador selecionado por `py -3` deve atender ao requisito Python 3.12+.
Não é necessário ativar o ambiente virtual.

## Configuração e inicialização do banco

Crie `.env` a partir do exemplo, somente se ainda não existir:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Defina as credenciais locais de operador nesse arquivo antes de iniciar a API.
As credenciais do exemplo são demonstrativas; `.env` é ignorado pelo Git.
Variáveis já definidas no processo têm precedência sobre `.env`.

| Variável | Finalidade |
|---|---|
| `OPERADOR_USUARIO` | Usuário de operador; obrigatório. |
| `OPERADOR_SENHA` | Senha do operador; obrigatória. |
| `BANCO_CAMINHO` | Arquivo SQLite; padrão `data/maquina.db`, relativo ao diretório de execução. |

O banco é inicializado automaticamente durante a inicialização da API, a partir de
`src/maquina_cafe/schema.sql`. Na primeira execução, são criadas as tabelas e preenchidos
os seis reservatórios. Nas seguintes, os registros existentes são preservados.
Não há comando de migração ou reposição automática no reinício.

## Executar a API e acessar o Swagger

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

Ou diretamente, a partir da raiz:

```powershell
.\.venv\Scripts\python.exe -m uvicorn maquina_cafe.main:app --host 127.0.0.1 --port 8000
```

A API usa um único processo. Encerre com Ctrl+C. Acesse o
[Swagger UI](http://127.0.0.1:8000/docs) ou o
[OpenAPI JSON](http://127.0.0.1:8000/openapi.json).
Uma cópia do contrato é fornecida em [docs/openapi.json](docs/openapi.json).

## Testes, cobertura e análise estática

Executar todos os testes existentes:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Gerar cobertura de todo o pacote, com o limite obrigatório de 75%:

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=maquina_cafe --cov-branch --cov-fail-under=75 --cov-report=term-missing --cov-report=html:docs/evidencias/manual/htmlcov
```

Executar a auditoria completa e salvar evidências em `docs/evidencias/final/`:

```powershell
.\.venv\Scripts\python.exe scripts/verificar.py
```

O comando executa pytest, coverage.py, Ruff, verificação de formato, Pylint e Radon.
Registra resultados JUnit, cobertura JSON/XML/HTML, achados estáticos, métricas, versões,
comandos, códigos de saída e hashes dos arquivos medidos. Retorna código diferente de zero
quando uma verificação falha. Para preservar uma execução anterior, use `--saida` com outro diretório.

As verificações estáticas também podem ser executadas isoladamente:

```powershell
.\.venv\Scripts\python.exe -m ruff check src tests scripts
.\.venv\Scripts\python.exe -m ruff format --check src tests scripts
.\.venv\Scripts\python.exe -m pylint --disable=all --enable=duplicate-code,too-many-branches,too-many-statements,too-many-nested-blocks,too-many-arguments,too-many-locals --min-similarity-lines=6 --persistent=no src/maquina_cafe
.\.venv\Scripts\python.exe -m radon cc src/maquina_cafe -s -a
.\.venv\Scripts\python.exe -m radon mi src/maquina_cafe -s
.\.venv\Scripts\python.exe -m radon raw src/maquina_cafe
.\.venv\Scripts\python.exe -m radon hal src/maquina_cafe
```

As regras Pylint selecionadas verificam seis indícios específicos; a auditoria não afirma
detectar todos os code smells. As métricas de linhas e desvios são apresentadas separadamente.
O limite automatizado incide sobre a cobertura combinada de ambos.

Para reproduzir o exemplo do enunciado em um servidor HTTP real e banco temporário:

```powershell
.\.venv\Scripts\python.exe scripts/validar_http.py
```

O script inicia e encerra seu próprio Uvicorn em porta livre, aguarda 12 segundos de preparo
e confere o fluxo, sem alterar o banco de uso. As respostas ficam em
`docs/evidencias/http/demonstracao_http.json`; credenciais e token não são registrados.

## Exemplos de uso

Com a API em execução e a máquina inicialmente sem crédito, o fluxo abaixo insere R$ 10,00,
compra cappuccino com duas porções de açúcar, aguarda o preparo e recupera o saldo de R$ 3,50:

```powershell
$baseCafe = 'http://127.0.0.1:8000'
Invoke-RestMethod "$baseCafe/produtos"
Invoke-RestMethod "$baseCafe/credito" -Method Post -ContentType 'application/json' -Body '{"valor":10}'
$pedidoCafe = Invoke-RestMethod "$baseCafe/pedidos" -Method Post -ContentType 'application/json' -Body '{"produtoId":4,"acucar":2}'
Start-Sleep -Seconds 12
Invoke-RestMethod "$baseCafe/pedidos/$($pedidoCafe.id)"
Invoke-RestMethod "$baseCafe/troco" -Method Post
```

No Swagger, envie suas credenciais configuradas a `POST /operador/login`. Copie o campo
`token` da resposta e use **Authorize**. As demais operações de operador exigem Bearer:

| Operação | Entrada |
|---|---|
| `GET /operador/estoque` | Sem corpo; consulta níveis e alertas. |
| `POST /operador/manutencao` | `{"ativa":true}` para entrar; `false` para sair. |
| `POST /operador/estoque/reabastecer` | `{"item":"agua","quantidade":100}`; somente em manutenção. |
| `POST /operador/limpeza` | Sem corpo; somente em manutenção. |
| `PUT /operador/produtos/{produto_id}/preco` | `{"preco":4.50}`. |
| `GET /operador/relatorio` | `inicio` e `fim` em ISO 8601 com fuso horário. |

Por exemplo, o relatório de dezembro usa `inicio=2026-12-01T00:00:00-03:00` e
`fim=2027-01-01T00:00:00-03:00`. O Swagger codifica os parâmetros da URL.
Para cancelar durante o preparo, use `POST /pedidos/{pedido_id}/cancelar`.
`GET /status` retorna estado, crédito e contador desde a limpeza.

Entradas monetárias são números JSON positivos com até duas casas decimais.
Açúcar, identificadores no corpo e quantidades exigem inteiros; campos adicionais são recusados.
Erros têm o formato `{"erro":"CODIGO_ESTAVEL","mensagem":"Descrição"}` e códigos HTTP
400, 401, 402, 404, 409, 422 ou 503, conforme a situação documentada no OpenAPI.

## Decisões técnicas

- O padrão Repository é observado na separação de SQL em `RepositorioSQLite`/`SessaoSQLite`.
  Estados usam enumeração e transições em `Maquina`; a alternativa ao padrão State é justificada
  no documento de projeto.
- O preparo é reconciliado no início de cada operação da máquina a partir do prazo persistido.
  A API não mantém temporizador em segundo plano.
- Cada operação usa `BEGIN IMMEDIATE` antes de ler. Pedido, débito e consumo são atômicos;
  um índice único parcial impede dois pedidos em preparo. Consultas também são serializadas.
- Cálculos monetários usam centavos inteiros; cada pedido conserva seu preço histórico.
  Relatórios incluem somente conclusões em `[inicio, fim)`, normalizadas para UTC.
- A disponibilidade do cardápio considera receita sem açúcar e um copo; o açúcar escolhido
  é validado na compra. Crédito só entra em PRONTA, e troco é permitido em todos os estados.
- Tokens ficam em memória por resumo SHA-256. Reiniciar exige novo login; o banco é preservado.
  A configuração entregue atende a uma máquina e um processo local.

## Documentos acadêmicos e evidências

- [Documento de projeto — PDF](docs/documento_projeto.pdf) · [Markdown](docs/documento_projeto.md).
- [Relatório final de qualidade — PDF](docs/relatorio_qualidade.pdf) · [Markdown](docs/relatorio_qualidade.md).
- [Diagrama UML — PDF](docs/diagramas/componentes.pdf) · [SVG](docs/diagramas/componentes.svg) · [PlantUML](docs/diagramas/componentes.puml).
- [Histórico real de contribuições Git — PDF](docs/historico_contribuicoes_git.pdf) · [Markdown](docs/historico_contribuicoes_git.md).
- [Declaração individual — PDF](docs/contribuicoes_individuais.pdf) · [Markdown](docs/contribuicoes_individuais.md).
- [Requisitos](docs/requisitos.md) e [casos de teste](docs/casos_teste.md).
- [Evidências detalhadas](docs/evidencias/README.md) e [validação dos PDFs](docs/evidencias/documentos/manifesto.json).

Para regenerar os PDFs com as medições atuais:

```powershell
.\.venv\Scripts\python.exe scripts/gerar_documentos.py
```

Os textos editáveis completos acompanham os PDFs. A geração valida os hashes da auditoria
e interrompe se o código ou a configuração tiverem mudado. O relatório é limitado a duas
páginas e o diagrama a uma; a paginação é conferida com PyMuPDF e registrada no manifesto.
Diagramas prontos não exigem Java para execução da API. Para regenerá-los, utilize PlantUML
1.2025.4, com `java -jar` apontando para sua instalação do arquivo JAR e os parâmetros
`-charset UTF-8 -tpng docs/diagramas/componentes.puml` ou `-tsvg` para SVG.
