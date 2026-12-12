create schema if not exists mart;
create table if not exists mart.population_year (
    country_code varchar not null,
    country_name varchar not null,
    year smallint not null,
    population bigint not null check (population >= 0),
    previous_population bigint,
    change_people bigint,
    change_pct double,
    primary key (country_code, year)
);
