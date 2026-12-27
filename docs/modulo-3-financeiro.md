# Módulo 3 — Financeiro e caixa

## Objetivo

Transformar as vendas do salão em lançamentos financeiros e controlar contas a pagar, contas a receber e o fechamento do caixa.

## Funcionalidades

- Receita automática ao fechar uma comanda, com forma de pagamento
- Receitas de hoje e resultado do mês
- Contas a receber e a pagar
- Lançamentos vencidos destacados
- Recebimentos do dia agrupados por Pix, cartão, dinheiro e outros meios
- Cadastro manual de receitas e despesas
- Baixa e cancelamento de lançamentos pendentes
- Abertura e fechamento de caixa
- Conferência do valor esperado em dinheiro, valor contado e diferença
- Dados de demonstração de aluguel, fornecedores, equipe, energia, eventos e delivery

## Pagamentos

Nesta etapa, o sistema registra Pix, cartão de crédito, cartão de débito, dinheiro, boleto e transferência. A cobrança real por Pix/cartão depende das credenciais e do gateway ou maquininha escolhidos pelo restaurante; nenhuma chave real deve ser salva no GitHub.

## Endpoints

- `GET /api/finance/dashboard`
- `GET/POST /api/finance/entries`
- `POST /api/finance/entries/{id}/settle`
- `POST /api/finance/entries/{id}/cancel`
- `GET /api/finance/cash-flow`
- `GET /api/finance/cash-session/current`
- `POST /api/finance/cash-session/open`
- `POST /api/finance/cash-session/close`
