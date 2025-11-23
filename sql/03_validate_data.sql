-- =================================================================
-- 1. CHECAGEM DE VOLUMETRIA (Garantir que o script Python funcionou)
-- =================================================================
SELECT 'Profissionais' AS Tabela, COUNT(*) AS Total FROM profissionais
UNION ALL
SELECT 'Plantões' AS Tabela, COUNT(*) AS Total FROM plantoes
UNION ALL
SELECT 'Escalas' AS Tabela, COUNT(*) AS Total FROM escalas
UNION ALL
SELECT 'Substituições' AS Tabela, COUNT(*) AS Total FROM substituicoes
UNION ALL
SELECT 'Auditoria' AS Tabela, COUNT(*) AS Total FROM auditoria;

-- =================================================================
-- 2. VISÃO GERAL DA ESCALA (O "Dataset" principal para Data Science)
-- Esta consulta junta Plantão + Profissional + Escala
-- =================================================================
SELECT 
    pl.data AS Data_Plantao,
    CONCAT(pl.hora_inicio, ' - ', pl.hora_fim) AS Horario,
    pr.nome AS Profissional,
    pr.cargo AS Cargo,
    e.status AS Status_Escala,
    CASE 
        WHEN pl.id_local = 1 THEN 'UTI'
        WHEN pl.id_local = 2 THEN 'Pronto Socorro'
        ELSE 'Outros'
    END AS Local
FROM escalas e
INNER JOIN plantoes pl ON e.id_plantao = pl.id
INNER JOIN profissionais pr ON e.id_profissional = pr.id
ORDER BY pl.data DESC
LIMIT 15;

-- =================================================================
-- 3. ANÁLISE DE SUBSTITUIÇÕES (Foco na "sujeira" dos dados)
-- Verifica quem pediu substituição e qual o status atual
-- =================================================================
SELECT 
    s.id AS ID_Sub,
    solicitante.nome AS Solicitante,
    substituto.nome AS Substituto,
    s.status AS Status_Pedido,
    DATE_FORMAT(s.data_solicitacao, '%d/%m/%Y %H:%i') AS Data_Pedido
FROM substituicoes s
JOIN profissionais solicitante ON s.id_profissional_solicitante = solicitante.id
JOIN profissionais substituto ON s.id_profissional_substituto = substituto.id
ORDER BY s.data_solicitacao DESC
LIMIT 10;

-- =================================================================
-- 4. KPI DE CARGA DE TRABALHO (Distribuição para ver se não está viciado)
-- Conta quantos plantões cada profissional tem alocado
-- =================================================================
SELECT 
    pr.nome,
    pr.cargo,
    COUNT(e.id) AS Total_Plantoes
FROM profissionais pr
LEFT JOIN escalas e ON pr.id = e.id_profissional
GROUP BY pr.id, pr.nome, pr.cargo
ORDER BY Total_Plantoes DESC
LIMIT 10;