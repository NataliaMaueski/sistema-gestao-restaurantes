# Módulo 2 — Estoque e fichas técnicas

## Objetivo

Controlar insumos, alertar quando o estoque chega ao mínimo e baixar automaticamente os ingredientes consumidos por cada prato vendido.

## Funcionalidades

- Cadastro de insumos com unidade, estoque atual, estoque mínimo e custo
- Valor total em estoque
- Alerta de insumos abaixo do mínimo
- Entradas, saídas e ajustes manuais com motivo
- Histórico de movimentações
- Ficha técnica por prato
- Baixa automática ao enviar o pedido para a cozinha
- Estorno automático ao reduzir ou remover um item já enviado
- Dados de demonstração com insumos e fichas técnicas

## Regra da baixa automática

Ao enviar uma comanda para a cozinha, o sistema multiplica a quantidade de cada prato pela quantidade da ficha técnica e registra uma movimentação do tipo `venda` para cada insumo.

Exemplo: 2 risotos de cogumelos consomem 0,240 kg de cogumelos frescos, pois a ficha técnica usa 0,120 kg por prato.

Se a quantidade do item for reduzida ou o item for removido depois do envio, o sistema registra um `estorno` e devolve os insumos ao estoque.

## Endpoints

- `GET /api/stock/dashboard`
- `GET/POST /api/ingredients`
- `PATCH /api/ingredients/{id}`
- `POST /api/ingredients/{id}/movements`
- `GET /api/stock/movements`
- `GET/PUT /api/menu/{id}/recipe`
