# Implantação — plano operacional

Documento de pré-implementação, comandos definitivos serão preenchidos e testados após criação do Compose. Windows 11 ou Linux, containers Linux, computador de uso diário. Docker Desktop/WSL2 no Windows (verificar licença e inicialização após login); Docker Engine/Compose no Linux. Dimensionamento preliminar não medido: Windows 8 GB mínimo/16 recomendado; Linux 4/8 GB; 2/4 núcleos, SSD 20/50 GB livres; preferir Ethernet e nobreak se viável. Validar concorrência com atividades do salão.

## Pré-requisitos e gate

- Confirmar CPU/RAM/disco, sistema e acesso administrativo, LAN e IP estável/reserva DHCP, horários e suspensão.
- Instalar Docker adequado, configurar restart e verificar comportamento real após reboot. Não presumir Docker Desktop ativo antes do login.
- Definir DNS local independente de internet, HTTPS Caddy e confiança da raiz no iPhone/PC. WireGuard: verificar IPv4/IPv6 alcançável e UDP, roteador/CGNAT; se necessário, contratar IP público ou planejar endpoint intermediário aprovado. Não publicar app/DB diretamente na WAN.
- Criar segredos, roles e volumes protegidos, incluindo dados Caddy; backup local e destino externo criptografado definidos, restaurados e testados.
- Construir release identificada, aplicar migrations com role administrativa, provisionar conta sem senha padrão, smoke tests, validar LAN sem internet/VPN e iPhone, conferir backups e homologação. Liberar produção somente após gates.
- Inserir estoque inicial real via movimento auditado; sem dados demo. Documentar responsável, horário, versão, evidências e plano de contingência.

## Atualização e rollback

Responsável técnico executa manualmente: comunicar interrupção, backup consistente e verificado (inclui config/segredos protegidos), registrar versão, atualizar imagem/artefato e migrations, verificar saúde, fluxos e dados. Em falha, avaliar compatibilidade de schema; reverter imagem apenas quando compatível, senão restaurar backup em ambiente controlado, com autorização e registro do impacto em dados posteriores. Nunca usar down -v ou sobrescrever produção antes de testar restauração. Manter versão anterior e instruções. Não garantir RTO sem teste.

## Disponibilidade

Host ligado e LAN funcional: local disponível mesmo sem internet. Internet/VPN indisponível: remoto indisponível. Host desligado/suspenso/falha de disco ou energia: ambos indisponíveis. Sem sincronização offline de clientes. Definir rotina de ligar e manter host operacional e backup durante período ligado.
