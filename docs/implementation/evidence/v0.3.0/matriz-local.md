# Matriz de aceite local

| Critérios | Estado | Evidência |
| --- | --- | --- |
| CA-018 | PASS local | Compose recriou db/app mantendo conta sintética; teardown removeu somente essa conta |
| CA-019/022 | PASS automatizado | autenticação, expiração, CSRF e acessos diretos nos testes PostgreSQL/E2E |
| CA-036/046 | PASS local | constraint SKU, imutabilidade SQL, reenvio e payload divergente |
| CA-055/056/063 | PASS automatizado | Chromium6resoluções, catálogo e HTMX; matriz3engines na CI |
| CA-065/066/071/072/074/076 | PASS automatizado parcial | assets locais, labels/navegação, temas e preferência de perfil; revisão humana acessibilidade pendente |
| CA-017/073/075 | NOT_RUN integral | homologação física, contraste manual e componentes de versões futuras em v0.9 |
| Demais CA comerciais/estoque/backup externo | NOT_RUN | dependem de versões futuras, não são cobertos por mocks |

Nenhum teste emulado equivale ao Safari físico. Não há homologação humana final nesta matriz.
