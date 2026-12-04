# Consultas do sistema ConectaONG

Oito consultas SQL (PostgreSQL) que respondem perguntas do dia a dia da plataforma, que conecta voluntários a ONGs. Todas estão implementadas na aplicação web. Os resultados abaixo são a execução real das consultas no banco do projeto, em 04/12/2026; tabelas longas mostram as 10 primeiras linhas.

| # | Consulta | Joins | Agrupamento e agregação |
|---|---|---|---|
| 1 | ONGs e suas vagas | outer (left) | sim |
| 2 | Voluntários, nível e número de candidaturas | inner e outer (left) | sim |
| 3 | Ranking dos 10 voluntários com mais horas | inner e outer (left) | sim |
| 4 | Quantidade de vagas abertas por ONG | outer (left) | sim |
| 5 | Vagas abertas de uma ONG e número de inscritos | inner e outer (left) | sim |
| 6 | Voluntários ligados a uma ONG e a situação de cada participação | inner | não (usa CASE e ordenação) |
| 7 | Certificados emitidos por voluntário | inner | não |
| 8 | Participação em cada ONG | outer (left) | sim |

---

## 1. ONGs e suas vagas

**Pergunta que responde:** Quais ONGs estão cadastradas e quantas vagas cada uma já criou, no total e ainda abertas?

**Objetivo:** Listar todas as ONGs com seus dados de contato e o volume de vagas que cada uma oferece. O LEFT JOIN garante que uma ONG recém-cadastrada, ainda sem nenhuma vaga, também apareça (com 0).

**Recursos de SQL:** LEFT JOIN (outer), COUNT, COUNT com FILTER, GROUP BY, ORDER BY.

**Na aplicação:** ONGs › Consultar ONG.

```sql
SELECT o.id_ong, o.nome, o.cnpj, o.area_atuacao, o.contato,
       COUNT(v.id_vaga)                                    AS vagas,
       COUNT(v.id_vaga) FILTER (WHERE v.status = 'aberta') AS vagas_abertas
FROM ong o
LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong
GROUP BY o.id_ong
ORDER BY o.id_ong;
```

**Resultado da execução:**

| id_ong | nome | cnpj | area_atuacao | contato | vagas | vagas_abertas |
|---|---|---|---|---|---|---|
| 1 | Instituto Mar Limpo | 15.881.399/0001-34 | xdxc | (27) 3384-7891 | 4 | 0 |
| 2 | Associação Ler é Crescer | 98.797.309/0001-59 | Educação | (27) 3141-2814 | 6 | 2 |
| 3 | Casa de Apoio Esperança | 41.707.536/0001-29 | Saúde | (27) 3228-6696 | 6 | 1 |
| 4 | Projeto Prato Cheio | 56.815.188/0001-80 | Assistência social | (27) 3249-5712 | 5 | 1 |
| 5 | Abrigo Patas Unidas | 72.940.557/0001-13 | Proteção animal | (27) 3316-2485 | 5 | 1 |
| 6 | Instituto Raízes Capixabas | 69.871.689/0001-26 | Cultura e lazer | (27) 3351-7523 | 3 | 2 |
| 7 | Lar dos Idosos São Vicente | 84.697.880/0001-97 | Assistência social | (27) 3394-4678 | 3 | 2 |
| 8 | Conecta Jovem Digital | 20.819.672/0001-30 | Tecnologia social | (27) 3346-4750 | 5 | 1 |

_8 linha(s)._

**Leitura do resultado:** As 8 ONGs aparecem. Associação Ler é Crescer e Casa de Apoio Esperança são as que mais criaram vagas (6 cada); o Instituto Mar Limpo já criou 4, mas não tem nenhuma aberta agora.

---

## 2. Voluntários, nível e número de candidaturas

**Pergunta que responde:** Quem são os voluntários, em que nível de gamificação estão e quantas vezes cada um já se candidatou a uma vaga?

**Objetivo:** Reunir em uma linha os dados do voluntário (tabela voluntario), o e-mail de acesso (usuario) e o nome do nível (nivel), além de contar as candidaturas. O LEFT JOIN com candidatura mantém na lista quem ainda não se candidatou a nada.

**Recursos de SQL:** INNER JOIN (usuario, nivel), LEFT JOIN (candidatura), COUNT, GROUP BY, ORDER BY.

**Na aplicação:** Voluntários › Consultar voluntário.

```sql
SELECT v.fk_usuario_id_usuario AS id, v.nome, u.email, v.pontuacao,
       n.nome AS nivel,
       COUNT(c.id_candidatura) AS candidaturas
FROM voluntario v
INNER JOIN usuario u    ON u.id_usuario = v.fk_usuario_id_usuario
INNER JOIN nivel n      ON n.id_nivel = v.fk_nivel_id_nivel
LEFT JOIN candidatura c ON c.fk_voluntario_id_usuario = v.fk_usuario_id_usuario
GROUP BY v.fk_usuario_id_usuario, u.id_usuario, n.id_nivel
ORDER BY v.fk_usuario_id_usuario;
```

**Resultado da execução:**

| id | nome | email | pontuacao | nivel | candidaturas |
|---|---|---|---|---|---|
| 19 | Vanessa Rocha Costa | vanessa.costa@gmail.com | 60 | Semente | 2 |
| 20 | Nicolas Moraes Coutinho | nicolas.coutinho@icloud.com | 107 | Broto | 2 |
| 21 | Nicolas Pereira Andrade | nicolas.andrade@gmail.com | 0 | Semente | 1 |
| 22 | Vanessa Pereira Barbosa | vanessa.barbosa@gmail.com | 187 | Broto | 7 |
| 23 | Igor Barbosa Santos | igor.santos@gmail.com | 150 | Broto | 5 |
| 24 | Mateus Pinheiro Moraes | mateus.moraes@gmail.com | 150 | Broto | 4 |
| 25 | Felipe Oliveira Teixeira | felipe.teixeira@yahoo.com.br | 0 | Semente | 5 |
| 26 | Priscila Andrade Almeida | priscila.almeida@gmail.com | 15 | Semente | 2 |
| 27 | Lucas Marques Gomes | lucas.gomes@gmail.com | 66 | Semente | 4 |
| 28 | Rafael Soares Lima | rafael.lima@gmail.com | 60 | Semente | 3 |

_60 linhas no total; exibindo as 10 primeiras._

**Leitura do resultado:** Cada voluntário aparece uma única vez, com o nível correspondente à pontuação. Há quem tenha várias candidaturas e 0 pontos (por exemplo, Felipe Oliveira Teixeira, com 5): ele se candidatou, mas ainda não teve presença validada.

---

## 3. Ranking dos 10 voluntários com mais horas

**Pergunta que responde:** Quais são os 10 voluntários que mais contribuíram em vagas já encerradas, medido em horas validadas?

**Objetivo:** Premiar e reconhecer os voluntários mais engajados. Só entram vagas com status 'encerrada' (as abertas ainda não aconteceram e as canceladas não contam). Para cada voluntário a consulta conta candidaturas, soma as horas das presenças validadas e conta os certificados emitidos. Presença e certificado entram por LEFT JOIN porque nem toda candidatura gera presença.

**Recursos de SQL:** INNER JOIN, LEFT JOIN, COUNT, SUM com FILTER, COALESCE, GROUP BY, ORDER BY, LIMIT.

**Na aplicação:** Informações › Ranking de voluntários (ordenado por horas).

```sql
SELECT v.nome,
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
LIMIT 10;
```

**Resultado da execução:**

| nome | candidaturas | horas | certificados |
|---|---|---|---|
| Samuel Costa Bragatto | 4 | 15,50 | 3 |
| Eduarda Moreira Soares | 5 | 12,45 | 4 |
| Ana Moreira Ferreira | 5 | 12,00 | 3 |
| Vanessa Pereira Barbosa | 6 | 11,70 | 3 |
| Pedro Marques Almeida | 5 | 11,20 | 2 |
| Igor Barbosa Santos | 5 | 11,00 | 2 |
| Vinícius Correia Alves | 3 | 10,40 | 2 |
| Aline Moraes Ferreira | 3 | 10,00 | 2 |
| Mateus Pinheiro Moraes | 3 | 9,00 | 2 |
| Ana Gomes Bragatto | 3 | 8,60 | 2 |

_10 linha(s)._

**Leitura do resultado:** Samuel Costa Bragatto lidera com 15,5 horas mesmo tendo menos candidaturas que outros voluntários da lista: ordenar por horas mede a participação efetiva, não apenas o interesse.

---

## 4. Quantidade de vagas abertas por ONG

**Pergunta que responde:** Quantas vagas abertas cada ONG tem neste momento?

**Objetivo:** Mostrar onde há oportunidades disponíveis para os voluntários e quais ONGs estão sem vagas abertas. A condição do status fica no ON do LEFT JOIN (e não no WHERE) justamente para que ONGs sem nenhuma vaga aberta continuem no resultado, com 0.

**Recursos de SQL:** LEFT JOIN com condição no ON, COUNT, GROUP BY, ORDER BY.

**Na aplicação:** Informações › Vagas abertas por ONG (todas as ONGs).

```sql
SELECT o.id_ong, o.nome, COUNT(v.id_vaga) AS vagas_abertas
FROM ong o
LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong AND v.status = 'aberta'
GROUP BY o.id_ong, o.nome
ORDER BY vagas_abertas DESC, o.nome;
```

**Resultado da execução:**

| id_ong | nome | vagas_abertas |
|---|---|---|
| 2 | Associação Ler é Crescer | 2 |
| 6 | Instituto Raízes Capixabas | 2 |
| 7 | Lar dos Idosos São Vicente | 2 |
| 5 | Abrigo Patas Unidas | 1 |
| 3 | Casa de Apoio Esperança | 1 |
| 8 | Conecta Jovem Digital | 1 |
| 4 | Projeto Prato Cheio | 1 |
| 1 | Instituto Mar Limpo | 0 |

_8 linha(s)._

**Leitura do resultado:** Três ONGs têm 2 vagas abertas. O Instituto Mar Limpo aparece com 0 por causa do LEFT JOIN; com INNER JOIN ele simplesmente sumiria da lista.

---

## 5. Vagas abertas de uma ONG e número de inscritos

**Pergunta que responde:** Quais vagas abertas a ONG 2 oferece, de que tipo são, quando acontecem e quantos voluntários já se inscreveram em cada uma?

**Objetivo:** Ajudar a ONG a acompanhar a procura pelas suas próximas ações. O tipo da vaga vem de tipo_vaga (INNER JOIN, toda vaga tem tipo). Os inscritos são as candidaturas não canceladas; o LEFT JOIN mantém vagas que ainda não receberam nenhuma inscrição.

**Recursos de SQL:** INNER JOIN, LEFT JOIN, COUNT, GROUP BY, ORDER BY.

**Na aplicação:** Informações › Vagas abertas por ONG (uma ONG escolhida).

```sql
SELECT v.id_vaga, v.titulo, t.nome AS tipo, v.data_hora_inicio,
       COUNT(c.id_candidatura) AS inscritos
FROM vaga v
INNER JOIN tipo_vaga t  ON t.id_tipo_vaga = v.fk_tipo_vaga_id_tipo_vaga
LEFT JOIN candidatura c ON c.fk_vaga_id_vaga = v.id_vaga AND c.status <> 'cancelada'
WHERE v.fk_ong_id_ong = 2 AND v.status = 'aberta'
GROUP BY v.id_vaga, t.nome
ORDER BY v.data_hora_inicio;
```

**Resultado da execução:**

| id_vaga | titulo | tipo | data_hora_inicio | inscritos |
|---|---|---|---|---|
| 8 | Contação de histórias na biblioteca comunitária (2ª edição) | Educação | 15/12/2026 09:00 | 3 |
| 9 | Campanha de arrecadação de livros | Arrecadação e doações | 20/02/2027 10:00 | 4 |

_2 linha(s)._

**Leitura do resultado:** A ONG 2 tem duas vagas abertas: a contação de histórias, em dezembro, com 3 inscritos, e a campanha de arrecadação de livros, em fevereiro, com 4.

---

## 6. Voluntários ligados a uma ONG e a situação de cada participação

**Pergunta que responde:** Quais voluntários se candidataram às vagas da ONG 2 e em que situação está cada participação: já cumprida, aprovada para uma vaga futura, pendente, recusada ou cancelada?

**Objetivo:** Dar à ONG a visão de quem já atuou com ela e de quem está por vir. A situação combina o status da candidatura com o status da vaga: uma candidatura aprovada em vaga encerrada é considerada cumprida.

**Recursos de SQL:** INNER JOIN, CASE, subconsulta no FROM, ORDER BY.

**Na aplicação:** Informações › Voluntários de uma ONG.

```sql
SELECT * FROM (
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
    WHERE va.fk_ong_id_ong = 2
) x
ORDER BY situacao, voluntario;
```

**Resultado da execução:**

| voluntario | vaga | status_vaga | status_candidatura | situacao |
|---|---|---|---|---|
| Aline Zanotti Andrade | Campanha de arrecadação de livros | aberta | aprovada | aprovada |
| Manuela Loureiro Santos | Campanha de arrecadação de livros | aberta | aprovada | aprovada |
| Mateus Loureiro Lima | Contação de histórias na biblioteca comunitária (2ª edição) | aberta | aprovada | aprovada |
| Sofia Ramos Rocha | Contação de histórias na biblioteca comunitária (2ª edição) | aberta | aprovada | aprovada |
| Bruno Nunes Rocha | Aulas de inglês básico para adolescentes | encerrada | cancelada | cancelada |
| Felipe Oliveira Teixeira | Contação de histórias na biblioteca comunitária (2ª edição) | aberta | cancelada | cancelada |
| Mariana Machado Santos | Reforço escolar de matemática (1ª edição) | encerrada | cancelada | cancelada |
| Vinícius Correia Alves | Contação de histórias na biblioteca comunitária (2ª edição) | aberta | cancelada | cancelada |
| Eduardo Gomes Costa | Aulas de inglês básico para adolescentes | encerrada | aprovada | cumprida |
| Gabriela Rodrigues Dias | Reforço escolar de matemática (2ª edição) | encerrada | aprovada | cumprida |

_22 linhas no total; exibindo as 10 primeiras._

**Leitura do resultado:** A ordenação por situação separa os grupos: quem está aprovado para as vagas abertas, quem cancelou e quem já cumpriu (aprovado em vaga encerrada). A coluna situação é calculada; ela não existe em nenhuma tabela.

---

## 7. Certificados emitidos por voluntário

**Pergunta que responde:** Quais certificados cada voluntário já recebeu, por qual vaga e ONG, e quantas horas cada um comprova?

**Objetivo:** Permitir que o voluntário (ou a ONG) consulte e valide os certificados emitidos. O certificado está ligado à presença, que se liga à candidatura; só por essa cadeia de INNER JOINs se chega ao voluntário, à vaga e à ONG.

**Recursos de SQL:** INNER JOIN encadeado em 5 tabelas, ORDER BY.

**Na aplicação:** Informações › Certificados.

```sql
SELECT v.nome AS voluntario, ce.codigo_validacao, va.titulo AS vaga,
       o.nome AS ong, p.horas_validadas
FROM certificado ce
INNER JOIN presenca p    ON p.id_presenca = ce.fk_presenca_id_presenca
INNER JOIN candidatura c ON c.id_candidatura = p.fk_candidatura_aceita_id_candidatura
INNER JOIN voluntario v  ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
INNER JOIN vaga va       ON va.id_vaga = c.fk_vaga_id_vaga
INNER JOIN ong o         ON o.id_ong = va.fk_ong_id_ong
ORDER BY v.nome, va.titulo;
```

**Resultado da execução:**

| voluntario | codigo_validacao | vaga | ong | horas_validadas |
|---|---|---|---|---|
| Aline Moraes Ferreira | 20D960D9ABD2F0B965A4B6F01CB2E08A | Inclusão digital para idosos (2ª edição) | Conecta Jovem Digital | 3,00 |
| Aline Moraes Ferreira | B6487ED3746D00193B7EC2067F81D82A | Plantio de mudas no Parque da Fonte Grande | Instituto Mar Limpo | 5,00 |
| Aline Zanotti Andrade | 7A15E66D3BEA0255B71AB309BA8CBE5C | Distribuição de refeições no Centro de Vitória | Projeto Prato Cheio | 3,00 |
| Ana Gomes Bragatto | AC3CE3BD4435BC2D1DBF562C9134CE33 | Banho e cuidados no abrigo (1ª edição) | Abrigo Patas Unidas | 3,60 |
| Ana Gomes Bragatto | 289F996BFBFF0A302B211BDF42D08C28 | Feira de adoção responsável (1ª edição) | Abrigo Patas Unidas | 5,00 |
| Ana Moreira Ferreira | 628A08EFFAB828D6AE76D9A2337BEC67 | Aferição de pressão e glicemia na comunidade (1ª edição) | Casa de Apoio Esperança | 3,00 |
| Ana Moreira Ferreira | 46856C563ACD64B6E74F49824949C0B5 | Inclusão digital para idosos (1ª edição) | Conecta Jovem Digital | 3,00 |
| Ana Moreira Ferreira | 4B20C72E0EDC48D756458F902A7FF90E | Mutirão de limpeza na Praia de Camburi | Instituto Mar Limpo | 4,00 |
| André Souza Vieira | 63350A108D6D7341763C29584EDF5FD8 | Banho e cuidados no abrigo (1ª edição) | Abrigo Patas Unidas | 4,00 |
| Arthur Ferreira Machado | 879029BCA05F9716CE47211B0E9A1008 | Campanha de doação de sangue (2ª edição) | Casa de Apoio Esperança | 5,00 |

_57 linhas no total; exibindo as 10 primeiras._

**Leitura do resultado:** Cada linha é um certificado com seu código de validação. Ana Moreira Ferreira, por exemplo, tem três certificados emitidos por três ONGs diferentes.

---

## 8. Participação em cada ONG

**Pergunta que responde:** Como está a participação em cada ONG na plataforma: quantas vagas criou, quantas candidaturas recebeu, quantos voluntários efetivamente atendeu, quantas horas de voluntariado foram validadas e que nota média os voluntários deram a ela?

**Objetivo:** Comparar as ONGs pelo resultado real de voluntariado, base para o relatório de impacto. Todos os relacionamentos entram por LEFT JOIN para que ONGs sem vagas, sem candidaturas ou sem avaliações não sumam do resultado. A avaliação é filtrada no ON para pegar só a nota dada pelo voluntário: como cada candidatura tem no máximo uma presença e uma avaliação desse tipo, as linhas não se duplicam e a soma das horas fica correta. COUNT(DISTINCT) evita contar duas vezes o mesmo voluntário ou a mesma vaga.

**Recursos de SQL:** LEFT JOIN em 4 tabelas, COUNT, COUNT(DISTINCT) com FILTER, SUM com FILTER, AVG, ROUND, COALESCE, GROUP BY, ORDER BY.

**Na aplicação:** Informações › Participação por ONG (consulta nova).

```sql
SELECT o.nome                                                        AS ong,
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
ORDER BY horas_validadas DESC, o.nome;
```

**Resultado da execução:**

| ong | vagas | candidaturas | voluntarios_atendidos | horas_validadas | nota_media |
|---|---|---|---|---|---|
| Projeto Prato Cheio | 5 | 26 | 11 | 56,80 | 4,25 |
| Casa de Apoio Esperança | 6 | 29 | 12 | 48,75 | 4,36 |
| Abrigo Patas Unidas | 5 | 26 | 11 | 47,60 | 4,82 |
| Instituto Mar Limpo | 4 | 18 | 7 | 29,00 | 4,33 |
| Associação Ler é Crescer | 6 | 22 | 9 | 18,25 | 4,57 |
| Conecta Jovem Digital | 5 | 24 | 7 | 17,50 | 4,20 |
| Lar dos Idosos São Vicente | 3 | 14 | 3 | 10,00 | 5,00 |
| Instituto Raízes Capixabas | 3 | 12 | 0 | 0,00 | — |

_8 linha(s)._

**Leitura do resultado:** O Projeto Prato Cheio lidera em horas validadas (56,8 h) e o Lar dos Idosos São Vicente tem a melhor nota média (5,00). O Instituto Raízes Capixabas recebeu 12 candidaturas, mas ainda não teve presença validada: aparece com 0 horas e sem nota, e só está no resultado graças aos LEFT JOINs.
