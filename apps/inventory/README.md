# Inventory: fronteira mínima v0.3.0

`initialize_balance(product=...)` cria saldo 1:1 zerado na transação do catálogo. Quantidades físicas, reservas e valor não têm interface de mutação nesta versão. CHECKs protegem quantidades não negativas, reserva limitada ao físico e valor zero quando não há unidades.

Movimentos, compras, reservas e custeio pertencem às versões posteriores.
