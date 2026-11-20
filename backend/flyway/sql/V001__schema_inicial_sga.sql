-- V001__schema_inicial_sga.sql
-- Issue #14: baseline Flyway equivalente ao revision Alembic 20261103_0001.
-- Não editar após merge; correções via novo V00N.

CREATE TABLE categorias (
    id SERIAL NOT NULL,
    nome VARCHAR(120) NOT NULL,
    ativa BOOLEAN NOT NULL,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_categorias PRIMARY KEY (id),
    CONSTRAINT uq_categorias_nome UNIQUE (nome)
);

CREATE TABLE filiais (
    id SERIAL NOT NULL,
    nome VARCHAR(120) NOT NULL,
    cidade VARCHAR(100) NOT NULL,
    ativa BOOLEAN NOT NULL,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_filiais PRIMARY KEY (id),
    CONSTRAINT uq_filiais_nome UNIQUE (nome)
);

CREATE TABLE sequencias_relatorio_anual (
    ano SERIAL NOT NULL,
    ultimo_numero INTEGER NOT NULL,
    CONSTRAINT pk_sequencias_relatorio_anual PRIMARY KEY (ano)
);

CREATE TABLE usuarios (
    id SERIAL NOT NULL,
    codigo VARCHAR(50) NOT NULL,
    nome_completo VARCHAR(120) NOT NULL,
    username VARCHAR(60) NOT NULL,
    senha_hash VARCHAR(256) NOT NULL,
    role VARCHAR(20) NOT NULL,
    ativo BOOLEAN NOT NULL,
    gerente_id INTEGER,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_usuarios PRIMARY KEY (id),
    CONSTRAINT uq_usuarios_username UNIQUE (username),
    CONSTRAINT fk_usuarios_gerente_id_usuarios FOREIGN KEY (gerente_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX ix_usuarios_codigo ON usuarios (codigo);
CREATE INDEX ix_usuarios_gerente_id ON usuarios (gerente_id);

CREATE TABLE auditorias (
    id SERIAL NOT NULL,
    codigo_relatorio VARCHAR(20) NOT NULL,
    ano_exercicio INTEGER NOT NULL,
    numero_sequencial INTEGER NOT NULL,
    data_inicio DATE NOT NULL,
    data_final DATE,
    status VARCHAR(30) NOT NULL,
    notas_revisao TEXT,
    contexto_apresentacao TEXT,
    categoria_id INTEGER NOT NULL,
    filial_id INTEGER NOT NULL,
    realizado_por_id INTEGER NOT NULL,
    aprovado_por_id INTEGER,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    atualizado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    concluido_em TIMESTAMP WITH TIME ZONE,
    CONSTRAINT pk_auditorias PRIMARY KEY (id),
    CONSTRAINT uq_auditorias_exercicio_sequencial UNIQUE (ano_exercicio, numero_sequencial),
    CONSTRAINT fk_auditorias_categoria_id_categorias FOREIGN KEY (categoria_id) REFERENCES categorias (id) ON DELETE RESTRICT,
    CONSTRAINT fk_auditorias_filial_id_filiais FOREIGN KEY (filial_id) REFERENCES filiais (id) ON DELETE RESTRICT,
    CONSTRAINT fk_auditorias_realizado_por_id_usuarios FOREIGN KEY (realizado_por_id) REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT fk_auditorias_aprovado_por_id_usuarios FOREIGN KEY (aprovado_por_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE INDEX ix_auditorias_categoria_id ON auditorias (categoria_id);
CREATE INDEX ix_auditorias_realizado_por_id ON auditorias (realizado_por_id);
CREATE UNIQUE INDEX ix_auditorias_codigo_relatorio ON auditorias (codigo_relatorio);
CREATE INDEX ix_auditorias_status ON auditorias (status);
CREATE INDEX ix_auditorias_filial_id ON auditorias (filial_id);

CREATE TABLE pops (
    id SERIAL NOT NULL,
    titulo VARCHAR(200) NOT NULL,
    status VARCHAR(30) NOT NULL,
    categoria_id INTEGER NOT NULL,
    autor_id INTEGER NOT NULL,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    atualizado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_pops PRIMARY KEY (id),
    CONSTRAINT fk_pops_categoria_id_categorias FOREIGN KEY (categoria_id) REFERENCES categorias (id) ON DELETE RESTRICT,
    CONSTRAINT fk_pops_autor_id_usuarios FOREIGN KEY (autor_id) REFERENCES usuarios (id) ON DELETE RESTRICT
);

CREATE INDEX ix_pops_status ON pops (status);
CREATE INDEX ix_pops_categoria_id ON pops (categoria_id);

CREATE TABLE trilhas_auditoria (
    id SERIAL NOT NULL,
    entidade VARCHAR(50) NOT NULL,
    entidade_id INTEGER NOT NULL,
    acao VARCHAR(60) NOT NULL,
    ator_id INTEGER,
    detalhes JSON,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_trilhas_auditoria PRIMARY KEY (id),
    CONSTRAINT fk_trilhas_auditoria_ator_id_usuarios FOREIGN KEY (ator_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE INDEX ix_trilhas_auditoria_entidade ON trilhas_auditoria (entidade);
CREATE INDEX ix_trilhas_auditoria_entidade_id ON trilhas_auditoria (entidade_id);

CREATE TABLE anexos_auditoria (
    id SERIAL NOT NULL,
    auditoria_id INTEGER NOT NULL,
    enviado_por_id INTEGER NOT NULL,
    nome_original VARCHAR(255) NOT NULL,
    nome_armazenado VARCHAR(100) NOT NULL,
    content_type VARCHAR(120) NOT NULL,
    tamanho_bytes INTEGER NOT NULL,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_anexos_auditoria PRIMARY KEY (id),
    CONSTRAINT fk_anexos_auditoria_auditoria_id_auditorias FOREIGN KEY (auditoria_id) REFERENCES auditorias (id) ON DELETE CASCADE,
    CONSTRAINT fk_anexos_auditoria_enviado_por_id_usuarios FOREIGN KEY (enviado_por_id) REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT uq_anexos_auditoria_nome_armazenado UNIQUE (nome_armazenado)
);

CREATE INDEX ix_anexos_auditoria_auditoria_id ON anexos_auditoria (auditoria_id);

CREATE TABLE atividades_auditoria (
    id SERIAL NOT NULL,
    auditoria_id INTEGER NOT NULL,
    pop_origem_id INTEGER,
    realizado_por_id INTEGER,
    atividade_desc VARCHAR(300) NOT NULL,
    testes_realizados TEXT,
    observacao_resumo TEXT,
    nao_conformidade TEXT,
    recomendacao TEXT,
    situacao VARCHAR(40) NOT NULL,
    periodo_inicio DATE,
    periodo_fim DATE,
    extensao_exames VARCHAR(200),
    criterio_amostragem TEXT,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    atualizado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_atividades_auditoria PRIMARY KEY (id),
    CONSTRAINT fk_atividades_auditoria_auditoria_id_auditorias FOREIGN KEY (auditoria_id) REFERENCES auditorias (id) ON DELETE CASCADE,
    CONSTRAINT fk_atividades_auditoria_pop_origem_id_pops FOREIGN KEY (pop_origem_id) REFERENCES pops (id) ON DELETE SET NULL,
    CONSTRAINT fk_atividades_auditoria_realizado_por_id_usuarios FOREIGN KEY (realizado_por_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE INDEX ix_atividades_auditoria_auditoria_id ON atividades_auditoria (auditoria_id);

CREATE TABLE passos_pop (
    id SERIAL NOT NULL,
    pop_id INTEGER NOT NULL,
    tipo VARCHAR(30) NOT NULL,
    conteudo TEXT NOT NULL,
    ordem INTEGER NOT NULL,
    CONSTRAINT pk_passos_pop PRIMARY KEY (id),
    CONSTRAINT fk_passos_pop_pop_id_pops FOREIGN KEY (pop_id) REFERENCES pops (id) ON DELETE CASCADE
);

CREATE INDEX ix_passos_pop_pop_id ON passos_pop (pop_id);