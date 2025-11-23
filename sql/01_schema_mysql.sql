-- ===================================
-- Criação do Banco de Dados (Opcional)
-- ===================================
-- CREATE DATABASE escala360;
-- USE escala360;

-- ===================================
-- Tabelas
-- ===================================

CREATE TABLE profissionais (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    cargo VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    telefone VARCHAR(20),
    ativo BOOLEAN DEFAULT true
);

CREATE TABLE plantoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    data DATE NOT NULL,
    hora_inicio TIME NOT NULL,
    hora_fim TIME NOT NULL,
    id_funcao INT NOT NULL, -- 1: Médico, 2: Enfermeiro, 3: Técnico (Exemplo)
    id_local INT NOT NULL   -- 1: UTI, 2: PS, etc.
);

CREATE TABLE escalas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_plantao INT NOT NULL,
    id_profissional INT NOT NULL,
    status VARCHAR(50) DEFAULT 'ativo',
    data_alocacao DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_plantao) REFERENCES plantoes(id) ON DELETE CASCADE,
    FOREIGN KEY (id_profissional) REFERENCES profissionais(id) ON DELETE CASCADE
);

CREATE TABLE substituicoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_escala_original INT NOT NULL,
    id_profissional_solicitante INT NOT NULL,
    id_profissional_substituto INT NOT NULL,
    data_solicitacao DATETIME DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'pendente', -- pendente, aprovado, recusado
    FOREIGN KEY (id_escala_original) REFERENCES escalas(id),
    FOREIGN KEY (id_profissional_solicitante) REFERENCES profissionais(id),
    FOREIGN KEY (id_profissional_substituto) REFERENCES profissionais(id)
);

CREATE TABLE auditoria (
    id INT AUTO_INCREMENT PRIMARY KEY,
    entidade VARCHAR(50) NOT NULL, -- qual tabela foi alterada
    id_entidade INT NOT NULL,
    acao VARCHAR(50) NOT NULL,     -- criado, atualizado, deletado
    usuario VARCHAR(100) NOT NULL,
    data_hora DATETIME DEFAULT CURRENT_TIMESTAMP
);