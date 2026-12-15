import calendar
import re

MONTHS_HY = {
    "ՀՈՒՆՎԱՐ": 1, "ՓԵՏՐՎԱՐ": 2, "ՄԱՐՏ": 3, "ԱՊՐԻԼ": 4, "ՄԱՅԻՍ": 5, "ՀՈՒՆԻՍ": 6,
    "ՀՈՒԼԻՍ": 7, "ՕԳՈՍՏՈՍ": 8, "ՍԵՊՏԵՄԲԵՐ": 9, "ՀՈԿՏԵՄԲԵՐ": 10, "ՆՈՅԵՄԲԵՐ": 11, "ԴԵԿՏԵՄԲԵՐ": 12,
    "ՀՈԻՆԻՍ": 6,
}
MONTHS_RU = [None, "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]

EXACT = {
    "ԱԱՀ դեբետային (փոխհատուցվող) գումարների միասնական հաշվին մուտքագրման դիմումների ստացման ամսաթվից մինչև դրանց միասնական հաշվին մուտքագրման միջին ժամանակահատվածը 2018 թվականի երրորդ եռամսյակում կազմել է 25,1 օրացուցային օր:": (
        "The average time from receipt of an application to credit a VAT debit (refundable) amount to its crediting to the unified account was 25.1 calendar days in Q3 2018.",
        "Средний срок от получения заявления на зачисление дебетовой (возмещаемой) суммы НДС до её зачисления на единый счёт в III квартале 2018 года составил 25,1 календарного дня."),
    "ԱԱՀ-ի և ակցիզային հարկի մասով ` միասնական հաշիվ վերադարձված գումարներ": (
        "VAT and excise tax amounts refunded from the unified account", "Суммы НДС и акцизного налога, возвращённые с единого счёта"),
    "ԱԱՀ-ի և ակցիզային հարկի մասով` միասնական հաշիվ վերադարձված գումարներ": (
        "VAT and excise tax amounts refunded from the unified account", "Суммы НДС и акцизного налога, возвращённые с единого счёта"),
    "ԱԱՀ-ի և ակցիզային հարկի մասով` միասնական հաշիվ վերադարձված գումարներ (հազ. դրամ)": (
        "VAT and excise tax amounts refunded from the unified account (thousand AMD)", "Суммы НДС и акцизного налога, возвращённые с единого счёта (тыс. драмов)"),
    "ԱԿ / ԴՍ (ակցիզային դրոշմանիշների և դրոշմապիտակների ստուգում)": (
        "Excise stamps and labels inspection", "Проверка акцизных марок и этикеток"),
    "Արձանագրված պարտավորության գումարը *": (
        "Recorded obligation amount *", "Сумма зафиксированного обязательства *"),
    "Բնապահպանական հարկեր՝ ըստ բնապահպանական հարկի և բնօգտագործման վճարների միասնական հարկային հաշվարկների": (
        "Environmental taxes under unified calculations of environmental tax and natural resource use fees",
        "Экологические налоги по единым налоговым расчётам экологического налога и платы за пользование природными ресурсами"),
    "Գործունեության ժամկետի ավարտ`25.11.2017": (
        "End of activity period: 25.11.2017", "Окончание срока деятельности: 25.11.2017"),
    "Գտնվելու կամ գործունեություն իրականացնելու վայրը": (
        "Place of residence or business activity", "Место нахождения или осуществления деятельности"),
    "Գտնվելու կան գործունեություն իրականացնելու վայրը": (
        "Place of residence or business activity", "Место нахождения или осуществления деятельности"),
    "Էլեկտրոնային եղանակով ներկայացված հաշվետվությունների քանակ": (
        "Number of reports filed electronically", "Количество отчётов, поданных в электронной форме"),
    "Էլեկտրոնային հաշվետվություններ ներկայացնողների վերաբերյալ 2018թ. 3-րդ եռամսյակ": (
        "Electronic report filers, Q3 2018", "Подающие отчётность в электронной форме, III квартал 2018 года"),
    "Ըմդամենը` մաքսային արժեքը /հազ. դրամ/": (
        "Total customs value (thousand AMD)", "Общая таможенная стоимость (тыс. драмов)"),
    "Ընդամենը` մաքսային արժեքը /հազ. դրամ/": (
        "Total customs value (thousand AMD)", "Общая таможенная стоимость (тыс. драмов)"),
    "Ընդամենը հաշվետվություններ ներկայացնողների քանակ": (
        "Total number of report filers", "Общее количество подающих отчётность"),
    "Ընդամենը հսկողական միջոցառումներն՝ ըստ հարկ վճարողների խմբերի": (
        "Total control measures by taxpayer group", "Всего контрольных мероприятий по группам налогоплательщиков"),
    "Ընդամենը ներկայացված հաշվետվությունների քանակ": (
        "Total number of reports filed", "Общее количество поданных отчётов"),
    "Իրավաբանական անձի անվանումը կամ անհատ ձեռնարկատիրոջ, նոտարի անունը, ազգանունը": (
        "Legal entity name or individual entrepreneur's/notary's given name and surname",
        "Название юридического лица или имя и фамилия индивидуального предпринимателя/нотариуса"),
    "Կազմակերպության անվանումը կամ անհատ ձեռնարկատիրոջ, նոտարի անունը, ազգանունը": (
        "Organization name or individual entrepreneur's/notary's given name and surname",
        "Название организации или имя и фамилия индивидуального предпринимателя/нотариуса"),
    "Խախտում արձանագրած հսկողական միջոցառումների քանակը": (
        "Number of control measures recording a violation", "Количество контрольных мероприятий с зафиксированным нарушением"),
    "Ծանոթություն` ցանկում ներառված են առևտրային կազմակերպությունները և անհատ ձեռնարկատերերը": (
        "Note: the list includes commercial organizations and individual entrepreneurs",
        "Примечание: в список включены коммерческие организации и индивидуальные предприниматели"),
    "Հաշվարկը (ճշգրտված հաշվարկը), հայտարարագիրը (ճշգրտված հայտարարագիրը) ներկայացնելու ամսաթիվը (ամսաթվերը)": (
        "Date(s) of filing the calculation (adjusted calculation) or declaration (adjusted declaration)",
        "Дата(ы) подачи расчёта (уточнённого расчёта) или декларации (уточнённой декларации)"),
    "Հաշվետու տարում միասնական հաշվին վերադրարձված": (
        "Refunded to the unified account in the reporting year", "Возвращено на единый счёт в отчётном году"),
    "Հաշվետու տարում միասնական հաշվից և գանձապետական այլ հաշիվներից մարված (վճարված), ինչպես նաև մաքսային մարմնում վճարված (ներառյալ տույժերը և տուգանքները)": (
        "Paid in the reporting year from the unified and other treasury accounts and at customs, including fines and penalties",
        "Уплачено в отчётном году с единого и других казначейских счетов и на таможне, включая штрафы и пени"),
    "Հաշվետու տարում վճարված գումարը (ներառյալ տույժերը և տուգանքները)": (
        "Amount paid in the reporting year, including fines and penalties", "Сумма, уплаченная в отчётном году, включая штрафы и пени"),
    "Հաշվետու տարվա համար հարկային հաշվարկով (հայտարարագրով) հաշվարկված": (
        "Assessed by tax calculation (declaration) for the reporting year", "Начислено налоговым расчётом (декларацией) за отчётный год"),
    "Հաշվետվություններ ներկայացնողների քանակ": (
        "Number of report filers", "Количество подающих отчётность"),
    "Հավելված N 3 ՀՀ կառավարության 2018 թվականի հունիսի 8-ի N 666-Ն որոշման": (
        "Annex 3 to RA Government Decision No. 666-N of 8 June 2018", "Приложение № 3 к постановлению Правительства РА № 666-Н от 8 июня 2018 года"),
    "Հարկ վճարողի հաշվառման համարը (ՀՎՀՀ-ն)": ("Taxpayer identification number (TIN)", "Идентификационный номер налогоплательщика (ИНН)"),
    "Հարկ վճարողի հաշվառման համարը(ՀՎՀՀ-ն)": ("Taxpayer identification number (TIN)", "Идентификационный номер налогоплательщика (ИНН)"),
    "Հարկ վճարողի հաշվառման համարը(ՀՎՀՀ-ն)/": ("Taxpayer identification number (TIN)", "Идентификационный номер налогоплательщика (ИНН)"),
    "Հարկ վճարողների տեղեկատվական ցանկեր": ("Taxpayer information lists", "Информационные списки налогоплательщиков"),
    "Հարկ վճարողների տեղեկատվական ցանկերի արխիվ": ("Archive of taxpayer information lists", "Архив информационных списков налогоплательщиков"),
    "Հարկային մարմնի կողմից հաշվառումից հանման ենթակա հարկ վճարողների ցանկեր": (
        "Lists of taxpayers subject to deregistration by the tax authority", "Списки налогоплательщиков, подлежащих снятию с учёта налоговым органом"),
    "Հարկային մարմնի կողմից հաշվառումից հանման ենթակա՝ ՀՀ հարկային օրենսգրքի 380.1-ին և 381-րդ հոդվածների պահանջները չբավարարող հսկիչ դրամարկղային մեքենաներ": (
        "Cash registers subject to deregistration for non-compliance with Articles 380.1 and 381 of the RA Tax Code",
        "Контрольно-кассовые машины, подлежащие снятию с учёта из-за несоответствия статьям 380.1 и 381 Налогового кодекса РА"),
    "ՄՍ (մասնակի ստուգում՝ վերոնշյալ մեկից ավելի հարցերի միաժամանակյա ստուգում)": (
        "Partial inspection: simultaneous inspection of more than one of the above issues",
        "Частичная проверка: одновременная проверка нескольких из перечисленных вопросов"),
    "Ներկայացված հաշվետվությունների քանակ": ("Number of reports filed", "Количество поданных отчётов"),
    "Շրջանառության և արտոնագրային հարկ վճարողներ, ընտանեկան ձեռնարկատիրության սուբյեկտներ, ինքնուրույն հարկ վճարողներ": (
        "Turnover and license tax payers, family enterprise entities and independent taxpayers",
        "Плательщики налога с оборота и лицензионного налога, субъекты семейного предпринимательства и самостоятельные налогоплательщики"),
    "Որպես հարկային գործակալ ոչ ռեզիդենտ շահութահարկ վճարողներին վճարված եկամուտներից հաշվարկված, պահված և պետական բյուջե վճարված շահութահարկ": (
        "Profit tax calculated and withheld by a tax agent from income paid to non-resident taxpayers and paid to the state budget",
        "Налог на прибыль, начисленный и удержанный налоговым агентом из доходов нерезидентов и уплаченный в государственный бюджет"),
    "Ուսումնասիրության արդյունքը (խախտման հայտնաբերում)": ("Study result (violation detected)", "Результат исследования (выявлено нарушение)"),
    "ՉԱ (չգրանցված աշխատողների ստուգում)": ("Inspection for unregistered employees", "Проверка незарегистрированных работников"),
    "ՊԵՏԱԿԱՆ ԵԿԱՄՈՒՏՆԵՐԻ ԿՈՄԻՏԵԻ ԿՈՂՄԻՑ ՆԵՐԿԱՅԱՑՎՈՂ ՀՐԱՊԱՐԱԿԱՅԻՆ ՀԱՇՎԵՏՎՈՒԹՅԱՆ ՁԵՎԸ": (
        "Public reporting form submitted by the State Revenue Committee", "Форма публичной отчётности, представляемая Комитетом государственных доходов"),
    "Պետական եկամուտների կոմիտեի կողմից ներկայացվող հրապարակային հաշվետվության ձևը": (
        "Public reporting form submitted by the State Revenue Committee", "Форма публичной отчётности, представляемая Комитетом государственных доходов"),
    "Պետական ոչ առևտրային կազմակերպություն (ՊՈԱԿ)": (
        "State non-commercial organization (SNCO)", "Государственная некоммерческая организация (ГНКО)"),
    "Ջրօգտագործման թույլտվության տրամադրման պետական տուրք": (
        "State duty for issuance of a water use permit", "Государственная пошлина за выдачу разрешения на водопользование"),
    "Ստուգման ակտի (ակտերի) (ուսումնասիրության արձանագրության) ամսաթիվը (ամսաթվերը)": (
        "Date(s) of the inspection act(s) or study report", "Дата(ы) акта(ов) проверки или протокола исследования"),
    "Ստուգման ակտի (ակտերի) (ուսումնասիրության արձանագրության) համարը (համարները)": (
        "Number(s) of the inspection act(s) or study report", "Номер(а) акта(ов) проверки или протокола исследования"),
    "Ստուգման ակտով (ակտերով) (ուսումնասիրության արձանագրությամբ) հաշվարկված (ներառյալ տույժերը և տուգանքները)": (
        "Assessed by inspection act(s) or study report, including fines and penalties",
        "Начислено актом(ами) проверки или протоколом исследования, включая штрафы и пени"),
    "Ստուգման արդյունքը (խախտման հայտնաբերում)": ("Inspection result (violation detected)", "Результат проверки (выявлено нарушение)"),
    "Վարչական ակտի ամսաթիվը": ("Administrative act date", "Дата административного акта"),
    "Ցանկ՝ միկրոձեռնարկատիրության սուբյեկտ համարվելու վերաբերյալ հայտարարություն ներկայացրած հարկ վճարողների": (
        "Taxpayers that filed a declaration to qualify as a microenterprise", "Налогоплательщики, подавшие заявление о признании субъектом микропредпринимательства"),
    "Ցանկում չեն ներառվել Հայաստանի Հանրապետության պետական մարմինները և համայնքային կառավարչական հիմնարկները": (
        "RA state bodies and municipal administrative institutions are excluded from the list",
        "Государственные органы РА и муниципальные административные учреждения не включены в список"),
    "Օտարերկրյա իրավաբանական անձի մասնաճյուղ": ("Branch of a foreign legal entity", "Филиал иностранного юридического лица"),
    "առանց լիցենզիայի (թույլտվության, ծանուցման) այդպիսին հանդիսացող գործունեություն իրականացնելու հայտնաբերմանն ուղղված օպերատիվ հետախուզական միջոցառում": (
        "Operational investigative measure to detect activity requiring a licence, permit or notification conducted without one",
        "Оперативно-розыскное мероприятие по выявлению деятельности, требующей лицензии, разрешения или уведомления, без такового"),
    "կազմ.իրավ.ձևը չհամապ.": ("Non-conforming organizational-legal form", "Несоответствующая организационно-правовая форма"),
    "էլեկտրոնային եղանակով հաշվետվություններ ներկայացնողների կողմից վճարված հարկեր /մլն.դրամ/": (
        "Taxes paid by electronic report filers (million AMD)", "Налоги, уплаченные подающими отчётность в электронной форме (млн драмов)"),
    "էլեկտրոնային եղանակով հաշվետվություններ ներկայացնողների քանակ": (
        "Number of electronic report filers", "Количество подающих отчётность в электронной форме"),
    "հարկային մարմնի կողմից հավաքագրվածը": ("Collected by the tax authority", "Собрано налоговым органом"),
    "հարկային մարմնի կողմից հավաքագրվածը *": ("Collected by the tax authority *", "Собрано налоговым органом *"),
    "հարկային մարմնի կողմից հավաքագրվածը*": ("Collected by the tax authority*", "Собрано налоговым органом*"),
    "մաքսային մարմնի կողմից հավաքագրվածը": ("Collected by the customs authority", "Собрано таможенным органом"),
    "պետական բյուջեի եկամուտներ հարկային մարմնի մասով": (
        "State budget revenue administered by the tax authority", "Доходы государственного бюджета по налоговому органу"),
    "պետական բյուջեի եկամուտներ մաքսային մարմնի մասով": (
        "State budget revenue administered by the customs authority", "Доходы государственного бюджета по таможенному органу"),
    "Ազնիվ, գունավոր, սև և հազվագյուտ մետաղների յուրաքանչյուր հանքավայրի օգտագործման (շահագործման) թույլտվության տրամադրման համար պետական տուրք": (
        "State duty for granting a permit to use (operate) each deposit of precious, non-ferrous, ferrous and rare metals",
        "Государственная пошлина за выдачу разрешения на пользование (разработку) каждого месторождения драгоценных, цветных, чёрных и редких металлов"),
    "Դադարեցված: ՀՀ ՏԿԵ նախարարի 19.12. 2019թ. թիվ 711-Ա հրաման": (
        "Suspended: Order No. 711-A of the RA Minister of Territorial Administration and Infrastructure dated 19.12.2019",
        "Приостановлено: приказ Министра территориального управления и инфраструктуры РА № 711-А от 19.12.2019"),
    "ԵԱՏՄ անդամ չհամարվող երկրներից ներմուծված ապրանքների համար բնապահպանական հարկեր՝ ըստ ներկայացված մաքսային հայտարարագրերի": (
        "Environmental taxes on goods imported from non-EAEU countries under the submitted customs declarations",
        "Экологические налоги на товары, импортированные из стран — нечленов ЕАЭС, по представленным таможенным декларациям"),
    "ԵԱՏՄ երկրներից ներմուծված ապրանքների համար բնապահպանական հարկեր՝ ըստ ներկայացված ներմուծման հարկային հայտարարագրերի": (
        "Environmental taxes on goods imported from EAEU countries under the submitted import tax declarations",
        "Экологические налоги на товары, импортированные из стран ЕАЭС, по представленным импортным налоговым декларациям"),
    "Լիցենզիայի տրման ամսաթիվ` 06.06.2013, վայրը` ՀՀ Լոռու մարզի Քարաբերդի ոսկու հանքավայրի թ.թ. 1 և 3 հանքային մարմիններ, 06.06.2024թ լիցենզիայի գործողության ժամկետը ավարտվել է": (
        "Licence issued on 06.06.2013; location: ore bodies 1 and 3 of the Karaberd gold deposit, Lori Province, RA; the licence expired on 06.06.2024",
        "Лицензия выдана 06.06.2013; место: рудные тела 1 и 3 Карабердского золотого месторождения в Лорийской области РА; срок действия лицензии истёк 06.06.2024"),
    "ՀՀ ՏԿԵ նախարարի 19.12. 2019թ. թիվ 711-Ա հրամանի հիման վրա լիցենզիան դադարեցվել է: Հրամանը վիճարկվում է դատարանում:": (
        "The licence was suspended pursuant to Order No. 711-A of the RA Minister of Territorial Administration and Infrastructure dated 19.12.2019; the order is being challenged in court",
        "Лицензия приостановлена приказом Министра территориального управления и инфраструктуры РА № 711-А от 19.12.2019; приказ оспаривается в суде"),
    "ՀՀ հարկային օրենսգրքով սահմանված պահանջները չբավարարող ուղեկցող փաստաթղթով կամ առանց ուղեկցող փաստաթղթի ապրանքների մատակարարման կամ տեղափոխության հայտնաբերմանն ուղղված օպերատիվ հետախուզական միջոցառում": (
        "Operational investigative measure to detect the supply or movement of goods with an accompanying document that does not meet RA Tax Code requirements or without such a document",
        "Оперативно-розыскное мероприятие по выявлению поставки или перемещения товаров с сопроводительным документом, не соответствующим требованиям Налогового кодекса РА, или без такого документа"),
    "դադարեցվել է ՀՀ ՏԿԵ նախարարի 31.07.2020թ. N 1033-Ա հրամանի համաձայն": (
        "Terminated in accordance with Order No. 1033-A of the RA Minister of Territorial Administration and Infrastructure dated 31.07.2020",
        "Прекращено в соответствии с приказом Министра территориального управления и инфраструктуры РА № 1033-А от 31.07.2020"),
}


# Column headers and organizational-legal forms of the registry attachment lists.
EXACT.update({
    "Հարկ վճարող": ("Taxpayer", "Налогоплательщик"),
    "ՀԴՄ-ի գրանցման համար": ("Cash register registration number", "Регистрационный номер ККМ"),
    "ՀԴՄ-ի գործարանային համար": ("Cash register factory number", "Заводской номер ККМ"),
    "ՀԴՄ մոդել": ("Cash register model", "Модель ККМ"),
    "Գրանցման (հաշվառման) ամսաթիվ": ("Registration (record) date", "Дата регистрации (учёта)"),
    "Գրանցման (հաշվառման) համար": ("Registration (record) number", "Номер регистрации (учёта)"),
    "Կազմակերպության անվանումը կամ անհատ ձեռնարկատիրոջ անունը, ազգանունը": ("Name of the organization or first and last name of the individual entrepreneur", "Наименование организации или имя и фамилия индивидуального предпринимателя"),
    "Պետական գրանցման (հաշվառման) համարը": ("State registration (record) number", "Номер государственной регистрации (учёта)"),
    "Գտնվելու կամ բնակության վայրը": ("Location or place of residence", "Место нахождения или жительства"),
    "Հարկման համակարգի վերաբերյալ` հարկման ռեժիմներում առկա տեղեկատվություն": ("Taxation system: information recorded in the taxation regimes", "Система налогообложения: сведения из режимов налогообложения"),
    "Միկրոձեռնարկատիրության սուբյեկտ համարվելու սկիզբ": ("Start of microenterprise status", "Начало статуса субъекта микропредпринимательства"),
    "Միկրոձեռնարկատիրության սուբյեկտ համարվելու ավարտ": ("End of microenterprise status", "Окончание статуса субъекта микропредпринимательства"),
    "Միկրոձեռնարկատիրության սկիզբ": ("Start of microenterprise status", "Начало статуса субъекта микропредпринимательства"),
    "Միկրոձեռնարկատիրության ավարտ": ("End of microenterprise status", "Окончание статуса субъекта микропредпринимательства"),
    "ԼՈՒԾԱՐՎԱԾ (ՊԵՏԱԿԱՆ ՀԱՇՎԱՌՈՒՄԻՑ ՀԱՆՎԱԾ) ՀԱՐԿ ՎՃԱՐՈՂՆԵՐԻ": ("Liquidated (removed from state registration) taxpayers", "Ликвидированные (снятые с государственного учёта) налогоплательщики"),
    "Անհատական (ընտանեկան) ձեռնարկություն": ("Individual (family) enterprise", "Индивидуальное (семейное) предприятие"),
    "Հասարակական կազմակերպություն (ՀԿ)": ("Non-governmental organization (NGO)", "Общественная организация (ОО)"),
    "Սպառողական կոպերատիվ": ("Consumer cooperative", "Потребительский кооператив"),
    "Արհեստակցական կազմակերպություն": ("Trade union organization", "Профсоюзная организация"),
    "ՓԲԸ `դուստր տնտեսական": ("Closed joint-stock company, subsidiary company", "Закрытое акционерное общество, дочернее хозяйственное общество"),
    "Արհեստակցական կազմակերպությունների միություն": ("Union of trade union organizations", "Объединение профсоюзных организаций"),
    "Պետական ոչ առևտրային կազմակերպություն": ("State non-commercial organization", "Государственная некоммерческая организация"),
    "Լիակատար ընկերակցություն (ԼԸ)": ("General partnership (GP)", "Полное товарищество (ПТ)"),
    "Օրենքով նախատեսված այլ ձևեր (ԱՈԱԿ)": ("Other forms provided by law (other non-commercial organization)", "Иные формы, предусмотренные законом (иная некоммерческая организация)"),
    "Այլ տիպի ոչ առևտրային կոպերատիվ": ("Non-commercial cooperative of another type", "Некоммерческий кооператив иного типа"),
    "Համայնքային ոչ առևտրային կազմակերպություն (ՀՈԱԿ)": ("Community non-commercial organization (CNCO)", "Общинная некоммерческая организация (ОНКО)"),
    "Համատիրություն": ("Condominium", "Кондоминиум"),
    "Օրենքով նախատեսված այլ ձև": ("Other form provided by law", "Иная форма, предусмотренная законом"),
    "Ջրօգտագործողների ընկերություն (ՋՕԸ)": ("Water users' association (WUA)", "Общество водопользователей"),
    "Իրավաբանական անձանց միություն": ("Union of legal entities", "Объединение юридических лиц"),
    "Կրոնական կազմակերպություն": ("Religious organization", "Религиозная организация"),
    "Դուստր ձեռնարկություն": ("Subsidiary enterprise", "Дочернее предприятие"),
    "Պետական (իշխանության տեղական մարմնի) ձեռնարկություն": ("State (local government body) enterprise", "Государственное предприятие (местного органа власти)"),
    "Գյուղատնտեսության ոլորտում աշխատող": ("Working in agriculture", "Работающий в сфере сельского хозяйства"),
    "Ջրօգտագործողների միություն (ՋՕՄ)": ("Union of water users", "Союз водопользователей"),
    "Ակտիվների համախումբ": ("Pool of assets", "Совокупность активов"),
    "Բարեգործական կազմակերպություն": ("Charitable organization", "Благотворительная организация"),
    "Ազգային ֆեդերացիա (ԱՖ)": ("National federation (NF)", "Национальная федерация (НФ)"),
    "Գյուղատնտեսական կոոպերատիվ": ("Agricultural cooperative", "Сельскохозяйственный кооператив"),
    "Արտոնագրային վճարող": ("Patent fee payer", "Плательщик патентного платежа"),
    "ԼՊԸ` դուստր տնտեսական": ("Additional liability company, subsidiary company", "Общество с дополнительной ответственностью, дочернее хозяйственное общество"),
    "Վստահության վրա հիմնված (կոմանդիտային) ընկերակցություն (ԿԸ)": ("Limited partnership (LP)", "Товарищество на вере (коммандитное товарищество)"),
    "ՀՀ իրավաբանական անձի ներկայացուցչություն": ("Representative office of an RA legal entity", "Представительство юридического лица РА"),
    "Կուսակցություն": ("Political party", "Политическая партия"),
    "Փակ բաժնետիրական ընկերություն": ("Closed joint-stock company", "Закрытое акционерное общество"),
    "Արտադրական կոպերատիվ": ("Production cooperative", "Производственный кооператив"),
    "ՀԾՀ չունեցող օտարերկրյա քաղաքացի": ("Foreign citizen without a public services number", "Иностранный гражданин без номера публичных услуг"),
})

ARMENIAN = re.compile(r"[\u0531-\u058f\ufb13-\ufb17]")
YEAR = re.compile(r"(?:19|20)\d{2}")
DATE = r"(\d{2}\.\d{2}\.\s*(?:19|20)\d{2})"
QUARTER = re.compile(r"((?:19|20)\d{2})թ-ի ([1-4])-(?:ին|րդ) եռամսյակում")
MONTHS_GENITIVE = {name.lower() + "ի": number for name, number in MONTHS_HY.items()}
LONG_DATE = rf"((?:19|20)\d{{2}})\s*(?:թ\.|թվականի)\s+({'|'.join(MONTHS_GENITIVE)})\s+(\d{{1,2}})-ի"
MINISTER = r"ՀՀ (?:ՏԿԵ|տարածքային կառավարման և ենթակառուցվածքների) նախարարի"
TERMINATION_ORDER = re.compile(rf"{DATE}թ?\.?(?:-ի)?\s+(?:N\s*|թիվ\s+)?(\d+)-Ա\s+հրաման(?:ով|ի համաձայն)")
TERMINATION_WORDING = (
    MINISTER,
    r"Ընդեր?քօգտագործման իրավունքը դադարեցվել է",
    r"ընդերքօգտագործման իրավունքը համարվել է դադարեցված",
)


def compact_date(value: str) -> str:
    return re.sub(r"\s+", "", value)


def subsoil_termination(text: str):
    """Translate a termination note clause by clause; an unrecognized clause makes the whole note untranslatable here."""
    order = TERMINATION_ORDER.search(text)
    if not order:
        return None
    rest = text[:order.start()] + " " + text[order.end():]

    def take(pattern: str):
        nonlocal rest
        match = re.search(pattern, rest)
        if match:
            rest = rest[:match.start()] + " " + rest[match.end():]
        return match

    order_date, order_no = compact_date(order.group(1)), order.group(2)
    en = f"Subsoil use right terminated by Order No. {order_no}-A of the RA Minister of Territorial Administration and Infrastructure dated {order_date}"
    ru = f"Право недропользования прекращено приказом Министра территориального управления и инфраструктуры РА № {order_no}-А от {order_date}"
    if take(r"Հրամանը (?:վիճարկվում|բողոքարկվում) է դատարանում"):
        en += "; the order is being challenged in court"
        ru += "; приказ оспаривается в суде"
    overpayment = take(rf"Գերավճար՝ ([\d,]+) դրամ \({DATE}թ\.?( դրությամբ)?\s*\)")
    if overpayment:
        amount, date = overpayment.group(1), compact_date(overpayment.group(2))
        en += f"; overpayment: AMD {amount} ({'as of ' if overpayment.group(3) else ''}{date})"
        ru += f"; переплата: {amount} драмов ({'по состоянию на ' if overpayment.group(3) else ''}{date})"
    effective = take(rf"{DATE}թ\.?-ից")
    if effective:
        en += f"; effective from {compact_date(effective.group(1))}"
        ru += f"; действует с {compact_date(effective.group(1))}"
    bankrupt = take(rf"Սնանկ(?:\s*\({DATE}\s*\))?")
    if bankrupt:
        date = f" ({compact_date(bankrupt.group(1))})" if bankrupt.group(1) else ""
        en += f"; bankrupt{date}"
        ru += f"; банкрот{date}"
    for wording in TERMINATION_WORDING:
        take(wording)
    if ARMENIAN.search(rest) or re.search(r"\d", rest):
        return None
    return {"en": en, "ru": ru}


def subsoil_annulment(text: str):
    """Translate a note on a termination order annulled by the Cassation Court; every number and date comes from the text."""
    court = re.search(rf"ՀՀ վճռաբեկ դատարանի {DATE}թ\.? որոշմամբ անվավեր է ճանաչվել", text)
    orders = re.findall(rf"{LONG_DATE}\s+թիվ\s+(\d+)-Ա\s+հրաման(ի|ը)", text)
    basis = [order for order in orders if order[4] == "ի"]
    annulled = [order for order in orders if order[4] == "ը"]
    if not court or len(basis) != 1 or len(annulled) != 1 or "իրավունքը դադարեցնելու մասին" not in text:
        return None

    def long_date(order) -> str:
        return f"{int(order[2])} {calendar.month_name[MONTHS_GENITIVE[order[1]]]} {order[0]}"

    def short_date(order) -> str:
        return f"{int(order[2]):02d}.{MONTHS_GENITIVE[order[1]]:02d}.{order[0]}"

    court_date = compact_date(court.group(1))
    return {"en": f"By RA Cassation Court decision of {court_date}, Order No. {annulled[0][3]}-A of {long_date(annulled[0])} terminating the subsoil use right "
                  f"was declared invalid in accordance with Order No. {basis[0][3]}-A of {long_date(basis[0])}.",
            "ru": f"Решением Кассационного суда РА от {court_date} приказ № {annulled[0][3]}-А от {short_date(annulled[0])} о прекращении права недропользования "
                  f"признан недействительным в соответствии с приказом № {basis[0][3]}-А от {short_date(basis[0])}."}


def period_title(year: str, month: int | None = None) -> tuple[str, str]:
    if month:
        return f"January–{calendar.month_name[month]} {year}", f"январь–{MONTHS_RU[month]} {year} года"
    return f"tax year {year}", f"налоговый год {year}"


def structured_text_translation(text: str):
    if text in EXACT:
        return {"en": EXACT[text][0], "ru": EXACT[text][1]}
    quarter_sheet = re.fullmatch(r"((?:19|20)\d{2})_([1-4])\s*Եռ\.?", text)
    if quarter_sheet:
        # Worksheet names such as "2025_4Եռ" (Եռ = եռամսյակ, quarter).
        return {"en": f"{quarter_sheet.group(1)} Q{quarter_sheet.group(2)}", "ru": f"{quarter_sheet.group(1)}, {quarter_sheet.group(2)} кв."}
    microenterprise = re.fullmatch(
        r"Ցանկ ((?:19|20)\d{2}) թվականի համար միկրոձեռնարկատիրության սուբյեկտ համարվելու վերաբերյալ հայտարարություն ներկայացրած հարկ վճարողների", text)
    if microenterprise:
        # The title printed inside the worksheet; the file title with "Ցանկ՝" is translated from the file metadata.
        return {"en": f"List of taxpayers that filed a declaration to be treated as a microenterprise entity for {microenterprise.group(1)}",
                "ru": f"Список налогоплательщиков, подавших заявление о признании субъектом микропредпринимательства на {microenterprise.group(1)} год"}
    # A worksheet prints "Ցանկ" in one cell and the rest of the title in the next, so the title also occurs without it.
    # The source spells the first letter of "հարկային" with a Latin h in some titles.
    deregistration = re.match(r"(Ցանկ՝?\s*)?[hհՀ]արկային մարմնի կողմից հաշվառումից հանման ենթակա՝", text)
    if deregistration and text.endswith(("մեքենաների", "հարկ վճարողների")):
        listed = bool(deregistration.group(1))
        if "հսկիչ դրամարկղային մեքենաների" in text:
            en = "subject to deregistration by the tax authority for non-compliance with Articles 380.1 and 381 of the RA Tax Code"
            ru = "снятию с учёта налоговым органом из-за несоответствия статьям 380.1 и 381 Налогового кодекса РА"
            return {"en": f"{'List of cash registers' if listed else 'Cash registers'} {en}",
                    "ru": f"{'Список контрольно-кассовых машин, подлежащих' if listed else 'Контрольно-кассовые машины, подлежащие'} {ru}"}
        reasons = (
            ("պետական ռեգիստրի", "registered with the tax authority but lacking state registration with the State Register Agency of Legal Entities of the RA Ministry of Justice",
             "состоящие на учёте в налоговом органе, но не имеющие государственной регистрации в Агентстве государственного регистра юридических лиц Минюста РА"),
            ("կենտրոնական բանկի", "registered with the tax authority but lacking state registration with the Central Bank of the RA",
             "состоящие на учёте в налоговом органе, но не имеющие государственной регистрации в Центральном банке РА"),
            ("քաղաքացիական օրենսգրքի 5-րդ գլխով", "not conforming to the organizational-legal forms provided by Chapter 5 of the RA Civil Code",
             "не соответствующие организационно-правовым формам, предусмотренным главой 5 Гражданского кодекса РА"),
        )
        for marker, en, ru in reasons:
            if marker in text:
                return {"en": f"{'List of taxpayers' if listed else 'Taxpayers'} subject to deregistration by the tax authority: {en}",
                        "ru": (f"{'Список налогоплательщиков, подлежащих' if listed else 'Налогоплательщики, подлежащие'} "
                               f"снятию с учёта налоговым органом: {ru}")}
    if text.startswith(("ՏԱՐՎԱ ԸՆԹԱՑՔՈՒՄ ՎՃԱՐՎԱԾ", "ԸՆԹԱՑՔՈՒՄ ՎՃԱՐՎԱԾ")):
        return {"en": "Taxes and payments paid during the reporting period", "ru": "Налоги и платежи, уплаченные за отчётный период"}
    date_match = re.fullmatch(
        r"(\d{2}\.\d{2}\.(?:19|20)\d{2})թ\. դրությամբ հարկ վճարողների կողմից ՀՀ պետական բյուջե վճարված հարկերի և վճարների ընդհանուր գումարը \(հազ\. դրամ\)", text)
    if date_match:
        date = date_match.group(1)
        return {"en": f"Total taxes and payments paid by taxpayers to the RA state budget as of {date} (thousand AMD)",
                "ru": f"Общая сумма налогов и платежей, уплаченных налогоплательщиками в государственный бюджет РА по состоянию на {date} (тыс. драмов)"}
    year_match = YEAR.search(text)
    year = year_match.group() if year_match else None
    if "ԱՌԱՋԻՆ 1000 ԽՈՇՈՐ ՀԱՐԿ ՎՃԱՐՈՂՆԵՐԻ" in text and year:
        months = [number for name, number in MONTHS_HY.items() if name in text]
        month = max(months) if months else None
        en_period, ru_period = period_title(year, month)
        return {"en": f"First 1000 major taxpayers and taxes paid by them: {en_period}",
                "ru": f"Первые 1000 крупнейших налогоплательщиков и уплаченные ими налоги: {ru_period}"}
    if text.startswith(("ՀՀ ՊԵԿ խոշոր և միջին", "ՑԱՆԿ ՀՀ ԿԱ ՊԵԿ")) and year:
        return {"en": f"Taxpayers registered with or serviced by the SRC large and medium taxpayer tax inspectorate in {year}",
                "ru": f"Налогоплательщики, учтённые или обслуживаемые налоговой инспекцией крупных и средних налогоплательщиков КГД в {year} году"}
    if text.startswith("ՑԱՆԿ") and year:
        if "10 միլիոն" in text:
            return {"en": f"List of commercial tax agents paying AMD 10 million or more in personal income tax to the RA state budget for {year}",
                    "ru": f"Список коммерческих налоговых агентов, уплативших НДФЛ в размере 10 млн драмов и более в госбюджет РА за {year} год"}
        if "50 միլիոն" in text:
            return {"en": f"List of taxpayers paying AMD 50 million or more in profit tax to the RA state budget for {year}",
                    "ru": f"Список налогоплательщиков, уплативших налог на прибыль в размере 50 млн драмов и более в госбюджет РА за {year} год"}
        if "ապառք" in text:
            threshold = " of AMD 1 million or more" if "1մլն" in text else ""
            threshold_ru = " в размере 1 млн драмов и более" if "1մլն" in text else ""
            return {"en": f"List of taxpayers with accumulated tax arrears{threshold} for {year}",
                    "ru": f"Список налогоплательщиков с накопленной налоговой задолженностью{threshold_ru} за {year} год"}
    quarter = QUARTER.search(text)
    if text.startswith("ՏԵՂԵԿԱՆՔ") and "թեմատիկ ստուգումների" in text and quarter:
        return {"en": f"Information note on thematic inspections, studies and operational investigative measures completed in Q{quarter.group(2)} {quarter.group(1)}",
                "ru": f"Справка о тематических проверках, исследованиях и оперативно-розыскных мероприятиях, завершённых в {quarter.group(2)} квартале {quarter.group(1)} года"}
    if text.startswith("ՑԱՆԿ") and "հարկային մարմնի կողմից" in text and quarter:
        types = [
            ("ՀԴՄ", "cash register inspections", "проверок ККМ"),
            ("ակցիզային դրոշմանիշների", "excise stamp and label inspections", "проверок акцизных марок и этикеток"),
            ("առանց լիցենզիայի", "operational measures to detect unlicensed activity", "ОРМ по выявлению нелицензионной деятельности"),
            ("ելակետային տվյալների", "baseline data verification inspections", "проверок достоверности исходных данных"),
            ("հսկիչ գնման", "controlled purchase studies", "исследований контрольных закупок"),
            ("մասնակի", "partial inspections covering multiple issues", "частичных проверок нескольких вопросов"),
            ("չափագրման", "measurement studies", "обмерных исследований"),
            ("չգրանցված աշխատողների", "inspections to detect unregistered employees", "проверок по выявлению незарегистрированных работников"),
            ("ՀՀ հարկային օրենսգրքով", "operational measures concerning non-compliant or missing goods accompanying documents", "ОРМ по выявлению товаров с несоответствующими сопроводительными документами или без них"),
        ]
        selected = next(((en, ru) for marker, en, ru in types if marker in text), None)
        if selected:
            return {"en": f"List of {selected[0]} completed by the tax authority in Q{quarter.group(2)} {quarter.group(1)}",
                    "ru": f"Список {selected[1]}, завершённых налоговым органом в {quarter.group(2)} квартале {quarter.group(1)} года"}
    deadline = re.fullmatch(rf"Ընկերության տարեկան պետական տուրքի վճարման ժամկետ(?:ն է)?[՝:\s]*{DATE}թ?\.?", text)
    if deadline:
        date = compact_date(deadline.group(1))
        return {"en": f"Deadline for payment of the company's annual state duty: {date}",
                "ru": f"Срок уплаты годовой государственной пошлины компании: {date}"}
    if "օգտագործման իրավունք" in text and "անվավեր" in text:
        return subsoil_annulment(text)
    if "օգտագործման իրավունք" in text and "դադարեց" in text:
        return subsoil_termination(text)
    methodology = re.fullmatch(
        rf"Տվյալների հաշվարկման մեթոդաբանությունը սահմանված է ՀՀ կառավարության {DATE} թվականի N\s*(\d+)-Ն որոշմամբ"
        rf"(?:\s*\(փոփոխված[`՝]\s*{DATE}թ-ի N\s*(\d+)-Ն\))?", text)
    if methodology:
        date, number, amended_date, amended_number = methodology.groups()
        amended = f" (as amended by Decision No. {amended_number}-N of {compact_date(amended_date)})" if amended_number else ""
        amended_ru = f" (с изменениями постановления № {amended_number}-Н от {compact_date(amended_date)})" if amended_number else ""
        return {"en": f"Data calculation methodology established by RA Government Decision No. {number}-N of {compact_date(date)}{amended}",
                "ru": f"Методология расчёта данных установлена постановлением Правительства РА № {number}-Н от {compact_date(date)}{amended_ru}"}
    return None
