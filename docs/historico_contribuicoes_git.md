# Relatório do histórico real de contribuições Git

Engenharia de Sistemas de Informação · Sistemas de Informação · EACH-USP

## Objetivo, método e corte temporal

A coleta ocorreu em 13/12/2026, 21:25 (UTC-3), considerando todas as referências locais alcançáveis, até o commit 55675e3b5d41. Foram consultados log, autores, alterações por arquivo, índice, referências, reflog e nomes de remotos. As saídas e os códigos de retorno constam em `evidencias/git/`. Esta fotografia antecede o registro dos próprios relatórios gerados e não inclui commits posteriores ao corte.

| Indicador | Resultado na coleta |
|---|---|
| Commits alcançáveis | 4 |
| Autores distintos por nome | 1 |
| Arquivos registrados no índice | 180 |
| Ramo de trabalho | main |
| Remotos configurados | 1 |

## Situação inicial e origem dos registros

A primeira auditoria encontrou zero commits, zero arquivos no índice, nenhuma referência com commit e nenhum remoto. Essa condição está preservada em `evidencias/git_inicial/`. Os artefatos existiam no diretório de trabalho, mas sua presença não demonstrava autoria individual nem sequência de desenvolvimento.

Posteriormente, Beatriz Marques Ramos Bezerra, nº USP 11932334, informou ter realizado o projeto integralmente e solicitou a organização do Git por etapas. Os commits foram então registrados com datas reais e identificação fornecida. As etapas agrupam artefatos existentes e alterações verificadas nesta revisão; não constituem reconstrução retroativa da cronologia do desenvolvimento. A preparação técnica, a revisão final e a organização do versionamento receberam assistência do Codex, explicitada nos registros.

## Autores, commits e alterações

| Commit | Autor | Registro e alcance |
|---|---|---|
| `8a26fa916e9b` | Beatriz Marques Ramos Bezerra | Registra dominio e persistencia transacional da maquina; 9 arquivos; 2026-12-13T21:18:20-03:00 |
| `0ebf39cb34c4` | Beatriz Marques Ramos Bezerra | Registra API REST, servicos e autenticacao de operador; 8 arquivos; 2026-12-13T21:18:20-03:00 |
| `1c14541fb0b1` | Beatriz Marques Ramos Bezerra | Registra testes e automacao da avaliacao de qualidade; 9 arquivos; 2026-12-13T21:19:44-03:00 |
| `55675e3b5d41` | Beatriz Marques Ramos Bezerra | Consolida documentacao academica, UML e evidencias verificadas; 155 arquivos; 2026-12-13T21:24:04-03:00 |

Os arquivos e números de linhas adicionadas/removidas por commit são preservados no JSON detalhado e nas saídas `*_alteracoes.txt`. Arquivos binários, como PDFs e imagens, não recebem contagem artificial de linhas. Os registros permitem localizar domínio e persistência em `src/maquina_cafe`, contratos e coordenação da API nos respectivos módulos, testes em `tests` e documentação e evidências em `docs`.

## Conclusão sobre atribuição

A identificação da contribuição integral tem como fonte a declaração da integrante. O Git comprova os registros e seus conteúdos a partir da organização realizada nesta entrega, sem comprovar autoria manual de cada linha, revisões anteriores ou participação de pessoas não identificadas. Não foram criados integrantes, números USP ou datas pretéritas. A ausência inicial de histórico permanece documentada, mesmo após a criação dos commits atuais.
