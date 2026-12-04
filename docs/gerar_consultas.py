'''
Gera docs/CONSULTAS.md: as 8 consultas do sistema, com objetivo, SQL e o resultado real
da execucao no banco (ilustracao). Rodar da raiz do projeto:  python docs/gerar_consultas.py
'''
import re
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlalchemy import text  # noqa: E402

from consumo import engine  # noqa: E402

MAX_LINHAS = 10

CONSULTAS = [
    {
        "titulo": "ONGs e suas vagas",
        "tela": "ONGs › Consultar ONG",
        "pergunta": "Quais ONGs estão cadastradas e quantas vagas cada uma já criou, no total e ainda abertas?",
        "objetivo": "Listar todas as ONGs com seus dados de contato e o volume de vagas que cada uma oferece. "
                    "O LEFT JOIN garante que uma ONG recém-cadastrada, ainda sem nenhuma vaga, também apareça (com 0).",
        "recursos": "LEFT JOIN (outer), COUNT, COUNT com FILTER, GROUP BY, ORDER BY",
        "leitura": "As 8 ONGs aparecem. Associação Ler é Crescer e Casa de Apoio Esperança são as que mais criaram vagas (6 cada); o Instituto Mar Limpo já criou 4, mas não tem nenhuma aberta agora.",
        "sql": """SELECT o.id_ong, o.nome, o.cnpj, o.area_atuacao, o.contato,
       COUNT(v.id_vaga)                                    AS vagas,
       COUNT(v.id_vaga) FILTER (WHERE v.status = 'aberta') AS vagas_abertas
FROM ong o
LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong
GROUP BY o.id_ong
ORDER BY o.id_ong;""",
    },
    {
        "titulo": "Voluntários, nível e número de candidaturas",
        "tela": "Voluntários › Consultar voluntário",
        "pergunta": "Quem são os voluntários, em que nível de gamificação estão e quantas vezes cada um já se candidatou a uma vaga?",
        "objetivo": "Reunir em uma linha os dados do voluntário (tabela voluntario), o e-mail de acesso (usuario) "
                    "e o nome do nível (nivel), além de contar as candidaturas. O LEFT JOIN com candidatura mantém "
                    "na lista quem ainda não se candidatou a nada.",
        "recursos": "INNER JOIN (usuario, nivel), LEFT JOIN (candidatura), COUNT, GROUP BY, ORDER BY",
        "leitura": "Cada voluntário aparece uma única vez, com o nível correspondente à pontuação. Há quem tenha várias candidaturas e 0 pontos (por exemplo, Felipe Oliveira Teixeira, com 5): ele se candidatou, mas ainda não teve presença validada.",
        "sql": """SELECT v.fk_usuario_id_usuario AS id, v.nome, u.email, v.pontuacao,
       n.nome AS nivel,
       COUNT(c.id_candidatura) AS candidaturas
FROM voluntario v
INNER JOIN usuario u    ON u.id_usuario = v.fk_usuario_id_usuario
INNER JOIN nivel n      ON n.id_nivel = v.fk_nivel_id_nivel
LEFT JOIN candidatura c ON c.fk_voluntario_id_usuario = v.fk_usuario_id_usuario
GROUP BY v.fk_usuario_id_usuario, u.id_usuario, n.id_nivel
ORDER BY v.fk_usuario_id_usuario;""",
    },
    {
        "titulo": "Ranking dos 10 voluntários com mais horas",
        "tela": "Informações › Ranking de voluntários (ordenado por horas)",
        "pergunta": "Quais são os 10 voluntários que mais contribuíram em vagas já encerradas, medido em horas validadas?",
        "objetivo": "Premiar e reconhecer os voluntários mais engajados. Só entram vagas com status 'encerrada' "
                    "(as abertas ainda não aconteceram e as canceladas não contam). Para cada voluntário a consulta "
                    "conta candidaturas, soma as horas das presenças validadas e conta os certificados emitidos. "
                    "Presença e certificado entram por LEFT JOIN porque nem toda candidatura gera presença.",
        "recursos": "INNER JOIN, LEFT JOIN, COUNT, SUM com FILTER, COALESCE, GROUP BY, ORDER BY, LIMIT",
        "leitura": "Samuel Costa Bragatto lidera com 15,5 horas mesmo tendo menos candidaturas que outros voluntários da lista: ordenar por horas mede a participação efetiva, não apenas o interesse.",
        "sql": """SELECT v.nome,
       COUNT(c.id_candidatura)                                       AS candidaturas,
       COALESCE(SUM(p.horas_validadas) FILTER (WHERE p.validada), 0) AS horas,
       COUNT(ce.id_certificado)                                      AS certificados
FROM voluntario v
INNER JOIN candidatura c ON c.fk_voluntario_id_usuario = v.fk_usuario_id_usuario
INNER JOIN vaga va       ON va.id_vaga = c.fk_vaga_id_vaga AND va.status = 'encerrada'
LEFT JOIN presenca p     ON p.fk_candidatura_aceita_id_candidatura = c.id_candidatura
LEFT JOIN certificado ce ON ce.fk_presenca_id_presenca = p.id_presenca
GROUP BY v.fk_usuario_id_usuario, v.nome
ORDER BY horas DESC, v.nome
LIMIT 10;""",
    },
    {
        "titulo": "Quantidade de vagas abertas por ONG",
        "tela": "Informações › Vagas abertas por ONG (todas as ONGs)",
        "pergunta": "Quantas vagas abertas cada ONG tem neste momento?",
        "objetivo": "Mostrar onde há oportunidades disponíveis para os voluntários e quais ONGs estão sem vagas abertas. "
                    "A condição do status fica no ON do LEFT JOIN (e não no WHERE) justamente para que ONGs sem "
                    "nenhuma vaga aberta continuem no resultado, com 0.",
        "recursos": "LEFT JOIN com condição no ON, COUNT, GROUP BY, ORDER BY",
        "leitura": "Três ONGs têm 2 vagas abertas. O Instituto Mar Limpo aparece com 0 por causa do LEFT JOIN; com INNER JOIN ele simplesmente sumiria da lista.",
        "sql": """SELECT o.id_ong, o.nome, COUNT(v.id_vaga) AS vagas_abertas
FROM ong o
LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong AND v.status = 'aberta'
GROUP BY o.id_ong, o.nome
ORDER BY vagas_abertas DESC, o.nome;""",
    },
    {
        "titulo": "Vagas abertas de uma ONG e número de inscritos",
        "tela": "Informações › Vagas abertas por ONG (uma ONG escolhida)",
        "params": {"id": 2},
        "pergunta": "Quais vagas abertas a ONG 2 oferece, de que tipo são, quando acontecem e quantos voluntários já se inscreveram em cada uma?",
        "objetivo": "Ajudar a ONG a acompanhar a procura pelas suas próximas ações. O tipo da vaga vem de tipo_vaga "
                    "(INNER JOIN, toda vaga tem tipo). Os inscritos são as candidaturas não canceladas; o LEFT JOIN "
                    "mantém vagas que ainda não receberam nenhuma inscrição.",
        "recursos": "INNER JOIN, LEFT JOIN, COUNT, GROUP BY, ORDER BY",
        "leitura": "A ONG 2 tem duas vagas abertas: a contação de histórias, em dezembro, com 3 inscritos, e a campanha de arrecadação de livros, em fevereiro, com 4.",
        "sql": """SELECT v.id_vaga, v.titulo, t.nome AS tipo, v.data_hora_inicio,
       COUNT(c.id_candidatura) AS inscritos
FROM vaga v
INNER JOIN tipo_vaga t  ON t.id_tipo_vaga = v.fk_tipo_vaga_id_tipo_vaga
LEFT JOIN candidatura c ON c.fk_vaga_id_vaga = v.id_vaga AND c.status <> 'cancelada'
WHERE v.fk_ong_id_ong = :id AND v.status = 'aberta'
GROUP BY v.id_vaga, t.nome
ORDER BY v.data_hora_inicio;""",
    },
    {
        "titulo": "Voluntários ligados a uma ONG e a situação de cada participação",
        "tela": "Informações › Voluntários de uma ONG",
        "params": {"id": 2},
        "pergunta": "Quais voluntários se candidataram às vagas da ONG 2 e em que situação está cada participação: já cumprida, aprovada para uma vaga futura, pendente, recusada ou cancelada?",
        "objetivo": "Dar à ONG a visão de quem já atuou com ela e de quem está por vir. A situação combina o status da "
                    "candidatura com o status da vaga: uma candidatura aprovada em vaga encerrada é considerada cumprida.",
        "recursos": "INNER JOIN, CASE, subconsulta no FROM, ORDER BY",
        "leitura": "A ordenação por situação separa os grupos: quem está aprovado para as vagas abertas, quem cancelou e quem já cumpriu (aprovado em vaga encerrada). A coluna situação é calculada; ela não existe em nenhuma tabela.",
        "sql": """SELECT * FROM (
    SELECT v.nome    AS voluntario,
           va.titulo AS vaga,
           va.status AS status_vaga,
           c.status  AS status_candidatura,
           CASE
               WHEN c.status = 'aprovada' AND va.status = 'encerrada' THEN 'cumprida'
               ELSE c.status
           END AS situacao
    FROM candidatura c
    INNER JOIN vaga va      ON va.id_vaga = c.fk_vaga_id_vaga
    INNER JOIN voluntario v ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
    WHERE va.fk_ong_id_ong = :id
) x
ORDER BY situacao, voluntario;""",
    },
    {
        "titulo": "Certificados emitidos por voluntário",
        "tela": "Informações › Certificados",
        "pergunta": "Quais certificados cada voluntário já recebeu, por qual vaga e ONG, e quantas horas cada um comprova?",
        "objetivo": "Permitir que o voluntário (ou a ONG) consulte e valide os certificados emitidos. O certificado está "
                    "ligado à presença, que se liga à candidatura; só por essa cadeia de INNER JOINs se chega ao "
                    "voluntário, à vaga e à ONG.",
        "recursos": "INNER JOIN encadeado em 5 tabelas, ORDER BY",
        "leitura": "Cada linha é um certificado com seu código de validação. Ana Moreira Ferreira, por exemplo, tem três certificados emitidos por três ONGs diferentes.",
        "sql": """SELECT v.nome AS voluntario, ce.codigo_validacao, va.titulo AS vaga,
       o.nome AS ong, p.horas_validadas
FROM certificado ce
INNER JOIN presenca p    ON p.id_presenca = ce.fk_presenca_id_presenca
INNER JOIN candidatura c ON c.id_candidatura = p.fk_candidatura_aceita_id_candidatura
INNER JOIN voluntario v  ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
INNER JOIN vaga va       ON va.id_vaga = c.fk_vaga_id_vaga
INNER JOIN ong o         ON o.id_ong = va.fk_ong_id_ong
ORDER BY v.nome, va.titulo;""",
    },
    {
        "titulo": "Participação em cada ONG",
        "tela": "Informações › Participação por ONG (consulta nova)",
        "pergunta": "Como está a participação em cada ONG na plataforma: quantas vagas criou, quantas candidaturas recebeu, "
                    "quantos voluntários efetivamente atendeu, quantas horas de voluntariado foram validadas e que nota "
                    "média os voluntários deram a ela?",
        "objetivo": "Comparar as ONGs pelo resultado real de voluntariado, base para o relatório de impacto. Todos os "
                    "relacionamentos entram por LEFT JOIN para que ONGs sem vagas, sem candidaturas ou sem avaliações "
                    "não sumam do resultado. A avaliação é filtrada no ON para pegar só a nota dada pelo voluntário: "
                    "como cada candidatura tem no máximo uma presença e uma avaliação desse tipo, as linhas não se "
                    "duplicam e a soma das horas fica correta. COUNT(DISTINCT) evita contar duas vezes o mesmo "
                    "voluntário ou a mesma vaga.",
        "recursos": "LEFT JOIN em 4 tabelas, COUNT, COUNT(DISTINCT) com FILTER, SUM com FILTER, AVG, ROUND, COALESCE, GROUP BY, ORDER BY",
        "leitura": "O Projeto Prato Cheio lidera em horas validadas (56,8 h) e o Lar dos Idosos São Vicente tem a melhor nota média (5,00). O Instituto Raízes Capixabas recebeu 12 candidaturas, mas ainda não teve presença validada: aparece com 0 horas e sem nota, e só está no resultado graças aos LEFT JOINs.",
        "sql": """SELECT o.nome                                                        AS ong,
       COUNT(DISTINCT va.id_vaga)                                    AS vagas,
       COUNT(c.id_candidatura)                                       AS candidaturas,
       COUNT(DISTINCT c.fk_voluntario_id_usuario)
             FILTER (WHERE p.validada)                               AS voluntarios_atendidos,
       COALESCE(SUM(p.horas_validadas) FILTER (WHERE p.validada), 0) AS horas_validadas,
       ROUND(AVG(a.nota), 2)                                         AS nota_media
FROM ong o
LEFT JOIN vaga va       ON va.fk_ong_id_ong = o.id_ong
LEFT JOIN candidatura c ON c.fk_vaga_id_vaga = va.id_vaga
LEFT JOIN presenca p    ON p.fk_candidatura_aceita_id_candidatura = c.id_candidatura
LEFT JOIN avaliacao a   ON a.fk_candidatura_id_candidatura = c.id_candidatura
                       AND a.avaliador = 'Voluntário'
GROUP BY o.id_ong, o.nome
ORDER BY horas_validadas DESC, o.nome;""",
    },
]


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, Decimal):
        return f"{v:.2f}".replace(".", ",")
    return str(v).replace("|", "\\|")


def tabela_md(colunas, linhas):
    out = ["| " + " | ".join(colunas) + " |", "|" + "|".join("---" for _ in colunas) + "|"]
    out += ["| " + " | ".join(fmt(v) for v in l) + " |" for l in linhas]
    return "\n".join(out)


def main():
    partes = [
        "# Consultas do sistema ConectaONG",
        "",
        "Oito consultas SQL (PostgreSQL) que respondem perguntas do dia a dia da plataforma, que conecta "
        "voluntários a ONGs. Todas estão implementadas na aplicação web. "
        "Os resultados abaixo são a execução real das consultas no banco do projeto, em "
        f"{date.today():%d/%m/%Y}; tabelas longas mostram as {MAX_LINHAS} primeiras linhas.",
        "",
        "| # | Consulta | Joins | Agrupamento e agregação |",
        "|---|---|---|---|",
    ]
    for i, q in enumerate(CONSULTAS, 1):
        s = q["sql"].upper()
        antes = re.findall(r"(\w+)\s+JOIN", s)
        joins = " e ".join(x for x, ok in [("inner", any(a != "LEFT" for a in antes)),
                                           ("outer (left)", "LEFT" in antes)] if ok)
        agrega = "sim" if "GROUP BY" in s else "não (usa CASE e ordenação)" if "CASE" in s else "não"
        partes.append(f"| {i} | {q['titulo']} | {joins} | {agrega} |")
    partes.append("")

    with engine.connect() as conn:
        for i, q in enumerate(CONSULTAS, 1):
            res = conn.execute(text(q["sql"].rstrip(";")), q.get("params", {}))
            colunas, linhas = list(res.keys()), res.all()
            mostra = linhas[:MAX_LINHAS]
            aviso = (f"{len(linhas)} linhas no total; exibindo as {MAX_LINHAS} primeiras."
                     if len(linhas) > MAX_LINHAS else f"{len(linhas)} linha(s).")
            sql_doc = q["sql"]
            for k, v in q.get("params", {}).items():
                sql_doc = sql_doc.replace(f":{k}", str(v))
            partes += [
                "---", "",
                f"## {i}. {q['titulo']}", "",
                f"**Pergunta que responde:** {q['pergunta']}", "",
                f"**Objetivo:** {q['objetivo']}", "",
                f"**Recursos de SQL:** {q['recursos']}.", "",
                f"**Na aplicação:** {q['tela']}.", "",
                "```sql", sql_doc, "```", "",
                "**Resultado da execução:**", "",
                tabela_md(colunas, mostra), "",
                f"_{aviso}_", "",
            ]
            if q.get("leitura"):
                partes += [f"**Leitura do resultado:** {q['leitura']}", ""]
    engine.dispose()

    destino = Path(__file__).with_name("CONSULTAS.md")
    destino.write_text("\n".join(partes), encoding="utf-8")
    print(f"Gerado: {destino}")


if __name__ == "__main__":
    main()
