# Checklist de produção — somente com autorização explícita

Host/OS: [ ] · Release/commit: [ ] · Responsável técnico: [ ] · Janela: [ ] · Referência de autorização: [ ]

## Antes do deploy

- [ ] v0.9 homologada com proprietária, CA e matriz completas.
- [ ] Hardware medido, disponibilidade, suspensão/reboot, espaço e rede verificados.
- [ ] Destino externo criptografado definido, cópia válida e restore real testado; RTO/RPO observados.
- [ ] Backup prévio consistente, manifesto, hash, versão e configurações protegidas; rollback avaliado e autorizado.
- [ ] Segredos e roles provisionados; TLS Caddy confiável em PC/iPhone e WireGuard funcional; firewall e portas privadas.
- [ ] Plano de migrations, conta inicial, dados reais e contingência revisados; sem dados demo.
- [ ] Autorização de deploy e importação de estoque real registradas (separadas); nada destrutivo sem autorização específica.

## Após deploy

- [ ] Serviço saudável, login e permissões, LAN sem internet e VPN verificados.
- [ ] Migrations e integridade dos dados conferidas; sem perda/dados demo.
- [ ] Estoque inicial via movimento auditado e conferência da proprietária; evitar reenvio duplicado.
- [ ] Backup local/externo e monitoramento funcionando, falhas registradas.
- [ ] Teste de restart acordado e persistência verificada.
- [ ] Manuais reais entregues, responsável e rotina operacional definidos.
- [ ] Resultado, incidentes, versões e evidências registrados; autorização de tag final.

Se falha impeditiva: interromper, preservar estado/evidência, comunicar e avaliar rollback conforme docs/14-deploy.md e docs/15-backup-recuperacao.md. Não apagar volume, dados ou restaurar sobre produção automaticamente. Aprovação humana: [pendente].
