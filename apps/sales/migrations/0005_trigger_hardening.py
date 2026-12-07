from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("sales", "0004_cancellation")]

    operations = [
        migrations.RunSQL(
            """
            DROP TRIGGER payment_events_immutable ON payment_events;
            DROP TRIGGER sale_payments_immutable ON sale_payments;
            DROP TRIGGER sale_items_immutable ON sale_items;
            DROP TRIGGER sales_history_immutable ON sales;
            DROP FUNCTION protect_sale_children();
            DROP FUNCTION protect_sale_history();

            CREATE FUNCTION protect_sale_history() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
              IF TG_OP = 'DELETE' THEN
                IF OLD.status <> 'DRAFT' THEN
                  RAISE EXCEPTION 'Sales history is immutable';
                END IF;
                RETURN OLD;
              END IF;
              IF OLD.status = 'DRAFT' THEN
                RETURN NEW;
              END IF;
              IF OLD.status = 'COMPLETED' AND NEW.status = 'CANCELLED'
                 AND NEW.sale_number = OLD.sale_number
                 AND NEW.customer_name = OLD.customer_name
                 AND NEW.sale_date = OLD.sale_date
                 AND NEW.gross_total = OLD.gross_total
                 AND NEW.item_discount_total = OLD.item_discount_total
                 AND NEW.general_discount_type = OLD.general_discount_type
                 AND NEW.general_discount_input = OLD.general_discount_input
                 AND NEW.general_discount_total = OLD.general_discount_total
                 AND NEW.net_total = OLD.net_total
                 AND NEW.cost_total = OLD.cost_total
                 AND NEW.completed_by_id = OLD.completed_by_id
                 AND NEW.completed_at = OLD.completed_at
                 AND NEW.created_by_id = OLD.created_by_id
                 AND NEW.created_at = OLD.created_at
                 AND NEW.notes = OLD.notes
                 AND NEW.replacement_of_id IS NOT DISTINCT FROM OLD.replacement_of_id
                 AND NEW.below_cost_confirmed_at IS NOT DISTINCT FROM OLD.below_cost_confirmed_at
                 AND NEW.below_cost_confirmed_by_id IS NOT DISTINCT FROM OLD.below_cost_confirmed_by_id
              THEN
                IF (
                  SELECT count(*) FROM sale_cancellation_items c
                  JOIN sale_items i ON i.id = c.sale_item_id
                  WHERE c.sale_id = NEW.id AND i.sale_id = NEW.id
                ) <> (SELECT count(*) FROM sale_items WHERE sale_id = NEW.id) THEN
                  RAISE EXCEPTION 'Cancellation requires decomposition';
                END IF;
                RETURN NEW;
              END IF;
              RAISE EXCEPTION 'Sales history is immutable';
            END $$;

            CREATE FUNCTION protect_sale_children() RETURNS trigger LANGUAGE plpgsql AS $$
            DECLARE parent_status text;
            DECLARE parent_id bigint;
            BEGIN
              IF TG_OP = 'UPDATE' AND NEW.sale_id IS DISTINCT FROM OLD.sale_id THEN
                RAISE EXCEPTION 'Sales history is immutable';
              END IF;
              IF TG_OP = 'INSERT' THEN
                parent_id := NEW.sale_id;
              ELSE
                parent_id := OLD.sale_id;
              END IF;
              SELECT status INTO parent_status FROM sales WHERE id = parent_id;
              IF TG_TABLE_NAME = 'payment_events' THEN
                IF TG_OP = 'INSERT' AND parent_status = 'DRAFT' THEN
                  RETURN NEW;
                END IF;
                IF TG_OP = 'INSERT' AND parent_status = 'COMPLETED'
                   AND NEW.event_type = 'REFUND' THEN
                  RETURN NEW;
                END IF;
              ELSIF parent_status = 'DRAFT' THEN
                RETURN COALESCE(NEW, OLD);
              END IF;
              RAISE EXCEPTION 'Sales history is immutable';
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

            CREATE FUNCTION protect_sale_history() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
              IF TG_OP = 'DELETE' THEN
                IF OLD.status <> 'DRAFT' THEN
                  RAISE EXCEPTION 'Sales history is immutable';
                END IF;
                RETURN OLD;
              END IF;
              IF OLD.status = 'DRAFT' THEN
                RETURN NEW;
              END IF;
              IF OLD.status = 'COMPLETED' AND NEW.status = 'CANCELLED'
                 AND NEW.sale_number = OLD.sale_number
                 AND NEW.customer_name = OLD.customer_name
                 AND NEW.sale_date = OLD.sale_date
                 AND NEW.gross_total = OLD.gross_total
                 AND NEW.item_discount_total = OLD.item_discount_total
                 AND NEW.general_discount_type = OLD.general_discount_type
                 AND NEW.general_discount_input = OLD.general_discount_input
                 AND NEW.general_discount_total = OLD.general_discount_total
                 AND NEW.net_total = OLD.net_total
                 AND NEW.cost_total = OLD.cost_total
                 AND NEW.completed_by_id = OLD.completed_by_id
                 AND NEW.completed_at = OLD.completed_at
                 AND NEW.created_by_id = OLD.created_by_id
                 AND NEW.created_at = OLD.created_at
                 AND NEW.notes = OLD.notes
                 AND NEW.replacement_of_id IS NOT DISTINCT FROM OLD.replacement_of_id
                 AND NEW.below_cost_confirmed_at IS NOT DISTINCT FROM OLD.below_cost_confirmed_at
                 AND NEW.below_cost_confirmed_by_id IS NOT DISTINCT FROM OLD.below_cost_confirmed_by_id
              THEN
                RETURN NEW;
              END IF;
              RAISE EXCEPTION 'Sales history is immutable';
            END $$;

            CREATE FUNCTION protect_sale_children() RETURNS trigger LANGUAGE plpgsql AS $$
            DECLARE parent_status text;
            DECLARE parent_id bigint;
            BEGIN
              parent_id := COALESCE(NEW.sale_id, OLD.sale_id);
              SELECT status INTO parent_status FROM sales WHERE id = parent_id;
              IF TG_TABLE_NAME = 'payment_events' THEN
                IF TG_OP = 'INSERT' AND parent_status IN ('DRAFT', 'COMPLETED') THEN
                  RETURN NEW;
                END IF;
              ELSIF parent_status = 'DRAFT' THEN
                RETURN COALESCE(NEW, OLD);
              END IF;
              RAISE EXCEPTION 'Sales history is immutable';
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
        )
    ]
