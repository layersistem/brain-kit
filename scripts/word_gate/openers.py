"""The family of opening words: the verbs and verb forms that count as an explicit order (Turkish).

Base verbs: bare imperative, -(y)In, -(y)AlIm, written out. Change roots: the same three forms generated with vowel
harmony and the buffer consonant ('giderelim', 'kaldırın', 'hazırlayalım'). Reading verbs (incele, bul, kontrol et,
sor, konuş) do not open; 'ölç' and 'araştır' do. Further forms, all rule-based: the passive request (root + -Il/-In +
-sIn: 'yapılsın', 'eklensin'), the second-person future with the base roots only ('uygulayacaksın'), a converb chain
whose last verb is an order ('lab kurup ... sok'), the third-person order ('başlatsın'), the decision form (passive
aorist at the head of a list item: '3 sadece bu proje için açılır') and the approval family ('onay', 'onaylıyorum',
'izin veriyorum'). A verbal noun (-mA, -mAk) matches none of these: 'düzenleme konuş' does not open.

English openers are a plain word list at the end of this file; they were not measured in the author's house.
"""
import re

BASE = ('yap yapın yapalım başla başlayın başlayalım başlat başlatın uygula uygulayın uygulayalım '
        'düzelt düzeltin düzeltelim yaz yazın yazalım kaydet kaydedin kaydedelim gönder gönderin gönderelim '
        'koş koşun koşalım kur kurun kuralım sil silin silelim çöz çözün çözelim hallet halledin halledelim '
        'bitir bitirin bitirelim kurtar kurtarın kurtaralım toparla toparlayın toparlayalım temizle temizleyin '
        'temizleyelim taşı taşıyın taşıyalım çevir çevirin çevirelim').split()
BASE_ROOTS = ('yap', 'başla', 'başlat', 'uygula', 'düzelt', 'yaz', 'kaydet', 'gönder', 'kur', 'sil', 'çöz', 'hallet',
              'bitir', 'kurtar', 'toparla', 'temizle', 'taşı')
# The change roots. 'kes' and 'bas' are left out: 'kesin' and 'basın' are common nouns. In the author's house the list
# grew on 12 Dec 2026 after a two-week count: every one of the 26 wrong blocks carried an order whose verb was missing here.
CHANGE_ROOTS = ('birleştir', 'üret', 'oluştur', 'hazırla', 'güncelle', 'değiştir', 'ekle', 'kaldır', 'çalıştır',
                'koştur', 'düzenle', 'aktar', 'yükle', 'sırala', 'gider', 'onar', 'kapat', 'ölç', 'araştır',
                'tablola', 'listele', 'çıkar', 'çıkart', 'raporla', 'topla', 'derle', 'aç', 'genişlet', 'dağıt', 'bağla',
                'yayınla', 'yayımla')
CHAIN_END = ('sor', 'sok', 'gel', 'getir', 'ver', 'paylaş', 'çık')
VOWELS = 'aeıioöuü'
_I = {'a': 'ı', 'ı': 'ı', 'o': 'u', 'u': 'u', 'e': 'i', 'i': 'i', 'ö': 'ü', 'ü': 'ü'}


def _last_vowel(k):
    return next((c for c in reversed(k) if c in VOWELS), 'e')


def _stem(k):
    """The stem before a vowel-initial suffix: t > d in the 'et' compounds ('kaydedin', 'halledelim')."""
    return k[:-1] + 'd' if k in ('kaydet', 'hallet') else k


def _suffix(k, suffix):
    """k + a vowel-initial suffix written with I or A: buffer y, vowel harmony."""
    v = _last_vowel(k)
    suffix = suffix.replace('I', _I[v]).replace('A', 'a' if v in 'aıou' else 'e')
    return (k + 'y' + suffix) if k[-1] in VOWELS else (_stem(k) + suffix)


def forms(k):
    a = _suffix(k, 'A')[-1]
    return [k, _suffix(k, 'In'), _suffix(k, 'InIz'), _suffix(k, 'Al') + ('ım' if a == 'a' else 'im')]


def passive_request(k):
    g = (k + 'n') if k[-1] in VOWELS else _suffix(k, 'In' if k.endswith('l') else 'Il')
    return g + 's' + _I[_last_vowel(g)] + 'n'


def future_2p(k):
    g = _suffix(k, 'AcAk')
    return g + 's' + ('ı' if _last_vowel(g) == 'a' else 'i') + 'n'


def converb(k):
    return _suffix(k, 'Ip')


def third_person(k):
    """Third-person order: root + -sIn ('başlatsın', 'yapsın', 'eklesin')."""
    return k + 's' + _I[_last_vowel(k)] + 'n'


def decision_form(k):
    """Passive aorist ('açılır', 'eklenir', 'uygulanır', 'kurulur'): a decision written as a list item."""
    g = (k + 'n') if k[-1] in VOWELS else _suffix(k, 'In' if k.endswith('l') else 'Il')
    return g + _I[_last_vowel(g)] + 'r'


VERBS = BASE + [f for k in CHANGE_ROOTS for f in forms(k)]
_ROOTS = BASE_ROOTS + CHANGE_ROOTS
PASSIVE = sorted({passive_request(k) for k in _ROOTS})
FUTURE = sorted({future_2p(k) for k in BASE_ROOTS})
CONVERB = sorted({converb(k) for k in _ROOTS})
THIRD = sorted({third_person(k) for k in _ROOTS})
DECISION = sorted({decision_form(k) for k in _ROOTS})
_END = '|'.join(CHAIN_END + _ROOTS)
FORMS = (r'(?:' + '|'.join(PASSIVE) + r')|(?:' + '|'.join(FUTURE) + r')(?:[ıi]z)?|'
         r'(?:' + '|'.join(THIRD) + r')(?:lar|ler)?|(?:' + '|'.join(DECISION) + r')|'
         r'(?:' + '|'.join(CONVERB) + r')\s(?:[^,;:.!?\n]*\s)?(?:' + _END + r')(?=\s|$|[,.!])')
APPROVAL = r'onay(?=\s*$|\s*[.,!;:\n])|onaylıyor(?:um|uz)|onayladım|(?:onay|izin)\s+ver(?:iyorum|iyoruz|dim)'
# A -sIn order (third person or passive) followed by a speech word is an order to relay, not a quotation
# ('öbür ajan analiz başlatsın de'); narration stays a quotation: dedi, demiş, diye, diyor, demek, dese, derse.
SIN_ORDERS = set(THIRD) | set(PASSIVE) | {f + e for f in THIRD for e in ('lar', 'ler')}
NARRATION = re.compile(r'(?:ded[iı]\w*|demiş\w*|diy\w*|demek\w*|der(?:ler|di|miş)\w*|ders[ei]\w*|des[ei]\w*|komut\w*|'
                       r'emr\w*|emir\w*|talimat\w*|söz\w*|kelime\w*|gibi)$')
# An output verb with a work product as its object is an order ('tablolu farklarını bana ekran bas'); a bare
# 'ekrana bas / bana yaz / göster' is not: the text is the answer.
SCREEN = ('bas', 'göster', 'gösterin', 'gösterelim')
WORK_PRODUCT = re.compile(r'\b(?:tablo\w*|fark(?!ınd|ına)\w*|kıyas\w*|karşılaştırma\w*|döküm\w*|diff\w*)')

# English openers (1.9.5): a plain list, not measured in the author's house. A question form around them does not
# open ("should I go ahead?"), see orders.opens_en.
EN_OPEN = re.compile(r'\b(?:go ahead|proceed|do it|do that|make (?:the|those|these) changes?|apply (?:it|them|the change)|'
                     r'fix it|implement (?:it|this|that)|ship it|run it|start(?: now| it)?|continue|carry on|'
                     r'write it (?:to|into) the file|approved|you have my approval)\b')
EN_LOCK = re.compile(r'\b(?:read[ -]?only|readonly|chat only|just chat|only talk|do not (?:change|touch|edit) anything|'
                     r"don't (?:change|touch|edit) anything|no changes?\b(?! (?:needed|required|were|are|detected))|"
                     r'hands off)\b')
EN_WEAK = re.compile(r"\b(stop|wait|hold on|let's talk|lets talk|discuss first)\b")
EN_QUESTION = re.compile(r"^\s*(?:can|could|should|would|will|shall|do|does|did|is|are|may|might)\b|\?\s*$")
