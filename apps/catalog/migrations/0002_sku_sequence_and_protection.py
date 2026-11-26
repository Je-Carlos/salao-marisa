from django.db import migrations

FORWARD = """
CREATE SEQUENCE product_sku_sequence AS bigint START WITH 1;
ALTER TABLE products ADD CONSTRAINT product_sku_format CHECK (sku ~ '^PRD-[0-9]{6,}$');
ALTER TABLE products ADD CONSTRAINT product_price_finite
CHECK (sale_price IS NULL OR sale_price <> 'NaN'::numeric);
CREATE FUNCTION protect_product_sku() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.sku IS DISTINCT FROM OLD.sku THEN
        RAISE EXCEPTION 'SKU is immutable' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER product_sku_immutable BEFORE UPDATE OF sku ON products
FOR EACH ROW EXECUTE FUNCTION protect_product_sku();
"""
REVERSE = """
DROP TRIGGER product_sku_immutable ON products;
DROP FUNCTION protect_product_sku();
ALTER TABLE products DROP CONSTRAINT product_price_finite;
ALTER TABLE products DROP CONSTRAINT product_sku_format;
DROP SEQUENCE product_sku_sequence;
"""


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    operations = [migrations.RunSQL(FORWARD, REVERSE)]
