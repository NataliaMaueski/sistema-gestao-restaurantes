# Módulo 4 — Relatórios gerenciais

## Objetivo

Mostrar o desempenho do restaurante a partir das comandas fechadas, sem depender de planilhas manuais.

## Funcionalidades

- Filtro por últimos 7, 30 ou 90 dias na interface
- Filtro por data inicial e final na API
- Total de vendas, comandas fechadas, itens vendidos e ticket médio
- Gráfico de vendas por dia
- Produtos mais vendidos por quantidade e receita
- Faturamento por forma de pagamento
- Ranking de mesas por faturamento
- Ranking de atendentes por comandas, itens, faturamento e ticket médio
- Exportação das vendas em CSV compatível com Excel
- Histórico de demonstração com 21 comandas fechadas nos últimos 7 dias

## Endpoints

- `GET /api/reports/sales?start=AAAA-MM-DD&end=AAAA-MM-DD`
- `GET /api/reports/products`
- `GET /api/reports/tables`
- `GET /api/reports/waiters`
- `GET /api/reports/export.csv`
