from functools import lru_cache

from pymorphy3 import MorphAnalyzer

STOP_WORDS = {
    "а",
    "без",
    "бы",
    "был",
    "была",
    "были",
    "было",
    "быть",
    "в",
    "вам",
    "вас",
    "весь",
    "во",
    "вот",
    "вы",
    "где",
    "да",
    "для",
    "до",
    "его",
    "её",
    "если",
    "есть",
    "еще",
    "ещё",
    "же",
    "за",
    "здесь",
    "и",
    "из",
    "или",
    "им",
    "их",
    "к",
    "как",
    "ко",
    "когда",
    "кто",
    "ли",
    "мы",
    "на",
    "над",
    "нам",
    "нас",
    "о",
    "об",
    "он",
    "она",
    "они",
    "оно",
    "от",
    "по",
    "под",
    "при",
    "про",
    "с",
    "со",
    "так",
    "там",
    "то",
    "у",
    "уже",
    "что",
    "чтобы",
    "это",
    "я",
}

morph = MorphAnalyzer()


def preprocess(text):
    text = text.lower()
    text = "".join(char if char.isalnum() else " " for char in text)
    return " ".join(text.split())


@lru_cache(maxsize=50_000)
def normal_form(word):
    return morph.parse(word)[0].normal_form


def lemmatize(text):
    words = text.split()
    return [normal_form(word) for word in words if word not in STOP_WORDS]
