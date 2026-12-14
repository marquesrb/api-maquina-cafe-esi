# Roteiro do vídeo — duração sugerida de 10 a 15 minutos

O vídeo ainda precisa ser gravado pelo grupo. Uma única pessoa pode narrar, conforme
o enunciado, mas deve conseguir explicar o código e as decisões. Use dados de demonstração.

| Tempo aproximado | Conteúdo | Evidência a mostrar |
|---|---|---|
| 0–1 min | Objetivo, integrantes reais e escopo | README e regras principais. |
| 1–3 min | Arquitetura e decisão sobre State | Diagrama, `Maquina`, `ServicoMaquina`, repositório e justificativa da alternativa simples. |
| 3–5 min | Compra e preparo | Swagger: cardápio, R$ 10 de crédito, cappuccino com açúcar 2, erro de pedido concorrente e conclusão após 12 s. |
| 5–6 min | Cancelamento e troco | Reembolso durante preparo, estoque sem devolução e saldo zerado pelo troco. |
| 6–8 min | Operador | Login, bloqueio sem token, manutenção, reposição, limpeza, preço e relatório com datas e fuso. |
| 8–10 min | Testes e métricas | Executar `scripts/verificar.py`; explicar um caso de fronteira e um de estado. Mostrar relatório produzido. |
| 10–12 min | Persistência e atomicidade | Reiniciar e conferir estado; explicar o teste que simula falha ao gravar e reverte compra inteira. |
| 12–13 min | Participação e limites | Histórico Git real, declarações preenchidas, interpretações do enunciado e execução local. |

Para um fluxo inicial independente do banco de uso, execute
`.venv\Scripts\python.exe scripts\validar_http.py`. O script espera os 12 segundos de
preparo e registra as respostas reais. Para demonstrar reinício pelo Swagger, mantenha
o mesmo `BANCO_CAMINHO` nas duas execuções.

A evidência automatizada de trinta preparos está em
`test_trinta_preparos_e_limpeza_pela_api`; mostre o teste e sua execução, evitando esperar
trinta preparos manuais durante a gravação. O relógio controlado é uma dependência de teste,
não uma rota administrativa que permita alterar o tempo da máquina em uso.

O vídeo deve mostrar os resultados obtidos naquela execução. Se houver falha, corrija e
repita a demonstração correspondente antes de registrar o resultado final.
