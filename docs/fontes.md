# Fontes e fundamentação

As páginas referem-se à posição no PDF disponibilizado, não a uma edição impressa.
O enunciado prevalece sobre exemplos e recomendações gerais dos materiais de apoio.
Os arquivos originais foram localizados em `C:/Users/user/Downloads`; não são redistribuídos
no pacote do código. A leitura integral do enunciado foi realizada. As referências abaixo
identificam as seções efetivamente consultadas dos materiais complementares, sem afirmar
leitura integral de seus dez capítulos e cinco conjuntos de slides.

| Referência verificada | Páginas | Uso |
|---|---|---|
| EACH/USP, Bacharelado em Sistemas de Informação. `ESI - projeto maquina-cafe.pdf`. Projeto da disciplina: API REST de uma máquina de café. | 1–7 | Fonte de requisitos, números, regras, restrições, entregas e prazo. |
| VALENTE, Marco Tulio. Engenharia de Software Moderna. Cap. 2: Processos. PDF fornecido. | 33–35 | Organização por quadro Kanban e limites de trabalho em andamento. |
| VALENTE, Marco Tulio. Mesma obra. Cap. 3: Requisitos. | 2–3, 9–12 | Tipos de requisitos, histórias, conversas e confirmação. |
| VALENTE, Marco Tulio. Mesma obra. Cap. 4: Modelos. | 8–9 | Separação de modelos estruturais/comportamentais e papel da modelagem UML. O projeto usa componente, permitido pelo enunciado. |
| VALENTE, Marco Tulio. Mesma obra. Cap. 5: Princípios de Projeto. | 12–15, 19–20, 34, 38–39 | Coesão, acoplamento, responsabilidade única e contexto de métricas/complexidade ciclomática. |
| VALENTE, Marco Tulio. Mesma obra. Cap. 6: Padrões de Projeto. | 4, 30 | Categorias GoF e custos de padrões; State é citado, sem seção específica sobre sua implementação. |
| VALENTE, Marco Tulio. Mesma obra. Cap. 7: Arquitetura. | 5–7 | Separação de responsabilidades em camadas. A solução é local e não exige três servidores físicos. |
| VALENTE, Marco Tulio. Mesma obra. Cap. 8: Testes. | 15, 18, 21–23, 38–39, 41–43 | Determinismo, cobertura, testabilidade, integração e distinção entre técnicas funcionais/estruturais. |
| VALENTE, Marco Tulio. Mesma obra. Cap. 9: Refactoring. | 2–3, 23–26 | Preservação do comportamento, duplicação, métodos longos e classes grandes. |
| Material da disciplina. `14 - Teste Funcional ou Caixa-Preta.pdf`. | 44–47, 59–63 | Partição em classes de equivalência e análise de valores-limite. |
| Material da disciplina. `15 - Teste de Software_ técnica estrutural ou caixa-branca.pdf`. | 12–14, 18–19 | Cobertura de linhas/desvios e critérios de fluxo de controle. |
| Material da disciplina. `16 - Teste Baseado em Estados.pdf`. | 38–42 | Estados, transições, condições, ações e sequências de teste. |
| Material da disciplina. `18 - TDD e BDD (1).pdf`. | 3, 17, 26 | Definição do ciclo TDD e formato Dado/Quando/Então. O projeto não reivindica adoção integral desses processos. |

Foram localizados também os capítulos 1 e 10 e os slides de mutação. Sua presença no
inventário não é apresentada como fundamentação de técnicas não aplicadas. Não foram
inventados autores dos slides, ano de edição, páginas impressas ou resultados de mutação.

Documentação técnica primária de apoio, complementar à disciplina:

- Python 3.12, `sqlite3`: https://docs.python.org/3.12/library/sqlite3.html — transações e conexões.
- FastAPI: https://fastapi.tiangolo.com/advanced/testing-events/ — ciclo de vida e TestClient.
- Pydantic: https://docs.pydantic.dev/latest/concepts/strict_mode/ — validação de tipos.
- PlantUML: https://plantuml.com/component-diagram — diagrama de componentes.

O renderizador utilizado foi o artefato oficial PlantUML 1.2025.4. As versões Python
instaladas estão fixadas em `requirements.lock` e registradas nas evidências da execução.
