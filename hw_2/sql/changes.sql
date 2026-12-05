-- Снимок целиком определяет состояние трёх стран за фиксированный период
create temp table incoming as
select country_code, year, country_name, population
from ods.typed_population where batch_id = ?;
