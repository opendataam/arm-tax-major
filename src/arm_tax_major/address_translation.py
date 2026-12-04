import re

from .utils import clean_text

LOCATION_NAMES = {
    "երևան": ("Yerevan", "Ереван"), "կոտայք": ("Kotayk", "Котайк"),
    "արարատ": ("Ararat", "Арарат"), "արմավիր": ("Armavir", "Армавир"),
    "շիրակ": ("Shirak", "Ширак"), "լոռի": ("Lori", "Лори"),
    "սյունիք": ("Syunik", "Сюник"), "գեղարքունիք": ("Gegharkunik", "Гегаркуник"),
    "արագածոտն": ("Aragatsotn", "Арагацотн"), "տավուշ": ("Tavush", "Тавуш"),
    "վայոց ձոր": ("Vayots Dzor", "Вайоц Дзор"), "կենտրոն": ("Kentron", "Кентрон"),
    "աբովյան": ("Abovyan", "Абовян"), "գյումրի": ("Gyumri", "Гюмри"),
    "վանաձոր": ("Vanadzor", "Ванадзор"), "կապան": ("Kapan", "Капан"),
    "արաբկիր": ("Arabkir", "Арабкир"), "մալաթիա-սեբաստիա": ("Malatia-Sebastia", "Малатия-Себастия"),
    "հրազդան": ("Hrazdan", "Раздан"), "վաղարշապատ": ("Vagharshapat", "Вагаршапат"),
    "մասիս": ("Masis", "Масис"), "արտաշատ": ("Artashat", "Арташат"),
    "տաշիր": ("Tashir", "Ташир"), "շենգավիթ": ("Shengavit", "Шенгавит"),
    "չարենցավան": ("Charentsavan", "Чаренцаван"), "սևան": ("Sevan", "Севан"),
    "քաջարան": ("Kajaran", "Каджаран"), "ավան": ("Avan", "Аван"),
    "աշտարակ": ("Ashtarak", "Аштарак"), "եղվարդ": ("Yeghvard", "Егвард"),
    "առինջ": ("Arinj", "Ариндж"), "նոր նորք": ("Nor Nork", "Нор Норк"),
    "սպիտակ": ("Spitak", "Спитак"), "գավառ": ("Gavar", "Гавар"),
    "նորք-մարաշ": ("Nork-Marash", "Норк-Мараш"), "դիլիջան": ("Dilijan", "Дилижан"),
    "գորիս": ("Goris", "Горис"), "ագարակ": ("Agarak", "Агарак"),
    "բալահովիտ": ("Balahovit", "Балаховит"), "ավշար": ("Avshar", "Авшар"),
    "քանաքեռ-զեյթուն": ("Kanaker-Zeytun", "Канакер-Зейтун"),
    "աճափնյակ": ("Ajapnyak", "Аджапняк"), "էրեբունի": ("Erebuni", "Эребуни"),
    "նուբարաշեն": ("Nubarashen", "Нубарашен"), "դավթաշեն": ("Davtashen", "Давташен"),
    "ոսկեվազ": ("Voskevaz", "Воскеваз"),
    "գեղարդ": ("Geghard", "Гегард"), "գառնի": ("Garni", "Гарни"),
}

LOCATION_NAMES = {key.replace("և", "եվ"): value for key, value in LOCATION_NAMES.items()}
LOCATION_NAMES["աջափնյակ"] = ("Ajapnyak", "Аджапняк")

GENERIC = {
    "հյուրանոցային համալիր": ("hotel complex", "гостиничный комплекс"),
    "հանրակացարան": ("hostel", "общежитие"),
    "միկրոշրջան": ("microdistrict", "микрорайон"),
    "բնակարան": ("apartment", "квартира"),
    "նրբանցք": ("lane", "переулок"),
    "թաղամաս": ("block", "квартал"),
    "փողոց": ("street", "улица"),
    "փակուղի": ("dead-end street", "тупик"),
    "խճուղի": ("highway", "шоссе"),
    "մայրուղի": ("highway", "трасса"),
    "հրապարակ": ("square", "площадь"),
    "հյուրանոց": ("hotel", "гостиница"),
    "համալիր": ("complex", "комплекс"),
    "գործարան": ("factory", "завод"),
    "շենք": ("building", "здание"),
    "քաղաք": ("city", "город"),
    "գյուղ": ("village", "село"),
    "տուն": ("house", "дом"),
    "գործող": ("active", "действующий"),
}

ABBREVIATIONS = [
    (r"\bփող\.", "փողոց"), (r"\bփ\.", "փողոց"), (r"\bնրբ\.", "նրբանցք"),
    (r"\bթաղ\.", "թաղամաս"), (r"\bթղմ\.", "թաղամաս"), (r"\bշ\.", "շենք"),
    (r"\bբն\.", "բնակարան"), (r"\bխճղ?\.", "խճուղի"), (r"\bհրապ\.", "հրապարակ"),
    (r"\bհյուր\.համալիր", "հյուրանոցային համալիր"), (r"\bփկղ\.", "փակուղի"),
    (r"\bտ\.", "տուն"), (r"\bմկրշ\.", "միկրոշրջան"),
]

LATIN = {
    "ա": "a", "բ": "b", "գ": "g", "դ": "d", "ե": "e", "զ": "z", "է": "e", "ը": "e",
    "թ": "t", "ժ": "zh", "ի": "i", "լ": "l", "խ": "kh", "ծ": "ts", "կ": "k", "հ": "h",
    "ձ": "dz", "ղ": "gh", "ճ": "ch", "մ": "m", "յ": "y", "ն": "n", "շ": "sh", "ո": "o",
    "չ": "ch", "պ": "p", "ջ": "j", "ռ": "r", "ս": "s", "վ": "v", "տ": "t", "ր": "r",
    "ց": "ts", "փ": "p", "ք": "k", "օ": "o", "ֆ": "f", "և": "ev", "ու": "u",
}
RUSSIAN = {
    "ա": "а", "բ": "б", "գ": "г", "դ": "д", "ե": "е", "զ": "з", "է": "э", "ը": "ы",
    "թ": "т", "ժ": "ж", "ի": "и", "լ": "л", "խ": "х", "ծ": "ц", "կ": "к", "հ": "х",
    "ձ": "дз", "ղ": "г", "ճ": "ч", "մ": "м", "յ": "й", "ն": "н", "շ": "ш", "ո": "о",
    "չ": "ч", "պ": "п", "ջ": "дж", "ռ": "р", "ս": "с", "վ": "в", "տ": "т", "ր": "р",
    "ց": "ц", "փ": "п", "ք": "к", "օ": "о", "ֆ": "ф", "և": "ев", "ու": "у",
}


def transliterate(value: str, lang: str) -> str:
    mapping = LATIN if lang == "en" else RUSSIAN
    value = value.casefold()
    result = []
    index = 0
    while index < len(value):
        pair = value[index:index + 2]
        if pair in mapping:
            result.append(mapping[pair])
            index += 2
        else:
            result.append(mapping.get(value[index], value[index]))
            index += 1
    return "".join(result)


def translate_address(source_text: str, lang: str) -> str:
    text = clean_text(source_text).casefold().replace("և", "եվ")
    if text in LOCATION_NAMES:
        return LOCATION_NAMES[text][0 if lang == "en" else 1]
    translated_segments = []
    for segment in text.split(","):
        segment = segment.strip()
        if segment in LOCATION_NAMES:
            translated_segments.append(LOCATION_NAMES[segment][0 if lang == "en" else 1])
            continue
        for pattern, replacement in ABBREVIATIONS:
            segment = re.sub(pattern, replacement, segment)
        for armenian in sorted(GENERIC, key=len, reverse=True):
            target = GENERIC[armenian][0 if lang == "en" else 1]
            segment = re.sub(rf"\b{re.escape(armenian)}\b", target, segment)
        translated_segments.append(transliterate(segment, lang).strip())
    result = ", ".join(part for part in translated_segments if part)
    result = re.sub(r"\s+([.,;/])", r"\1", result)
    result = re.sub(r"\s+", " ", result)
    if lang == "ru":
        result = result.replace("йа", "я").replace("йу", "ю").replace("ЙА", "Я").replace("ЙУ", "Ю")
    return result.title()
