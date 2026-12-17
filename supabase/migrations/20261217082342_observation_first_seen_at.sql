ALTER TABLE public.core_observation
ADD COLUMN first_seen_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP;

INSERT INTO public.django_migrations (app, name, applied)
VALUES ('core', '0002_observation_first_seen_at', CURRENT_TIMESTAMP);
