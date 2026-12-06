from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("sales", "0002_sale_number_sequence")]
    operations = [
        migrations.RunSQL(
            """
            CREATE FUNCTION protect_sale_history() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
              IF TG_OP = 'DELETE' THEN
                IF OLD.status <> 'DRAFT' THEN
                  RAISE EXCEPTION 'Sales history is immutable';
                END IF;
                RETURN OLD;
              END IF;
              IF OLD.status <> 'DRAFT' THEN
                RAISE EXCEPTION 'Sales history is immutable';
              END IF;
              RETURN NEW;
            END $$;

            CREATE FUNCTION protect_sale_children() RETURNS trigger LANGUAGE plpgsql AS $$
            DECLARE parent_status text;
            DECLARE parent_id bigint;
            BEGIN
              parent_id := COALESCE(NEW.sale_id, OLD.sale_id);
              SELECT status INTO parent_status FROM sales WHERE id = parent_id;
              IF parent_status IS DISTINCT FROM 'DRAFT' THEN
                RAISE EXCEPTION 'Sales history is immutable';
              END IF;
              RETURN COALESCE(NEW, OLD);
            END $$;

            CREATE TRIGGER sales_history_immutable BEFORE UPDATE OR DELETE ON sales
              FOR EACH ROW EXECUTE FUNCTION protect_sale_history();
            CREATE TRIGGER sale_items_immutable BEFORE INSERT OR UPDATE OR DELETE ON sale_items
              FOR EACH ROW EXECUTE FUNCTION protect_sale_children();
            CREATE TRIGGER sale_payments_immutable BEFORE INSERT OR UPDATE OR DELETE ON sale_payments
              FOR EACH ROW EXECUTE FUNCTION protect_sale_children();
            CREATE TRIGGER payment_events_immutable BEFORE INSERT OR UPDATE OR DELETE ON payment_events
              FOR EACH ROW EXECUTE FUNCTION protect_sale_children();
            """,
            """
            DROP TRIGGER payment_events_immutable ON payment_events;
            DROP TRIGGER sale_payments_immutable ON sale_payments;
            DROP TRIGGER sale_items_immutable ON sale_items;
            DROP TRIGGER sales_history_immutable ON sales;
            DROP FUNCTION protect_sale_children();
            DROP FUNCTION protect_sale_history();
            """,
        )
    ]
