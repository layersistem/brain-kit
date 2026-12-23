"""Work context and the 'dokunma' rule (Turkish).

An objectful 'yap' or 'devam' opens only in work context, and work context is an allow list: the word before it is a
closed-class word, a verb or converb form, a number in the last two words ('1.ciyi yapalım'), an ordinal, an ablative
('kaldığın yerden', 'sunucu üzerinden') or a work noun. An accusative or dative alone is not work context ('bunun
tanımını yap', 'hikayesine devam et' do not open). 'dokunma': bare, it locks; after a dative or 'ise' it is bound to
an object ('dosyaya dokunma') and does not lock; after a demonstrative object ('bunu unut dokunma') it is bound too.
"""
import re

from quotes import reported

CLOSED = re.compile(r'(tamam|evet|hadi|haydi|peki|ok|okey|olur|hemen|şimdi|artık|önce|sonra|lütfen|sen|siz|ise|'
                    r've|zaman|aynen|tekrar|yeniden|böyle|öyle|şöyle|birlikte|beraber|sırayla|gibi|göre|kadar|'
                    r'direkt|(bu|şu|o)(nu|na|nları|nlara)?|(hepsi|tümü|tamamı|gerisi|kalanı)(ni|ne|nı|na)?)')
VERB_FORM = re.compile(r'([ıiuü]p|[ae]r[ae]k|[^aeıioöuü\W\d]s[ae]|m[ae]z|yor|m[ıiuü]ş|'
                       r'[ae]c[ae]k)$|^(yap|başla|başlat|uygula|düzelt|kaydet|gönder|koş|kur|sil|çöz|hallet|bitir|'
                       r'kurtar|toparla|temizle|taşı|çevir)m[ae]y[ae]$')
SPEECH = ('planla', 'listele', 'özetle', 'değerlendir', 'yorumla', 'karşılaştır', 'açıkla', 'eleştir', 'konuş',
          'anlat', 'tartış', 'cevapla')
WORK_NOUN = ('iş', 'test', 'commit', 'push', 'merge', 'deploy', 'kurulum', 'temizli', 'yedek', 'değişikli',
             'düzeltme', 'güncelleme', 'tarama')
ABLATIVE = re.compile(r'[dt][ae]n$')
ORDINAL = re.compile(r'\w*c[ıiuü](?:y[ıiuü]|s[ıiuü]n[ıiuü]|n[ıiuü])$')
ADVERB = {'asla', 'kesinlikle', 'katiyen', 'ama', 'fakat', 'ancak', 'daha', 'bence', 'sonra', 'önce', 'öyle',
          'böyle', 'şöyle', 'yine', 'gene', 'hala', 'hâlâ', 'lütfen', 'hemen', 'şimdilik', 'sakın', 'sen', 'siz',
          'kimse', 'ben', 'biz', 'artık', 'bunda', 'burada', 'orada', 'şurada', 'ha',
          'aman', 'zaten', 'neyse', 'bile', 'zaman', 'süre', 'an', 'arada', 'sefer', 'kez', 'defa', 'şimdi', 'göre',
          'yoksa', 'bari', 'hele', 'biraz', 'tamam', 'evet', 'hayır', 'peki', 'hadi',
          'boşuna', 'boşa', 'öylesine', 'ola', 'anda', 'sırada', 'hafta', 'sene'}
NEGATIVE_ORDER = re.compile(r'^(?:sil|boz|değiştir|değiş|elle|elleş|karış|karıştır|kurcala|yap|yaz|oyna)m[ae]$|'
                            r'^\w+[^aeıioöuü\W]m[ae]$|m[ae]d[ae]n$')
DEMONSTRATIVE = {'bunu', 'şunu', 'onu', 'bunları', 'şunları', 'onları', 'buna', 'şuna', 'ona', 'bunlara', 'şunlara', 'onlara'}


def _before(c, start):
    """The words of the clause before the verb; the 'de/da' particle is skipped ('testi de yap')."""
    words = [w.strip('"\'.!;:()') for w in c[max(c.rfind(x, 0, start) for x in ',;:') + 1:start].split()]
    words = [w for w in words if w]
    while words and words[-1] in ('de', 'da'):
        words.pop()
    return words


def work_context(c, start, verb=''):
    words = _before(c, start)
    if not words:
        return True
    w = words[-1]
    if CLOSED.fullmatch(w):
        return True
    if VERB_FORM.search(w):
        return not (verb == 'devam' and w.startswith(SPEECH))
    return (any(re.search(r'\d', x) for x in words[-2:]) or w.startswith(WORK_NOUN) or bool(ABLATIVE.search(w))
            or bool(ORDINAL.search(w)))


def object_touch(tl):
    """An object-bound 'dokunma' (no lock; counted in the log as 'bound')."""
    return any(not reported(tl, m) for m in re.finditer(r'\bdokunma(?:yın|dan)?\b', tl)) and not touch_lock(tl)


def touch_lock(tl):
    """A bare 'dokunma' locks; after a dative noun or 'ise' it is bound to an object and does not."""
    out = False
    for m in re.finditer(r'\bdokunma(?:yın|dan)?\b', tl):
        if reported(tl, m):
            continue
        if m.group(0) == 'dokunmadan' and re.match(r'\s+(önce\w*|evvel\w*)\b', tl[m.end():]):
            continue  # 'dokunmadan önceki haline' is a time expression
        pre = _before(tl, m.start())
        prev = pre[-1] if pre else ''
        prev2 = pre[-2] if len(pre) > 1 else ''
        if prev.startswith('hiçbir') or prev2.startswith('hiçbir') or prev == 'hiç' or (
                prev.startswith('şeye') and 'başka' not in pre[-3:]):
            return True
        if DEMONSTRATIVE & set(pre[-2:]):
            continue
        if prev in ADVERB or NEGATIVE_ORDER.search(prev):
            out = True
            continue
        if prev and (prev == 'ise' or prev.startswith('şeye') or (
                re.search(r'[^aeıioöuü\W][ae]$', prev)
                and not re.search(r'[cç][ae]$|(?:[ıiuü]yor|[aeıioöuü]r|m[ae]z|[ae]c[ae]k|m[ıiuü]ş|i)s[ae]$', prev))):
            continue
        out = True
    return out
