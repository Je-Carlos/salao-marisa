# ER — Vendas e reservas

```mermaid
erDiagram
 USER ||--o{ SALE : registra
 SALE ||--o{ SALE_ITEM : contem
 SALE ||--o{ SALE_PAYMENT : possui
 PRODUCT ||--o{ SALE_ITEM : comercializado
 SALE ||--o{ STOCK_RESERVATION : reserva
 PRODUCT ||--o{ STOCK_RESERVATION : reservado
 SALE_ITEM o|--o{ STOCK_MOVEMENT : origina
 SALE ||--o| SALE_CANCELLATION : cancelada
 SALE_CANCELLATION ||--|{ SALE_CANCELLATION_ITEM : detalha
 SALE_ITEM ||--o| SALE_CANCELLATION_ITEM : referencia
 SALE_CANCELLATION o|--o| SALE : substituta
 SALE_ITEM o|--o{ SALE_ITEM : mantido
 SALE_CANCELLATION_ITEM o|--o{ STOCK_MOVEMENT : retorna
 SALE ||--o{ PAYMENT_EVENT : registra
 SALE_CANCELLATION o|--o{ PAYMENT_EVENT : ajusta
```
