-- Runs once, on first start of an empty Postgres volume.
-- Keycloak gets its own database so its tables never mix with ours.
CREATE DATABASE keycloak OWNER sanad;
