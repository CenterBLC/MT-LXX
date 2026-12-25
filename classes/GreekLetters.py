"""
Uniform Greek letters for the A-file.

What this module does:
It writes every Greek word (text word and lemma) with exactly the characters that occur in the A-file of the NT.

Why it is needed:
The model of ssi_morphology_serg reads single characters. Its list of characters is made from the training data (the NT).
A character that is not in this list stops the prediction with a KeyError (encode_string in src/data.py).
Counted for the LXX (CenterBLC/LXX, version 1935, features 'word' and 'lex_utf8', 623,693 words):
    237,622 words contain at least one character that is unknown to the model. With windows of 10 words,
            98% of all windows contain such a word, so practically nothing could be predicted.
        144 words are left when the same letter is always written in the same way (steps 1 to 3 below).
          0 words are left when these 144 words get the nearest known letter (step 4).

Method:
    1. Grave accents become acute accents: τὴν > τήν.
       Why: N1904 (feature 'normalized') has only acute accents. The grave says nothing about the syntax;
       it only shows that another word follows. This also concerns καὶ and δὲ. They are not among the 237,622 words,
       because ὶ and ὲ happen to be known from two lemmas of N1904 (τὶς, εἰδὲ μή), but the model has never seen them in καί or δέ.
    2. Acute accents get the character codes of N1904.
       Why: Unicode has two codes for the same letter, e.g., ά = U+1F71 (N1904) and U+03AC (LXX).
       They look the same, but for the model they are two different characters.
    3. The elision sign becomes the one of N1904: καθ᾿ (U+1FBF) > καθ’ (U+2019).
    4. The few characters that do not occur in the NT at all become the nearest known letter (see NEAREST_KNOWN).

The NT itself is not changed: tested with all 137,779 words of N1904, the A-file of the NT stays identical.
Only the A-file is affected. The TF data keeps the original spelling.
"""

import unicodedata

GRAVE = '\u0300'
ACUTE = '\u0301'

# Step 2. The letters with an acute accent in the codes of N1904.
# Why numbers and not letters: both codes look the same on the screen, and some editors and tools (all that use the
# standard form NFC) silently replace the first code by the second one. Then this table would have no effect.
_N1904_ACUTE_CODES = (0x1F71, 0x1F73, 0x1F75, 0x1F77, 0x1F79, 0x1F7B, 0x1F7D,  # ά έ ή ί ό ύ ώ
                      0x1FD3, 0x1FE3,                                          # ΐ ΰ
                      0x1FBB, 0x1FC9, 0x1FCB, 0x1FDB, 0x1FEB, 0x1FF9, 0x1FFB)  # Ά Έ Ή Ί Ύ Ό Ώ
# NFC gives the other code of the same letter, e.g., U+1F71 > U+03AC. The table is used in the opposite direction.
_TO_N1904_CODES = {ord(unicodedata.normalize('NFC', chr(code))): chr(code) for code in _N1904_ACUTE_CODES}

# Step 4. The characters of the 144 words. The number after each line says in how many words it occurs (after steps 1 to 3).
# "Nearest" means: the same letter with the same breathing and the same iota subscript; only the accent differs.
# Why the accent may differ: the breathing can distinguish words (ᾧ "to whom" is not ᾠ), the accent hardly ever does.
NEAREST_KNOWN = str.maketrans({
    '\u1FA4': '\u1FA0',  # ᾤ > ᾠ, e.g., ᾤκησεν (55)
    '\u1F86': '\u1F84',  # ᾆ > ᾄ, e.g., ᾆσμα (16)
    '\u1F80': '\u1F84',  # ᾀ > ᾄ, e.g., ᾀδόντων (13)
    '\u1F68': '\u1F6C',  # Ὠ > Ὤ, e.g., the lemma Ὠβήδ (16)
    '\u02B9': '\u2019',  # the sign after a Greek number, e.g., the lemma κθʹ = 29 (23). The word itself, κθ᾿, gets the same sign in step 3.
    '\u03DB': '\u03C2',  # ϛ > ς, the number sign for 6 (2). It is no letter of a word; ς has the same shape.
    '\u03DD': '\u03C2',  # ϝ > ς, the same number 6 in the lemma (2)
    '\u2014': None,      # The dash in names, e.g., Ιεχονια—ασιρ (22), is left out. Why: the NT has no dash and no letter that is near to it.
    '-': None,           # The same dash in the lemma: Ιεχονια-ασιρ (12)
})


# The only lemmas of N1904 that contain a grave accent (540 words). They stay as they are.
# Why: the grave has a meaning here. N1904 writes τὶς for "someone" (529 words) and τίς for "who?". With an acute accent
# both would become the same lemma, and the model would lose this information. The spaces are already removed (see get_lemma_value).
# NFC: this list is compared in the standard form, so that it does not matter which code of ή or ί an editor saves here (see step 2).
N1904_LEMMAS_WITH_GRAVE = {unicodedata.normalize('NFC', lemma) for lemma in ('τὶς', 'εἰδὲμή', 'τὸὄνομα', 'τὸἐναντίον')}


def make_uniform_lemma(lemma: str) -> str:
    """The same as make_uniform, but for a lemma: the four lemmas of N1904 with a grave accent are not changed."""
    if unicodedata.normalize('NFC', lemma) in N1904_LEMMAS_WITH_GRAVE:
        return lemma
    return make_uniform(lemma)


def make_uniform(text: str) -> str:
    """
    Write a Greek word with the characters of the A-file of the NT (see the explanation at the top of this file).
    Example: τὴν > τήν, καθ᾿ > καθ’, ᾤκησεν > ᾠκησεν.
    """
    # Step 1. NFD takes every letter apart into the letter and its signs. Why: so one replacement is enough for all
    # letters with a grave accent (ὰ, ἂ, ἃ, ὢ, ῒ ...), and none can be forgotten. NFC puts them together again.
    text = unicodedata.normalize('NFD', text).replace(GRAVE, ACUTE)
    text = unicodedata.normalize('NFC', text)
    # Step 2
    text = text.translate(_TO_N1904_CODES)
    # Step 3
    text = text.replace('\u1FBF', '\u2019')
    # Step 4
    return text.translate(NEAREST_KNOWN)
