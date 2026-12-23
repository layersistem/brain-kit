"""Problem reports (Turkish): a message that describes something broken is an evaluation turn, not an order.

Two rules. (1) A message without an opening word that names a problem (hata, sorun, bozuk, çalışmıyor ...) gets the
'problem' mark; without a question mark the turn is a locked one: the gate blocks writes for this turn and the
persistent mode does not change (the prompt hook's default policy softens that to a warning, see prompt_hook.py).
A negated problem ('sorun yok', 'hatasız') and a request-shaped message ('araştırma istiyorum', 'tespit et', 'bana
dön') take no mark. (2) An opening verb followed by a possessive noun (the head of a compound: 'kaydet butonu',
'temizle betiği', 'kur adımında') with a problem predicate or a third-person finite verb in the same clause is the
name of the thing described, not an order: it does not change the lock. A reason with a bare subject is an order
('devam et hephaistos bekliyor', 'kur yeni sürüm çıkmış'). Outside the rule: 'çünkü/zira' reasons, speech acts
('yap dedim'), first and second person ('düzelt bekliyorum'), a conditional ('çalışmıyorsa söyle'), an object
pronoun, adverb or -yI object right after the verb ('düzelt şunu hata veriyor', 'sil dosyayı').
"""
import re

from openers import forms

# problem predicate: root + finite inflection (the conditional -sA and the verbal noun are outside)
_TENSE = r'(?:lar|ler|du|dü|dı|di|muş|müş|mış|miş)?\b'
VERB = (r'(?:bozul(?:du|muş|uyor)|çalışm(?:ıyor|adı|amış)|işlem(?:iyor|edi|emiş)|olmuyor|çök(?:tü|üyor|müş)|'
        r'patl(?:adı|amış|ıyor)|(?:açıl|yüklen|görün|gel|kaydet)m(?:[ıiuü]yor|[ae]d[ıi]|[ae]m[ıi]ş))' + _TENSE)
PROBLEM = re.compile(r'\b(?:hata\w*|sorun\w*|bozuk\w*|arıza\w*|bug(?:lar\w*|ı|u)?\b|' + VERB + ')')
PREDICATE = re.compile(r'\b(?:hata\s+(?:ver(?:iyor|di|miş)|var|alıyor\w*|aldı\w*)|sorun\s+(?:var|çıkıyor|çıktı)|'
                       r'bozuk|arızalı|' + VERB + ')')
# clause-final third-person inflection: -Iyor, -mIş, passive past (-Il/-In + DI/mIş)
INFLECTED = re.compile(r'(?:\w+[ıiuü]yor(?:lar|du|muş)?|\w+m[ıiuü]ş(?:tı|tır|tir|lar|ler)?|'
                       r'\w+[ıiuü][ln](?:d[ıiuü]|m[ıiuü]ş)|\w{3,}[ae]n(?:d[ıi]|m[ıi]ş))$')
REASON = re.compile(r'\b(çünkü|zira)\b')
POSSESSIVE = re.compile(r'\w+[ıiuü](?:n(?:[ae]|d[ae]n?|[ıiuü]n))?$')
DETERMINER = {'bu', 'şu', 'o', 'her', 'bir', 'yeni', 'eski', 'son', 'ilk', 'tüm', 'bütün', 'diğer', 'öbür', 'öteki', 'bazı'}
OBJECT = re.compile(r'(?:(?:bu|şu|o)(?:nu|nları)|hepsini|tümünü|hemen|şimdi|artık|lütfen|\w*[aeıioöuü]y[ıiuü])$')
REQUEST_ROOTS = ('konuş', 'sor', 'iste', 'bul', 'araştır', 'incele', 'aç', 'kapat', 'ilet', 'onar', 'bildir', 'ayıkla')
# 'sor' with -In is the noun 'sorun': sor only bare and with -AlIm
REQUEST_VERBS = ['sor', 'soralım'] + [f for k in REQUEST_ROOTS if k != 'sor' for f in forms(k)]
NEGATED = re.compile(r'\b(?:sorun|hata|problem)\w*\s+(?:yok|değil|olmaz|olmadı|kalmadı)\w*|\b(?:sorun|hata)s[ıiuü]z\w*')
REQUEST = re.compile(r'\bistiyor(?:um|uz)\b|\w+[ae]bilir(?:sin|siniz)\b|\w{2,}(?<!m[ae])s[ıiuü]n(?:lar|ler)\b|'
                     r'\bbana\s+dön\b|\b(?:' + '|'.join(REQUEST_VERBS) + r'|(?:tespit|tesbit|kontrol|'
                     r'merge|push|dikkat)\s+et)\b|\w+\s+(?:et|edin|edelim|ediniz)(?=\s*$|\s*[,;:.!\n])|'
                     r'\bgeri\s+(?:al|çek)\w*')
FINITE = re.compile(r'(?:yor\w*|m[ıiuü]ş\w*|[ae]c[ae][kğ]\w*|m[ae]z\w*|m[ae]l[ıi]\w*|[dt][ıiuü](?:m|n|k|nız|niz|nuz|'
                    r'nüz|lar|ler)?|[dt][ae]n?|s[ae][mnk]?|[ıiuü]m|m[ae])$')  # -mA: negative order or a noun
OBJECT_CASE = re.compile(r"\w*(?:[^aeıioöuü\W][ıiuü]|y[ıiuü]|n[ıiuü]|y[ae]|'[ıiuüae]|’[ıiuüae])$")
CLOSED_END = {'var', 'yok', 'değil', 'gibi', 'sanki', 'galiba', 'herhalde', 'lazım', 'gerek', 'şart', 'yanlış', 'eksik',
              'boş', 'aynı', 'farklı', 'fazla', 'doğru', 'tamam', 'şimdi', 'hemen', 'bence', 'mi', 'mı', 'mu', 'mü'}
NOT_OBJECT = {'belki', 'şimdi', 'yani', 'hani', 'ki', 'gibi', 'keşke', 'tabi', 'tabii', 'sanki', 'galiba', 'bari', 'geri'}
UI_ROOT = (r'(?:buton|button|tuş|düğme|menü|sekme|ikon|simge|kutu|link|bağlantı|sayfa|ekran|pencere|form|seçene|'
           r'özelli|modal|dialog|diyalog)\w*')
UI = re.compile(UI_ROOT + '$')
# a verb that can be the name of a function is the subject of the predicate ('kaydet çalışmıyor'); a work verb is not
NAME_VERBS = ('kaydet', 'sil', 'gönder', 'ekle', 'kaldır', 'güncelle', 'yükle', 'aktar', 'sırala', 'birleştir', 'oluştur',
              'değiştir', 'düzenle', 'çalıştır', 'başlat', 'temizle', 'taşı', 'çevir', 'kur', 'yaz', 'kapat', 'aç', 'ara',
              'bul', 'paylaş', 'indir', 'kopyala', 'sor', 'ilet', 'incele', 'uygula')
UI_NAME = re.compile(r'\b(?:(?:kontrol|tespit|tesbit)\s+et|' + '|'.join(NAME_VERBS) + r')\s+' + UI_ROOT)
# 'X yapınca/deyince' is a usage description, not a request ('aç kapat yapınca hata veriyor')
CONVERB_PHRASE = re.compile(r'\b(?:\w+\s+){0,2}\w+(?:[ıiuü]n[cç][ae]|[ae]rken)\b|\b\w+\s+dey[ıi]nce\b')
LIGHT = {'hâlâ', 'hala', 'yine', 'gene', 'hep', 'hiç', 'artık', 'bazen', 'sürekli', 'asla', 'de', 'da', 'bile', 'bu',
         'şu', 'o', 'her', 'bir', 'hiçbir', 'zaman', 'kez', 'defa'}
SUBJECT_PREDICATE = re.compile(r'(?:hata\s+(?:ver(?:iyor|di|miş)|alıyor\w*)|bozuk|arızalı|sorunlu|hatalı|' + VERB + ')')
# a dative or ablative noun is also the order's object ('arşive al', 'yedekten dön'); closed-class words ending in
# consonant + A are not datives ('daha', 'kimse', 'sonra')
DIRECTION = re.compile(r'\w\w(?:[^aeıioöuü\W][ae]|[dt][ae]n)$')
NOT_DIRECTION = {'daha', 'kimse', 'sonra', 'önce', 'böyle', 'öyle', 'şöyle', 'yine', 'gene', 'bence', 'sadece',
                 'birlikte', 'beraber', 'sanki', 'belki', 'acaba', 'ayrıca', 'hemen', 'sakın', 'asla', 'herkese',
                 'nasılsa', 'yoksa', 'neyse'}


def _bare_request(tl):
    for c in re.split(r'[,;:.!?\n]', tl):
        w = [x.strip('"\'()') for x in c.split()]
        if len(w) > 1 and w[-1].isalpha() and (len(w[-1]) > 2 or w[-1] in ('al', 'at')) \
                and w[-1] not in CLOSED_END and w[-2] not in NOT_OBJECT \
                and (OBJECT_CASE.match(w[-2]) or (DIRECTION.search(w[-2]) and w[-2] not in NOT_DIRECTION)) \
                and not FINITE.search(w[-1]) and not PROBLEM.match(w[-1]):
            return True
    return False


def problem(tl):
    """Does the message report a problem (rule 1)? A negated problem and a request-shaped message do not count; a UI
    element's name is not a request; a verb inside a converb phrase is usage, not a request."""
    stripped = CONVERB_PHRASE.sub(' ', UI_NAME.sub(' ', tl))
    request = any(not describes(stripped, m.end()) for m in REQUEST.finditer(stripped))
    return bool(PROBLEM.search(NEGATED.sub(' ', tl))) and not request and not _bare_request(stripped)


def describes(c, end):
    """Is the opening verb (c[..end]) followed in its clause by a UI element, a problem predicate or a finite verb?"""
    e = min([i for i in (c.find(x, end) for x in ',;:') if i >= 0] or [len(c)])
    rest = c[end:e].strip(' .!\n')
    if not rest:  # a clause-final verb right after a converb whose head is a problem word is third person
        before = c[:end].split()
        return len(before) > 2 and bool(re.search(r'[ıiuü]p$', before[-2])) and bool(PROBLEM.match(before[-3]))
    w = rest.split()
    verb = (c[:end].split() or [''])[-1]
    if verb in NAME_VERBS and UI.match(w[0]) and not re.search(r'[aeıioöuü]y[ıiuü]$', w[0]):  # 'kaydet butonu'
        return True
    if REASON.search(rest):
        return False
    if verb in NAME_VERBS:  # function-name subject: adverbs, determiners, locative/ablative, at most one unknown noun
        unknown = 0
        for j, x in enumerate(w):
            if SUBJECT_PREDICATE.match(' '.join(w[j:])):
                return True
            if x in LIGHT or x in DETERMINER or re.search(r'[dt][ae]n?$', x):
                continue
            if OBJECT.match(x):  # an accusative object makes it an order ('sil dosyayı hata veriyor')
                break
            unknown += 1
            if unknown > 1:
                break
    if OBJECT.match(w[0]) or w[0] in DETERMINER or not POSSESSIVE.match(w[0]):
        return False
    return bool(PREDICATE.search(rest)) or (len(w) > 1 and bool(INFLECTED.search(w[-1])))
