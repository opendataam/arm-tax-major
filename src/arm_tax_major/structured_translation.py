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


def period_title(year: str, month: int | None = None) -> tuple[str, str]:
    if month:
        return f"January–{calendar.month_name[month]} {year}", f"январь–{MONTHS_RU[month]} {year} года"
    return f"tax year {year}", f"налоговый год {year}"


def structured_text_translation(text: str):
    if text in EXACT:
        return {"en": EXACT[text][0], "ru": EXACT[text][1]}
    if text.startswith(("ՏԱՐՎԱ ԸՆԹԱՑՔՈՒՄ ՎՃԱՐՎԱԾ", "ԸՆԹԱՑՔՈՒՄ ՎՃԱՐՎԱԾ")):
        return {"en": "Taxes and payments paid during the reporting period", "ru": "Налоги и платежи, уплаченные за отчётный период"}
    date_match = re.fullmatch(r"(\d{2}\.\d{2}\.(?:19|20)\d{2})թ\. դրությամբ .* \(հազ\. դրամ\)", text)
    if date_match:
        date = date_match.group(1)
        return {"en": f"Total taxes and payments paid by taxpayers to the RA state budget as of {date} (thousand AMD)",
                "ru": f"Общая сумма налогов и платежей, уплаченных налогоплательщиками в государственный бюджет РА по состоянию на {date} (тыс. драмов)"}
    if "ԱՌԱՋԻՆ 1000 ԽՈՇՈՐ ՀԱՐԿ ՎՃԱՐՈՂՆԵՐԻ" in text:
        year_match = re.search(r"(?:19|20)\d{2}", text)
        year = year_match.group() if year_match else ""
        months = [number for name, number in MONTHS_HY.items() if name in text]
        month = max(months) if months else None
        en_period, ru_period = period_title(year, month)
        return {"en": f"First 1000 major taxpayers and taxes paid by them: {en_period}",
                "ru": f"Первые 1000 крупнейших налогоплательщиков и уплаченные ими налоги: {ru_period}"}
    if text.startswith(("ՀՀ ՊԵԿ խոշոր և միջին", "ՑԱՆԿ ՀՀ ԿԱ ՊԵԿ")):
        year = re.search(r"(?:19|20)\d{2}", text).group()
        return {"en": f"Taxpayers registered with or serviced by the SRC large and medium taxpayer tax inspectorate in {year}",
                "ru": f"Налогоплательщики, учтённые или обслуживаемые налоговой инспекцией крупных и средних налогоплательщиков КГД в {year} году"}
    if text.startswith("ՑԱՆԿ") and re.search(r"(?:19|20)\d{2}", text):
        year = re.search(r"(?:19|20)\d{2}", text).group()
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
    if text.startswith("ՏԵՂԵԿԱՆՔ") and "թեմատիկ ստուգումների" in text:
        quarter = 1 if "1-ին" in text else 2
        return {"en": f"Information note on thematic inspections, studies and operational investigative measures completed in Q{quarter} 2018",
                "ru": f"Справка о тематических проверках, исследованиях и оперативно-розыскных мероприятиях, завершённых в {quarter} квартале 2018 года"}
    if text.startswith("ՑԱՆԿ 2018թ-ի") and "հարկային մարմնի կողմից" in text:
        quarter = 1 if "1-ին" in text else 2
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
            return {"en": f"List of {selected[0]} completed by the tax authority in Q{quarter} 2018",
                    "ru": f"Список {selected[1]}, завершённых налоговым органом в {quarter} квартале 2018 года"}
    deadline = re.search(r"Ընկերության տարեկան պետական տուրքի վճարման ժամկետ.*(\d{2}\.\d{2}\.(?:19|20)\d{2})", text)
    if deadline:
        date = deadline.group(1)
        return {"en": f"Deadline for payment of the company's annual state duty: {date}",
                "ru": f"Срок уплаты годовой государственной пошлины компании: {date}"}
    if "օգտագործման իրավունք" in text and ("դադարեց" in text or "անվավեր" in text):
        order = re.search(r"(?:N\s*)?(\d+)-Ա", text)
        dates = re.findall(r"\d{2}\.\d{2}\.\s*(?:19|20)\d{2}", text)
        order_no = order.group(1) if order else ""
        date = re.sub(r"\s+", "", dates[0]) if dates else ""
        if "անվավեր" in text:
            return {"en": "By RA Cassation Court decision of 09.06.2023, Order No. 692-A of 13 December 2019 terminating the subsoil use right was declared invalid in accordance with Order No. 1712-A of 29 August 2023.",
                    "ru": "Решением Кассационного суда РА от 09.06.2023 приказ № 692-А от 13.12.2019 о прекращении права недропользования признан недействительным в соответствии с приказом № 1712-А от 29.08.2023."}
        en = f"Subsoil use right terminated by Order No. {order_no}-A of the RA Minister of Territorial Administration and Infrastructure dated {date}"
        ru = f"Право недропользования прекращено приказом Министра территориального управления и инфраструктуры РА № {order_no}-А от {date}"
        if "վիճարկվում" in text or "բողոքարկվում" in text:
            en += "; the order is being challenged in court"
            ru += "; приказ оспаривается в суде"
        overpayment = re.search(r"Գերավճար՝ ([\d,]+) դրամ \(([^)]+)\)", text)
        if overpayment:
            en += f"; overpayment: AMD {overpayment.group(1)} ({overpayment.group(2)})"
            ru += f"; переплата: {overpayment.group(1)} драмов ({overpayment.group(2)})"
        if "16.05.2021" in text:
            en += "; effective from 16.05.2021"
            ru += "; действует с 16.05.2021"
        if "Սնանկ" in text:
            en += "; bankrupt (16.12.2016)"
            ru += "; банкрот (16.12.2016)"
        return {"en": en, "ru": ru}
    if text.startswith("Տվյալների հաշվարկման մեթոդաբանությունը"):
        amended = " (as amended by Decision No. 2157-N of 24.12.2020)" if "2157" in text else ""
        amended_ru = " (с изменениями постановления № 2157-Н от 24.12.2020)" if "2157" in text else ""
        return {"en": f"Data calculation methodology established by RA Government Decision No. 783-N of 06.07.2017{amended}",
                "ru": f"Методология расчёта данных установлена постановлением Правительства РА № 783-Н от 06.07.2017{amended_ru}"}
    return None
