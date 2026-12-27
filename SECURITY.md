# Segurança

Este projeto contém contas e dados fictícios para demonstração local.

Antes de publicar uma instância ou usar dados reais:

1. Troque todas as senhas de demonstração.
2. Use HTTPS e um domínio sob controle do restaurante.
3. Configure `DATABASE_URL` e demais segredos fora do Git.
4. Faça backups automáticos do banco de dados e teste a restauração.
5. Restrinja o acesso administrativo e desative usuários que saírem da equipe.
6. Nunca envie chaves de gateway, certificado fiscal ou senhas reais para o repositório.

O sistema registra auditoria de logins, bloqueios e alterações importantes, mas isso não substitui monitoramento, backup e revisão de segurança de uma implantação real.
