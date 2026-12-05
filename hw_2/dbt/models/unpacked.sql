select
    batch_id,
    row_no,
    payload ->> '$.countryiso3code' as country_raw,
    payload ->> '$.country.value' as name_raw,
    payload ->> '$.indicator.id' as indicator,
    payload ->> '$.date' as year_raw,
    payload ->> '$.value' as value_raw
from {{ source('raw', 'observations') }}
