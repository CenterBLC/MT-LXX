from typing import TYPE_CHECKING

from classes.GntApiWrapper import GntApiWrapper
from .GntPhraseHandler import GntPhraseHandler
from .dataclasses.WordPositionInPhraseLevelDescriptors import WordPositionInPhraseLevelDescriptors
from .dataclasses.WordPositionInPhraseLevelViews import WordPositionInPhraseLevelViews
from .dataclasses.LevelDescriptor import LevelDescriptor
from .dataclasses.LevelLetters import LevelLetters
from .dataclasses.LevelView import LevelView
from .dataclasses.CompressedView import CompressedView
from .dataclasses.PhraseSyntacticStructureDefinitions import PhraseSyntacticStructureDefinitions
from .enums.SyntacticStructure import SyntacticStructure

if TYPE_CHECKING:
    from classes.Manager import Manager
    from .GntVerseHandler import GntVerseHandler
    from .WordHandler import WordHandler

class WordPositionInGntPhrase():

    def __init__(self
                 , manager: "Manager"
                 , word_id: int
                 , containing_verseHandler: "GntVerseHandler") -> None:

        # assigning received objects        
        self._manager: "Manager" = manager
        self._word_id: int = word_id
        self._containing_verseHandler: "GntVerseHandler" = containing_verseHandler

        # local objects
        self._compressedView: str = None
        self._is_subsequent_wordHandler_calculated: bool = False
        self._subsequent_wordHandler: WordHandler = None
        self._containing_subsuming_phraseHandlers: tuple[GntPhraseHandler] = None
        self._containing_phraseHandlers: tuple[GntPhraseHandler] = None
        self._is_without_subsuming_phrase: bool = None
        self._is_mostRight_element_in_gntPhrase: bool = None
        self._is_mostRight_in_a_nonPhrased_word_sequence: bool = None
        self._is_lastWord_before_phraseRupture: bool = None
        self._is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears: bool = None
        self._phraseAnytypeNestLevelCount: int | None = None
        self._word_position_inPhrase_level_descriptors: WordPositionInPhraseLevelDescriptors = None
        self._word_position_inPhrase_level_compressedViews: WordPositionInPhraseLevelViews = None
        # self._nestedPhraseLevelCountAssigned: bool = False

    @property
    def levelDescriptors(self) -> WordPositionInPhraseLevelDescriptors:
        if self._word_position_inPhrase_level_descriptors is None:
            lds = WordPositionInPhraseLevelDescriptors()
            if self.containing_PhraseHandlers is not None: # meaning both logically and physically containing...
                for phrase_handler in sorted(self.containing_PhraseHandlers, key=lambda ph: ph.phrase_id):
                    lds.add(LevelDescriptor(syntacticalStructureId=phrase_handler.phrase_id
                                            , isWordPhysicalPartOfSyntacticStructure=self._word_id in phrase_handler.words
                                            , gntPhraseHandler=phrase_handler))
            self._word_position_inPhrase_level_descriptors = lds
        return self._word_position_inPhrase_level_descriptors
    
    @property
    def levelCompressedViews(self) -> WordPositionInPhraseLevelViews:
        if self._word_position_inPhrase_level_compressedViews is None:
            lcvs = WordPositionInPhraseLevelViews()
                                                        # self._manager
                                                        # #    , self._word_id
                                                        #    , self.subsequent_wordHandler
                                                        #    , self.levelDescriptors)

            for level_index, level_descriptor in enumerate(self.levelDescriptors):
                
                if level_index not in PhraseSyntacticStructureDefinitions.LEVELS:
                    raise IndexError(f"Level index {level_index} not found in PhraseSyntacticStructureDefinitions.LEVELS")

                if (level_index == 0 and not self._manager.settings.fileB_include_lxxPhrases_level0):
                    continue
                if (level_index == 1 and not self._manager.settings.fileB_include_lxxPhrases_level1):
                    continue
                if (level_index == 2 and not self._manager.settings.fileB_include_lxxPhrases_level2):
                    continue
                if (level_index == 3 and not self._manager.settings.fileB_include_lxxPhrases_level3):
                    continue
                if (level_index == 4 and not self._manager.settings.fileB_include_lxxPhrases_level4):
                    continue

                subsequentWord_level_descriptor = (
                    self.subsequent_wordHandler.gntPhrasePosition.levelDescriptors[level_index]
                    if (self.subsequent_wordHandler 
                        and self.subsequent_wordHandler.gntPhrasePosition.levelDescriptors
                        and level_index < len(self.subsequent_wordHandler.gntPhrasePosition.levelDescriptors))
                    else None
                )
                
                # is_same_structure_to_subsequent_Word = (
                #     subsequentWord_level_descriptor and 
                #     subsequentWord_level_descriptor.syntacticalStructureId == level_descriptor.syntacticalStructureId
                # )
                
                compressedView: CompressedView = CompressedView(
                    
                    # first, take the end of the structure, then other elements. The Beginning == The End in some cases.
                    self.getStructureSymbolAccordingToSettings(level_index, SyntacticStructure.END_OF_STRUCTURE) 
                    # if not is_same_structure_to_subsequent_Word
                    if self._word_id == level_descriptor.gntPhraseHandler.theMostRightWord

                    else self.getStructureSymbolAccordingToSettings(level_index, SyntacticStructure.START_OF_STRUCTURE) 
                    if self._word_id == level_descriptor.gntPhraseHandler.theMostLeftWord

                    # Must come before the next two, because the words of an intercalating phrase would fall into them.
                    else self.getStructureSymbolAccordingToSettings(level_index, SyntacticStructure.IN_INTERCALATING_STRUCTURE) 
                    if self.is_in_intercalating_phrase(level_descriptor)

                    else self.getStructureSymbolAccordingToSettings(level_index, SyntacticStructure.IN_SUBSUMING_STRUCTURE) 
                    if level_descriptor.isWordPhysicalPartOfSyntacticStructure

                    else self.getStructureSymbolAccordingToSettings(level_index, SyntacticStructure.IN_BREAKING_STRUCTURE)
                )

                levelView = LevelView(level_descriptor, compressedView)
                lcvs.add(levelView)
                if (level_index != len (lcvs)-1):
                    raise IndexError(f"Level index {level_index} not found in WordPositionInPhraseLevelViews")
                
            self._word_position_inPhrase_level_compressedViews = lcvs
        return self._word_position_inPhrase_level_compressedViews

    def is_in_intercalating_phrase(self, level_descriptor: LevelDescriptor) -> bool:
        """
        True if the word belongs to an intercalating phrase (see GntPhraseHandler.is_crossed_by).

        Why these words need their own tag: the tags of one level assume that each phrase ends before the next one
        begins. An intercalating phrase begins in the gap of another phrase and continues after its end.
        Luke 7:17 without the own tag:
            ὁ A, λόγος Ã, οὗτος Ã, ἐν Ȧ, ὅλῃ Ȧ, τῇ Ȧ, Ἰουδαίᾳ Ȧ, περὶ Ã, αὐτοῦ Ạ, καὶ Ã, πάσῃ Ã, τῇ Ã, περιχώρῳ Ạ
        The first phrase is closed at αὐτοῦ, and καὶ stands inside a phrase that was never opened. Besides, nothing shows
        that ἐν ὅλῃ τῇ Ἰουδαίᾳ belongs to it. With the own tag:
            ὁ A, λόγος Ã, οὗτος Ã, ἐν Ä, ὅλῃ Ä, τῇ Ä, Ἰουδαίᾳ Ä, περὶ Ã, αὐτοῦ Ạ, καὶ Ä, πάσῃ Ä, τῇ Ä, περιχώρῳ Ạ
        Now both phrases can be read back from the tags: Ä is the second phrase, and it is closed by the second Ạ.
        """
        phrase_handler = level_descriptor.gntPhraseHandler

        if level_descriptor.isWordPhysicalPartOfSyntacticStructure:
            # After the end of the first phrase: the word's own phrase is the intercalating one.
            return any(other.is_crossed_by(phrase_handler) for other in self._containing_verseHandler.gntPhraseHandlers)

        # In the gap of the first phrase: the word belongs to another phrase that continues after the first one.
        return any(phrase_handler.is_crossed_by(other) and self._word_id in other.words
                   for other in self.containing_PhraseHandlers)

    def getStructureSymbolAccordingToSettings(self, level_index: int, structure_part: SyntacticStructure) -> str:
        
        if structure_part == SyntacticStructure.START_OF_STRUCTURE:
            if self._manager.settings.fileB_include_structurePart_start:
                return PhraseSyntacticStructureDefinitions.LEVELS[level_index].start_of_structure
            else:
                return self._manager.settings.orphan_symbol
        
        if structure_part == SyntacticStructure.END_OF_STRUCTURE:
            if self._manager.settings.fileB_include_structurePart_end:
                return PhraseSyntacticStructureDefinitions.LEVELS[level_index].end_of_structure
            else:
                return self._manager.settings.orphan_symbol
        
        if structure_part == SyntacticStructure.IN_SUBSUMING_STRUCTURE:
            if self._manager.settings.fileB_include_structurePart_subsuming:
                return PhraseSyntacticStructureDefinitions.LEVELS[level_index].in_subsuming_structure
            else:
                return self._manager.settings.orphan_symbol
        
        if structure_part == SyntacticStructure.IN_BREAKING_STRUCTURE:
            if self._manager.settings.fileB_include_structurePart_breaking:
                return PhraseSyntacticStructureDefinitions.LEVELS[level_index].in_breaking_structure
            else:
                return self._manager.settings.orphan_symbol
            
        if structure_part == SyntacticStructure.IN_INTERCALATING_STRUCTURE:
            if self._manager.settings.fileB_include_structurePart_intercalating:
                return PhraseSyntacticStructureDefinitions.LEVELS[level_index].in_intercalating_structure
            else:
                return self._manager.settings.orphan_symbol
            
        raise Exception(f"Unknown structure_part {structure_part}")

    @property
    def phraseAnytypeNestLevelCount(self) -> int:
        """
        Count None:     the Count has not been calcualted yet
        Count 0:        the word has no phrases
        Count 1:        the word has only 1 phrase
        Count 2:        the word has 2 phrases where the second phrase is nested under the first phrase
        ...
        Count Z:        the word has Z subnested phrases
        """
        if self._phraseAnytypeNestLevelCount is None:
            self._phraseAnytypeNestLevelCount = len(self.containing_PhraseHandlers) if self.containing_PhraseHandlers is not None else 0
        return self._phraseAnytypeNestLevelCount
    
    
    @property
    def subsequent_wordHandler(self) -> "WordHandler":
        if not self._is_subsequent_wordHandler_calculated:
            self._subsequent_wordHandler = self._containing_verseHandler.get_subsequent_wordHandler(self._word_id)
            self._is_subsequent_wordHandler_calculated = True
        return self._subsequent_wordHandler

    @property
    def is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears(self) -> bool:
        if self._is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears is None:
            # first, ruling out scenarios that are not relevant for this property
            if (self.is_without_subsuming_phrase): 
                self._is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears = False
            elif (self.subsequent_wordHandler is None):
                self._is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears = False
            elif (self.is_mostRight_element_in_gntPhrase):
                self._is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears = False
            # finally, calculating the property
            else:
                self._is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears = (
                    len(self.subsequent_wordHandler.gntPhrasePosition.containing_subsumingPhraseHandlers) >
                    len(self.containing_subsumingPhraseHandlers)
                )
        return self._is_inside_phrase_but_is_lastWord_before_additionalPhraseAppears

    @property
    def is_lastWord_before_phraseRupture(self) -> bool:
        if self._is_lastWord_before_phraseRupture is None:
            if (self.is_without_subsuming_phrase): 
                self._is_lastWord_before_phraseRupture = False
            else:
                self._is_lastWord_before_phraseRupture = any(
                        self._word_id != phrase_handler.words[-1]
                        and (self._word_id + 1) not in phrase_handler.words
                        for phrase_handler in self.containing_subsumingPhraseHandlers
                    )
        return self._is_lastWord_before_phraseRupture
    
    @property
    def is_mostRight_element_in_gntPhrase(self) -> bool:
        if self._is_mostRight_element_in_gntPhrase is None:
            self._is_mostRight_element_in_gntPhrase = (
                self.containing_subsumingPhraseHandlers is not None and any(
                    phrase_handler.words[-1] == int(self._word_id)
                    for phrase_handler in self.containing_subsumingPhraseHandlers
                )
            )
        return self._is_mostRight_element_in_gntPhrase
    
    @property
    def is_without_subsuming_phrase(self) -> bool:
        if self._is_without_subsuming_phrase is None:
            self._is_without_subsuming_phrase = self.containing_subsumingPhraseHandlers is None
        return self._is_without_subsuming_phrase
    
    @property
    def is_mostRight_in_a_nonPhrased_word_sequence(self) -> bool:
        if self._is_mostRight_in_a_nonPhrased_word_sequence is None:
            if (not self.is_without_subsuming_phrase): # there is at least one phrase for this word
                self._is_mostRight_in_a_nonPhrased_word_sequence = False
            else:
                self._is_mostRight_in_a_nonPhrased_word_sequence = not ( #negation
                    any(# there is a non-phrased word to the right of the current word
                        wh._word_id == self._word_id + 1
                        for wh in self._containing_verseHandler.nonGntPhrased_wordHandlers
                    )
                )
        return self._is_mostRight_in_a_nonPhrased_word_sequence
    
    @property
    def containing_PhraseHandlers(self) -> tuple[GntPhraseHandler]:
        """
        "Anytype" includes both subsuming and breaking phrases.
        This method returns all types of phrases
        """
        if self._containing_phraseHandlers is None:
            self._containing_phraseHandlers = self._containing_verseHandler.getContaining_gntPhraseHandlers(self._word_id)
        return self._containing_phraseHandlers
    

    @property
    def containing_subsumingPhraseHandlers(self) -> tuple[GntPhraseHandler]:
        """
        Phrase handlers could be calculated through 
        phrases = L.u(w, otype='phrase')
        But creating phrase handlers by the parent Verse object ensures there is only one Phrase Handler instance per phrase across all objects
        """
        if self._containing_subsuming_phraseHandlers is None:
            self._containing_subsuming_phraseHandlers = self._containing_verseHandler.getContaining_gntSubsumingPhraseHandlers(self._word_id)
        return self._containing_subsuming_phraseHandlers
    
