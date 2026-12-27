# Sistema de Gestão para Restaurantes

Sistema modular para operação de restaurantes, desenvolvido em Python com FastAPI e acesso web responsivo/PWA para computador, terminal e Android.

## Objetivo

Começar por um módulo operacional em uma unidade e evoluir, após validação, para estoque, financeiro, relatórios e gestão de rede/multiunidade.

## Módulos planejados

1. **Operação** — mesas, reservas, cardápio, comandas, pedidos, tela da cozinha, impressão de comanda e fechamento simples.
2. **Estoque** — insumos, fichas técnicas, baixa automática, estoque mínimo e inventário simples.
3. **Financeiro e pagamentos** — caixa, contas a pagar/receber, Pix por gateway e cartão conforme o serviço utilizado.
4. **Relatórios** — vendas por período, produto, mesa e atendente, ticket médio e exportação.
5. **Rede/multiunidade** — unidades, usuários por unidade, cardápio/preços por loja e painel central consolidado.

## Estrutura inicial

```text
backend/    API em Python/FastAPI
frontend/   Interface web responsiva/PWA
docs/       Escopo e decisões do projeto
```

## Como rodar o backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Na primeira execução, o sistema cria o banco local e cadastra dados de demonstração: 12 mesas, cardápio, reservas e comandas abertas.

Depois, acesse:

- `http://127.0.0.1:8000/` — protótipo visual do Módulo 1
- `http://127.0.0.1:8000/health` — verificação da API
- `http://127.0.0.1:8000/docs` — documentação interativa da API

## API do Módulo 1

- `GET /api/dashboard` — resumo da operação
- `GET/POST /api/tables` — mesas
- `GET/POST /api/menu` — cardápio
- `GET/POST /api/reservations` — reservas, check-in e cancelamento
- `GET/POST /api/orders` — comandas
- `POST /api/orders/{id}/items` — lançamento de itens
- `POST /api/orders/{id}/send-to-kitchen` — envio para a cozinha
- `GET /api/kitchen/tickets` — pedidos em produção
- `PATCH /api/kitchen/items/{id}/status` — avanço do preparo
- `POST /api/orders/{id}/close` — fechamento com pagamento e taxa de serviço

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest -q
```

## Configuração

Copie `.env.example` para `.env` e ajuste os valores locais. Nunca envie senhas, tokens ou chaves reais para o GitHub.

## Status

Protótipo clicável do Módulo 1 — Operação disponível em `frontend/index.html` e API funcional em Python/FastAPI com banco de dados, dados de demonstração e testes automatizados. A próxima etapa é ligar a interface visual à API para sincronizar salão, cozinha e caixa em tempo real.
