"""The user's own words: a lock phrase counts only in the user's own text, not in what they pasted or quoted.

Removed before the lock phrases are searched: a pasted block, a fenced code block, a '>' quote line, a quotation in
reporting context, inline code in reporting context, the quoted part of a message that introduces a paste ('aşağıdaki
mesaj: ...'), and a phrase that is reported rather than said (a negated or hypothetical speech act, a told past, a
third person's words, a status report). Openers are searched in the introducing sentence only (tail=False): a lock
in the pasted tail locks, an opener in the pasted tail does not open.
"""
import re

PASTE_BLOCK = re.compile(r'<pasted_content\b[^>]*>.*?</pasted_content\b[^>]*>', re.S)
CODE_BLOCK = re.compile(r'```.*?(?:```|\Z)', re.S)
CODE_INLINE = re.compile(r'`[^`\n]*`')
QUOTE_LINE = re.compile(r'^[ \t]*>.*$', re.M)
BRACKET_LINE = re.compile(r'⟦[^⟧]*⟧')   # a closed machine line; an unclosed one is the user's text
QUOTED = re.compile(r'"[^"\n]{0,300}"|“[^”\n]{0,300}”|«[^»\n]{0,300}»|„[^“”\n]{0,300}[“”]')
MARKS = '"“”«»„`'
# quotation marks and inline code are quotations only in reporting context (a speech or writing verb, or an
# introducing phrase, in the same sentence); the user's own emphasis quotes lose their marks and keep their content
REPORT_VERB = re.compile(r'\b(?:ded[iı]\w*|demiş\w*|diye\b|yaz[dm]ı\w*|yazıyor(?!u[mz])\w*|yazmış\w*|söyle[dm]i\w*|'
                         r'söylüyor(?!u[mz])\w*|cevapla[dm]ı\w*|geç[it]yor\w*|yazıl[ıi]\w*)')
INTRO = re.compile(r'\b(?:aşağıdaki|alttaki)\s+(?:konuşma\w*|yazışma\w*|mesaj\w*|cevab\w*|cevap\w*|yanıt\w*|'
                   r'çıktı\w*|metn\w*|metin\w*)|\bkonuşma\s+(?:yaşandı|geçti|oldu)|\byapıştır\w*|'
                   r'\balıntı\w*|\b(?:şunu|şöyle|bunu)\s+(?:yazdı|dedi|söyledi|yazmış|demiş|cevapladı)\w*|'
                   r'\b(?:dedi|diyor|yazdı|yazmış|demiş)\s+ki\b')
SPEAKER = re.compile(r"[^\W\d][\w'-]{0,19}:\s")   # a dialogue label ('B: ', 'Agent: '): the quotation continues
END = re.compile(r'[.!?;\n]')
# reported speech is only the PAST inflection; present and aorist ('diyorum', 'derim') lock. A continuity word
# ('hâlâ geçerli', 'değişmedi') carries the prohibition into the present and locks.
REPORTED = re.compile(r'\s+(?:ded[iı]\w*|demiş\w*|diye\b)')
CONTINUITY = re.compile(r'\b(?:hâlâ|hala|geçerli\w*|değişmedi\w*|değişmiş\s+değil|sürüyor\w*|aynen\s+devam|uy\b|'
                        r'artık\b)')
ADDRESS = {'sana', 'size', 'sen', 'siz'}
# a negated, conditional, converb or negative-future speech act states no prohibition ('sadece sohbet demiyorum,
# devam et', 'diyene kadar', 'dersem'); a positive future is a repetition and locks
NOT_SAID = re.compile(r'\s+(?:demiy\w*|deme\w*|derse\w*|des[ei]\w*|diyecek\s+değil\w*|diyen\w*|dey\w*|diyerek)\b')
# first-person past ('dedim', 'demiştim') repeats the prohibition and locks, except in narration: a past adverb before
# it or a past verb after it in the same sentence; 'dedim ya' is a reminder; second person ('anladın mı') locks
FIRST_PAST = re.compile(r'ded[iı][mk]|demiş(?:tim|tik)')
YA = re.compile(r'\s*,?\s*(?:ya|işte)\b')
PRESENT_VERB = re.compile(r'\s+(?:\w+\s+)?\w+(?:yor(?:um|uz)|[ae]r[ıi][mz])\b')
PAST_ADVERB = re.compile(r'\b(?:dün\w*|evvelsi\w*|geçen\w*|önceki|önceden|daha\s+önce|o\s+zaman|o\s+gün\w*|'
                         r'o\s+sıra\w*|zamanında|bir\s+keresinde)\b')
EVENT = re.compile(r'\b\w{2,}(?:[dt][ıiuü]|m[ıiuü]ş)\b')
NOT_EVENT = {'şimdi', 'kendi', 'hadi', 'haydi', 'adı', 'tadı', 'ayrıntı'}
# a phrase named as a mode with a past verb in the same clause is a status report ('sadece sohbet kipinde kaldım');
# present ('kipindeyiz') and imperative ('kipine geç') lock
MODE_NOUN = re.compile(r'\s+(?:kip|mod)\w*')
PAST = re.compile(r'\b\w{2,}[dt][ıiuü][mk]?\b')
# a quoted phrase in a list is a mention; a meta noun after the quote is a mention unless a continuity word follows
META_NOUN = re.compile(r'\s*(?:kalı[bp]|kural|kelime|sözcü|ifade|desen|örne)\w*')
# a positive question about the phrase ('sadece sohbet dedim mi') asks about words and does not lock
QUESTION_SAID = re.compile(r'\s+(?:ded[iı](?:m|n|niz|k)|demiş(?:tim|tik))\s+m[ıi]\b|\s+m[ıiuü]\s+ded[iı](?:m|n|niz|k)\b')


def _mark(c):
    return c != '' and c in MARKS


def _in_list(s, m):
    before, after = s[:m.start()].rstrip(), s[m.end():].lstrip()
    return (before.endswith(',') and _mark(before[:-1].rstrip()[-1:])) or (after.startswith(',') and
                                                                            _mark(after[1:].lstrip()[:1]))


def _drop_in_context(rx, s, lock=True):
    """Remove rx matches only in reporting or mention context. In the lock text a match followed by a speech act stays
    and reported() decides; in the opener text it is removed."""
    def _d(m):
        b = max(s.rfind('\n', 0, m.start()), s.rfind('.', 0, m.start())) + 1
        e0 = s.find('\n', m.end()); e1 = s.find('.', m.end())
        e = min([x for x in (e0, e1) if x >= 0] or [len(s)])
        inner = ' ' + m.group(0).strip(MARKS) + ' '
        if lock and (REPORTED.match(s, m.end()) or NOT_SAID.match(s, m.end())):
            return inner
        sentence = s[b:m.start()] + ' ' + s[m.end():e]
        if REPORT_VERB.search(sentence) or INTRO.search(sentence):
            return ' '
        if _in_list(s, m) or (META_NOUN.match(s, m.end()) and not CONTINUITY.search(s, m.end(), e)):
            return ' '
        return inner
    return rx.sub(_d, s)


def own_text(tl, tail=True):
    """The user's own text of a lower-cased message (tail=True: the lock text; False: the opener text, the introducing
    sentence only). An introduced paste: after the colon of the introduction (within 20 characters) the rest of the
    line is the quotation, else the second paragraph is; in a single paragraph the quotation is the first sentence;
    later paragraphs are the user's unless they start with a speaker label. With no colon, only the first paragraph
    is the user's."""
    s = BRACKET_LINE.sub(' ', QUOTE_LINE.sub(' ', CODE_BLOCK.sub(' ', PASTE_BLOCK.sub(' ', tl))))
    p = re.split(r'\n[ \t]*\n', s.strip())
    g = INTRO.search(p[0])
    if g:
        colon = p[0].find(':', g.end(), g.end() + 20)
        head, inner = (p[0][:colon + 1], p[0][colon + 1:].strip()) if colon >= 0 else (p[0], '')
        if len(p) == 1:
            n = END.search(inner)
            s = head + (' ' + inner[n.end():] if tail and n else '')
        elif colon < 0:
            s = p[0]
        else:
            rest = [x for x in (p[1:] if inner else p[2:]) if not SPEAKER.match(x.lstrip())]
            s = head + ('\n' + '\n'.join(rest) if tail and rest else '')
    s = _drop_in_context(QUOTED, s, tail)
    return _drop_in_context(CODE_INLINE, s, tail)


def reported(s, m):
    """Is the match m in s a phrase that does not lock: a negated or hypothetical speech act, a mode status report,
    a past speech act without address, continuity word or 'dedim ya' (first person past only in narration, 'diye'
    only without a first-person present verb after it; third person is somebody else's words)."""
    if QUESTION_SAID.match(s, m.end()) or NOT_SAID.match(s, m.end()):
        return True
    if re.search(r'(?:kip|mod)\w*$', m.group(0)) or MODE_NOUN.match(s, m.end()):
        clause = re.split(r'[.!?\n,;]', s[m.end():], maxsplit=1)[0]
        if any(w not in NOT_EVENT for w in PAST.findall(clause)):
            return True
    a = REPORTED.match(s, m.end())
    if not a:
        return False
    near = s[:m.start()].split()[-4:] + s[m.end():].split()[1:3]
    if ADDRESS & {w.strip('.,!?;:') for w in near}:
        return False
    if CONTINUITY.search(s[a.end():a.end() + 80]) or YA.match(s, a.end()):
        return False
    f = a.group(0).strip()
    if f == 'diye':
        return not PRESENT_VERB.match(s, a.end())
    if FIRST_PAST.fullmatch(f):
        before = re.split(r'[.!?\n]', s[:m.start()])[-1]
        after = re.split(r'[.!?\n]', s[a.end():], maxsplit=1)[0]
        return bool(PAST_ADVERB.search(before)) or any(w not in NOT_EVENT for w in EVENT.findall(after))
    return True


def triggers(rx, s):
    """Does rx match s somewhere that is not reported speech?"""
    return any(not reported(s, m) for m in rx.finditer(s))
