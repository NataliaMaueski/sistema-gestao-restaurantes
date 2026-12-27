# Módulo 5 — Rede e multiunidade

## Objetivo

Permitir que a mesma rede opere várias lojas com dados separados por unidade e uma visão central consolidada.

## Funcionalidades

- Cadastro de unidades
- Seletor de unidade no topo do sistema
- Mesas, comandas, cozinha e reservas separados por unidade
- Estoque separado por unidade, com baixa no insumo da loja correta
- Financeiro e caixa separados por unidade
- Relatórios filtrados por unidade
- Usuários vinculados a uma unidade ou administradores da rede
- Cardápio central com preço específico por unidade
- Painel central com vendas do dia, comandas abertas, ocupação, alertas de estoque, contas e equipe
- Unidade Jardins de demonstração, com mesas, usuários, preços próprios, estoque e vendas históricas

## Observação sobre acesso

Usuários e funções são protegidos por login com senha, permissões por função/unidade, auditoria e desativação pelo admin. As senhas de demonstração devem ser trocadas antes de uso real com dados de clientes.

## Endpoints

- `GET/POST /api/units`
- `PATCH /api/units/{id}`
- `GET /api/units/dashboard`
- `GET/POST /api/users`
- `GET /api/units/{id}/menu`
- `PUT /api/units/{id}/menu/{menu_item_id}`
- Filtro `unit_id` nas rotas de operação, estoque, financeiro e relatórios
