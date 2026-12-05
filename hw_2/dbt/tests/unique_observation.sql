select country_code, year, count(*) as occurrences
from {{ ref('typed_population') }}
where batch_id = '{{ var("batch_id") }}'
group by country_code, year
having count(*) > 1
