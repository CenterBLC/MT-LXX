from typing import TYPE_CHECKING

from classes.GntApiWrapper import GntApiWrapper
from .GntPhraseHandler import GntPhraseHandler
from .WordHandler import WordHandler
from classes.enums.FileBDisplayMode import FileBDisplayMode

if TYPE_CHECKING:
    from classes.Manager import Manager

class GntVerseHandler():

    def __init__(self, manager: "Manager", verse_id: str) -> None:
        self._manager: "Manager" = manager
        self._gnt_wrapper: GntApiWrapper = manager.gnt_wrapper
        self._verse_id: str = verse_id
        self._gnt_phrases: tuple[int] = None
        self._words: tuple[int] = None
        self._wordHandlers: tuple[WordHandler] = None
        self._gntPhraseHandlers: tuple[GntPhraseHandler] = None

        self._nonGntPhrased_wordHandlers_calculated: bool = False
        self._nonGntPhrased_wordHandlers: tuple[WordHandler] = None
        # self._unused_words: list[int] = None

    def get_transformed_content(self) -> str:
        
        verse_text = ""

        strCompressedView: str = ""
        if (self._manager.settings.fileB_display_mode == FileBDisplayMode.COMPRESSED):
            tupleCompressed: tuple = tuple(wordHandler.compressedView for wordHandler in self.wordHandlers)
            strCompressedView = " ".join(tupleCompressed)
            verse_text = strCompressedView

        # dummy return
        # phrases_ofthe_verse: tuple = self._gnt_wrapper.L.d(self._verse_id, 'phrase')
        # for phrase_id in phrases_ofthe_verse:
        #     phrase_handler: PhraseHandler = PhraseHandler(self._manager, phrase_id)
        #     verse_text = f"{verse_text}{phrase_handler.abc()}"

        bo, ch, ve = self._gnt_wrapper.T.sectionFromNode(self._verse_id)
        res = "\t".join([bo, str(ch), str(ve), verse_text.strip()])
        return res
    
    @property
    def gntPhraseHandlers(self) -> tuple[GntPhraseHandler, ...]:
        if self._gntPhraseHandlers is None:
            self._gntPhraseHandlers = tuple(
                GntPhraseHandler(self._manager, phrase_id) for phrase_id in self.gntPhrases
            )
        return self._gntPhraseHandlers
    
    @property
    def wordHandlers(self) -> tuple[WordHandler, ...]:
        if self._wordHandlers is None:
            res = list[WordHandler]()
            for word_id in self.words:
                res.append(WordHandler(self._manager
                                       , word_id
                                       , self))
            self._wordHandlers = tuple(res)
        return self._wordHandlers

    def getContaining_gntPhraseHandlers(self, word_id: int) -> tuple[GntPhraseHandler, ...] | None:
        containing_gntPhraseHandlers = tuple(
                phrase_handler for phrase_handler in self.gntPhraseHandlers 
                if min(phrase_handler.words) <= word_id <= max(phrase_handler.words)
            ) or None # returns None if the tuple is empty
        return containing_gntPhraseHandlers
    
    def getContaining_gntSubsumingPhraseHandlers(self, word_id: int) -> tuple[GntPhraseHandler, ...] | None:
        containing_gntPhraseHandlers = tuple(
                    phrase_handler for phrase_handler in self.gntPhraseHandlers 
                    if word_id in phrase_handler.words
                ) or None # returns None if the tuple is empty
        return containing_gntPhraseHandlers
    
    def get_previous_wordHandler(self, word_id: int) -> WordHandler | None:
        return next(
            (wh for wh in self.wordHandlers if wh._word_id == word_id - 1)
            , None
        )

    def get_subsequent_wordHandler(self, word_id: int) -> WordHandler | None:
        return next(
            (wh for wh in self.wordHandlers if wh._word_id == word_id + 1)
            , None
        )
    
    @property
    def nonGntPhrased_wordHandlers(self) -> tuple[WordHandler, ...] | None:
        if not self._nonGntPhrased_wordHandlers_calculated:
        # if self._nonPhrased_words is None:
            self._nonGntPhrased_wordHandlers = tuple(
                    wh for wh in self.wordHandlers 
                    if wh.gntPhrasePosition.is_without_subsuming_phrase
                ) or None # returns None if the tuple is empty
            self._nonGntPhrased_wordHandlers_calculated = True
        return self._nonGntPhrased_wordHandlers

    @property
    def gntPhrases(self) -> tuple[int, ...]:
        """
        All phrases that have at least one word in this verse, also those that begin in an earlier verse or end in a later one.

        Why they are found through the words: L.d(verse, 'phrase') returns only phrases that lie completely inside the verse.
        In the NT, 198 phrases cross a verse boundary and were missing. Their words were tagged as if they had no phrase,
        or with the tags of the smaller phrases inside. Example, Luke 20:30-31, where "ὁ δεύτερος / καὶ ὁ τρίτος" is one phrase:
            before: καὶ 0, ὁ 0, δεύτερος 0  /  καὶ 0, ὁ 0, τρίτος 0
            now:    καὶ 0, ὁ A, δεύτερος Ã  /  καὶ Ã, ὁ Ã, τρίτος Ạ
        So a verse can now end inside a phrase, and the next verse can begin inside it.
        """
        if self._gnt_phrases is None:
            self._gnt_phrases = tuple(sorted({
                phrase_id
                for word_id in self.words
                for phrase_id in self._gnt_wrapper.L.u(word_id, 'phrase')
            }))
        return self._gnt_phrases

    @property
    def words(self) -> tuple[int, ...]:
        if self._words is None:
            self._words = self._gnt_wrapper.L.d(self._verse_id, 'word')
        return self._words
