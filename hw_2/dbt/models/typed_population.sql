select
    batch_id,
    row_no,
    upper(trim(country_raw)) as country_code,
    nullif(trim(name_raw), '') as country_name,
    indicator,
    case when regexp_full_match(year_raw, '[0-9]{4}')
         then try_cast(year_raw as smallint) end as year,
    case when regexp_full_match(value_raw, '-?[0-9]+')
         then try_cast(value_raw as bigint) end as population
from {{ ref('unpacked') }}
