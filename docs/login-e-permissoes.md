# Login e permissões

## Como funciona

- Senhas são salvas somente com hash PBKDF2-SHA256 e salt individual.
- O login cria uma sessão temporária de 12 horas.
- O token da sessão é salvo no banco apenas como hash.
- Logout e troca de senha revogam sessões.
- A API exige login em todas as rotas `/api`, exceto `/api/auth/login`.
- Usuários que não são administradores só acessam a própria unidade.

## Permissões por função

| Função | Áreas |
|---|---|
| Admin | Todas as unidades e módulos |
| Gerente | Operação, estoque, financeiro e relatórios da sua unidade |
| Atendente | Salão, reservas, cozinha e cardápio da sua unidade |
| Cozinha | Tela de produção e cardápio da sua unidade |
| Caixa | Salão, reservas, cardápio, financeiro e relatórios da sua unidade |

## Contas de demonstração

| Usuário | E-mail | Senha |
|---|---|---|
| Admin | admin@sabor-e-gestao.local | admin123 |
| Ana, atendente | ana.centro@sabor-e-gestao.local | ana12345 |
| Carla, gerente | carla.jardins@sabor-e-gestao.local | carla123 |
| Diego, cozinha | diego.jardins@sabor-e-gestao.local | diego123 |

> Estas senhas são apenas para demonstração local. Troque todas antes de publicar o sistema ou cadastrar dados reais.

## Endpoints

- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/auth/logout`
- `POST /api/auth/change-password`
