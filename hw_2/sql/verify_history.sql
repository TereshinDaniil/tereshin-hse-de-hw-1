-- NULL в valid_to означает актуальную версию. Кроме последней версии ключа
-- открытых интервалов быть не должно. Между удалением и возвратом возможен разрыв.
with ordered as (
    select *, lead(valid_from) over (
        partition by country_code, year order by valid_from
    ) as next_from
    from ods.population_history
)
select country_code, year, valid_from from ordered
where next_from is not null and (valid_to is null or valid_to > next_from);
