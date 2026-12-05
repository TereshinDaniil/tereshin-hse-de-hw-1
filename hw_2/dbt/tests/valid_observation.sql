select row_no, country_code, year, population
from {{ ref('typed_population') }}
where batch_id = '{{ var("batch_id") }}'
  and (country_code is null or country_code not in ('BRA', 'CHN', 'IND')
       or country_name is null or year is null or year not between 2015 and 2024
       or indicator is distinct from 'SP.POP.TOTL'
       or population is null or population < 0)
