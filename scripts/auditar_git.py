"""Registra autores, commits e alterações observáveis, com corte temporal explícito."""

import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "docs/evidencias/git"


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    comandos = []

    def executar(nome, argumentos):
        resultado = subprocess.run(
            ["git", *argumentos],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        (DESTINO / nome).write_text(resultado.stdout + resultado.stderr, "utf-8")
        comandos.append(
            {
                "comando": ["git", *argumentos],
                "codigo_saida": resultado.returncode,
                "arquivo": nome,
            }
        )
        return resultado.stdout

    contagem = int(executar("contagem.txt", ["rev-list", "--all", "--count"]).strip())
    executar(
        "log.txt",
        [
            "log",
            "--all",
            "--reverse",
            "--date=iso-strict",
            "--format=%H%x09%aN%x09%aE%x09%ad%x09%s",
            "--numstat",
        ],
    )
    metadados = executar(
        "commits.txt",
        [
            "log",
            "--all",
            "--reverse",
            "--format=%H%x1f%aN%x1f%aE%x1f%aI%x1f%s",
        ],
    )
    commits = []
    for linha in metadados.splitlines():
        sha, autor, email, data, assunto = linha.split("\x1f", 4)
        alteracoes = executar(
            f"{sha[:12]}_alteracoes.txt",
            [
                "show",
                "--format=",
                "--numstat",
                sha,
            ],
        )
        arquivos = []
        for registro in alteracoes.splitlines():
            adicionadas, removidas, caminho = registro.split("\t", 2)
            arquivos.append(
                {"arquivo": caminho, "adicionadas": adicionadas, "removidas": removidas}
            )
        commits.append(
            {
                "sha": sha,
                "autor": autor,
                "email": email,
                "data": data,
                "assunto": assunto,
                "alteracoes": arquivos,
            }
        )
    executar("autores.txt", ["log", "--all", "--format=%aN <%aE>"])
    autores = sorted({c["autor"] for c in commits})
    rastreados = executar("arquivos_versionados.txt", ["ls-files"])
    executar("status.txt", ["status", "--short", "--untracked-files=normal"])
    executar("referencias.txt", ["show-ref"])
    executar("reflog.txt", ["reflog", "--all"])
    remotos = executar("remotos.txt", ["remote"])
    ramo = executar("ramo.txt", ["symbolic-ref", "--short", "HEAD"]).strip()
    resumo = {
        "executado_em_utc": datetime.now(UTC).isoformat(),
        "commits": contagem,
        "autores": autores,
        "arquivos_versionados": len(rastreados.splitlines()),
        "remotos": remotos.splitlines(),
        "ramo": ramo,
        "comandos": comandos,
        "detalhes_commits": commits,
    }
    (DESTINO / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), "utf-8")
    data = (datetime.fromisoformat(resumo["executado_em_utc"]) - timedelta(hours=3)).strftime(
        "%d/%m/%Y, %H:%M (UTC−3)"
    )
    corte = commits[-1]["sha"][:12] if commits else "nenhum commit"
    linhas = [
        "# Relatório do histórico real de contribuições Git",
        "",
        "Engenharia de Sistemas de Informação · Sistemas de Informação · EACH-USP",
        "",
        "## Objetivo, método e corte temporal",
        "",
        f"A coleta ocorreu em {data}, considerando todas as referências locais alcançáveis, "
        f"até o commit {corte}. Foram consultados log, autores, alterações por arquivo, índice, "
        "referências, reflog e nomes de remotos. As saídas e os códigos de retorno constam "
        "em `evidencias/git/`. Esta fotografia antecede o registro dos próprios relatórios "
        "gerados e não inclui commits posteriores ao corte.",
        "",
        "| Indicador | Resultado na coleta |",
        "|---|---|",
        f"| Commits alcançáveis | {contagem} |",
        f"| Autores distintos por nome | {len(autores)} |",
        f"| Arquivos registrados no índice | {resumo['arquivos_versionados']} |",
        f"| Ramo de trabalho | {ramo} |",
        f"| Remotos configurados | {len(resumo['remotos'])} |",
        "",
        "## Situação inicial e origem dos registros",
        "",
        "A primeira auditoria encontrou zero commits, zero arquivos no índice, nenhuma "
        "referência com commit e nenhum remoto. Essa condição está preservada em "
        "`evidencias/git_inicial/`. Os artefatos existiam no diretório de trabalho, mas sua "
        "presença não demonstrava autoria individual nem sequência de desenvolvimento.",
        "",
        "Posteriormente, Beatriz Marques Ramos Bezerra, nº USP 11932334, informou ter "
        "realizado o projeto integralmente e solicitou a organização do Git por etapas. "
        "Os commits foram então registrados com datas reais e identificação fornecida. "
        "As etapas agrupam artefatos existentes e alterações verificadas nesta revisão; "
        "não constituem reconstrução retroativa da cronologia do desenvolvimento. "
        "A preparação técnica, a revisão final e a organização do versionamento receberam "
        "assistência do Codex, explicitada nos registros.",
        "",
        "## Autores, commits e alterações",
        "",
        "| Commit | Autor | Registro e alcance |",
        "|---|---|---|",
    ]
    for c in commits:
        linhas.append(
            f"| `{c['sha'][:12]}` | {c['autor']} | {c['assunto']}; "
            f"{len(c['alteracoes'])} arquivos; {c['data']} |"
        )
    if not commits:
        linhas.append("| Sem registros | Nenhum autor identificável | Nenhum commit na coleta |")
    linhas.extend(
        [
            "",
            "Os arquivos e números de linhas adicionadas/removidas por commit são preservados "
            "no JSON detalhado e nas saídas `*_alteracoes.txt`. Arquivos binários, como PDFs e "
            "imagens, não recebem contagem artificial de linhas. Os registros permitem localizar "
            "domínio e persistência em `src/maquina_cafe`, contratos e coordenação da API nos "
            "respectivos módulos, testes em `tests` e documentação e evidências em `docs`.",
            "",
            "## Conclusão sobre atribuição",
            "",
            "A identificação da contribuição integral tem como fonte a declaração da integrante. "
            "O Git comprova os registros e seus conteúdos a partir da organização realizada nesta "
            "entrega, sem comprovar autoria manual de cada linha, revisões anteriores ou "
            "participação de pessoas não identificadas. Não foram criados integrantes, números "
            "USP ou datas pretéritas. A ausência inicial de histórico permanece documentada, "
            "mesmo após a criação dos commits atuais.",
        ]
    )
    (RAIZ / "docs/historico_contribuicoes_git.md").write_text("\n".join(linhas) + "\n", "utf-8")
    print(
        json.dumps(
            {k: v for k, v in resumo.items() if k not in {"comandos", "detalhes_commits"}},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
