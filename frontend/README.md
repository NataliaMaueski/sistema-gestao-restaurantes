# Frontend — Módulo 1

O arquivo `index.html` contém a interface do Módulo 1 — Operação, ligada à API Python/FastAPI quando aberta pelo servidor.

## Como usar com dados reais

Na raiz do projeto:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Depois abra `http://127.0.0.1:8000/`. O selo **Conectado à API** confirma que mesas, cardápio, reservas, comandas e cozinha estão sendo carregados do banco de dados.

Se o arquivo `index.html` for aberto sozinho, sem o servidor, ele entra em **Modo demonstração** com dados temporários apenas para visualização.

## Fluxos disponíveis

- Mapa do salão com mesas livres, ocupadas, reservadas e com conta pedida
- Abertura de comanda ao lançar o primeiro item
- Cardápio por categoria, com observação por item
- Envio de pedidos para a tela de produção da cozinha
- Avanço de status: novo → preparando → pronto → entregue
- Cadastro, check-in e cancelamento de reservas
- Impressão de comanda pelo navegador
- Fechamento de conta com forma de pagamento e taxa de serviço opcional
- Resumo de mesas, pedidos na cozinha e vendas fechadas
- Atualização automática dos dados a cada 20 segundos quando conectado à API
