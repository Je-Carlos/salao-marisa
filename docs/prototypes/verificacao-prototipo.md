# Verificação da revisão v2.1

Testes Playwright/Chromium executados com carregamento do conteúdo HTML (file:// e localhost bloqueados pelo ambiente):

- Chromium 1440×900: seleção claro/escuro/automático, mudança da preferência do dispositivo, fundo escuro de card, dashboard sem scroll horizontal global e navegação básica; sem erros JavaScript capturados.
- Chromium 390×844: seleção claro/escuro/automático, mudança da preferência do dispositivo, fundo escuro de card, dashboard sem scroll horizontal global e navegação básica; sem erros JavaScript capturados.

Persistência localStorage após reabertura não validada por restrição do ambiente. Apenas smoke test de temas e navegação; não foram retestados todos os fluxos de estoque/vendas, nem Safari físico, acessibilidade ou app Django.
