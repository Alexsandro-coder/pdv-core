INSERT INTO categoria (nome, ativo) VALUES
('Camisetas', TRUE),
('Calças', TRUE),
('Acessórios', TRUE)
ON CONFLICT (nome) DO NOTHING;

INSERT INTO tamanho (nome, ordem) VALUES
('P', 1),
('M', 2),
('G', 3),
('GG', 4)
ON CONFLICT (nome) DO NOTHING;


INSERT INTO cor (nome, codigo_hex) VALUES
('branco', '#FFFFFF'),
('preto', '#000000'),
('vermelho', '#FF0000'),
('azul', '#0000FF'),
('verde', '#00FF00')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO produto (nome, descricao, categoria_id, ativo) VALUES
('Camiseta Básica', 'Camiseta de algodão básica', 1, TRUE),
('Calça Jeans', 'Calça jeans azul escura', 2, TRUE),
('Boné Estampado', 'Boné com estampa divertida', 3, TRUE)
ON CONFLICT (nome) DO NOTHING;

INSERT INTO variante (produto_id, tamanho_id, cor_id, sku, preco, estoque_atual, ativo) VALUES
(1, 1, 1, 'CAM-BAS-P-BR', 29.90, 100, TRUE),
(1, 2, 2, 'CAM-BAS-M-PR', 29.90, 150, TRUE),
(2, 3, 3, 'CAL-JEANS-G-VM', 79.90, 50, TRUE),
(3, 4, 4, 'BON-EST-GG-AZ', 19.90, 200, TRUE)
ON CONFLICT (sku) DO NOTHING;
