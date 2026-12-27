# Sabor & Gestão — Sistema de Gestão para Restaurantes

Sistema web modular para restaurantes e redes, desenvolvido com **Python/FastAPI**, banco de dados relacional e interface responsiva para computador, terminal e celular.

O projeto cobre a operação completa de uma unidade — salão, comandas, cozinha, reservas, estoque, financeiro, caixa e relatórios — e evolui para gestão multiunidade, com permissões por função, auditoria e cardápio virtual acessível para os clientes.

![Salão e comandas](docs/screenshots/01-salao-comandas.svg)

## Destaques

- **Salão e comandas:** mapa de mesas, reservas, lançamento de itens com observações, impressão e fechamento com taxa de serviço.
- **Cozinha:** tela de produção com pedidos novos, em preparo e prontos.
- **Estoque:** insumos, fichas técnicas, baixa automática, alertas de mínimo, movimentações e valor em estoque.
- **Financeiro:** receitas automáticas das comandas, contas a pagar/receber, vencidos, recebimentos por forma de pagamento e conferência de caixa.
- **Relatórios:** vendas por período, ticket médio, rankings de produtos, mesas e atendentes e exportação CSV.
- **Multiunidade:** unidades separadas, usuários e preços por loja e painel central consolidado.
- **Segurança:** login individual, permissões por função e unidade, sessões revogáveis, auditoria, desativação de usuários e redefinição de senha pelo admin.
- **Cardápio virtual acessível:** QR Code por mesa, português/inglês, botão para ativar/desativar áudio, narração completa ou por item, busca e ajuste do tamanho da letra.

## Telas do sistema

| Cozinha | Estoque |
|---|---|
| ![Tela da cozinha](docs/screenshots/02-cozinha.svg) | ![Estoque e fichas técnicas](docs/screenshots/03-estoque.svg) |

| Financeiro | Relatórios |
|---|---|
| ![Financeiro e caixa](docs/screenshots/04-financeiro.svg) | ![Relatórios gerenciais](docs/screenshots/05-relatorios.svg) |

| Rede e auditoria | Cardápio e QR Codes |
|---|---|
| ![Painel da rede e auditoria](docs/screenshots/06-rede-auditoria.svg) | ![Cardápio e QR Codes das mesas](docs/screenshots/07-cardapio-qr-codes.svg) |

### Cardápio virtual do cliente

O cliente acessa pelo QR Code da mesa, sem login, escolhe português ou inglês e pode ouvir o cardápio com a voz do próprio aparelho.

| Português com áudio acessível | English |
|---|---|
| ![Cardápio virtual em português](docs/screenshots/08-cardapio-virtual-acessivel.svg) | ![Virtual menu in English](docs/screenshots/09-cardapio-virtual-english.svg) |

## Arquitetura

```mermaid
flowchart LR
    Equipe[Equipe do restaurante] --> Web[Interface web responsiva]
    Cliente[Cliente na mesa] --> QR[QR Code]
    QR --> Publico[Cardápio virtual público]
    Web --> API[API FastAPI]
    Publico --> API
    API --> DB[(SQLite local / MySQL em produção)]
    API --> Auditoria[Auditoria e permissões]
```

```text
backend/    API em Python/FastAPI, regras de negócio e testes
frontend/   Interface web responsiva
docs/       Escopo, segurança, acessibilidade e capturas de tela
```

## Como executar localmente

Pré-requisito: Python 3.11 ou superior.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

No Windows, ative o ambiente com `.venv\Scripts\activate`.

Depois, acesse:

- `http://127.0.0.1:8000/` — sistema interno
- `http://127.0.0.1:8000/cardapio?unit=1&table=4` — cardápio virtual do cliente
- `http://127.0.0.1:8000/docs` — documentação interativa da API
- `http://127.0.0.1:8000/health` — verificação da API

Na primeira execução, o sistema cria o banco local e dados fictícios de demonstração: duas unidades, mesas, cardápio bilíngue, reservas, comandas, estoque, financeiro e histórico de vendas.

### Contas de demonstração local

| Função | E-mail | Senha |
|---|---|---|
| Admin | `admin@sabor-e-gestao.local` | `admin123` |
| Atendente | `ana.centro@sabor-e-gestao.local` | `ana12345` |
| Gerente | `carla.jardins@sabor-e-gestao.local` | `carla123` |
| Cozinha | `diego.jardins@sabor-e-gestao.local` | `diego123` |

> Estas contas servem apenas para demonstração local. Troque todas as senhas antes de publicar uma instância ou cadastrar dados reais.

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest -q
```

A suíte cobre operação, estoque, financeiro, relatórios, multiunidade, login, permissões, auditoria, desativação de usuários, cardápio público bilíngue e QR Codes.

## Configuração e produção

Copie `.env.example` para `.env` e ajuste os valores do ambiente. Em produção, use MySQL, HTTPS, domínio próprio, backups automáticos e segredos fora do Git. Nunca envie senhas, tokens, chaves de gateway ou certificados fiscais para o repositório.

Consulte também:

- [Login, permissões e auditoria](docs/login-e-permissoes.md)
- [Cardápio virtual acessível e QR Codes](docs/cardapio-virtual-acessivel.md)
- [Segurança](SECURITY.md)

## Limites atuais e próximos passos

O sistema registra formas de pagamento, mas a cobrança real depende da integração com o gateway ou maquininha do restaurante. Emissão de NFC-e, impressão automática em modelo específico de impressora e delivery completo são integrações planejadas conforme fornecedor e API.

## Autora

Projeto desenvolvido por **Natalia Maueski** como sistema modular para restaurantes e peça de portfólio em Python/FastAPI.

## Licença

Todos os direitos reservados. O código é disponibilizado para avaliação profissional e portfólio; uso, cópia, modificação ou distribuição comercial dependem de autorização prévia por escrito. Consulte [LICENSE](LICENSE).
