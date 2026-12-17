# Neon database migration and cutover

Neon is the selected PostgreSQL host. The existing live database must remain active until the migration is verified. Do not change the GitHub Actions secret before completing this procedure.

## 1. Create the Neon project

1. Create a Neon project in the region closest to the Django runtime.
2. Create a dedicated application role with only the permissions needed for the MEID schema.
3. Copy the pooled connection string from Neon.
4. Keep the connection string private. It belongs in the backend environment and GitHub Actions secret only.
5. Confirm the URL uses TLS, for example sslmode=require, and use the pooled hostname for automated jobs.

## 2. Create the target schema

Set DATABASE_URL to the Neon pooled connection string in a trusted environment, then install dependencies and run:

```bash
python manage.py migrate --noinput
```

Django migrations are the schema source of truth. The Supabase-specific provisioning SQL has been removed; Django migrations are the schema source of truth.

## 3. Transfer existing application data

Use PostgreSQL client tools from a trusted environment that can reach both databases. Do not paste either connection string into chat, source code, terminal transcripts or logs.

Set SOURCE_DATABASE_URL to the existing database connection string and TARGET_DATABASE_URL to the Neon pooled connection string in your local shell. Then export only the MEID application tables:

```bash
pg_dump --data-only --format=custom --no-owner --no-acl \
  --dbname="$SOURCE_DATABASE_URL" \
  --table=public.core_source \
  --table=public.core_indicator \
  --table=public.core_series \
  --table=public.core_ingestionrun \
  --table=public.core_observation \
  --table=public.core_observationrevision \
  --table=public.core_dataqualitycheck \
  --file=meid-data.dump
```

Restore the data into the Neon schema created in step 2:

```bash
pg_restore --data-only --no-owner --no-acl --exit-on-error \
  --dbname="$TARGET_DATABASE_URL" meid-data.dump
```

The Django migration table is intentionally not copied. The target database must retain the migration history created by Django on Neon. Keep the dump securely and delete it after the migration has been verified and a backup is retained.

## 4. Verify before cutover

Compare source and target counts for all seven MEID tables. Also verify:

- all six World Bank series and their annual observation counts;
- RBM daily series and latest publication date;
- NSO CPI and trade monthly series and latest periods;
- all observation revision and ingestion-run records;
- foreign-key relationships and unique constraints;
- the Django migration state using python manage.py showmigrations;
- the health endpoint and a read-only API query.

Do not cut over if any count, constraint or sample value differs. Keep the existing database unchanged until the target is accepted.

## 5. Switch automation

After verification, replace the GitHub Actions repository secret MEID_DATABASE_URL with the Neon pooled connection string. Update the deployed Django backend environment to use the same target. Trigger one ingestion workflow and confirm it writes to Neon. Then verify the API reads the same data.

Keep the old database available for rollback until the new database has completed a successful ingestion and read-only API verification.

## 6. Backups and connection settings

The application defaults DB_CONN_MAX_AGE to 0 for compatibility with pooled PostgreSQL connections. Use Neon pooled connections for automated jobs. Configure database backups and test a restore independently; temporary GitHub Actions artifacts are not database backups.

Never commit connection strings or place them in frontend environment variables.
