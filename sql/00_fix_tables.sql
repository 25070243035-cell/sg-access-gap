-- Makes tables loaded with GeoPandas default names match the repo SQL (geometry column called geom).
-- Safe to run more than once. No percent signs in this file on purpose (psycopg2).
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['buildings','study_area','services','services_earlier'] LOOP
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name=t AND column_name='geometry')
       AND NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name=t AND column_name='geom') THEN
      EXECUTE 'ALTER TABLE ' || quote_ident(t) || ' RENAME COLUMN geometry TO geom';
    END IF;
  END LOOP;
END $$;
