-- Снимок ODS задаёт полный набор ключей в области анализа.
create temp table changed as
select coalesce(s.country_code, m.country_code) as country_code,
       coalesce(s.year, m.year) as year
from source_rows s full join mart.population_year m using (country_code, year)
where s.country_code is null or m.country_code is null
   or s.population is distinct from m.population
   or s.country_name is distinct from m.country_name;

-- Изменение базы сравнения влияет на прирост ровно через один год.
create temp table affected as
select country_code, year from changed
union
select country_code, year + 1 from changed;

delete from mart.population_year as m using affected as a
where m.country_code = a.country_code and m.year = a.year;

insert into mart.population_year
select s.country_code, s.country_name, s.year, s.population, p.population,
       s.population - p.population,
       100.0 * (s.population - p.population) / nullif(p.population, 0)
from source_rows s
join affected a on a.country_code = s.country_code and a.year = s.year
left join source_rows p on p.country_code = s.country_code and p.year = s.year - 1;
