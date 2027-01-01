-- Intentionally public credentials for a disposable, loopback-only demo.
CREATE ROLE analyst LOGIN PASSWORD 'demo-only';
ALTER ROLE analyst SET default_transaction_read_only = on;
DO $$
DECLARE s text;
BEGIN
  FOR s IN SELECT schema_name FROM information_schema.schemata WHERE schema_name IN ('finance','sales')
  LOOP
    EXECUTE format('GRANT USAGE ON SCHEMA %I TO analyst', s);
    EXECUTE format('GRANT SELECT ON ALL TABLES IN SCHEMA %I TO analyst', s);
    EXECUTE format('ALTER ROLE analyst SET search_path TO %I', s);
  END LOOP;
END $$;
