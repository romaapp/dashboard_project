# Здесь вы можете хранить все свои SQL-запросы
SQL_QUERIES = {
    'Не выданные заявки': """
select
	distinct hd.purchasenumber as "Номер заявки",
	hd.addresseedebtorname as "Грузополучатель",
	hd.routename as "Транспорт",
	hd.comment as "Комментарий",
	TO_CHAR(hd.shipmentdate, 'dd.mm.yyyy') as "Плановая дата отгрузки",
	CURRENT_DATE - hd.shipmentdate::date as "Количество дней",
	TO_CHAR(hd.shipmentdate, 'dd.mm.yyyy') || ' (заявок: ' || COUNT(*) over (partition by CURRENT_DATE - hd.shipmentdate::date) || ')' as "Дата и кол-во заявок"
from
	hdr_delivery as hd
where
	hd.isshipped = 0
	and CURRENT_DATE - hd.shipmentdate::date >1
order by
	"Количество дней" desc
    """,
    
    'Неотобранные артикулы с разбивкой на подтипы': """
        select
	d.deliverysubtype as "Подтип поставки",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE) as "Осталось арт. на сегодня",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+1) as "Осталось арт. на завтра",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+2) as "Осталось арт. на послезавтра",
	COUNT(td.material_id) filter (
where
	td.sys_pickedbasequantity is null and d.deliverydate::date >= CURRENT_DATE) as "Неотобранных арт. всего"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
--Проверка на вычерки и тип поставки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype is not null
group by d.deliverysubtype
    """,
    
    'Статистика по отобранным и неотобранным артикулам': """
with mh as (
	select count(hm.material_id) as x,
	count(distinct hm.row_id) as y
	from hdr_materialpicking hm
	where hm.finishdate::date = current_date
	)
select
	mh.x as "К-о отборов в операциях",
	mh.y as "К-во уникальных отобранных арт.",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE) as "Осталось арт. на сегодня",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+1) as "Осталось арт. на завтра",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+2) as "Осталось арт. на послезавтра",
	COUNT(td.material_id) filter (
where
	td.sys_pickedbasequantity is null and d.deliverydate::date >= CURRENT_DATE) as "Неотобранных арт. всего"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
	cross join mh
-- Проверка на вычерки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype is not null
group by mh.x, mh.y
    """,

	    'Статусы заявок отгрузки': """
        SELECT
            d.purchasenumber as "Номер заявки",
            ts.status_code as "Код",
            tts.status_name as "Статус",
            u.login as "Логин",
            ts.record_date as "Дата"
        FROM transaction_statuses_log as ts
        JOIN users as u ON u.people_id = ts.people_id
        JOIN hdr_delivery as d ON d.transaction_id = ts.transaction_id
        JOIN transaction_type_statuses as tts ON ts.status_code = tts.status_code
        WHERE d.purchasenumber = %s  -- ← Плейсхолдер для параметра
        ORDER BY record_date ASC
    """,

		    'Количество отборов сотрудников по волнам': """
        select
	ct.name as "Сотрудник",
	count(ct.cnt) filter (
where
	ct.cnt <= 2) as "До 2 отборов",
	count(ct.cnt) filter (
where
	ct.cnt <= 5 and ct.cnt > 2) as "От 3 до 5 отборов",
	count(ct.cnt) filter (
where
	ct.cnt <= 10 and ct.cnt > 5) as "От 6 до 10 отборов",
	count(ct.cnt) filter (
where
	ct.cnt > 10) as "Больше 10 отборов"
from (
select 
	hm.targetlocationname as name,
	count(hm.tid) as cnt,
	hm.wave_id,
	hm.wavetare_id
from hdr_materialpicking as hm
where hm.finishdate::date = current_date
group by 	
	hm.targetlocationname,
	hm.wave_id,
	hm.wavetare_id
) as ct
group by ct.name
order by 
	ct.name
    """,

	    'Отборы сотрудников по волнам': """
        SELECT 
            hm.targetlocationname as "Сотрудник",
            count(hm.tid) as "Количество отборов в таре",
            hm.wave_id as "Номер волны",
            hm.targetstorageobjectname as "Номер тары"
        FROM hdr_materialpicking as hm
        WHERE hm.finishdate::date = current_date
        GROUP BY 	
            hm.targetlocationname,
            hm.wave_id,
            hm.targetstorageobjectname
        ORDER BY 
            hm.targetlocationname,
            hm.wave_id
    """,
    

	    'Средняя скорость отбора в час': """
select 
	hm.targetlocationname as "Сотрудник",
	count(hm.tid) as "Общее количество отборов",
	ROUND(count(hm.tid)/(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - CURRENT_DATE - INTERVAL '5 hours')) / 3600),2) as "Средняя скорость отбора в час",
	count(distinct hm.material_id) as "Количество артикулов",
	ROUND(count(distinct hm.material_id)/(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - CURRENT_DATE - INTERVAL '5 hours')) / 3600),2) as "Количество артикулов в час", 
	ROUND(sum(hm.nettoweight),1) as "Общий вес"
from hdr_materialpicking as hm
where hm.finishdate::date = current_date
group by 	
	hm.targetlocationname
order by 
	hm.targetlocationname
    """,

'Выданные клиентам заказы': """
    SELECT
        CASE 
            WHEN hd.shipdate::DATE IS NULL
            THEN 'Заказ не отгружен'
            ELSE TO_CHAR(hd.shipdate::DATE, 'DD.MM.YYYY')
        END AS "Дата отгрузки",
        d.deliverynumber AS "Номер заявки",
        d.debtorpartnername AS "Грузополучатель",
        d.extrafield3 AS "Заказ клиента",
        COUNT(*) FILTER (
            WHERE td.sys_pickedbasequantity IS NOT NULL
        ) AS "К-во арт."
    FROM
        hdr_deliveryrequest AS d
    JOIN tbl_deliveryrequestmaterials AS td ON
        td.transaction_id = d.transaction_id
    JOIN hdr_delivery AS hd ON
        hd.purchasenumber = d.deliverynumber
    WHERE
        td.shortagereason_id IS NULL
        AND d.deliverytype_id = 7
        AND d.deliverysubtype_id = '109'

        -- Промежуток дат
        AND TO_DATE(
            SUBSTRING(
                d.transportnumber FROM '\d{2}\.\d{2}\.\d{4}'
            ),
            'DD.MM.YYYY'
        ) BETWEEN %s AND %s

        AND hd.isreadyforshipment = '1'

    GROUP BY
        d.deliverynumber,
        d.debtorpartnername,
        d.extrafield3,
        hd.shipdate::date

    ORDER BY
        "Дата отгрузки",
        d.deliverynumber
""",

	    'Операции по ресурсам': """
        select
	d.shipmentdate::date as "Дата отгрузки",
	p.nameru as "Производственный ресурс",
	count(hm.tid) as "Количество заданий"
from hdr_materialpicking as hm
join waves as w
	on hm.wave_id = w.tid
join wavetypes as wt
	on w.wavetype_id = wt.tid
join productionresourcegroups as p
	on wt.productionresourcegroup_id = p.tid
join tbl_deliveryrequestmaterials as td on
	hm.row_id = td.tid
join hdr_delivery as d on
	td.deliverytransaction_id = d.transaction_id
where 
	hm.taskdate is null 
	and td.shortagereason_id is null
group by 
	d.shipmentdate::date,
	p.nameru
order by d.shipmentdate::date, p.nameru
    """,

	    'Неотобранные артикулы(Заказы в работе)': """
select
	tz.nameen as "Технозона",
	COUNT(hm.material_id)  as "Количество артикулов"
from
	hdr_materialpicking as hm
join locations as l on
	l.tid = hm.sourcelocation_id
join technozones as tz on
	tz.tid = l.routezone_id
where 
hm.taskdate is null
group by 
tz.nameen
    """,

	    'Количество неотобранных артикулов': """
select
	d.deliverydate::date as "Дата отгрузки",
	COUNT(*)  as "Количество артикулов"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
--Проверка на вычерки и тип поставки
where  td.shortagereason_id is null
and d.deliverydate::date >= CURRENT_DATE
and d.deliverytype_id = 7
and d.deliverysubtype is not null
and td.sys_pickedbasequantity is null
group by d.deliverydate::date
    """,

	    'Расчёт количества мест с ВГХ': """
select
	d.deliverydate::date as "Дата отгрузки",
	d.debtorpartnername as "Контрагент",
	td.materialname as "Артикул",
	sum(td.quantity) over (partition by d.debtorpartnername, td.materialname) as "Количество",
	(sum(td.quantity) over (partition by d.debtorpartnername, td.materialname))*mu.nettoweight as "Вес",
	(sum(td.quantity) over (partition by d.debtorpartnername, td.materialname))*mu.unitvolume as "Объем",
	CAST(ROUND(mu.length, 3) AS VARCHAR) || '/' || CAST(ROUND(mu.width, 3) AS VARCHAR) || '/' || CAST(ROUND(mu.height, 3) AS VARCHAR) as "ВГХ(д,ш,в)",
	case when 
	mu.length > 7 or mu.width > 7 or mu.height > 7 or mu.length = 0.001 or mu.width = 0.001 or mu.length is null or mu.width is null or mu.height is null
	then 'Проверить ВГХ'
	else ''
	end as "Верные ВГХ?"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
join materialunits as mu on
	td.materialunit_id = mu.tid
join materials as m on
	mu.material_id = m.tid
--Проверка на вычерки и тип поставки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype is not null
and d.deliverydate::date BETWEEN (%s)::DATE AND %s::DATE	
order by td.materialname asc
    """,

	    'Объём-расчёт количества мест': """
select tmp.deldate as "Дата отгрузки",
	tmp.dpn as "Контрагент",
	ROUND(SUM(tmp.wght),2) as "Вес",
	ROUND(SUM(tmp.vol),4) as "Объем",
	CEIL(SUM(tmp.wght)/750) as "Паллет по весу",
	CEIL(SUM(tmp.vol)/1.344) as "Паллет по объему",
	CEIL(SUM(tmp.vol)/1.344)+max(tmp.pog)::numeric as "По объему с погонажом"
	from(
select
	d.deliverydate::date as deldate,
	d.debtorpartnername as dpn,
	td.materialname as art,
	sum(td.quantity) over (partition by d.debtorpartnername, td.materialname) as qty,
	(sum(td.quantity) over (partition by d.debtorpartnername, td.materialname))*mu.nettoweight as wght,
	(sum(td.quantity) over (partition by d.debtorpartnername, td.materialname))*mu.unitvolume as vol,
	m.materialgroup_id,
	case 
	when m.materialgroup_id = '162' then '5'
	when m.materialgroup_id = '165' then '5'
	when m.materialgroup_id = '166' then '4'
	when m.materialgroup_id = '163' then '3'
	when m.materialgroup_id = '164' then '2'
	else '0' 
	end as pog
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
join materialunits as mu on
	td.materialunit_id = mu.tid
join materials as m on
	mu.material_id = m.tid
--Проверка на вычерки и тип поставки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype is not null
and d.deliverydate::date BETWEEN (%s)::DATE AND %s::DATE
) as tmp
group by tmp.deldate,
	tmp.dpn
order by tmp.dpn
    """,

	    'Артикулы, отбирающиеся упаковками': """
	select
	distinct mu.material_id as "ID артикула",
		m.nameen as "Артикул",
		m.nameru as "Наименование",
	count(td.tid) over (partition by mu.material_id) as "Количество отборов"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
join materialunits as mu on
	td.materialunit_id = mu.tid
join materials as m on
	mu.material_id = m.tid
--Проверка на вычерки и тип поставки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype is not null
and (mu.unitkoeff > 1 or m.nameru like '%%00 штук%%')
and d.deliverydate::date BETWEEN (%s)::DATE AND %s::DATE
order by m.nameen
    """,

	    'Смена вида запаса': """
with l as (select 
	s.barcode,
	mw.storageobject_id,
	mw.recorddate::date as dta,
	mw.recorddate as dtb,
	to_char(mw.recorddate, 'HH24:MI DD.MM.YYYY') as dt,
	mw.stocktype_id,
	st.nameru,
	u.login,
	lag(mw.stocktype_id) over (
	partition by mw.storageobject_id
	order by mw.recorddate, mw.tid) as stlag,
	lag(st.nameru) over (
	partition by mw.storageobject_id
	order by mw.recorddate, mw.tid) as slag
from movements_warehousesummary as mw
	join storageobjects as s on
	mw.storageobject_id = s.tid
	join stocktypes as st on
	mw.stocktype_id = st.tid
	left join users as u on
	mw.user_id = u.tid
)
select
	l.barcode as "Номер ОС",
	l.dt as "Дата изменения",
	l.slag as "Предыдущий вид запаса",
	l.nameru as "Текущий вид запаса",
	l.login as "Пользователь"
from l
where l.stocktype_id <> l.stlag
and l.storageobject_id <> 0
and l.dta BETWEEN (%s)::DATE AND %s::DATE
order by l.dtb desc
    """,

	    'Дефициты заявок отгрузки': """
select distinct
	d.deliverynumber as "Номер заявки",
	td.materialname as "Артикул",
	td.quantity as "К-во в заявке",
	so.barcode as "ОС",
	w.basequantity as "К-во на ОС",
	l.locationname as "Место",
	case when l.isblockoutput = '1'
	then 'Да' 
	end as "Блок",
	so.stocktypename as "Вид запаса",
	ds.shortname as "Владелец запаса",
	hw.documentnumber as "Входящая поставка",
	case when hw.incomestatus = 'STARTED' then 'В работе'
	when hw.incomestatus = 'ACCEPTED' then 'Создана' 
	when hw.incomestatus = 'CONFIRMED' then 'Закрыта' 
	end as "Статус поставки",
	case when wr.tid is not null then 'В резерве' 
	when d2.deliverynumber is not null then d2.deliverynumber
	end as "В заявке"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
	and td.shortagereason_id is null
join materialdeficitepositions as md on
	d.transaction_id = md.transaction_id
	and td.material_id = md.material_id
join warehousesummary as w on
	td.material_id = w.material_id
	and w.basequantity > 0
join storageobjects as so on	
	w.storageobject_id = so.tid
join locations as l on
	so.location_id = l.tid
join barcodeobjects as b on
	w.barcodeobject_id = b.tid
join debtors as ds on
	b.ownerdebtor_id = ds.tid
left join tbl_warehouseincomeobjects as tw on
	so.tid = tw.storageobject_id
left join hdr_warehouseincome as hw on
	tw.transaction_id = hw.transaction_id
left join warehousereserve as wr on
	so.tid = wr.storageobject_id
left join transactions as t on
	so.deliverytransaction_id = t.tid 
left join hdr_deliveryrequest as d2 on
	t.parenttransaction_id = d2.transaction_id
where  
 d.deliverytype_id = 7
	and d.deliverydate::date BETWEEN (%s)::DATE AND %s::DATE
    """,

	    'Жесткая упаковка': """
select
	d.deliverydate::date as "Дата отгрузки",
	COUNT(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	NOT IN ('125', '162', '163', '164', '165', '166')) as "Арт. отобрано",
	COALESCE(SUM(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	NOT IN ('125', '162', '163', '164', '165', '166')), 0) as "Шт. отобрано",
	COUNT(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	IN ('125', '162', '163', '164', '165', '166')) as "Арт. отобрано пог.",
	COALESCE(SUM(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	IN ('125', '162', '163', '164', '165', '166')), 0) as "Шт. отобрано пог.",	
	COUNT(td.quantity) FILTER (WHERE m.materialgroup_id 
	NOT IN ('125', '162', '163', '164', '165', '166'))
	-COUNT(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	NOT IN ('125', '162', '163', '164', '165', '166'))  as "Арт. осталось",
	SUM(td.quantity) FILTER (WHERE m.materialgroup_id 
	NOT IN ('125', '162', '163', '164', '165', '166'))
	-COALESCE(SUM(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	NOT IN ('125', '162', '163', '164', '165', '166')), 0) as "Шт. осталось",
	COUNT(td.quantity) FILTER (WHERE m.materialgroup_id 
	IN ('125', '162', '163', '164', '165', '166'))
	-COUNT(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	IN ('125', '162', '163', '164', '165', '166'))  as "Арт. осталось пог.",
	SUM(td.quantity) FILTER (WHERE m.materialgroup_id 
	IN ('125', '162', '163', '164', '165', '166'))
	-COALESCE(SUM(td.sys_pickedbasequantity) FILTER (WHERE m.materialgroup_id 
	IN ('125', '162', '163', '164', '165', '166')), 0) as "Шт. осталось пог.",		
	ROUND(COALESCE(SUM(td.sys_pickedbasequantity), 0)*SUM(mu.nettoweight),2)  as "Вес отобрано",
	ROUND(COALESCE(SUM(td.sys_pickedbasequantity), 0)*SUM(mu.unitvolume),2)  as "Объем отобрано",
	ROUND((SUM(td.quantity)-COALESCE(SUM(td.sys_pickedbasequantity), 0))*SUM(mu.nettoweight),2)  as "Вес осталось",
	ROUND((SUM(td.quantity)-COALESCE(SUM(td.sys_pickedbasequantity), 0))*SUM(mu.unitvolume),2)  as "Объем осталось"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
left join materialunits as mu on
	td.material_id = mu.tid
join materials as m on
	td.material_id = m.tid
--Проверка на вычерки и тип поставки
where  td.shortagereason_id is null
	and td.extrafield2 is not null
and d.deliverydate::date >= CURRENT_DATE
and d.deliverytype_id = 7
and d.deliverysubtype is not null
group by d.deliverydate::date
    """,

	    'Пустые короба на отгрузке': """
select distinct 
	hd.shipmentdate::date as "Дата отгрузки",
	hd.gatename as "Док",
	hd.purchasenumber as "Номер заявки",
	case when s1.barcode is null then s.barcode
	else s1.barcode
	end as "ОС"
from hdr_delivery as hd
join storageobjects as s
    on hd.transaction_id = s.deliverytransaction_id
left join storageobjects as s1
    on s.bottomstorageobject_id = s1.tid
left join warehousesummary as w
    on s.tid = w.storageobject_id
where hd.shipmentdate BETWEEN (%s)::DATE AND %s::DATE 
  and w.storageobject_id is null;
    """,

	    'Оптимизация зоны отбора фронт': """
with stock as (
    select ws.materialunit_id,
	       ws.material_id,
           s.barcode,
           l.locationname,
           m.nameen,
	       m.nameru,
	       ws.basequantity
    from warehousesummary ws
    join storageobjects s on s.tid = ws.storageobject_id
    join locations l      on l.tid = s.location_id
    join materials m on m.tid = ws.material_id
    where l.technozone_id = 105
      and ws.basequantity > 0
)
select a.nameen as "Артикул", 
	   a.nameru as "Наименование",
       a.barcode as "Текущий ОС", 
	   a.locationname as "Место",
	   a.basequantity as "Количество",
       b.barcode as "Предполагаемый ОС", 
	   b.locationname as "Место ",
	   b.basequantity as "Количество "
from stock a
join lateral (
	select b.barcode,
	       b.locationname,
	       b.basequantity
	from stock b
    where b.materialunit_id = a.materialunit_id
    and b.locationname <> a.locationname
	and a.basequantity < b.basequantity
	order by b.basequantity desc
	limit 1
	) as b on true
order by a.nameen;
    """,

	    'Заявки в работе': """
SELECT DISTINCT
		hd.deliverynumber AS "Номер заявки",
		CONCAT(hd.deliverydate::date, ' ', hd.deliverytime) AS "Дата отгрузки",
		hd.recorddate::char(16) AS "Загружен в WMS",
		d.starteddate::char(16) AS "Старт",
		d.readydate::char(16) AS "Готовность",
        -- tts.status_name as "Статус",
	    LAST_VALUE(ts.status_code) OVER (
        PARTITION BY ts.transaction_id
        ORDER BY ts.tid
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
        ) AS "Статус",
		hd.isfinished AS "Отгружен",
		CASE WHEN COUNT(hm.tid) = 0 THEN COUNT(td.quantity)
		ELSE COUNT(hm.tid)
		END AS "Количество",
		SUM(td.quantity*mu.nettoweight) AS "Вес",
		SUM(td.quantity*mu.unitvolume) AS "Объем"
FROM hdr_deliveryrequest AS hd
JOIN hdr_delivery AS d ON d.purchasenumber = hd.deliverynumber
JOIN transaction_statuses_log AS ts ON d.transaction_id = ts.transaction_id
-- JOIN transaction_type_statuses AS tts ON ts.status_code = tts.status_code
-- 	AND tts.transaction_type_id = 5
JOIN tbl_deliveryrequestmaterials AS td ON td.transaction_id = hd.transaction_id
LEFT JOIN hdr_materialpicking AS hm ON hm.row_id = td.tid
JOIN materialunits AS mu ON td.materialunit_id = mu.tid
WHERE hd.deliverytype_id = 7
	AND d.shipmentdate::date BETWEEN (%s)::DATE AND %s::DATE
GROUP BY hd.deliverynumber,
		hd.deliverydate,
		hd.deliverytime,
		hd.recorddate,
		d.starteddate,
		d.readydate,
		ts.status_code,
		ts.tid,
		hd.isfinished
ORDER BY hd.deliverynumber;
    """,

	    'Неактивные ячейки': """
WITH lp AS (
SELECT
		so.barcode,
		l.locationname,
	    LAST_VALUE(hm.finishdate) OVER (
        PARTITION BY hm.sourcestorageobject_id
        ORDER BY hm.finishdate ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
		) AS lastpick
FROM storageobjects as so
JOIN hdr_materialpicking as hm ON so.tid = hm.sourcestorageobject_id
JOIN locations as l ON so.location_id = l.tid
WHERE l.technozone_id = 105)
SELECT DISTINCT
		lp.barcode AS "ОС",
		lp.locationname AS "Место",
		lp.lastpick AS "Последний отбор",
		current_date - lp.lastpick::date as "Прошло дней"
FROM lp
-- WHERE lp.lastpick::date < current_date -30
ORDER BY lp.locationname;
    """,

	    'Сводный по закрытым тарам': """
SELECT
    pr.nameru    AS "Сотрудник",
    count(*)     AS "Закрытых тар без отборов"
FROM dbo.tbl_wavetare wt
JOIN dbo.productionresources pr
    ON pr.tid = wt.productionresource_id
LEFT JOIN LATERAL (
    SELECT count(*) AS positions
    FROM dbo.hdr_materialpicking p
    WHERE p.wavetare_id = wt.tid
) pick ON true
WHERE wt.finishdate >= CURRENT_DATE
  AND wt.finishdate <  CURRENT_DATE + 1
  AND coalesce(pick.positions, 0) = 0
GROUP BY pr.nameru
ORDER BY 2 DESC;
    """,

	    'Отгружаемые марки позаказно': """
WITH base AS (
    SELECT
	    hd.purchasenumber,
        so.barcode,
        m.nameen,
        m.nameru,
        COUNT(s.cis_code) FILTER (
            WHERE s.cis_level = '0'
        ) AS cnt_km,
        w.basequantity,
        w.barcodeobject_id,
		hd.shipmentdate
    FROM storageobjects AS so
    JOIN warehousesummary AS w
        ON so.tid = w.storageobject_id
    AND w.basequantity > 0
    LEFT JOIN cis.stock s
        ON so.tid = s.storageobject_id
    AND (w.barcodeobject_id = s.barcodeobject_id
    AND w.storageobject_id = s.storageobject_id)
    -- OR (w.storageobject_id = s.storageobject_id
    -- AND w.basequantity > 0))
    JOIN materials AS m
        ON w.material_id = m.tid
    AND m.isam = '1'
	JOIN hdr_delivery AS hd
	    ON so.deliverytransaction_id = hd.transaction_id
	WHERE hd.shipmentdate::date BETWEEN (%s)::DATE AND %s::DATE
    GROUP BY
		hd.purchasenumber,
        so.barcode,
        m.nameen,
        m.nameru,
        w.basequantity,
        w.barcodeobject_id,
		hd.shipmentdate
)
SELECT
        purchasenumber AS "Номер заявки",
		shipmentdate::date AS "Дата отгрузки",
        SUM(cnt_km) AS "Количество КМ",
        SUM(basequantity) AS "Количество штук"
FROM base
GROUP BY purchasenumber, shipmentdate;
    """,

	    'Отгружаемые марки поартикульно': """
WITH base AS (
    SELECT
	    hd.purchasenumber,
		l.locationname,
        so.barcode,
        m.nameen,
        m.nameru,
        COUNT(s.cis_code) FILTER (
            WHERE s.cis_level = '0'
        ) AS cnt_km,
        w.basequantity,
        w.barcodeobject_id,
		hd.shipmentdate
    FROM storageobjects AS so
    JOIN warehousesummary AS w
        ON so.tid = w.storageobject_id
    AND w.basequantity > 0
    LEFT JOIN cis.stock s
        ON so.tid = s.storageobject_id
    AND (w.barcodeobject_id = s.barcodeobject_id
    AND w.storageobject_id = s.storageobject_id)
    -- OR (w.storageobject_id = s.storageobject_id
    -- AND w.basequantity > 0))
    JOIN materials AS m
        ON w.material_id = m.tid
    AND m.isam = '1'
    LEFT JOIN locations AS l
        ON so.location_id = l.tid
        AND l.tid <> '1000001'
	JOIN hdr_delivery AS hd
	    ON so.deliverytransaction_id = hd.transaction_id
	 WHERE hd.shipmentdate::date BETWEEN (%s)::DATE AND %s::DATE
    GROUP BY
		hd.purchasenumber,
        so.barcode,
        m.nameen,
        m.nameru,
        w.basequantity,
		l.locationname,
        w.barcodeobject_id,
		hd.shipmentdate
)
SELECT
        purchasenumber AS "Номер заявки",
		shipmentdate::date AS "Дата отгрузки",
        barcode AS "Номер ОС",
		locationname AS "Место",
        nameen AS "Артикул",
        nameru AS "Наименование",
        cnt_km AS "Количество КМ",
        basequantity AS "Количество штук"
FROM base
ORDER BY barcode, nameen;
    """,




# ============================================================
# ============================================================
# ============================================================
# ============================================================
# ============================================================
# ============================================================
# Отчеты Алексея
# ============================================================
# ============================================================
# ============================================================
# ============================================================
# ============================================================
# ============================================================

	    'Производительность комплектации': """
WITH operations AS (
    SELECT
        mp.targetlocationname AS ФИО,
        mp.sourcelocationname,
        coalesce(case when dbo.MaterialUnitPickingGroup(mp.MaterialUnit_id) = 'QW' then mp.NettoWeight else null end, mp.BaseQuantity / mu.UnitKoeff * mu.NettoWeight) as вес,
        mp.BaseQuantity / mu.UnitKoeff * mu.UnitVolume as объём,
        mp.taskdate AS начало_операции,
        mp.finishdate AS окончание_операции,
        mp.material_id as артикула,
        mp.finishdate - mp.taskdate AS время_операции,
        LAG(mp.finishdate) OVER (
            PARTITION BY mp.targetlocationname
            ORDER BY mp.taskdate, mp.finishdate
        ) AS окончание_предыдущей_операции,
        CASE 
            WHEN tz.nameru IN ('Зона отбора с фронтальных стеллажей (13)', N'Зона хранения и отбора ЛВЖ', N'Зона хранения крупногабарита (3)') THEN 'Фронт'
            WHEN tz.nameru IN (N'30.Зона отбора погонажа 2м', N'28.Зона отбора погонажа 3м', N'36.Зона отбора погонажа 4м', N'35.Зона отбора погонажа 5м', N'26.Зона отбора погонажа 6м', N'37.Зона отбора погонажа MIX', N'Зона хранения и отбора погонажа (5)') THEN 'Погонаж'
            WHEN tz.nameru IN (N'Мезонин, 1 этаж, блок М1, зона 1', N'Мезонин, 1 этаж, блок М1, зона 2', N'Мезонин, 1 этаж, блок М1, зона 3', N'Мезонин, 1 этаж, блок М2, зона 1', N'Мезонин, 1 этаж, блок М2, зона 2', N'Мезонин, 1 этаж, блок М2, зона 3') THEN 'Мезонин'
            ELSE 'Другое'
        END AS зона
    FROM hdr_materialpicking mp
    JOIN locations l ON mp.sourcelocation_id = l.tid
    JOIN technozones tz ON l.technozone_id = tz.tid
    JOIN Materials m ON m.tid = mp.material_id
    JOIN MaterialUnits mu ON mp.AlternateMaterialUnit_id = mu.tid
    JOIN Units u ON u.tid = mu.unit_id AND u.nameru = mp.alternatematerialunitname
    WHERE tz.nameru in( 'Зона отбора с фронтальных стеллажей (13)',N'30.Зона отбора погонажа 2м',N'28.Зона отбора погонажа 3м',N'36.Зона отбора погонажа 4м',
       N'35.Зона отбора погонажа 5м',N'26.Зона отбора погонажа 6м',N'37.Зона отбора погонажа MIX',N'Зона хранения и отбора погонажа (5)',
       N'Мезонин, 1 этаж, блок М1, зона 1',N'Мезонин, 1 этаж, блок М1, зона 2',N'Мезонин, 1 этаж, блок М1, зона 3',N'Мезонин, 
       1 этаж, блок М2, зона 1',N'Мезонин, 1 этаж, блок М2, зона 2',N'Мезонин, 1 этаж, блок М2, зона 3',N'Зона хранения и отбора ЛВЖ',
       N'Зона хранения крупногабарита (3)' ,N'Мезонин, 1 этаж, блок М2, зона 1')
	  AND mp.finishdate::date BETWEEN  (%s)::TIMESTAMP AND %s::TIMESTAMP
	      AND mp.taskdate IS NOT NULL
      AND mp.finishdate IS NOT NULL
      AND mp.targetlocationname IS NOT NULL
    GROUP BY 
        mp.targetlocationname,
        mp.sourcelocationname,
        mp.nettoweight,
        mp.basequantity,
        mp.taskdate,
        mp.finishdate,
        mp.material_id,
        mp.materialunit_id,
        mu.UnitKoeff,
        mu.NettoWeight,
        mu.unitvolume,
        CASE 
            WHEN tz.nameru IN ('Зона отбора с фронтальных стеллажей (13)', N'Зона хранения и отбора ЛВЖ', N'Зона хранения крупногабарита (3)') THEN 'Фронт'
            WHEN tz.nameru IN (N'30.Зона отбора погонажа 2м', N'28.Зона отбора погонажа 3м', N'36.Зона отбора погонажа 4м', N'35.Зона отбора погонажа 5м', N'26.Зона отбора погонажа 6м', N'37.Зона отбора погонажа MIX', N'Зона хранения и отбора погонажа (5)') THEN 'Погонаж'
            WHEN tz.nameru IN (N'Мезонин, 1 этаж, блок М1, зона 1', N'Мезонин, 1 этаж, блок М1, зона 2', N'Мезонин, 1 этаж, блок М1, зона 3', N'Мезонин, 1 этаж, блок М2, зона 1', N'Мезонин, 1 этаж, блок М2, зона 2', N'Мезонин, 1 этаж, блок М2, зона 3') THEN 'Мезонин'
            ELSE 'Другое'
        END
),
operations_with_pause AS (
    SELECT
        ФИО,
        sourcelocationname,
        начало_операции,
        окончание_операции,
        время_операции,
        артикула,
        вес,
        объём,
        зона,
        CASE
            WHEN окончание_предыдущей_операции IS NULL THEN INTERVAL '0'
            WHEN начало_операции > окончание_предыдущей_операции THEN начало_операции - окончание_предыдущей_операции
            ELSE INTERVAL '0'
        END AS время_простоя
    FROM operations
)
SELECT
    ФИО,
    COUNT(sourcelocationname) AS "К-во операций",
                ROUND(
        COUNT(sourcelocationname)::numeric
        /
        NULLIF(
            EXTRACT(
                EPOCH FROM (
                    (MAX(окончание_операции) - MIN(начало_операции))
                    - COALESCE(
                        SUM(
                            CASE
                                WHEN время_простоя > INTERVAL '10 minutes' THEN время_простоя
                                ELSE INTERVAL '0'
                            END
                        ),
                        INTERVAL '0'
                    )
                )
            ) / 3600.0,
            0
        ),
        2
    ) AS "Производительность по операциям",
    round(sum(вес)) AS "Вес",
    ROUND(SUM(объём), 2) AS "Объём",
    COUNT(distinct (sourcelocationname, артикула,CAST(окончание_операции AS date))) AS "К-во артикулов",
                                 ROUND(
        COUNT(distinct (sourcelocationname, артикула,CAST(окончание_операции AS date)))::numeric
        /
        NULLIF(
            EXTRACT(
                EPOCH FROM (
                    (MAX(окончание_операции) - MIN(начало_операции))
                    - COALESCE(
                        SUM(
                            CASE
                                WHEN время_простоя > INTERVAL '10 minutes' THEN время_простоя
                                ELSE INTERVAL '0'
                            END
                        ),
                        INTERVAL '0'
                    )
                )
            ) / 3600.0,
            0
        ),
        2
    ) AS "Производительность по артикулам",
    зона as "Зона",
  TO_CHAR(
    SUM(
        CASE
            WHEN время_простоя > INTERVAL '10 minutes' THEN время_простоя
            ELSE INTERVAL '0'
        END
    ),
    'HH24:MI:SS'
) AS "Время простоя более 10 минут",
    COUNT(*) FILTER (WHERE время_простоя > INTERVAL '10 minutes') AS "К-во простоев более 10 минут"
FROM operations_with_pause
GROUP BY ФИО, Зона
ORDER BY "К-во операций" desc
    """,

	    'Производительность ВШ': """
WITH Params AS (
     SELECT 
		DATE (%s)::TIMESTAMP AS start_date,
        DATE (%s)::TIMESTAMP AS end_date,	
        ARRAY[
            'Вывоз брака по заказу',
            'Пополнение зоны пикинга',
            'Возврат в зону хранения',
            'Вывоз товара по заказу',
            'Приемка материалов',
            'Вымещение из зоны пикинга'
        ]::citext[] AS tip_list,
        ARRAY[
            'Водитель штабелера', 'Водитель штабелера(INBOUND)', 'Штабелёр (IN)',
            'Водитель УПШ', 'Водитель погрузчика', 'Погрузчик', 'Штабелёр (OUT)', 'УПШ'
        ]::citext[] AS posts_list
)
SELECT 
    tt.fio AS "ФИО",    
    -- 1. Количество операций по заданным типам (Перемещения)
    count(
        case when tt.tip_rabota IN (SELECT unnest(tip_list) FROM Params) then 1 end
    ) AS "Кол-во перемещений",
    -- 2. Количество операций типа "Раскладка"
    count(
        case when tt.tip_rabota = 'Раскладка' then 1 end
    ) AS "Раскладка",
    -- 3. Количество операций типа "Привязка к местам"
    count(
        case when tt.tip_rabota = 'Привязка к местам' then 1 end
    ) AS "Ручное перемещение ОС",    
    -- === Производительность (кол-во операций в час) ===
    -- Здесь вычитаются ВСЕ паузы > 10 минут
    round(
        count(tt.KOl_operations)::numeric 
        / nullif(
            extract(epoch from (
                (max(tt.date_fanish) - min(tt.date_start)) 
                - coalesce(
                    sum(
                        case when tt.окончание_предыдущей_операции is not null 
                              and (tt.date_start - tt.окончание_предыдущей_операции) > interval '10 minutes' 
                        then tt.date_start - tt.окончание_предыдущей_операции 
                        else interval '0' end
                    ), interval '0')
            )) / 3600.0
        , 0)
    , 2) AS "Производительность",    
    -- === Общее время простоя более 10 минут (но менее 5 часов) ===
    to_char(
        coalesce(
            sum(
                case when tt.окончание_предыдущей_операции is not null 
                      and (tt.date_start - tt.окончание_предыдущей_операции) > interval '10 minutes' 
                      and (tt.date_start - tt.окончание_предыдущей_операции) < interval '5 hours'
                then tt.date_start - tt.окончание_предыдущей_операции 
                else interval '0' end
            ), interval '0'
        )
    , 'HH24:MI:SS') AS "Время простоя более 10 минут",    
    -- === Количество раз простоя > 10 минут (но менее 5 часов) ===
    count(
        case when tt.окончание_предыдущей_операции is not null 
              and (tt.date_start - tt.окончание_предыдущей_операции) > interval '10 minutes' 
              and (tt.date_start - tt.окончание_предыдущей_операции) < interval '5 hours'
        then 1 end
    ) AS "Кол-во простоев более 10 минут"
FROM (
    SELECT 
        tt.fio, 
        tt.date_start, 
        tt.date_fanish, 
        LAG(tt.date_fanish) OVER (
            PARTITION BY tt.fio
            ORDER BY tt.date_start, tt.date_fanish
        ) AS окончание_предыдущей_операции,
        tt.tip_rabota, 
        tt.KOl_operations 
    FROM (
        -- 1. Итоговый раскладка
        SELECT 
            COALESCE(NULLIF(p.shortname::text, ''), PR.NameRU::text)::text AS FIO,
            COALESCE(sonm.need_taskdate, CL.recorddate) AS date_start, 
            COALESCE(sonm.need_finishdate, CL.recorddate) AS date_fanish,
            'Раскладка'::text AS tip_rabota,
            CL.material_id::text AS KOl_operations
        FROM ComplectationLog CL
        JOIN ProductionResources PR ON PR.TID = CL.ProductionResource_id
        JOIN ProductionResourceGroups pg ON pg.tid = pr.productionresourcegroup_id
        JOIN PeopleProductionResources ppr ON ppr.productionresource_id = pr.parentresource_id
        JOIN People p ON p.tid = ppr.people_id
        LEFT JOIN Materials M ON M.tid = CL.Material_id
        LEFT JOIN (
            SELECT 
                productionresource_id, material_id, taskdate::date AS task_date,
                min(taskdate) AS need_taskdate, max(finishdate) AS need_finishdate
            FROM StorageObjectNeedMaterials
            WHERE productionresource_id IS NOT NULL AND material_id IS NOT NULL
            GROUP BY productionresource_id, material_id, taskdate::date
        ) sonm 
          ON sonm.productionresource_id = CL.productionresource_id
         AND sonm.material_id = CL.material_id
         AND sonm.task_date = CL.recorddate::date
        WHERE GREATEST(
                COALESCE(sonm.need_taskdate, CL.recorddate),
                COALESCE(sonm.need_finishdate, CL.recorddate)
              )::date BETWEEN (SELECT start_date FROM Params) AND (SELECT end_date FROM Params)
          AND EXISTS (SELECT 1 FROM repoperationlist o WHERE o.nameen = 'Putaway')
        UNION ALL            
        -- 2. Производительность ВЭШ
        SELECT
            p.shortname::text AS FIO,
            ho.taskdate AS date_start,
            ho.finishdate AS date_fanish,
            ho.movementflowname::text AS tip_rabota,
            ho.storageobjectname::text AS kol_operations
        FROM hdr_ObjectMovement ho
        JOIN ProductionResources pr ON pr.tid = ho.productionresource_id
        JOIN ProductionResourceGroups pg ON pg.tid = pr.productionresourcegroup_id
        JOIN PeopleProductionResources ppr ON ppr.productionresource_id = pr.parentresource_id
        JOIN People p ON p.tid = ppr.people_id
        WHERE ho.finishdate::date BETWEEN (SELECT start_date FROM Params) AND (SELECT end_date FROM Params)
        UNION ALL            
        -- 3. Привязка к местам
        SELECT 
            COALESCE(NULLIF(p.shortname::text, ''), PR.NameRU::text)::text AS FIO,
            MAL.RecordDate AS date_start, 
            MAL.RecordDate AS date_fanish, 
            'Привязка к местам'::text AS tip_rabota,      
            dbo.ObjectName(MAL.StorageObject_id) AS KOl_operations  
        FROM ManualAllocationlog MAL
        JOIN ProductionResources PR ON PR.tid = MAL.ProductionResource_id
        JOIN ProductionResourceGroups pg ON pg.tid = pr.productionresourcegroup_id
        JOIN PeopleProductionResources ppr ON ppr.productionresource_id = pr.parentresource_id
        LEFT JOIN People p ON p.tid = ppr.people_id
        LEFT JOIN StorageObjects so ON so.tid = MAL.StorageObject_id
        WHERE 1=1  
          AND MAL.operation IN ('ALLOCATE')
          AND MAL.RecordDate::date BETWEEN (SELECT start_date FROM Params) AND (SELECT end_date FROM Params)
          AND pg.nameru IN (SELECT unnest(posts_list) FROM Params)
    ) tt
) tt
GROUP BY tt.fio;
    """,

	    'Отчёт экспедиции ОПТ (шуты)': """
WITH 
-- ??? МЕСТО ДЛЯ ВВОДА ДАТЫ ???
TimeParams AS (
    SELECT 
        -- Если нужна конкретная дата:
       -- date '2026-10-30'::timestamp AS start_time,
    --    (date '2026-10-30' + interval '1 day')::timestamp AS end_time
   date (%s)::timestamp AS start_time,
        (date (%s) + interval '1 day')::timestamp AS end_time

	
        -- Если нужна сегодняшняя дата, раскомментируйте строки ниже:
        -- date_trunc('day', now())::timestamp AS start_time,
        -- date_trunc('day', now() + interval '1 day')::timestamp AS end_time
),
-- 0. Справочник ресурсов (ID -> ФИО)
ResourcesDict AS (
    SELECT 
        pr.tid AS productionresource_id,
        COALESCE(NULLIF(p.shortname::text, ''), pr.nameru::text)::text AS FIO
    FROM dbo.ProductionResources pr
    LEFT JOIN dbo.PeopleProductionResources ppr ON ppr.productionresource_id = pr.tid
    LEFT JOIN dbo.People p ON p.tid = ppr.people_id
),
-- 1. Вывоз с шутов
ConsolidationAgg AS (
    SELECT 
        ho.productionresource_id,
        COUNT(ho.storageobjectname)::int AS consolidation_count
    FROM dbo.hdr_ObjectMovement ho
    CROSS JOIN TimeParams tp
    WHERE ho.finishdate >= tp.start_time
      AND ho.finishdate <  tp.end_time
      AND ho.movementflowname = 'Консолидация завершена'
    GROUP BY ho.productionresource_id
),
-- 2. Снято с шутов
ConsolidationLogAgg AS (
    SELECT 
        cl.productionresource_id,
        COUNT(cl.toobject_id)::int AS toobject_count
    FROM dbo.ConsolidationLog cl 
    CROSS JOIN TimeParams tp
    WHERE cl.recorddate >= tp.start_time
      AND cl.recorddate <  tp.end_time
      AND cl.transaction_id IS NOT NULL
    GROUP BY cl.productionresource_id
),
-- 3. Ручные перемещения (ИСПРАВЛЕНА ОШИБКА)
ManualAllocAgg AS (
    SELECT 
        a.productionresource_id,
        COUNT(1)::int AS cnt_allocations
    FROM dbo.ManualAllocationlog a
    CROSS JOIN TimeParams tp
    WHERE a.recorddate >= tp.start_time
      AND a.recorddate <  tp.end_time
      AND a.operation = 'ALLOCATE' 
      AND a.iscompleted = 1
    GROUP BY a.productionresource_id
),
-- 4. ОБЫЧНЫЙ JOIN: берем только тех, у кого есть ручные перемещения
MainData AS (
    SELECT 
        COALESCE(ca.productionresource_id, cla.productionresource_id) AS productionresource_id,
        COALESCE(cla.toobject_count, 0)     AS "Снято с шутов",
        COALESCE(ca.consolidation_count, 0) AS "Вывоз с шутов",
        ma.cnt_allocations                  AS "Ручные перемещения"
    FROM ConsolidationAgg ca
    FULL OUTER JOIN ConsolidationLogAgg cla ON ca.productionresource_id = cla.productionresource_id
    -- Обычный INNER JOIN отсекает тех, кого нет в ManualAllocAgg
    JOIN ManualAllocAgg ma ON ma.productionresource_id = COALESCE(ca.productionresource_id, cla.productionresource_id)
),
-- 5. Приклеиваем ФИО
JoinedData AS (
    SELECT 
        d.FIO AS "Сотрудник",
        md."Снято с шутов",
        md."Вывоз с шутов",
        md."Ручные перемещения"
    FROM MainData md
    JOIN ResourcesDict d ON d.productionresource_id = md.productionresource_id
),
-- 6. Добавляем TOTAL
CombinedData AS (
    SELECT 
        0 AS sort_order, 
        "Сотрудник",
        "Снято с шутов",
        "Вывоз с шутов",
        "Ручные перемещения"
    FROM JoinedData
    
    UNION ALL
    
    SELECT 
        1 AS sort_order, 
        'TOTAL' AS "Сотрудник",
        SUM("Снято с шутов"),
        SUM("Вывоз с шутов"),
        SUM("Ручные перемещения")
    FROM JoinedData
)
-- 7. Финальный вывод
SELECT 
    "Сотрудник",
    "Снято с шутов",
    "Вывоз с шутов",
    "Ручные перемещения"
FROM CombinedData
ORDER BY 
    sort_order,
    "Снято с шутов" DESC, 
    "Вывоз с шутов" DESC,
    "Ручные перемещения" DESC;
    """,

	    'Упаковка мезонин': """
WITH 
-- ??? МЕСТО ДЛЯ ВВОДА ДАТЫ И ВРЕМЕНИ ???
TimeParams AS (
    SELECT 
        -- ВАРИАНТ 1: Конкретный день (с 00:00 до 23:59:59)
       -- date '2026-10-30'::timestamp AS start_time,
      --  (date '2026-10-30' + interval '1 day')::timestamp AS end_time
         date (%s)::timestamp AS start_time,
        (date (%s) + interval '1 day')::timestamp AS end_time
        -- ВАРИАНТ 2: Конкретный интервал с часами (раскомментируйте это и закомментируйте верхнее)
        -- timestamp '2026-10-30 08:00:00' AS start_time,
        -- timestamp '2026-10-30 20:00:01' AS end_time
        
        -- ВАРИАНТ 3: Сегодняшний день
        -- date_trunc('day', now())::timestamp AS start_time,
        -- date_trunc('day', now() + interval '1 day')::timestamp AS end_time
),
AggregatedData AS (
    SELECT 
        COALESCE(NULLIF(p.shortname::text, ''), pr.nameru::text)::text AS "FIO",
        
        -- Считаем короба
        COUNT(DISTINCT (c.deliverytransaction_id, c.storageobject_id)) 
            FILTER (WHERE c.material_id IS NULL) AS "Кол-во коробов",
        
        -- Количество артикулов
        COUNT(c.tid) FILTER (WHERE c.material_id IS NOT NULL) AS "Кол-во артикулов",
        
        -- Веса и объём
        SUM(c.basequantity * mu.nettoweight)::numeric(28,9) AS "Вес нетто (всего)",
        SUM(c.basequantity * mu.unitvolume)::numeric(28,9) AS "Объём (всего)"
        
    FROM dbo.controllog c     
    JOIN dbo.ProductionResources pr ON pr.tid = c.productionresource_id
    JOIN dbo.ProductionResourceGroups pg ON pg.tid = pr.productionresourcegroup_id
    LEFT JOIN dbo.PeopleProductionResources ppr ON ppr.productionresource_id = pr.tid
    LEFT JOIN dbo.People p ON p.tid = ppr.people_id
    LEFT JOIN dbo.BarcodeObjects bo ON bo.tid = c.barcodeobject_id
    LEFT JOIN dbo.MaterialUnits mu ON mu.tid = bo.materialunit_id
    -- Подставляем даты из параметров
    CROSS JOIN TimeParams tp
    WHERE c.recorddate >= tp.start_time
      AND c.recorddate <  tp.end_time
    GROUP BY COALESCE(NULLIF(p.shortname::text, ''), pr.nameru::text)::text
),
CombinedData AS (
    -- 1. Данные по сотрудникам
    SELECT 
        0 AS sort_order,
        "FIO",
        "Кол-во коробов",
        "Кол-во артикулов",
        "Вес нетто (всего)",
        "Объём (всего)"
    FROM AggregatedData
    
    UNION ALL
    
    -- 2. Итоговая строка TOTAL
    SELECT 
        1 AS sort_order,
        'TOTAL' AS "FIO",
        SUM("Кол-во коробов"),
        SUM("Кол-во артикулов"),
        SUM("Вес нетто (всего)"),
        SUM("Объём (всего)")
    FROM AggregatedData
)
-- 3. Финальный вывод с ОКРУГЛЕНИЕМ
SELECT 
    "FIO",
    "Кол-во коробов",
    "Кол-во артикулов",
    ROUND("Вес нетто (всего)") AS "Вес нетто (всего)", -- Округление до целого
    ROUND("Объём (всего)", 1) AS "Объём (всего)"      -- Округление до десятых
FROM CombinedData
ORDER BY 
    sort_order, 
    "Кол-во коробов" DESC;
    """


}

# === ОТЧЕТЫ ДЛЯ СТРАНИЦЫ АВТООБНОВЛЕНИЯ - КЛИЕНТАМ ===
AUTO_REFRESH_CLIENTS = {

    'Выдача клиенту': """
select
	d.deliverynumber as "Номер заявки",
	d.debtorpartnername as "Грузополучатель",
	d.extrafield3 as "Заказ клиента",
	(COUNT(*) filter (
where
	td.sys_pickedbasequantity is not null)*100/COUNT(td.material_id)) || '%%' as "Процент",
    case
	when hd.isreadyforshipment = '1'
	then 'Готов к выдаче' 
	when (COUNT(*) filter (
where
	td.sys_pickedbasequantity is not null)/COUNT(td.material_id)) = '1'
	then 'Упаковывается'
	else 'Собирается'
	end as "Статус"
from
	hdr_deliveryrequest as d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
join hdr_delivery as hd on
	hd.purchasenumber = d.deliverynumber
--Проверки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype_id = '109'
and hd.taskpriority = '5000'
and d.isfinished is null
and d.transportnumber is null
and d.deliverydate::date >= CURRENT_DATE-10
group by 	
	d.deliverynumber,
	d.debtorpartnername,
	d.extrafield3,
	hd.isreadyforshipment
order by d.deliverynumber 
    """

}
	

# === ОТЧЕТЫ ДЛЯ СТРАНИЦЫ АВТООБНОВЛЕНИЯ - OUT ===
AUTO_REFRESH_OUT = {

    'Неотобранные артикулы с разбивкой на подтипы': """
        select
	d.deliverysubtype as "Подтип поставки",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE) as "Осталось арт. на сегодня",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+1) as "Осталось арт. на завтра",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+2) as "Осталось арт. на послезавтра",
	COUNT(td.material_id) filter (
where
	td.sys_pickedbasequantity is null and d.deliverydate::date >= CURRENT_DATE) as "Неотобранных арт. всего"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
--Проверка на вычерки и тип поставки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype is not null
group by d.deliverysubtype
    """,

    'Статистика по отобранным и неотобранным артикулам': """
with mh as (
	select count(hm.material_id) as x,
	count(distinct hm.row_id) as y
	from hdr_materialpicking hm
	where hm.finishdate::date = current_date
	)
select
	mh.x as "К-о отборов в операциях",
	mh.y as "К-во уникальных отобранных арт.",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE) as "Осталось арт. на сегодня",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+1) as "Осталось арт. на завтра",
	COUNT(*) filter (
where
	td.sys_pickedbasequantity is null
	and d.deliverydate::date = CURRENT_DATE+2) as "Осталось арт. на послезавтра",
	COUNT(td.material_id) filter (
where
	td.sys_pickedbasequantity is null and d.deliverydate::date >= CURRENT_DATE) as "Неотобранных арт. всего"
from
	hdr_deliveryrequest d
join tbl_deliveryrequestmaterials as td on
	td.transaction_id = d.transaction_id
	cross join mh
-- Проверка на вычерки
where  td.shortagereason_id is null
and d.deliverytype_id = 7
and d.deliverysubtype is not null
group by mh.x, mh.y
    """

}
