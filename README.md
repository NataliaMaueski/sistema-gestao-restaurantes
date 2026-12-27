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

Depois, acesse `http://127.0.0.1:8000/health` para confirmar que a API está no ar e `http://127.0.0.1:8000/docs` para ver a documentação automática.

## Configuração

Copie `.env.example` para `.env` e ajuste os valores locais. Nunca envie senhas, tokens ou chaves reais para o GitHub.

## Status

Protótipo clicável do Módulo 1 — Operação disponível em `frontend/index.html`, com mapa do salão, comandas, reservas, tela da cozinha, impressão e fechamento de conta usando dados de demonstração.
