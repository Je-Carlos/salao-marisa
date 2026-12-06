from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("inventory", "0002_purchase_purchaseitem_stockmovement_and_more")]
    operations = [
        migrations.RunSQL(
            """
        CREATE FUNCTION protect_inventory_history() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'Inventory history is immutable'; END $$;
        CREATE TRIGGER stock_movements_immutable BEFORE UPDATE OR DELETE ON stock_movements
          FOR EACH ROW EXECUTE FUNCTION protect_inventory_history();
        CREATE TRIGGER purchases_immutable BEFORE UPDATE OR DELETE ON purchases
          FOR EACH ROW EXECUTE FUNCTION protect_inventory_history();
        CREATE TRIGGER purchase_items_immutable BEFORE UPDATE OR DELETE ON purchase_items
          FOR EACH ROW EXECUTE FUNCTION protect_inventory_history();
        """,
            """DROP TRIGGER purchase_items_immutable ON purchase_items;
        DROP TRIGGER purchases_immutable ON purchases;
        DROP TRIGGER stock_movements_immutable ON stock_movements;
        DROP FUNCTION protect_inventory_history();""",
        )
    ]
