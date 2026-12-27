# Portfólio — Sabor & Gestão

## Resumo para apresentação

Sistema de gestão para restaurantes e redes, desenvolvido em Python/FastAPI com interface web responsiva. O projeto integra salão, comandas, cozinha, reservas, estoque com fichas técnicas, financeiro, caixa, relatórios, multiunidade, permissões por função, auditoria e cardápio virtual bilíngue com áudio acessível e QR Codes por mesa.

## Problema

Restaurantes costumam operar com ferramentas separadas para atendimento, cozinha, estoque e financeiro. Isso gera retrabalho, falta de controle sobre insumos e pouca visibilidade para o gestor, principalmente quando a operação cresce para mais de uma unidade.

## Solução

Uma plataforma modular que começa pela operação de uma unidade e evolui para a rede completa:

1. Piloto operacional com mesas, comandas, cozinha, reservas e cardápio acessível.
2. Estoque com baixa automática a partir das fichas técnicas.
3. Financeiro e caixa conectados ao fechamento das comandas.
4. Relatórios gerenciais e exportação.
5. Painel multiunidade com usuários, preços e resultados por loja.

## Diferenciais

- Permissões reais no servidor: garçom não acessa financeiro, estoque, relatórios ou outra unidade.
- Auditoria de logins, bloqueios e alterações importantes.
- Desativação imediata de usuários e revogação de sessões.
- Cardápio virtual em português e inglês, com narração para pessoas que não enxergam.
- QR Code individual por mesa e folha imprimível para o salão.
- Testes automatizados cobrindo os principais fluxos.

## Tecnologias

- Python e FastAPI
- SQLAlchemy
- SQLite para demonstração local e MySQL para produção
- HTML, CSS e JavaScript responsivos
- API REST documentada
- Testes automatizados com pytest

## Limites e evolução

Cobrança real por gateway/maquininha, emissão de NFC-e, impressão automática em modelo específico e delivery completo dependem de fornecedor, equipamento e API, e estão previstos como integrações posteriores.
