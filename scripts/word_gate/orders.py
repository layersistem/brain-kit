"""Order words (Turkish grammar, English word list): the strong lock phrases, the weak words, the opener family and the
forms that do not open.

An opener opens only in a sentence that is not a question and not a prohibition: 'yapalım mı?', 'yap demiyorum', 'yap
dememi bekle', 'plan yap', 'bana yaz' do not open; 'neden durdun? devam et' and 'tamam, dosyaya yaz' do. A question
and an order in the same message: the order wins when they stand in different parts joined by 'ayrıca / ama / fakat /
bu arada / aynı zamanda'. The decision form ('açılır', 'yazılır') opens only at the head of a list item.
"""
import re

from context import work_context, touch_lock  # noqa: F401
from openers import (APPROVAL, EN_LOCK, EN_OPEN, EN_QUESTION, EN_WEAK, FORMS, DECISION, NARRATION, SCREEN,
                     SIN_ORDERS, VERBS, WORK_PRODUCT)
from problems import describes

DECISION_SET = set(DECISION)
LIST_ITEM = re.compile(r'^\s*(?:\d+[.)]?|[-•*])\s')

STRONG = re.compile(r'\bsadece sohbet\b|\bread[ -]?only\b|\breadonly\b|\bsalt[ -]?oku\w*|'
                    r'\bsadece cevap\b|\bsohbet mod\w*|\bsadece konuş\w*|\bsadece\s+(?:okuma|oku\w*|bak\w*|incele\w*)\b|'
                    r'\b(?:düzeltme|değişiklik|ekleme|yazma)\s+yok\b|' + EN_LOCK.pattern)
WEAK = re.compile(r'\b(dur|durdur|bekle|konuşalım|sohbet)\b|' + EN_WEAK.pattern)
OPEN = re.compile(r'\b(' + '|'.join(VERBS + list(SCREEN)) + '|' + FORMS + '|' + APPROVAL + r'|geri al(ın|alım)?|'
                  r'devam(?=\s*$|\s*[.,!;:]|\s+(et|edin|edelim|ettir\w*)\b))\b')
VERB_RX = '|'.join(VERBS) + r'|geri al(?:ın|alım)?|devam(?:\s+(?:et|edin|edelim))?'
# a verb chained with a conjunction (yap ya da başla, yap/başla): a speech act at the end quotes all of them
CONJ = r'(?:\s*[,/]\s*|\s+(?:ya\s+da|yada|veya|yahut|ve|ile)\s+)(?:' + VERB_RX + r')\b'
CHAIN = re.compile(r'(?:' + CONJ + r')+')
# question form only; the negated and conditional forms are in PROHIBIT and CONDITION
NEG_QUESTION = re.compile(r'\b(?:(?:' + VERB_RX + r')(?:' + CONJ + r')+|\w+)\s+(dedim mi|dedin mi|dedim mı)\b')
# the conditional or temporal form of a speech act binds the rest of the sentence to that condition: no opening
CONDITION = re.compile(r'\b(demeden|d[ie]yene kadar|d[ie]yinceye kadar|d[ie]yince|dersem|dersen|derseniz|dediğimde|'
                       r'dediğinde|dediğim zaman|denince|denene kadar)\b')
# a negated speech act: the sentence is not an opener
PROHIBIT = re.compile(r'\b(deme|demeyin\w*|demiyor\w*|demedi\w*|dememiş\w*|demeyeceğ\w*|'
                      r'demek\s+iste(me|mi)\w*|demek\s+değil\w*)\b')
# quotation: a de-/di- inflection, a speech noun or 'gibi' right after the opener. Outside: dene-, derhal, ders,
# devam and other words that are not de-; 'yap dedim' without a question particle is the user's own order
NOT_DE = (r'(?!(?:dene(?:y|me|mi|r\b|rs|t)|denen(?:m|e[cç]|d|i[rl])|deniz|derhal|derin|dert|ders(?!e)|derece|'
          r'dere\b|dergi|derle|destek|deste\b|demin|demo|demir|demet|devam|değ|dedim\b(?!\s+m[iı]\b)|'
          r'de\s+\w+(?:alım|elim|sın|sin|sun|sün)\b))')
DE_SPEECH = re.compile(r'\s+' + NOT_DE + r'(de|de[dmnrsy]\w*|diy\w*|'
                       r'komut\w*|emr\w*|emir\w*|talimat\w*|söz\w*|kelime\w*|gibi)\b')
# a negated prohibition verb (-mA, -mAyIn, -mAsIn, -mAyAlIm, -mAdAn, -mAyAcAk, -mIyor, '-mAk yok/yasak'), 'aynı
# kalsın' or 'değişiklik yok' in the message: the 'yaz' family does not open, the text is the answer
NEG_ORDER = re.compile(r'\b(dokun|değiştir|değiş|elle|elleş|sil|boz|karış|yap|yaz)(m[ae](yın|yin|yınız|yiniz|sın|sin|'
                       r'yalım|yelim|dan|den)?\b|m[ae]y[ae]c[ae][kğ]\w*|m[ıiuü]yor\w*|m[ae]k\s+(yok|yasak)\b)|'
                       r'\baynı\s+kal(sın|malı|acak)\b|\bdeğişiklik\s+(yok|olmasın|yapılmasın|iste(me|mi)\w*)')
# 'yaz' stays in the list; with a screen or answer context in the same clause it does not open
ANSWER_CONTEXT = re.compile(r'\b(bana|ekrana|buraya|kısaca|cevab\w*|cevap\w*|liste\w*)\b')
Q_RX = re.compile(r'\b(mı|mi|mu|mü|mısın|misin|musun|müsün|mıyım|miyim|mıyız|miyiz|mısınız|misiniz|'
                  r'musunuz|müsünüz|mıdır|midir|mudur|müdür|mıydı|miydi|muydu|müydü)\b|'
                  r'\b(neden|niye|niçin)\b')
# a clause with a question word is a question ('kur ne oldu bugün', 'ne anladığını yaz'); with a conditional after
# the question word the pronoun is indefinite ('ne gerekiyorsa yap'); 'diye' after it is a reported question
QUESTION_WORD = re.compile(r'\b(ne|neyi|neye|neyin|neler\w*|nedir|neydi|nere\w*|nasıl|kaç|kaçta|kaçıncı|hangi\w*|'
                           r'kim|kimi|kime|kimin|kimden)\b')
CONDITIONAL = re.compile(r'\b(?!(?:borsa|korsan|kursa|terse|neyse)\b)(?:\w+(?:yor|[aeıiuü]r|m[ae]z|[ae]c[ae]k|m[ıiuü]ş|y)|'
                         r'i|yok)s[ae](?:m|n|k|nız|niz|lar|ler)?\b')
LIGHT, WRITE_FAMILY = ('yap', 'yapın', 'devam'), ('yaz', 'yazın', 'yazalım')
TRANSLATE = ('çevir', 'çevirin', 'çevirelim')
LANGUAGE = re.compile(r'\b\w+[cç][ae]y[ae]\b')   # 'ingilizceye', 'türkçeye': a translation is a conversation product
QUOTE_MARKS = set('/"\'«»“”‘’`')
# a comprehension question does not turn the order into a question ('... düzelt anlaşıldı mı tekrar soruyorum')
TAG = re.compile(r'\b(?:anlaşıldı|anladın|anladınız|anlaştık)\s+m[ıi]\b(?:\s+(?:tekrar\s+)?soruyorum\b)?')
PART = re.compile(r'\s+(?:ayrıca|ama|fakat|bu arada|aynı zamanda)\s+')


def tr_lower(s):
    return s.replace('İ', 'i').replace('I', 'ı').lower()


def _clause(c, start, end):
    """The clause of c (between commas, semicolons, colons) holding [start, end)."""
    b = max(c.rfind(x, 0, start) for x in ',;:') + 1
    e = min([i for i in (c.find(x, end) for x in ',;:') if i >= 0] or [len(c)])
    return c[b:e]


def _question(clause):
    report = r'\b(diye|sor|sorar\w*|soralım|sorsana|sorabilir\w*)\b'
    return any(not re.search(report, clause[q.end():]) and not CONDITIONAL.search(clause, q.end())
               for q in QUESTION_WORD.finditer(clause))


def opens(tl):
    """Is there an opening word in a sentence that is neither a question nor a prohibition?"""
    no_write = bool(NEG_ORDER.search(tl))
    for c0 in re.split(r'(?<=[.!?\n])', tl):
        if PROHIBIT.search(c0) or CONDITION.search(c0):
            continue
        for c in PART.split(TAG.sub(' ', NEG_QUESTION.sub(' ', c0))):
            if _opens_part(c, no_write):
                return True
    return opens_en(tl)


def opens_en(tl):
    """English openers: a plain list; a question form around them does not open (not measured in the author's house)."""
    for c0 in re.split(r'(?<=[.!?\n])', tl):
        for c in re.split(r'\s+(?:but|however|also|and then)\s+', c0):
            if EN_QUESTION.search(c):
                continue
            if EN_OPEN.search(c):
                return True
    return False


def _opens_part(c, no_write):
    if c.rstrip().endswith('?') or Q_RX.search(c):
        return False
    for m in OPEN.finditer(c):
        z = CHAIN.match(c, m.end())
        de = DE_SPEECH.match(c, m.end())
        if de and m.group(1) in SIN_ORDERS and not NARRATION.match(de.group(1)):   # '-sIn de': an order to relay
            de = None
        if de or (z and DE_SPEECH.match(c, z.end())) or describes(c, z.end() if z else m.end()):
            continue
        clause = _clause(c, m.start(), m.end())
        if _question(c if m.group(1) in WRITE_FAMILY + SCREEN else clause):   # the text answers the question
            continue
        if m.group(1) in WRITE_FAMILY + SCREEN and (no_write or (m.group(1) in SCREEN or ANSWER_CONTEXT.search(clause))
                                                   and not WORK_PRODUCT.search(clause)):
            continue
        if m.group(1) in LIGHT and not work_context(c, m.start(), m.group(1)):
            continue
        if m.group(1) in TRANSLATE and LANGUAGE.search(clause):
            continue
        if m.group(1) in DECISION_SET and not LIST_ITEM.match(c):
            continue
        if m.group(1).startswith('kapat') and re.match(r'\s+aç\b', c[m.end():]):   # 'kapat aç' names a restart
            continue
        if c[m.start() - 1:m.start()] not in QUOTE_MARKS and c[m.end():m.end() + 1] not in QUOTE_MARKS:
            return True
    return False
