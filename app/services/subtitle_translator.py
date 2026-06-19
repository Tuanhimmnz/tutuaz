import logging
from pathlib import Path
import pysubs2

logger = logging.getLogger(__name__)


class SubtitleTranslator:
    """
    Service responsible for translating SubRip (.srt) files using the active AI service.
    Handles text extraction, batch translation to optimize API usage, and SRT file reconstruction.
    """

    def __init__(self, ai_service):
        """
        Args:
            ai_service (AIAnalysisService): The AI service helper.
        """
        self.ai_service = ai_service

    def translate_srt(
        self,
        input_srt_path: Path | str,
        output_srt_path: Path | str,
        target_language: str,
        batch_size: int = 20,
    ) -> Path:
        """
        Reads an input SRT file, translates its text content in batches, 
        and saves the translated subtitles to a new SRT file preserving the original timestamps.

        Args:
            input_srt_path: Path to the original subtitle file.
            output_srt_path: Path where the translated subtitle file will be saved.
            target_language: Target language code (e.g. 'vi', 'en').
            batch_size: Number of subtitle lines to translate per API request.

        Returns:
            Path: The path to the translated SRT file.
        """
        input_path = Path(input_srt_path)
        output_path = Path(output_srt_path)
        if not input_path.exists():
            raise FileNotFoundError(f"Input subtitle file not found: {input_path}")
        if input_path.stat().st_size == 0:
            logger.warning("Subtitle file is empty. Writing empty output file.")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text("", encoding="utf-8")
            return output_path
        logger.info(f"Loading subtitle file for translation: {input_path}")
        subs = pysubs2.load(str(input_path), encoding="utf-8")
        texts_to_translate = [event.text.strip() for event in subs]
        if not texts_to_translate:
            logger.warning("Subtitle file has no events. Copying original file directly.")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            subs.save(str(output_path), encoding="utf-8")
            return output_path
        logger.info(f"Translating {len(texts_to_translate)} lines in batches of {batch_size} into language: {target_language}")
        translated_texts = []
        for i in range(0, len(texts_to_translate), batch_size):
            batch = texts_to_translate[i : i + batch_size]
            try:
                translated_batch = self.ai_service.translate_subtitles(batch, target_language)
                if len(translated_batch) != len(batch):
                    logger.warning(f"Batch translation returned mismatched count. Expected {len(batch)}, got {len(translated_batch)}. Falling back to original texts.")
                    translated_batch = batch
            except Exception as e:
                logger.error(f"Failed to translate subtitle batch starting at index {i}: {e}. Falling back to original texts.")
                translated_batch = batch
            translated_texts.extend(translated_batch)
        for idx, event in enumerate(subs):
            if idx < len(translated_texts):
                event.text = translated_texts[idx]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        subs.save(str(output_path), encoding="utf-8")
        logger.info(f"Successfully translated and saved subtitle to: {output_path}")
        return output_path
