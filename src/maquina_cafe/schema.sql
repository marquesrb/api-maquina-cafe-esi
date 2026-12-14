PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS maquina (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    credito INTEGER NOT NULL CHECK (credito BETWEEN 0 AND 5000),
    estado TEXT NOT NULL CHECK (estado IN
        ('PRONTA', 'PREPARANDO', 'AGUARDANDO_LIMPEZA', 'MANUTENCAO')),
    preparos INTEGER NOT NULL CHECK (preparos >= 0)
);
CREATE TABLE IF NOT EXISTS estoque (
    item TEXT PRIMARY KEY,
    quantidade INTEGER NOT NULL CHECK (quantidade >= 0),
    capacidade INTEGER NOT NULL CHECK (quantidade <= capacidade)
);
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY,
    preco INTEGER NOT NULL CHECK (preco > 0)
);
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produto_id INTEGER NOT NULL REFERENCES produtos(id),
    produto_nome TEXT NOT NULL,
    acucar INTEGER NOT NULL CHECK (acucar BETWEEN 0 AND 3),
    preco INTEGER NOT NULL CHECK (preco > 0),
    criado_em TEXT NOT NULL,
    previsao_termino TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('EM_PREPARO', 'CONCLUIDO', 'CANCELADO')),
    concluido_em TEXT,
    CHECK ((status = 'CONCLUIDO') = (concluido_em IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS um_pedido_em_preparo
    ON pedidos(status) WHERE status = 'EM_PREPARO';
CREATE INDEX IF NOT EXISTS pedidos_periodo ON pedidos(status, concluido_em);
