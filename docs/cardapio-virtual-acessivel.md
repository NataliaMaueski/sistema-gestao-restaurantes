# Cardápio virtual acessível

Os clientes podem acessar o cardápio sem login em:

- `/cardapio`
- `/cardapio?unit=1`
- `/cardapio?unit=2&lang=en`

Na aba interna **Cardápio**, a equipe encontra o link da unidade selecionada para copiar e gerar o QR Code das mesas.

## Acessibilidade

- Botão para ativar e desativar o áudio
- Botão para ouvir o cardápio completo
- Botão para parar a narração
- Botão de áudio em cada item
- Narração em português ou inglês, conforme o idioma escolhido
- Botões grandes e identificados para leitores de tela
- Busca de pratos e bebidas
- Aumento e redução do tamanho da letra
- Seleção da unidade, com os preços próprios de cada loja

A voz usa o recurso de leitura do próprio celular ou computador do cliente, sem custo de API de voz.

## Inglês

Cada item pode guardar nome e descrição em português e inglês (`name_en` e `description_en`). As categorias principais também são traduzidas. Se um item novo ainda não tiver tradução, o sistema mostra o texto em português como alternativa até a tradução ser cadastrada.

O cardápio público mostra somente unidade, itens, descrições, categorias e preços. Mesas, comandas, estoque, financeiro, usuários e relatórios continuam exigindo login e permissão.
