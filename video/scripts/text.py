"""Rules for text, whatever its source: a script, a transcript, or what a
speech recognizer heard.

    normalize("Don’t event-source it.")    "don't event source it"
    split_sentences("It failed, e.g. twice. Then it worked.")
                                            [["It", "failed,", "e.g.", "twice."],
                                             ["Then", "it", "worked."]]

Normalizing lowercases the text, straightens curly apostrophes, splits it at
hyphens and dashes as well as spaces, and strips the punctuation, leaving the
words separated by single spaces. A hyphen splits a word because a speech
recognizer can hear "event-sourced" as one word or two, and a script can write
it either way. What to do with the result, such as scoring how well two texts
line up, is up to the caller.

A sentence ends at a word ending in a full stop, question mark, exclamation
mark or ellipsis, perhaps followed by a closing quote or bracket, when the next
word starts with a capital letter or a digit, perhaps after an opening quote.
An abbreviation doesn't end one. Abbreviations with more than one dot, such as
"e.g." or "U.S.", are recognized by their shape, so they need no list. One-dot
abbreviations, such as "Dr.", look like the last word of a sentence, so they're
listed in ONE_DOT_ABBREVIATIONS. "No." is an abbreviation only before a number:
"No. 5" is one sentence, and "No. That's it." is two.
"""

import re

# --- Configuration -----------------------------------------------------------

ONE_DOT_ABBREVIATIONS = {"vs.", "etc.", "mr.", "mrs.", "ms.", "dr.", "st."}
ABBREVIATIONS_BEFORE_NUMBERS = {"no."}

# --- Normalizing -------------------------------------------------------------


def normalize(text):
    """The text in its standard form: lowercase, curly apostrophes made
    straight, split at spaces, hyphens and dashes, without punctuation, and
    with its words separated by single spaces. Empty if nothing is left, as
    for a lone dash."""
    straightened = text.replace("’", "'").replace("‘", "'")
    words = [re.sub(r"[^a-z0-9']", "", part.lower()) for part in re.split(r"[\s\-–—]+", straightened)]
    return " ".join(word for word in words if word)


# --- Finding sentences -------------------------------------------------------

SENTENCE_END = re.compile(r"[.!?…][\"”’')\]]*$")
SENTENCE_START = re.compile(r"^[\"“‘'(\[]*[A-Z0-9]")
DOTTED_ABBREVIATION = re.compile(r"^[\"“‘'(\[]*(?:[A-Za-z]\.){2,}[\"”’')\]]*$")


def ends_sentence(word, next_word):
    """Whether a sentence ends after `word`, by the rules in the module
    docstring."""
    is_abbreviation = (DOTTED_ABBREVIATION.match(word) is not None
                       or word.lower() in ONE_DOT_ABBREVIATIONS)
    is_abbreviation_before_number = word.lower() in ABBREVIATIONS_BEFORE_NUMBERS and next_word[:1].isdigit()
    return (SENTENCE_END.search(word) is not None
            and not is_abbreviation
            and not is_abbreviation_before_number
            and SENTENCE_START.match(next_word) is not None)


def split_sentences(text):
    """The text's sentences, each a list of its words as written, keeping
    every mark, closing quotes and brackets included. A sentence can run on
    across a line or paragraph break."""
    sentences = []
    current = []
    words = text.split()
    for i, word in enumerate(words):
        current.append(word)
        is_last = i + 1 == len(words)
        if is_last or ends_sentence(word, words[i + 1]):
            sentences.append(current)
            current = []
    return sentences
