create schema if not exists raw;
create schema if not exists ods;

create table if not exists raw.batches (
    batch_id varchar primary key,
    observed_at timestamptz not null unique,
    sha256 varchar not null,
    row_count integer not null check (row_count > 0),
    applied boolean not null default false
);
create table if not exists raw.observations (
    batch_id varchar not null references raw.batches(batch_id),
    row_no integer not null,
    payload json not null,
    primary key (batch_id, row_no)
);
create table if not exists ods.population_history (
    country_code varchar not null,
    year smallint not null,
    country_name varchar not null,
    population bigint not null check (population >= 0),
    valid_from timestamptz not null,
    valid_to timestamptz,
    primary key (country_code, year, valid_from),
    check (valid_to is null or valid_from < valid_to)
);
create view if not exists ods.population_current as
    select country_code, year, country_name, population, valid_from
    from ods.population_history where valid_to is null;
