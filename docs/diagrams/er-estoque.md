# ER — Catálogo e estoque

```mermaid
erDiagram
 CATEGORY ||--o{ PRODUCT : classifica
 SUPPLIER o|--o{ PRODUCT : preferencial
 SUPPLIER o|--o{ PURCHASE : fornece
 PRODUCT ||--|| STOCK_BALANCE : possui
 PRODUCT ||--o{ STOCK_MOVEMENT : movimenta
 PRODUCT ||--o{ STOCK_RESERVATION : reserva
 PRODUCT ||--o{ PURCHASE_ITEM : adquirido
 PURCHASE ||--|{ PURCHASE_ITEM : contem
 INVENTORY ||--o{ INVENTORY_ITEM : contem
 PRODUCT ||--o{ INVENTORY_ITEM : conferido
 PURCHASE_ITEM o|--o{ STOCK_MOVEMENT : origina
 INVENTORY_ITEM o|--o{ STOCK_MOVEMENT : origina
 STOCK_MOVEMENT o|--o| STOCK_MOVEMENT : estorna
 USER ||--o{ PURCHASE : registra
 USER ||--o{ INVENTORY : realiza
 USER ||--o{ STOCK_MOVEMENT : registra
```

Diagrama conceitual aprovado; cardinalidade de estorno compensatório e referências adicionais deve ser refinada nas migrations. Ver dicionário.
