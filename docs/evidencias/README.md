# Evidências de avaliação

| Diretório | Conteúdo |
|---|---|
| `antes/` | Execução integral anterior à refatoração de rotas; contém o achado Pylint R0914. |
| `final/` | Testes e cobertura após a correção, lint, formato, Pylint, Radon e inventário estrutural. |
| `http/` | Cenário do enunciado em Uvicorn real com banco temporário. |
| `git/` | Saídas de comandos Git, inventário do diretório de trabalho e resumo da auditoria. |
| `git_inicial/` | Primeira auditoria: ausência de commits, arquivos versionados e remotos. |
| `documentos/` | Manifesto dos PDFs, páginas renderizadas e textos extraídos para revisão. |

Cada auditoria de qualidade registra `comandos.json` com horários UTC, comandos e códigos
de saída, e `resumo.json` com versões, contagens e SHA-256 dos arquivos avaliados.
`junit.xml` permite identificar os casos individuais e sua classificação por diretório.
`coverage.json` e `coverage.xml` contêm a medição de todo o pacote da aplicação;
`htmlcov/index.html` permite consultar linhas e desvios por arquivo.

`ruff.json` contém achados de lint e `formato.txt` o resultado da verificação de formatação.
`pylint.json` restringe-se às regras de duplicação, excesso de ramos, instruções, aninhamento,
argumentos e variáveis locais. A similaridade usa limiar configurado de seis linhas,
com os demais parâmetros padrão; zero achados não representa uma taxa universal de duplicação.
`complexidade.json`, `tamanho.json`, `manutenibilidade.json` e `halstead.json` preservam
as métricas Radon sem transformar estimativas teóricas em falhas ou tempos observados.
Arquivos `.stderr.txt` mantêm separadas mensagens de diagnóstico.

As datas de execução são preservadas em UTC; os documentos apresentam a conversão para
UTC−3, fuso de São Paulo. A execução final de 14/12/2026 em UTC corresponde a 13/12/2026
no horário local informado pelo cliente. Os registros não contêm `.env`, senhas ou tokens
reais. As credenciais efêmeras da demonstração não são credenciais de uso do sistema.
