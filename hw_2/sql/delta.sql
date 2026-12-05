create temp table delta as
select coalesce(n.country_code, c.country_code) as country_code,
       coalesce(n.year, c.year) as year, n.country_name, n.population,
       case when n.country_code is null then 'delete'
            when c.country_code is null then 'insert'
            else 'update' end as action
from incoming n
full join ods.population_current c using (country_code, year)
where n.country_code is null or c.country_code is null
   or n.country_name is distinct from c.country_name
   or n.population is distinct from c.population;
