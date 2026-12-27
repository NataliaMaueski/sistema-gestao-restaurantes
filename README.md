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
- `GET/POST /api/ingredients` — insumos e alertas de estoque mínimo
- `POST /api/ingredients/{id}/movements` — entradas, saídas e ajustes
- `GET/PUT /api/menu/{id}/recipe` — ficha técnica de cada prato
- `GET /api/stock/dashboard` — resumo e valor do estoque
- `GET /api/finance/dashboard` — receitas, despesas, resultado e contas pendentes
- `GET/POST /api/finance/entries` — contas a pagar e a receber
- `POST /api/finance/cash-session/open` e `/close` — abertura e fechamento de caixa
- `GET /api/reports/sales` — vendas por período, dia e forma de pagamento
- `GET /api/reports/products`, `/tables` e `/waiters` — rankings gerenciais
- `GET /api/reports/export.csv` — exportação das vendas para Excel
- `GET/POST /api/units` — unidades da rede
- `GET /api/units/dashboard` — painel central consolidado
- `GET/POST /api/users` — usuários por unidade e administradores da rede
- `PUT /api/units/{id}/menu/{item_id}` — preço do prato em cada unidade
- `POST /api/auth/login` — login com sessão temporária
- `GET /api/auth/me`, `POST /api/auth/logout` e `/change-password` — sessão e senha
- `PATCH /api/users/{id}` — ativar/desativar usuário e alterar função/unidade
- `POST /api/users/{id}/reset-password` — redefinição de senha pelo admin
- `GET /api/audit` — auditoria de logins, bloqueios e alterações
- `GET /api/public/menu?unit_id=1` — cardápio virtual público, bilíngue e acessível
- `/cardapio?unit=1` — página do cliente para QR Code, com áudio em português/inglês
- `GET /api/public/tables/{id}/qr.svg` — QR Code individual da mesa

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest -q
```

## Configuração

Copie `.env.example` para `.env` e ajuste os valores locais. Nunca envie senhas, tokens ou chaves reais para o GitHub.

## Status

Módulos 1 a 5 com login e permissões por função/unidade, interface visual ligada à API Python/FastAPI e ao banco de dados: operação, estoque, financeiro, relatórios e rede multiunidade com seletor de loja, preços por loja e painel central consolidado. Ao abrir `frontend/index.html` sem o servidor, a tela entra em modo demonstração temporário.


## Login de demonstração

Ao abrir pelo servidor, entre com `admin@sabor-e-gestao.local` / `admin123`. Outras contas e a matriz de permissões estão em `docs/login-e-permissoes.md`. Troque as senhas de demonstração antes de usar dados reais.
