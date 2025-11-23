CREATE OR REPLACE VIEW v_dataset_treino AS
SELECT 
    e.id AS id_escala,
    pl.data,
    DAYOFWEEK(pl.data) as dia_semana, -- Feature importante para IA (1=Dom, 7=Sab)
    pl.hora_inicio,
    TIME_TO_SEC(TIMEDIFF(pl.hora_fim, pl.hora_inicio))/3600 as duracao_horas,
    pr.id as id_profissional,
    pr.cargo,
    pl.id_local,
    (SELECT COUNT(*) FROM substituicoes s WHERE s.id_escala_original = e.id) as teve_substituicao
FROM escalas e
JOIN plantoes pl ON e.id_plantao = pl.id
JOIN profissionais pr ON e.id_profissional = pr.id;