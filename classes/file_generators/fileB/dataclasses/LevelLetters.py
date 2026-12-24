from dataclasses import dataclass

@dataclass(frozen=True)
class LevelLetters:
    start_of_structure: str
    in_subsuming_structure: str
    in_breaking_structure: str
    end_of_structure: str
    # The word belongs to a phrase that begins in the gap of another phrase and ends after it (see GntPhraseHandler.is_crossed_by).
    # It has a default value, because so far only level 0 has a letter for it.
    in_intercalating_structure: str = "not_defined"